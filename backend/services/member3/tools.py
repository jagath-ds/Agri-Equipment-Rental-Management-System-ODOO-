"""Small-tool checkout and return transactions using the tested pure logic."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from member3.business_logic.billing import payment_status
from member3.business_logic.tool_rentals import (
    ToolRental,
    ToolRentalPricing,
    ToolRentalRegister,
    V4_TOOL_PRICING,
    check_in_tool as calculate_return,
    checkout_tool as calculate_checkout,
    create_tool_register,
)

from backend.repositories.member3 import billing, maintenance, tools
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound
from backend.services.member3.maintenance import refresh_machine_availability


def list_tools_counter(conn):
    return {"tools": tools.list_tools(conn), "rentals": tools.list_open_tool_rentals(conn)}


def checkout_small_tool(conn, *, machine_id: int, farmer_id: int, booked_days: int, condition_out: str, actor_id: int, checked_out_at=None, audit_logger=None):
    checked_out_at = checked_out_at or datetime.now(timezone.utc)
    if isinstance(booked_days, bool) or not isinstance(booked_days, int) or booked_days <= 0:
        raise InvalidInput("days_booked must be a positive whole number")
    expected_return_at = checked_out_at + timedelta(days=booked_days)
    with conn.transaction():
        machine = tools.lock_tool(conn, machine_id)
        if machine is None or not machine["is_small_tool"]:
            raise NotFound("Small tool was not found")
        farmer = tools.lock_farmer(conn, farmer_id)
        if farmer is None or not farmer["is_active"] or farmer["role_name"] != "farmer":
            raise NotFound("Active farmer was not found")
        if machine["status"] != "available":
            raise Conflict("Tool is not available for checkout")
        if machine["service_due_at_hours"] is not None and machine["engine_hours"] >= machine["service_due_at_hours"]:
            raise Conflict("Tool is due for service")
        if tools.lock_open_rental(conn, machine_id) is not None:
            raise Conflict("Tool already has an active rental")
        pricing = ToolRentalPricing(
            rental_per_day=machine["rate"],
            late_fee_per_day=V4_TOOL_PRICING.late_fee_per_day,
            deposit=V4_TOOL_PRICING.deposit,
        )
        register = create_tool_register(machine_id, is_available=True)
        try:
            planned = calculate_checkout(
                register,
                "pending-rental",
                farmer_id,
                checked_out_at,
                expected_return_at,
                booked_days,
                condition_out,
                pricing,
            )
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        rental = planned.rentals[0]
        row = tools.insert_tool_rental(conn, (
            machine_id,
            farmer_id,
            rental.checked_out_at,
            rental.expected_return_at,
            rental.condition_out,
            rental.deposit,
            rental.booked_days,
            rental.rental_per_day,
            rental.late_fee_per_day,
        ))
        if row is None:
            raise Conflict("Tool checkout could not be recorded")
        maintenance.set_machine_status(conn, machine_id, "busy")
        log_member3_action(conn, actor_id, "tools", row["id"], "create", {
            "machine_id": machine_id,
            "farmer_id": farmer_id,
            "booked_days": str(rental.booked_days),
            "deposit": str(rental.deposit),
        }, shared_log_action=audit_logger)
        return row


def check_in_small_tool(
    conn,
    rental_id: int,
    *,
    condition_in: str,
    damage_charge,
    actor_id: int,
    assessed_late_days=None,
    checked_in_at=None,
    cleared_for_rental: bool = True,
    allowed_farmer_id=None,
    audit_logger=None,
):
    checked_in_at = checked_in_at or datetime.now(timezone.utc)
    with conn.transaction():
        rental_row = tools.lock_tool_rental(conn, rental_id)
        if rental_row is None:
            raise NotFound("Tool rental was not found")
        if rental_row["returned_at"] is not None:
            raise Conflict("Tool rental has already been returned")
        if allowed_farmer_id is not None and rental_row["farmer_id"] != allowed_farmer_id:
            raise Forbidden("Tool rental is outside the signed-in farmer's scope")
        if assessed_late_days is None:
            if checked_in_at > rental_row["due_at"]:
                raise Conflict("Late-day rounding is pending team confirmation; provide an approved assessed_late_days value")
            assessed_late_days = Decimal("0")
        if rental_row["booked_days"] is None or rental_row["rental_rate"] is None or rental_row["late_fee_rate"] is None:
            raise Conflict("This legacy tool rental has no saved price snapshot and cannot be settled safely")

        pricing = ToolRentalPricing(
            rental_per_day=rental_row["rental_rate"],
            late_fee_per_day=rental_row["late_fee_rate"],
            deposit=rental_row["deposit"],
        )
        rental = ToolRental(
            rental_id=rental_row["id"],
            tool_id=rental_row["machine_id"],
            farmer_id=rental_row["farmer_id"],
            checked_out_at=rental_row["out_at"],
            expected_return_at=rental_row["due_at"],
            booked_days=rental_row["booked_days"],
            rental_per_day=rental_row["rental_rate"],
            late_fee_per_day=rental_row["late_fee_rate"],
            deposit=rental_row["deposit"],
            condition_out=rental_row["condition_out"],
        )
        register = ToolRentalRegister(
            tool_id=rental_row["machine_id"],
            is_available=False,
            active_rental_id=rental_row["id"],
            rentals=(rental,),
        )
        try:
            returned = calculate_return(
                register,
                rental_id,
                checked_in_at,
                condition_in,
                assessed_late_days,
                damage_charge,
                tool_cleared_for_rental=cleared_for_rental,
            )
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        final = returned.rentals[0]
        settlement = final.settlement
        row = tools.return_tool(conn, (
            checked_in_at,
            final.condition_in,
            final.late_days * final.late_fee_per_day,
            final.damage_charge,
            settlement.refund_due,
            settlement.deposit_applied,
            final.booked_days * final.rental_per_day,
            rental_id,
        ))
        if row is None:
            raise Conflict("Tool rental was already returned")

        # The bill records the remaining amount after the deposit application;
        # the full charge components remain on the settlement response and rental.
        due = settlement.balance_due
        status = "paid" if due == 0 else payment_status(due, 0)
        bill_row = billing.insert_tool_bill(
            conn,
            farmer_id=final.farmer_id,
            rental_id=final.rental_id,
            description="Tool rental, late, and damage charges after deposit",
            booked_days=final.booked_days,
            rate=final.rental_per_day,
            amount=due,
            status=status,
        )
        if bill_row is None:
            raise Conflict("A bill already exists for this tool rental")
        if final.damage_charge > 0 or not cleared_for_rental:
            maintenance.set_machine_status(conn, final.tool_id, "in_repair")
            availability = "in_repair"
        else:
            availability = refresh_machine_availability(conn, final.tool_id)
        log_member3_action(conn, actor_id, "tools", rental_id, "update", {
            "state": "returned",
            "bill_id": bill_row["id"],
            "rental_charge": str(final.booked_days * final.rental_per_day),
            "late_fee": str(final.late_days * final.late_fee_per_day),
            "damage_charge": str(final.damage_charge),
            "deposit_applied": str(settlement.deposit_applied),
            "refund": str(settlement.refund_due),
            "balance_due": str(settlement.balance_due),
        }, shared_log_action=audit_logger)
        return {
            "rental": row,
            "bill": bill_row,
            "settlement": {
                "rent": final.booked_days * final.rental_per_day,
                "late_fee": final.late_days * final.late_fee_per_day,
                "damage_fee": final.damage_charge,
                "deposit": final.deposit,
                "deposit_applied": settlement.deposit_applied,
                "refund": settlement.refund_due,
                "extra_to_khata": settlement.balance_due,
            },
            "availability_status": availability,
        }
