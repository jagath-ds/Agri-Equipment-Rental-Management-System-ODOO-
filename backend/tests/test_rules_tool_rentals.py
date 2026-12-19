from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

import pytest

from rules.tool_rentals import (
    ToolRentalPricing,
    check_in_tool,
    checkout_tool,
    count_late_days,
    create_tool_register,
    set_tool_availability,
)


OUT = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
EXPECTED = OUT + timedelta(days=2)


def checkout(register=None, *, pricing=None):
    return checkout_tool(
        register or create_tool_register("SPR-1"),
        "REN-1",
        "FARM-1",
        OUT,
        EXPECTED,
        "2",
        "Good, clean condition",
        pricing or ToolRentalPricing(),
    )


def test_checkout_records_farmer_tool_condition_and_deposit():
    register = checkout()
    rental = register.rentals[0]
    assert rental.farmer_id == "FARM-1"
    assert rental.tool_id == "SPR-1"
    assert rental.condition_out == "Good, clean condition"
    assert rental.deposit == D("1000")
    assert not register.is_available


def test_tool_cannot_be_checked_out_twice_or_when_unavailable():
    register = checkout()
    with pytest.raises(ValueError, match="not available"):
        checkout_tool(register, "REN-2", "FARM-2", OUT, EXPECTED, "1", "Good")
    with pytest.raises(ValueError, match="not available"):
        checkout_tool(create_tool_register("SPR-2", False), "REN-3", "FARM-2", OUT, EXPECTED, "1", "Good")


def test_on_time_return_settles_deposit_and_releases_undamaged_tool():
    register = checkout()
    returned = check_in_tool(register, "REN-1", EXPECTED, "Good condition", late_days="0")
    rental = returned.rentals[0]
    assert rental.bill.total_amount == D("600")
    assert rental.settlement.deposit_applied == D("600")
    assert rental.settlement.refund_due == D("400")
    assert rental.settlement.balance_due == D("0")
    assert returned.is_available


def test_v4_late_damaged_return_matches_example():
    register = checkout()
    returned = check_in_tool(
        register,
        "REN-1",
        EXPECTED + timedelta(days=3),
        "Damaged nozzle",
        late_days="3",
        damage_charge="500",
    )
    rental = returned.rentals[0]
    assert rental.bill.base_amount == D("2000")  # 600 rent + 900 late + 500 damage
    assert rental.bill.total_amount == D("2000")
    assert rental.settlement.deposit_applied == D("1000")
    assert rental.settlement.balance_due == D("1000")
    assert rental.settlement.refund_due == D("0")
    assert not returned.is_available


def test_damaged_tool_requires_an_explicit_availability_update_after_inspection():
    register = checkout()
    returned = check_in_tool(register, "REN-1", EXPECTED, "Cracked", damage_charge="10")
    assert not returned.is_available
    inspected = set_tool_availability(returned, True)
    assert inspected.is_available


def test_custom_tool_rates_are_supported():
    pricing = ToolRentalPricing(rental_per_day=D("400"), late_fee_per_day=D("25"), deposit=D("250"))
    register = checkout(pricing=pricing)
    returned = check_in_tool(register, "REN-1", EXPECTED + timedelta(days=2), "Good", late_days="2")
    rental = returned.rentals[0]
    assert rental.bill.total_amount == D("850")  # 2*400 + 2*25
    assert rental.settlement.balance_due == D("600")


def test_duplicate_return_is_rejected_and_returned_tool_can_be_checked_out_again():
    register = checkout()
    returned = check_in_tool(register, "REN-1", EXPECTED, "Good")
    with pytest.raises(ValueError, match="already returned"):
        check_in_tool(returned, "REN-1", EXPECTED, "Good")
    again = checkout_tool(returned, "REN-2", "FARM-2", EXPECTED, EXPECTED + timedelta(days=1), "1", "Good")
    assert again.active_rental_id == "REN-2"


def test_an_on_time_return_has_no_late_days():
    register = checkout()
    with pytest.raises(ValueError):
        check_in_tool(register, "REN-1", EXPECTED, "Good", late_days="1")


def test_a_late_fee_can_be_waived():
    returned = check_in_tool(
        checkout(), "REN-1", EXPECTED + timedelta(days=1), "Good", late_days="0"
    )
    assert returned.rentals[0].settlement.refund_due == D("400")


def test_tool_checkout_validates_dates_days_and_condition():
    with pytest.raises(ValueError):
        checkout_tool(create_tool_register("SPR-1"), "R", "F", OUT, OUT, "1", "Good")
    with pytest.raises(ValueError):
        checkout_tool(create_tool_register("SPR-1"), "R", "F", OUT, EXPECTED, "0", "Good")
    with pytest.raises(ValueError):
        checkout_tool(create_tool_register("SPR-1"), "R", "F", OUT, EXPECTED, "1", " ")


def test_negative_damage_or_late_days_are_rejected():
    register = checkout()
    with pytest.raises(ValueError):
        check_in_tool(register, "REN-1", EXPECTED + timedelta(days=1), "Good", late_days="1", damage_charge="-1")


@pytest.mark.parametrize(
    "late_by, days",
    [
        (timedelta(hours=-5), 0),
        (timedelta(0), 0),
        (timedelta(minutes=1), 1),
        (timedelta(days=1), 1),
        (timedelta(days=2, hours=6), 3),
    ],
)
def test_every_started_day_counts_as_late(late_by, days):
    assert count_late_days(EXPECTED, EXPECTED + late_by) == days
