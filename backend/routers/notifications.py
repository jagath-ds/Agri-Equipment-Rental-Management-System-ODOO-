from datetime import date, datetime, time, timedelta, timezone

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from queries import notifications_q
from schemas.notification import (
    NotificationOut,
    NotificationRespond,
    RainAlertRequest,
    RainAlertResponse,
    RainAlertStatusResponse,
)
from services.auth_stub import AccessContext, allow, get_conn, log_audit
from services.notifications import create_notification_and_sms

router = APIRouter(prefix="/api", tags=["notifications"])
IST = timezone(timedelta(hours=5, minutes=30))


@router.get("/notifications", response_model=list[NotificationOut])
def list_my_notifications(
    access: AccessContext = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    return notifications_q.list_user_notifications(conn, access.user["id"])


@router.patch("/notifications/{notification_id}/respond", response_model=NotificationOut)
def respond_to_notification(
    notification_id: int,
    payload: NotificationRespond,
    access: AccessContext = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_conn),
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

        log_audit(
            conn,
            user_id=access.user["id"],
            module="notifications",
            record_id=notif["id"],
            action="update",
            details={"response": payload.response},
        )
    return notif


@router.post("/alerts/rain", response_model=RainAlertResponse)
def send_rain_alert(
    payload: RainAlertRequest,
    access: AccessContext = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_conn),
):
    day_start = datetime.combine(payload.date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    with conn.transaction():
        rows = notifications_q.get_bookings_for_rain_alert(
            conn, payload.village_ids, day_start, day_end
        )
        for row in rows:
            text_hi = f"बारिश की चेतावनी ({payload.date.strftime('%d-%m')}): जवाब दें KEEP / NEW / CANCEL"
            text_en = (
                f"Rain alert for {payload.date.strftime('%d-%m')}: "
                f"please choose Keep, Reschedule, or Cancel for booking #{row['booking_id']}."
            )
            create_notification_and_sms(
                conn,
                user_id=row["farmer_id"],
                phone=row["farmer_phone"],
                notif_type="rain",
                text_hi=text_hi,
                text_en=text_en,
                booking_id=row["booking_id"],
            )

        log_audit(
            conn,
            user_id=access.user["id"],
            module="notifications",
            record_id=0,
            action="create",
            details={"type": "rain", "village_ids": payload.village_ids, "notified_count": len(rows)},
        )
    return RainAlertResponse(notified_count=len(rows))


@router.get("/alerts/rain/status", response_model=RainAlertStatusResponse)
def get_rain_alert_status(
    date: date = Query(...),
    access: AccessContext = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    day_start = datetime.combine(date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    rows = notifications_q.get_rain_alert_status(conn, day_start, day_end)
    replied = [r for r in rows if r["response"]]
    pending = [r for r in rows if not r["response"]]
    return RainAlertStatusResponse(replied=replied, pending=pending)