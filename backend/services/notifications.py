import psycopg

from core.audit import log_action
from core.errors import BadRequest, NotFound
from core.rbac import require_access
from queries import bookings as bookings_q
from queries import notifications as notifications_q
from services.bookings import cancel_booking
from services.callbacks import ask_for_new_date
from services.sms_language import choose_sms_text

ALERT_TYPES = ("rain", "repair")


def create_notification(
    conn: psycopg.Connection,
    user_id: int,
    phone: str,
    notif_type: str,
    text_hi: str,
    text_en: str,
    booking_id: int | None = None,
    sms_en: str | None = None,
) -> tuple[str, str, int]:
    notifications_q.insert_notification(
        conn,
        user_id=user_id,
        booking_id=booking_id,
        notif_type=notif_type,
        text_hi=text_hi,
        text_en=text_en,
    )
    return phone, choose_sms_text(conn, user_id, text_hi, sms_en or text_en), user_id


def tell_office(conn, notif_type, text_hi, text_en):
    for user_id in notifications_q.list_office_user_ids(conn):
        notifications_q.insert_notification(
            conn, user_id=user_id, booking_id=None, notif_type=notif_type,
            text_hi=text_hi, text_en=text_en,
        )


def mark_read(conn, user, notification_id):
    saved = notifications_q.mark_read(conn, notification_id, user["id"])
    if saved is None:
        raise NotFound("Notification not found")
    return saved


def send_message(conn, user, data):
    farmer_id = data.farmer_id if data.target_type == "farmer" else None
    village_id = data.village_id if data.target_type == "village" else None
    booking_id = data.booking_id if data.target_type == "booking" else None
    with conn.transaction():
        if booking_id is not None:
            booking = bookings_q.get_booking_detail(conn, booking_id)
            farmer_id = booking["farmer_id"] if booking else None
        farmers = notifications_q.find_message_farmers(conn, farmer_id, village_id)
        if not farmers:
            raise NotFound("No farmer was found for this message")
        messages = [
            create_notification(
                conn, farmer["id"], farmer["phone"], data.type, data.text_hi, data.text_en, booking_id
            )
            for farmer in farmers
        ]
        details = {
            "type": data.type, "farmer_id": farmer_id, "village_id": village_id,
            "booking_id": booking_id, "sent_count": len(messages),
        }
        log_action(conn, user, "notifications", booking_id or 0, "create", details)
    return messages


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
                sms_en=f"Machine {code} is in repair. Reply KEEP, NEW (new date) or CANCEL.",
            )
        )

    tell_office(
        conn, "breakdown", f"मशीन {code} खराब: {issue}", f"Machine {code} broke down: {issue}"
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
