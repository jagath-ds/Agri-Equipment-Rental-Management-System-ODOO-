import re
from datetime import date, datetime

from config import IST
from core.audit import log_action
from queries import master_data as master_data_q
from queries import sms as sms_q
from queries.common import insert_row, update_row
from services.booking_placeholder import BookingNotReady, book_first_free_slot, cancel_booking

MACHINE_CODES = {
    "ROTA": "Tractor + Rotavator",
    "SEED": "Seed Drill",
    "HARV": "Combine Harvester",
    "REAP": "Straw Reaper",
    "SPRAY": "Sprayer",
    "PUMP": "Water Pump",
}

REPLIES = {
    "booked": "बुकिंग पक्की। कतार {queue_no}, कोड {job_code}, {start_at:%d-%m %H:%M}",
    "no_slot": "उस दिन मशीन खाली नहीं है। दूसरी तारीख भेजें।",
    "next_booking": "अगली बुकिंग: {start_at:%d-%m %H:%M}, मशीन {machine}",
    "no_booking": "आपकी कोई बुकिंग नहीं है।",
    "due": "आपका बकाया ₹{due:,.2f} है।",
    "no_due": "आपका कोई बकाया नहीं है।",
    "kept": "ठीक है, बुकिंग पक्की रहेगी।",
    "new_date": "ठीक है, नई तारीख के लिए हम फोन करेंगे।",
    "cancelled": "आपकी बुकिंग रद्द हो गई है।",
    "call_back": "हम आपको जल्दी फोन करेंगे।",
}


def find_next_date(text, today):
    match = re.fullmatch(r"([0-9]{1,2})-([0-9]{1,2})", text)
    if match is None:
        return None
    day, month = int(match[1]), int(match[2])
    for year in (today.year, today.year + 1):
        try:
            wanted = date(year, month, day)
        except ValueError:
            continue
        if wanted >= today:
            return wanted
    return None


def add_callback(conn, farmer, phone, note):
    farmer_id = farmer["id"] if farmer else None
    callback_id = insert_row(
        conn, "callbacks", {"phone": phone, "farmer_id": farmer_id, "note": note}
    )
    if farmer:
        log_action(conn, farmer, "callbacks", callback_id, "create", {"note": note})


def save_response(conn, farmer, alert, response):
    update_row(conn, "notifications", alert["id"], {"response": response, "is_read": True})
    log_action(conn, farmer, "notifications", alert["id"], "update", {"response": response})


def book(conn, farmer, phone, words):
    if len(words) != 2:
        return None
    day = find_next_date(words[1], datetime.now(IST).date())
    machine_type = master_data_q.find_machine_type_by_name(conn, MACHINE_CODES.get(words[0]))
    field = sms_q.find_recent_field(conn, farmer["id"])
    if day is None or machine_type is None or machine_type["is_small_tool"] or field is None:
        return None
    booking = book_first_free_slot(conn, farmer["id"], field["id"], machine_type["id"], day)
    return REPLIES["booked"].format(**booking) if booking else REPLIES["no_slot"]


def status(conn, farmer, phone, words):
    booking = sms_q.find_next_booking(conn, farmer["id"])
    return REPLIES["next_booking"].format(**booking) if booking else REPLIES["no_booking"]


def due(conn, farmer, phone, words):
    amount = sms_q.find_amount_due(conn, farmer["id"])
    return REPLIES["due"].format(due=amount) if amount else REPLIES["no_due"]


def keep(conn, farmer, phone, words):
    alert = sms_q.find_open_alert(conn, farmer["id"])
    if alert is None:
        return None
    save_response(conn, farmer, alert, "keep")
    return REPLIES["kept"]


def new_date(conn, farmer, phone, words):
    alert = sms_q.find_open_alert(conn, farmer["id"])
    if alert is None:
        return None
    save_response(conn, farmer, alert, "reschedule")
    add_callback(conn, farmer, phone, f"Wants a new date for booking #{alert['booking_id']}")
    return REPLIES["new_date"]


def cancel(conn, farmer, phone, words):
    alert = sms_q.find_open_alert(conn, farmer["id"])
    if alert is None:
        return None
    cancel_booking(conn, alert["booking_id"], farmer["id"])
    save_response(conn, farmer, alert, "cancel")
    return REPLIES["cancelled"]


COMMANDS = {
    "BOOK": book,
    "STATUS": status,
    "DUE": due,
    "KEEP": keep,
    "NEW": new_date,
    "CANCEL": cancel,
}


def handle(conn, farmer, phone, text):
    words = text.upper().split()
    command = COMMANDS.get(words[0]) if farmer and words else None
    try:
        reply = command(conn, farmer, phone, words[1:]) if command else None
    except BookingNotReady:
        reply = None
    if reply is None:
        add_callback(conn, farmer, phone, f"SMS: {text}")
        return REPLIES["call_back"]
    return reply
