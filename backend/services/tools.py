from datetime import datetime, timedelta

from config import IST
from core.audit import log_action
from core.errors import Conflict, InvalidInput, NotFound, rule_errors_as
from queries import bills as bills_q
from queries import repairs as repairs_q
from queries import tools as tools_q
from rules.tool_rentals import (
    ToolRental,
    ToolRentalPricing,
    ToolRentalRegister,
    check_in_tool,
    checkout_tool,
    count_late_days,
    create_tool_register,
)
from services.repairs import refresh_availability


def list_tools_counter(conn):
    now = datetime.now(IST)
    rentals = [
        {**rental, "late_days": count_late_days(rental["due_at"], now)}
        for rental in tools_q.list_open_rentals(conn)
    ]
    return {"tools": tools_q.list_tools(conn), "rentals": rentals}


def checkout_small_tool(conn, user, data):
    out_at = datetime.now(IST)
    due_at = out_at + timedelta(days=data.days_booked)
    with conn.transaction():
        tool = tools_q.lock_tool(conn, data.machine_id)
        if tool is None:
            raise NotFound("Tool not found")
        if not tools_q.is_active_farmer(conn, data.farmer_id):
            raise NotFound("Farmer not found")
        if tool["status"] != "available" or tool["is_out"]:
            raise Conflict("This tool is not available")

        with rule_errors_as(InvalidInput):
            register = checkout_tool(
                create_tool_register(tool["id"]), "new", data.farmer_id, out_at, due_at,
                data.days_booked, data.condition_out, ToolRentalPricing(tool["rate"]),
            )
        rental = tools_q.insert_rental(conn, register.rentals[0])
        repairs_q.set_machine_status(conn, tool["id"], "busy")
        details = {
            "tool": tool["code"], "farmer_id": data.farmer_id,
            "booked_days": data.days_booked, "deposit": rental["deposit"],
        }
        log_action(conn, user, "tools", rental["id"], "create", details)
    return rental


def describe_charges(row, settlement):
    parts = [f"rent ₹{settlement['rent']:,.2f}"]
    if settlement["late_fee"]:
        parts.append(f"late fee ₹{settlement['late_fee']:,.2f}")
    if settlement["damage_fee"]:
        parts.append(f"damage ₹{settlement['damage_fee']:,.2f}")
    paid = f"deposit ₹{settlement['deposit_applied']:,.2f}"
    return f"{row['tool_name']} ({row['tool_code']}): {' + '.join(parts)} - {paid}"


def check_in_small_tool(conn, user, rental_id, data):
    returned_at = datetime.now(IST)
    with conn.transaction():
        row = tools_q.lock_rental(conn, rental_id)
        if row is None:
            raise NotFound("Tool rental not found")
        if row["returned_at"] is not None:
            raise Conflict("This tool was already returned")

        counted_late_days = count_late_days(row["due_at"], returned_at)
        late_days = data.assessed_late_days
        if late_days is None:
            late_days = counted_late_days
        reason = (data.late_days_reason or "").strip()
        was_changed = late_days != counted_late_days
        if was_changed and not reason:
            raise InvalidInput("Give a reason for changing the late days")
        rental = ToolRental(
            rental_id=row["id"],
            tool_id=row["machine_id"],
            farmer_id=row["farmer_id"],
            checked_out_at=row["out_at"],
            expected_return_at=row["due_at"],
            booked_days=row["booked_days"],
            rental_per_day=row["rental_rate"],
            late_fee_per_day=row["late_fee_rate"],
            deposit=row["deposit"],
            condition_out=row["condition_out"],
        )
        register = ToolRentalRegister(row["machine_id"], False, row["id"], (rental,))
        with rule_errors_as(InvalidInput):
            register = check_in_tool(
                register, row["id"], returned_at, data.condition_in, late_days, data.damage_fee,
                tool_cleared_for_rental=data.cleared_for_rental,
            )
        rental = register.rentals[0]
        settlement = {
            "rent": rental.booked_days * rental.rental_per_day,
            "late_days": rental.late_days,
            "late_fee": rental.late_days * rental.late_fee_per_day,
            "damage_fee": rental.damage_charge,
            "deposit": rental.deposit,
            "deposit_applied": rental.settlement.deposit_applied,
            "refund": rental.settlement.refund_due,
            "extra_to_khata": rental.settlement.balance_due,
        }
        saved = tools_q.return_tool(conn, rental, settlement)

        bill = None
        if settlement["extra_to_khata"] > 0:
            bill = bills_q.insert_bill(
                conn,
                farmer_id=row["farmer_id"],
                tool_rental_id=row["id"],
                description=describe_charges(row, settlement),
                qty=1,
                unit="lot",
                rate=settlement["extra_to_khata"],
                amount=settlement["extra_to_khata"],
            )
        if register.is_available:
            status = refresh_availability(conn, row["machine_id"])
        else:
            status = "in_repair"
            repairs_q.set_machine_status(conn, row["machine_id"], status)
        details = {"state": "returned", **settlement}
        if was_changed:
            details |= {"counted_late_days": counted_late_days, "late_days_reason": reason}
        log_action(conn, user, "tools", row["id"], "update", details)
    return {"rental": saved, "settlement": settlement, "bill": bill, "machine_status": status}
