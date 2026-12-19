from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

import pytest

from rules.job_execution import (
    create_job_execution,
    end_job,
    pause_job,
    resume_job,
    start_job,
)


T0 = datetime(2026, 12, 19, 8, 0, tzinfo=timezone.utc)


def new_job(**overrides):
    values = {
        "job_id": 42,
        "operator_id": 7,
        "confirmation_code": "0427",
        "booked_rate": "1000",
    }
    values.update(overrides)
    return create_job_execution(**values)


def finish(job, *, code="0427", ended_at=T0 + timedelta(hours=5), meter="124.6", acres="2.5"):
    return end_job(job, 7, ended_at, meter, acres, "uploads/job-42.jpg", code)


def test_start_pause_resume_end_bills_hourly_job_and_keeps_engine_hours_distinct():
    job = start_job(new_job(), 7, T0, "120")
    paused = pause_job(job, 7, T0 + timedelta(hours=1), "121", "stuck")
    resumed = resume_job(paused, 7, T0 + timedelta(hours=2), "121")
    completed = finish(resumed)

    assert completed.state == "completed"
    assert completed.engine_hours == D("4.6")  # Physical meter delta includes stuck time.
    assert completed.accumulated_stuck == timedelta(hours=1)
    assert completed.billable_hours == D("3.6")
    assert completed.bill.total_amount == D("3600.0")
    assert completed.photo_reference == "uploads/job-42.jpg"
    assert completed.actual_acres == D("2.5")


def test_multiple_pauses_accumulate_stuck_duration_and_bill_only_working_hours():
    job = start_job(new_job(), 7, T0, "10")
    job = pause_job(job, 7, T0 + timedelta(hours=1), "11", "stuck")
    job = resume_job(job, 7, T0 + timedelta(hours=2), "11")
    job = pause_job(job, 7, T0 + timedelta(hours=2, minutes=30), "11.5", "breakdown")
    job = resume_job(job, 7, T0 + timedelta(hours=3), "11.5")
    completed = end_job(job, 7, T0 + timedelta(hours=4, minutes=30), "14.5", "3", "photo.jpg", "0427")

    assert completed.accumulated_stuck == timedelta(hours=1, minutes=30)
    assert completed.engine_hours == D("4.5")
    assert completed.billable_hours == D("3.0")
    assert completed.bill.total_amount == D("3000.0")


def test_end_while_paused_includes_open_pause_until_completion():
    job = start_job(new_job(), 7, T0, "1")
    job = pause_job(job, 7, T0 + timedelta(hours=1), "2", "breakdown")
    completed = end_job(job, 7, T0 + timedelta(hours=2), "3", "0", "photo.jpg", "0427")
    assert completed.accumulated_stuck == timedelta(hours=1)
    assert completed.billable_hours == D("1")
    assert completed.bill.total_amount == D("1000")


def test_acreage_job_uses_shared_tested_billing_logic():
    job = create_job_execution(42, 7, "0427", "2000", "acreage", "10")
    job = start_job(job, 7, T0, "10")
    completed = end_job(job, 7, T0 + timedelta(hours=3), "13", "3", "photo.jpg", "0427")
    assert completed.engine_hours == D("3")
    assert completed.billable_hours == D("3")
    assert completed.bill.total_amount == D("5400")


@pytest.mark.parametrize("action", ["start_twice", "pause_unstarted", "resume_unpaused", "end_unstarted"])
def test_invalid_state_transitions_are_rejected(action):
    job = new_job()
    if action == "start_twice":
        job = start_job(job, 7, T0, "0")
        with pytest.raises(ValueError):
            start_job(job, 7, T0 + timedelta(minutes=1), "0")
    elif action == "pause_unstarted":
        with pytest.raises(ValueError):
            pause_job(job, 7, T0, "0", "stuck")
    elif action == "resume_unpaused":
        with pytest.raises(ValueError):
            resume_job(job, 7, T0, "0")
    else:
        with pytest.raises(ValueError, match="cannot end"):
            finish(job)


