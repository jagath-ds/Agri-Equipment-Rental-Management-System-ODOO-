"""Atomic cash/UPI payment recording using shared bill and payment tables."""

from decimal import Decimal

from member3.business_logic.billing import summarize_payment

from backend.repositories.member3 import audit, billing, payments
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound


def record_payment(conn, bill_id: int, amount, mode: str, received_by: int):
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
        audit.write_audit(
            conn,
            received_by,
            "payments",
            bill_id,
            "create",
            {"payment_id": payment["id"], "amount": str(payment_amount), "mode": mode},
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
