"""Atomic cash/UPI payment recording using shared bill and payment tables."""

from decimal import Decimal

from member3.business_logic.billing import summarize_payment

from backend.repositories.member3 import billing, payments
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound


def record_payment(conn, bill_id: int, amount, mode: str, received_by: int, *, audit_logger=None):
    if mode not in {"cash", "upi"}:
        raise InvalidInput("mode must be 'cash' or 'upi'")
    try:
        payment_amount = amount if isinstance(amount, Decimal) else Decimal(str(amount))
        if not payment_amount.is_finite() or payment_amount <= 0:
            raise ValueError("payment amount must be finite and greater than zero")
    except (ValueError, TypeError, ArithmeticError) as exc:
        raise InvalidInput(str(exc)) from exc

    with conn.transaction():
        bill = billing.lock_bill(conn, bill_id)
        if bill is None:
            raise NotFound("Bill was not found")
        try:
            summary = summarize_payment(bill["amount"], bill["paid_amount"] + payment_amount)
        except (ValueError, TypeError) as exc:
            raise Conflict(str(exc)) from exc
        payment = payments.insert_payment(conn, bill_id, payment_amount, mode, received_by)
        updated = payments.update_bill_payment(conn, bill_id, summary.amount_paid, summary.status)
        if payment is None or updated is None:
            raise Conflict("The bill changed while the payment was being recorded")
        log_member3_action(
            conn,
            received_by,
            "payments",
            bill_id,
            "create",
            {"payment_id": payment["id"], "amount": str(payment_amount), "mode": mode},
            shared_log_action=audit_logger,
        )
        return {
            "payment": payment,
            "bill_id": bill_id,
            "amount_paid": summary.amount_paid,
            "balance_due": summary.balance_due,
            "status": summary.status,
        }


def list_farmer_bills(conn, farmer_id: int):
    """The caller supplies only the farmer ID from the authenticated context."""
    return billing.list_farmer_bills(conn, farmer_id)


def list_authorized_bills(conn):
    """Use only behind Member 1's staff/owner billing permission dependency."""
    return billing.list_all_bills(conn)


def list_bills_for_scope(conn, *, farmer_id: int | None = None):
    return billing.list_farmer_bills(conn, farmer_id) if farmer_id is not None else billing.list_all_bills(conn)


def list_farmer_payments(conn, farmer_id: int):
    return payments.list_farmer_payments(conn, farmer_id)


def list_payments_for_scope(conn, *, farmer_id: int | None = None):
    return payments.list_farmer_payments(conn, farmer_id) if farmer_id is not None else payments.list_payments(conn)


def get_bill(conn, bill_id: int, actor_id: int, scope: str):
    if scope == "all":
        row = billing.get_authorized_bill(conn, bill_id)
    elif scope == "own":
        row = billing.get_farmer_bill(conn, bill_id, actor_id)
    else:
        raise Forbidden("Billing scope is not authorized")
    if row is None:
        raise NotFound("Bill was not found")
    return row


def send_bill_reminder(conn, bill_id: int, actor_id: int, *, audit_logger=None):
    """Create an in-app reminder for an unpaid bill; no SMS is sent here."""
    with conn.transaction():
        bill = billing.lock_bill_for_reminder(conn, bill_id)
        if bill is None:
            raise NotFound("Bill was not found")
        if bill["paid_amount"] >= bill["amount"]:
            raise Conflict("A paid bill cannot be reminded")
        notification = billing.insert_bill_reminder(
            conn,
            bill["farmer_id"],
            bill["booking_id"],
            "आपका कृषि किराया बिल बकाया है। कृपया भुगतान करें।",
            "Your agricultural rental bill is outstanding. Please make a payment.",
        )
        if notification is None:
            raise Conflict("Bill reminder could not be created")
        log_member3_action(
            conn, actor_id, "bills", bill_id, "update",
            {"notification_id": notification["id"], "action": "reminder"},
            shared_log_action=audit_logger,
        )
        return {"bill_id": bill_id, "notification": notification}
