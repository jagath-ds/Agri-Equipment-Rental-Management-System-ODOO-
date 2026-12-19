import psycopg

from core.audit import log_action
from core.errors import BadRequest, NotFound
from core.rbac import require_access
from queries import bookings as bookings_q
from queries import notifications as notifications_q
from services.bookings import cancel_booking
from services.callbacks import ask_for_new_date

ALERT_TYPES = ("rain", "repair")


def create_notification(
    conn: psycopg.Connection,
    user_id: int,
    phone: str,
    notif_type: str,
    text_hi: str,
    text_en: str,
    booking_id: int | None = None,
) -> tuple[str, str, int]:
    notifications_q.insert_notification(
        conn,
        user_id=user_id,
        booking_id=booking_id,
        notif_type=notif_type,
        text_hi=text_hi,
        text_en=text_en,
    )
    return phone, text_hi, user_id


def respond_to_alert(conn, user, notification_id, response):
    messages = []
    with conn.transaction():
        alert = notifications_q.find_notification(conn, notification_id, user["id"])
        if alert is None:
            raise NotFound("Notification not found")
        if alert["type"] not in ALERT_TYPES or alert["booking_id"] is None:
            raise BadRequest("This message does not need an answer")
        bookings_q.lock_booking(conn, alert["booking_id"])
        booking = bookings_q.get_booking_detail(conn, alert["booking_id"])
        if booking["status"] != "booked":
            raise BadRequest("This booking can no longer be changed")

        saved = notifications_q.respond_notification(conn, alert["id"], user["id"], response)
        log_action(conn, user, "notifications", alert["id"], "update", {"response": response})
        if response == "cancel":
            access = require_access(conn, user, "bookings", "update")
            booking, text = cancel_booking(conn, access, booking["id"])
            messages.append((booking["farmer_phone"], text, booking["farmer_id"]))
        elif response == "reschedule":
            ask_for_new_date(conn, user, booking["id"])
    return saved, messages


def trigger_repair_alerts(conn: psycopg.Connection, machine: dict, issue: str) -> list[tuple]:
    code = machine["code"]
    messages = []
    for row in notifications_q.get_bookings_hit_by_breakdown(conn, machine["id"]):
        if row["status"] == "in_progress":
            notifications_q.insert_notification(
                conn,
                user_id=row["farmer_id"],
                booking_id=row["booking_id"],
                notif_type="breakdown",
                text_hi=f"मशीन {code} खराब हो गई है। आपका काम रुक सकता है।",
                text_en=f"Machine {code} has broken down. Your job may be delayed.",
            )
            continue
        text_hi = f"मशीन {code} मरम्मत में है। जवाब दें KEEP / NEW / CANCEL"
        text_en = (
            f"Machine {code} is in repair. Please choose Keep, Reschedule, or Cancel "
            f"for booking #{row['booking_id']}."
        )
        messages.append(
            create_notification(
                conn,
                user_id=row["farmer_id"],
                phone=row["farmer_phone"],
                notif_type="repair",
                text_hi=text_hi,
                text_en=text_en,
                booking_id=row["booking_id"],
            )
        )

    for user_id in notifications_q.list_office_user_ids(conn):
        notifications_q.insert_notification(
            conn,
            user_id=user_id,
            booking_id=None,
            notif_type="breakdown",
            text_hi=f"मशीन {code} खराब: {issue}",
            text_en=f"Machine {code} broke down: {issue}",
        )
    return messages


def trigger_straw_reaper_suggestion(conn: psycopg.Connection, booking_id: int) -> tuple:
    row = notifications_q.get_booking_farmer(conn, booking_id)
    return create_notification(
        conn,
        user_id=row["farmer_id"],
        phone=row["farmer_phone"],
        notif_type="straw_reaper",
        text_hi="कटाई पूरी हुई। पराली जुर्माने से बचने के लिए स्ट्रॉ रीपर बुक करें।",
        text_en="Harvest complete! Book a Straw Reaper now to avoid stubble-burning penalties.",
        booking_id=row["booking_id"],
    )
