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


def send_bill_reminder(conn, user, bill_id):
    with conn.transaction():
        bill = bills_q.lock_bill(conn, bill_id)
        if bill is None:
            raise NotFound("Bill not found")
        if bill["paid_amount"] >= bill["amount"]:
            raise Conflict("This bill is already paid")
        message = create_notification(
            conn,
            user_id=bill["farmer_id"],
            phone=bill["farmer_phone"],
            notif_type="reminder",
            text_hi="आपका कृषि किराया बिल बकाया है। कृपया भुगतान करें।",
            text_en="Your agricultural rental bill is outstanding. Please make a payment.",
            booking_id=bill["booking_id"],
        )
        log_action(conn, user, "bills", bill_id, "update", {"action": "reminder"})
    return [message]
