from decimal import Decimal as D

import pytest

from member3.business_logic.billing import (
    calculate_acreage_bill,
    calculate_hourly_bill,
    calculate_tool_rental_bill,
    payment_status,
    settle_deposit,
    summarize_payment,
)


def test_hourly_bill_subtracts_stuck_time_then_discount_and_zero_gst():
    bill = calculate_hourly_bill("100", "110", "2", "50", "10")
    assert bill.base_amount == D("400")
    assert bill.discount_amount == D("40")
    assert bill.taxable_amount == D("360")
    assert bill.gst_amount == D("0")
    assert bill.total_amount == D("360")


def test_rotavator_example():
    bill = calculate_hourly_bill("120", "124.6", "1", "1000")
    assert bill.total_amount == D("3600.0")


def test_acreage_bill_uses_actual_acres():
    bill = calculate_acreage_bill("3.5", "800")
    assert bill.base_amount == D("2800.0")
    assert bill.total_amount == D("2800.0")


def test_seed_drill_example():
    assert calculate_acreage_bill("3", "900").total_amount == D("2700")


def test_harvester_group_discount_example():
    bill = calculate_acreage_bill("3", "2000", "10")
    assert bill.base_amount == D("6000")
    assert bill.total_amount == D("5400")


def test_group_discount_can_be_one_hundred_percent():
    assert calculate_acreage_bill("2", "10", "100").total_amount == D("0")


@pytest.mark.parametrize("args", [
    ("-1", "5", "0", "10"),
    ("5", "4", "0", "10"),
    ("0", "5", "6", "10"),
    ("0", "5", "0", "-1"),
])
def test_hourly_bill_rejects_invalid_meter_or_negative_values(args):
    with pytest.raises(ValueError):
        calculate_hourly_bill(*args)


@pytest.mark.parametrize("discount", ["-0.01", "100.01"])
def test_discount_out_of_range_rejected(discount):
    with pytest.raises(ValueError):
        calculate_acreage_bill("1", "10", discount)


def test_tool_bill_includes_rental_late_and_damage_charges():
    bill = calculate_tool_rental_bill("3", "100", late_fee="50", damage_charge="25")
    assert bill.base_amount == D("375")
    assert bill.discount_amount == D("0")
    assert bill.total_amount == D("375")


def test_tool_discount_does_not_discount_late_or_damage_fees():
    bill = calculate_tool_rental_bill("2", "100", late_fee="50", damage_charge="25", group_discount_percent="10")
    assert bill.base_amount == D("275")
    assert bill.discount_amount == D("20")
    assert bill.total_amount == D("255")


def test_tool_rental_example_deposit_settlement():
    # V4 amounts: rent Rs. 600 + late fees Rs. 900 + damage Rs. 500.
    # The booked-day and late-day rates are not part of this function's inputs;
    # it receives the assessed charges from the tool-rental workflow.
    tool_bill = calculate_tool_rental_bill("1", "600", late_fee="900", damage_charge="500")
    settlement = settle_deposit(tool_bill.total_amount, "1000")
    assert tool_bill.total_amount == D("2000")
    assert settlement.deposit_applied == D("1000")
    assert settlement.balance_due == D("1000")


def test_deposit_is_applied_then_refund_or_balance_is_reported():
    assert settle_deposit("80", "100").refund_due == D("20")
    assert settle_deposit("100", "70").balance_due == D("30")
    assert settle_deposit("100", "100").balance_due == D("0")
    assert settle_deposit("0", "100").refund_due == D("100")


@pytest.mark.parametrize("charges,deposit", [("-1", "2"), ("1", "-2")])
def test_negative_deposit_inputs_rejected(charges, deposit):
    with pytest.raises(ValueError):
        settle_deposit(charges, deposit)


def test_payment_status_and_partial_balance():
    assert payment_status("300", "0") == "unpaid"
    assert payment_status("300", "125") == "partly_paid"
    assert payment_status("300", "300") == "paid"
    assert summarize_payment("300", "125").balance_due == D("175")


def test_partial_payment_example():
    summary = summarize_payment("3600", "1500")
    assert summary.status == "partly_paid"
    assert summary.balance_due == D("2100")


@pytest.mark.parametrize("kwargs", [
    {"rental_quantity": "-1", "booked_rate_per_unit": "100"},
    {"rental_quantity": "1", "booked_rate_per_unit": "-100"},
    {"rental_quantity": "1", "booked_rate_per_unit": "100", "late_fee": "-1"},
    {"rental_quantity": "1", "booked_rate_per_unit": "100", "damage_charge": "-1"},
])
def test_negative_tool_amounts_rejected(kwargs):
    with pytest.raises(ValueError):
        calculate_tool_rental_bill(**kwargs)


@pytest.mark.parametrize("args", [
    ("NaN", "1"),
    ("Infinity", "1"),
    ("not-money", "1"),
])
def test_nonfinite_or_non_numeric_values_rejected(args):
    with pytest.raises(ValueError):
        calculate_acreage_bill(*args)


@pytest.mark.parametrize("total,paid", [("-1", "0"), ("10", "-1"), ("10", "10.01")])
def test_invalid_payment_and_overpayment_rejected(total, paid):
    with pytest.raises(ValueError):
        payment_status(total, paid)


def test_float_money_input_rejected_to_prevent_binary_rounding():
    with pytest.raises(TypeError):
        calculate_acreage_bill(1, 0.1)
