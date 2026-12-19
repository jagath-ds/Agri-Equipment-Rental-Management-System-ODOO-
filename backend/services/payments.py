from core.audit import log_action
from core.errors import Conflict, NotFound, rule_errors_as
from queries import bills as bills_q
from queries import payments as payments_q
from rules.billing import summarize_payment


def list_payments(conn, farmer_id):
    return payments_q.list_payments(conn, farmer_id)


def record_payment(conn, user, data):
    with conn.transaction():
        bill = bills_q.lock_bill(conn, data.bill_id)
        if bill is None:
            raise NotFound("Bill not found")
        still_due = bill["amount"] - bill["paid_amount"]
        if data.amount > still_due:
            raise Conflict(f"Only {still_due} is still due on this bill")

        with rule_errors_as(Conflict):
            summary = summarize_payment(bill["amount"], bill["paid_amount"] + data.amount)
        payment = payments_q.insert_payment(conn, bill["id"], data.amount, data.mode, user["id"])
        payments_q.update_bill_payment(conn, bill["id"], summary.amount_paid, summary.status)
        details = {"bill_id": bill["id"], "amount": data.amount, "mode": data.mode}
        log_action(conn, user, "payments", payment["id"], "create", details)
    return {"payment": payment, "bill": bills_q.find_bill(conn, bill["id"])}
