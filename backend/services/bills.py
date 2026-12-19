from core.audit import log_action
from core.errors import Conflict, NotFound
from queries import bills as bills_q
from services.notifications import create_notification


def list_bills(conn, farmer_id):
    items = bills_q.list_bills(conn, farmer_id)
    summary = {
        "total_due": sum(bill["due_amount"] for bill in items),
        "total_paid": sum(bill["paid_amount"] for bill in items),
        "count": len(items),
    }
    return {"summary": summary, "items": items}


def get_bill(conn, bill_id, farmer_id):
    bill = bills_q.find_bill(conn, bill_id, farmer_id)
    if bill is None:
        raise NotFound("Bill not found")
    return bill


def remind(conn, farmer_id, phone, booking_id=None):
    return create_notification(
        conn,
        user_id=farmer_id,
        phone=phone,
        notif_type="reminder",
        text_hi="आपका कृषि किराया बिल बकाया है। कृपया भुगतान करें।",
        text_en="Your agricultural rental bill is outstanding. Please make a payment.",
        booking_id=booking_id,
    )


def remind_everyone(conn, user):
    with conn.transaction():
        farmers = bills_q.list_farmers_with_dues(conn)
        messages = [remind(conn, farmer["id"], farmer["phone"]) for farmer in farmers]
        details = {"action": "remind_everyone", "count": len(messages)}
        log_action(conn, user, "bills", 0, "update", details)
    return messages


def send_bill_reminder(conn, user, bill_id):
    with conn.transaction():
        bill = bills_q.lock_bill(conn, bill_id)
        if bill is None:
            raise NotFound("Bill not found")
        if bill["paid_amount"] >= bill["amount"]:
            raise Conflict("This bill is already paid")
        message = remind(conn, bill["farmer_id"], bill["farmer_phone"], bill["booking_id"])
        log_action(conn, user, "bills", bill_id, "update", {"action": "reminder"})
    return [message]
