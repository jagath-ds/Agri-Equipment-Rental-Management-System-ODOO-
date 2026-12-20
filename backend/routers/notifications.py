from datetime import date, datetime, time, timedelta

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, Query

from config import IST
from core.audit import log_action
from core.rbac import Access, allow, allow_all, apply_scope
from database import get_db
from queries import bookings as bookings_q
from queries import notifications as notifications_q
from schemas.notification import (
    MessageSend,
    MessageSent,
    NotificationOut,
    NotificationRespond,
    RainAlertRequest,
    RainAlertResponse,
    RainAlertStatusResponse,
)
from services import notifications as notifications_service
from services.sms import send_all

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    mine: bool = False,
    access: Access = Depends(allow("notifications", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    condition, values = apply_scope("notifications", access)
    if mine:
        condition, values = "notifications.user_id = %s", [access.user["id"]]
    return notifications_q.list_notifications(conn, condition, values)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    access: Access = Depends(allow("notifications", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    return notifications_service.mark_read(conn, access.user, notification_id)


@router.patch("/notifications/{notification_id}/respond", response_model=NotificationOut)
def respond_to_notification(
    notification_id: int,
    payload: NotificationRespond,
    background: BackgroundTasks,
    access: Access = Depends(allow("notifications", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    saved, messages = notifications_service.respond_to_alert(
        conn, access.user, notification_id, payload.response
    )
    background.add_task(send_all, messages)
    return saved


@router.post("/messages/send", response_model=MessageSent)
def send_message(
    payload: MessageSend,
    background: BackgroundTasks,
    access: Access = Depends(allow_all("notifications", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    messages = notifications_service.send_message(conn, access.user, payload)
    background.add_task(send_all, messages)
    return {"sent_count": len(messages)}


@router.post("/alerts/rain", response_model=RainAlertResponse)
def send_rain_alert(
    payload: RainAlertRequest,
    background: BackgroundTasks,
    access: Access = Depends(allow_all("notifications", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    day_start = datetime.combine(payload.date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)
    today = datetime.combine(datetime.now(IST).date(), time.min, tzinfo=IST)
    text_hi = f"बारिश की चेतावनी ({payload.date.strftime('%d-%m')}): जवाब दें KEEP / NEW / CANCEL"

    with conn.transaction():
        bookings_q.lock_day(conn, payload.date)
        rows = notifications_q.get_bookings_for_rain_alert(
            conn, payload.village_ids, day_start, day_end, today, text_hi
        )
        messages = []
        for row in rows:
            text_en = (
                f"Rain alert for {payload.date.strftime('%d-%m')}: "
                f"please choose Keep, Reschedule, or Cancel for booking #{row['booking_id']}."
            )
            messages.append(notifications_service.create_notification(
                conn,
                user_id=row["farmer_id"],
                phone=row["farmer_phone"],
                notif_type="rain",
                text_hi=text_hi,
                text_en=text_en,
                booking_id=row["booking_id"],
                sms_en=f"Rain alert ({payload.date:%d-%m}). Reply KEEP, NEW (new date) or CANCEL.",
            ))

        log_action(
            conn,
            user=access.user,
            module="notifications",
            record_id=0,
            action="create",
            details={"type": "rain", "village_ids": payload.village_ids, "notified_count": len(rows)},
        )

    background.add_task(send_all, messages)
    return RainAlertResponse(notified_count=len(rows))


@router.get("/alerts/rain/status", response_model=RainAlertStatusResponse)
def get_rain_alert_status(
    date: date = Query(...),
    access: Access = Depends(allow_all("notifications", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    day_start = datetime.combine(date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    rows = notifications_q.get_rain_alert_status(conn, day_start, day_end)
    replied = [r for r in rows if r["response"]]
    pending = [r for r in rows if not r["response"]]
    return RainAlertStatusResponse(replied=replied, pending=pending)