def test_wrong_operator_cannot_change_assigned_job():
    with pytest.raises(PermissionError):
        start_job(new_job(), 8, T0, "0")


def test_confirmation_code_rejects_wrong_code_and_preserves_leading_zero():
    job = start_job(new_job(), 7, T0, "0")
    assert job.confirmation_code == "0427"
    with pytest.raises(ValueError, match="incorrect"):
        finish(job, code="9999")
    with pytest.raises(ValueError, match="four digits"):
        finish(job, code="427")
    completed = finish(job, code="0427")
    assert completed.state == "completed"


def test_duplicate_completion_and_billing_are_rejected():
    job = start_job(new_job(), 7, T0, "120")
    completed = finish(job)
    assert completed.bill is not None
    with pytest.raises(ValueError, match="completed"):
        finish(completed)


@pytest.mark.parametrize("bad_meter", ["-1", "119.9"])
def test_end_rejects_negative_or_decreasing_meter(bad_meter):
    job = start_job(new_job(), 7, T0, "120")
    with pytest.raises(ValueError):
        finish(job, meter=bad_meter)


def test_pause_and_resume_reject_meter_regression():
    job = start_job(new_job(), 7, T0, "10")
    with pytest.raises(ValueError, match="previous reading"):
        pause_job(job, 7, T0 + timedelta(hours=1), "9", "stuck")
    paused = pause_job(job, 7, T0 + timedelta(hours=1), "11", "stuck")
    with pytest.raises(ValueError, match="previous reading"):
        resume_job(paused, 7, T0 + timedelta(hours=2), "10")


@pytest.mark.parametrize("acres", ["-0.1", "NaN"])
def test_end_rejects_invalid_actual_area(acres):
    job = start_job(new_job(), 7, T0, "0")
    with pytest.raises(ValueError):
        finish(job, acres=acres)


def test_end_rejects_area_larger_than_assigned_field():
    job = start_job(new_job(max_actual_acres="3"), 7, T0, "0")
    with pytest.raises(ValueError, match="assigned field area"):
        finish(job, acres="3.01")


def test_end_allows_optional_photo_and_requires_timezone_aware_events():
    job = new_job()
    with pytest.raises(ValueError, match="timezone-aware"):
        start_job(job, 7, datetime(2026, 12, 19, 8), "0")
    job = start_job(job, 7, T0, "0")
    with pytest.raises(ValueError, match="photo_reference"):
        end_job(job, 7, T0 + timedelta(hours=1), "1", "1", " ", "0427")
    completed = end_job(job, 7, T0 + timedelta(hours=1), "1", "1", None, "0427")
    assert completed.photo_reference is None


def test_event_times_cannot_move_backwards_after_resume():
    job = start_job(new_job(), 7, T0, "0")
    job = pause_job(job, 7, T0 + timedelta(hours=1), "1", "stuck")
    job = resume_job(job, 7, T0 + timedelta(hours=2), "1")
    with pytest.raises(ValueError, match="previous job event"):
        pause_job(job, 7, T0 + timedelta(hours=1, minutes=30), "1", "stuck")


def test_bill_lines_always_add_up_after_a_short_pause():
    job = start_job(new_job(group_discount_percent="10"), 7, T0, "120")
    job = pause_job(job, 7, T0 + timedelta(minutes=5), "120", "stuck")
    job = resume_job(job, 7, T0 + timedelta(minutes=5, seconds=50), "120")
    completed = finish(job)
    assert completed.billable_hours == D("4.59")
    assert completed.bill.base_amount == D("4590.00")
    assert completed.bill.discount_amount + completed.bill.total_amount == D("4590.00")


def test_stuck_time_does_not_block_an_acreage_job():
    job = start_job(new_job(billing_mode="acreage", booked_rate="900"), 7, T0, "120")
    job = pause_job(job, 7, T0 + timedelta(hours=1), "120", "stuck")
    completed = finish(job, meter="120", acres="3")
    assert completed.billable_hours == D("0")
    assert completed.bill.total_amount == D("2700")
