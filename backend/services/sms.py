import logging

import httpx2

from config import settings
from database import open_connection, pool
from queries import sms as sms_q
from queries import users as users_q
from queries.common import insert_row
from schemas.common import clean_phone
from services.sms_commands import handle

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5


def find_problem(phone):
    if not settings.sms_gateway_url:
        return "The SMS gateway is not set up."
    allowed = [number.strip() for number in settings.sms_only_to.split(",")]
    if "*" not in allowed and phone not in allowed:
        return "This number is not in SMS_ONLY_TO."
    return None


def post_to_gateway(phone, text):
    response = httpx2.post(
        settings.sms_gateway_url,
        json={"textMessage": {"text": text}, "phoneNumbers": [f"+91{phone}"]},
        auth=(settings.sms_gateway_user, settings.sms_gateway_password),
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()


def send_sms(phone: str, text: str, user_id: int | None = None) -> dict:
    phone = clean_phone(phone)
    error = find_problem(phone)
    if error is None:
        try:
            post_to_gateway(phone, text)
        except Exception as problem:
            error = f"{type(problem).__name__}: {problem}"

    message = {
        "direction": "out", "phone": phone, "user_id": user_id, "text": text,
        "status": "failed" if error else "sent", "error": error,
    }
    try:
        with open_connection() as conn:
            message["id"] = insert_row(conn, "sms_messages", message)
    except Exception:
        logger.exception("Could not save an outgoing SMS")
    return message


def send_all(messages):
    for phone, text, user_id in messages:
        send_sms(phone, text, user_id)


def receive_sms(message_id, sender, text):
    phone = clean_phone(sender)
    with pool.connection() as conn:
        farmer = users_q.find_farmer_by_phone(conn, phone)
        user_id = farmer["id"] if farmer else None
        is_new = sms_q.save_incoming(conn, message_id, phone or sender[:15], text, user_id)
        is_a_person = len(phone) == 10
        reply = None
        if is_new and is_a_person:
            with conn.transaction():
                reply = handle(conn, farmer, phone, text)
    if reply:
        send_sms(phone, reply, user_id)
