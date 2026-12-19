from datetime import datetime, timezone
from decimal import Decimal as D

import pytest

from member3.business_logic.diesel import (
    record_diesel,
    total_diesel_cost_for_booking,
    total_diesel_cost_for_machine,
)


NOW = datetime(2026, 12, 19, 10, tzinfo=timezone.utc)


def test_diesel_entry_can_be_machine_only_or_linked_to_a_booking():
    entries = [
        record_diesel("TR-1", "12.5", "1500.00", NOW),
        record_diesel("TR-1", "5", "600", NOW, booking_id=77),
        record_diesel("TR-2", "2", "250", NOW, booking_id=88),
    ]
    assert entries[0].booking_id is None
    assert total_diesel_cost_for_machine(entries, "TR-1") == D("2100.00")
    assert total_diesel_cost_for_booking(entries, 77) == D("600")
    assert total_diesel_cost_for_booking(entries, 99) == D("0")


@pytest.mark.parametrize("litres,cost", [("0", "10"), ("-1", "10"), ("1", "-0.01"), ("NaN", "10")])
def test_invalid_diesel_quantity_or_cost_is_rejected(litres, cost):
    with pytest.raises(ValueError):
        record_diesel(1, litres, cost, NOW)


def test_diesel_requires_valid_machine_and_timezone_aware_timestamp():
    with pytest.raises(ValueError):
        record_diesel(1, "1", "1", datetime(2026, 12, 19, 10))
    with pytest.raises(ValueError):
        record_diesel(0, "1", "1", NOW)


def test_diesel_rejects_float_money_or_quantity():
    with pytest.raises(TypeError):
        record_diesel(1, 1.5, "100", NOW)
