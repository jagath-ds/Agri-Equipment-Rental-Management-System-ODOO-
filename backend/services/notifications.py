import psycopg

from queries import notifications as notifications_q
from services.sms import send_sms


def create_notification_and_sms(
    conn: psycopg.Connection,
    user_id: int,
    phone: str | None,
    notif_type: str,
    text_hi: str,
    text_en: str,
    booking_id: int | None = None,
) -> dict:
    notif = notifications_q.insert_notification(
        conn,
        user_id=user_id,
        booking_id=booking_id,
        notif_type=notif_type,
        text_hi=text_hi,
        text_en=text_en,
    )
    if phone:
        send_sms(phone, text_hi, user_id)
    return notif


def trigger_repair_alerts(conn: psycopg.Connection, machine_id: int) -> int:
    """Hook for Member 3: notify upcoming booked farmers when a machine goes into repair."""
    upcoming = notifications_q.get_upcoming_bookings_for_machine(conn, machine_id)
    count = 0
    for row in upcoming:
        code = row["machine_code"]
        text_hi = f"मशीन {code} मरम्मत में है। जवाब दें KEEP / NEW / CANCEL"
        text_en = (
            f"Machine {code} is in repair. Please choose Keep, Reschedule, or Cancel "
            f"for booking #{row['booking_id']}."
        )
        create_notification_and_sms(
            conn,
            user_id=row["farmer_id"],
            phone=row["farmer_phone"],
            notif_type="repair",
            text_hi=text_hi,
            text_en=text_en,
            booking_id=row["booking_id"],
        )
        count += 1
    return count


def trigger_straw_reaper_suggestion(conn: psycopg.Connection, booking_id: int) -> dict | None:
    """Hook for Member 3: suggest booking a straw reaper after a harvester job finishes."""
    row = notifications_q.get_booking_farmer(conn, booking_id)
    if not row:
        return None

    text_hi = "कटाई पूरी हुई। पराली जुर्माने से बचने के लिए स्ट्रॉ रीपर बुक करें।"
    text_en = "Harvest complete! Book a Straw Reaper now to avoid stubble-burning penalties."
    return create_notification_and_sms(
        conn,
        user_id=row["farmer_id"],
        phone=row["farmer_phone"],
        notif_type="straw_reaper",
        text_hi=text_hi,
        text_en=text_en,
        booking_id=row["booking_id"],
    )
