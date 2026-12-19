from datetime import date, datetime, time, timedelta

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from config import IST
from core.audit import log_action
from core.rbac import Access, allow, allow_all, apply_scope, require_access
from database import get_db
from queries import notifications as notifications_q
from schemas.notification import (
    NotificationOut,
    NotificationRespond,
    RainAlertRequest,
    RainAlertResponse,
    RainAlertStatusResponse,
)
from services.bookings import cancel_booking
from services.sms import send_all, send_sms

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get("/notifications", response_model=list[NotificationOut])
def list_my_notifications(
    access: Access = Depends(allow("notifications", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    condition, values = apply_scope("notifications", access)
    return notifications_q.list_notifications(conn, condition, values)


@router.patch("/notifications/{notification_id}/respond", response_model=NotificationOut)
def respond_to_notification(
    notification_id: int,
    payload: NotificationRespond,
    background: BackgroundTasks,
    access: Access = Depends(allow("notifications", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.transaction():
        notif = notifications_q.respond_notification(
            conn,
            notification_id=notification_id,
            user_id=access.user["id"],
            response=payload.response,
        )
        if not notif:
            raise HTTPException(status_code=404, detail="Notification not found")

        log_action(
            conn,
            user=access.user,
            module="notifications",
            record_id=notif["id"],
            action="update",
            details={"response": payload.response},
        )
        if payload.response == "cancel" and notif["booking_id"]:
            booking_access = require_access(conn, access.user, "bookings", "update")
            booking, text = cancel_booking(conn, booking_access, notif["booking_id"])
            background.add_task(send_sms, booking["farmer_phone"], text, booking["farmer_id"])
    return notif


@router.post("/alerts/rain", response_model=RainAlertResponse)
def send_rain_alert(
    payload: RainAlertRequest,
    background: BackgroundTasks,
    access: Access = Depends(allow_all("notifications", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    day_start = datetime.combine(payload.date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)
    text_hi = f"बारिश की चेतावनी ({payload.date.strftime('%d-%m')}): जवाब दें KEEP / NEW / CANCEL"

    with conn.transaction():
        rows = notifications_q.get_bookings_for_rain_alert(
            conn, payload.village_ids, day_start, day_end
        )
        for row in rows:
            text_en = (
                f"Rain alert for {payload.date.strftime('%d-%m')}: "
                f"please choose Keep, Reschedule, or Cancel for booking #{row['booking_id']}."
            )
            notifications_q.insert_notification(
                conn,
                user_id=row["farmer_id"],
                booking_id=row["booking_id"],
                notif_type="rain",
                text_hi=text_hi,
                text_en=text_en,
            )

        log_action(
            conn,
            user=access.user,
            module="notifications",
            record_id=0,
            action="create",
            details={"type": "rain", "village_ids": payload.village_ids, "notified_count": len(rows)},
        )

    messages = [(row["farmer_phone"], text_hi, row["farmer_id"]) for row in rows]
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
