import re
from datetime import date, datetime

from config import IST
from core.audit import log_action
from core.rbac import find_access
from queries import master_data as master_data_q
from queries import sms as sms_q
from queries.common import insert_row, update_row
from services.bookings import book_first_free_slot, cancel_booking

MACHINE_CODES = {
    "ROTA": "Tractor + Rotavator",
    "SEED": "Seed Drill",
    "HARV": "Combine Harvester",
    "REAP": "Straw Reaper",
    "SPRAY": "Sprayer",
    "PUMP": "Water Pump",
}

REPLIES = {
    "no_slot": "उस दिन मशीन खाली नहीं है। दूसरी तारीख भेजें।",
    "next_booking": "अगली बुकिंग: {start_at:%d-%m %H:%M}, मशीन {machine}",
    "no_booking": "आपकी कोई बुकिंग नहीं है।",
    "due": "आपका बकाया ₹{due:,.2f} है।",
    "no_due": "आपका कोई बकाया नहीं है।",
    "kept": "ठीक है, बुकिंग पक्की रहेगी।",
    "new_date": "ठीक है, नई तारीख के लिए हम फोन करेंगे।",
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


def book(conn, access, phone, words):
    if len(words) != 2:
        return None
    day = find_next_date(words[1], datetime.now(IST).date())
    machine_type = master_data_q.find_machine_type_by_name(conn, MACHINE_CODES.get(words[0]))
    field = sms_q.find_recent_field(conn, access.user["id"])
    if day is None or machine_type is None or machine_type["is_small_tool"] or field is None:
        return None
    confirmation = book_first_free_slot(conn, access, field["id"], machine_type["id"], day)
    return confirmation or REPLIES["no_slot"]


def status(conn, access, phone, words):
    booking = sms_q.find_next_booking(conn, access.user["id"])
    return REPLIES["next_booking"].format(**booking) if booking else REPLIES["no_booking"]


def due(conn, access, phone, words):
    amount = sms_q.find_amount_due(conn, access.user["id"])
    return REPLIES["due"].format(due=amount) if amount else REPLIES["no_due"]


def keep(conn, access, phone, words):
    alert = sms_q.find_open_alert(conn, access.user["id"])
    if alert is None:
        return None
    save_response(conn, access.user, alert, "keep")
    return REPLIES["kept"]


def new_date(conn, access, phone, words):
    alert = sms_q.find_open_alert(conn, access.user["id"])
    if alert is None:
        return None
    save_response(conn, access.user, alert, "reschedule")
    note = f"Wants a new date for booking #{alert['booking_id']}"
    add_callback(conn, access.user, phone, note)
    return REPLIES["new_date"]


def cancel(conn, access, phone, words):
    alert = sms_q.find_open_alert(conn, access.user["id"])
    if alert is None:
        return None
    _, confirmation = cancel_booking(conn, access, alert["booking_id"])
    save_response(conn, access.user, alert, "cancel")
    return confirmation


COMMANDS = {
    "BOOK": (book, "bookings", "create"),
    "STATUS": (status, "bookings", "read"),
    "DUE": (due, "bills", "read"),
    "KEEP": (keep, "notifications", "update"),
    "NEW": (new_date, "notifications", "update"),
    "CANCEL": (cancel, "bookings", "update"),
}


def run_command(conn, farmer, phone, words):
    if farmer is None or not words or words[0] not in COMMANDS:
        return None
    command, module, action = COMMANDS[words[0]]
    access = find_access(conn, farmer, module, action)
    return command(conn, access, phone, words[1:]) if access else None


def handle(conn, farmer, phone, text):
    reply = run_command(conn, farmer, phone, text.upper().split())
    if reply is None:
        add_callback(conn, farmer, phone, f"SMS: {text}")
        return REPLIES["call_back"]
    return reply
