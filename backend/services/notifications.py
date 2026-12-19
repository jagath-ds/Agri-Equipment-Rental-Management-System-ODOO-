import psycopg

from queries import notifications as notifications_q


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


def trigger_repair_alerts(conn: psycopg.Connection, machine_id: int) -> list[tuple]:
    messages = []
    for row in notifications_q.get_upcoming_bookings_for_machine(conn, machine_id):
        code = row["machine_code"]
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
