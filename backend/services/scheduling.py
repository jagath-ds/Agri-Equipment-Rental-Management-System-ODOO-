from datetime import date, datetime, time, timedelta

import psycopg

from config import IST
from queries import bookings as bookings_q

WORK_START = time(6, 0)
WORK_END = time(19, 30)
MIN_DURATION = timedelta(minutes=30)
TRAVEL_GAP = timedelta(minutes=30)
WINDOW_STEP = timedelta(minutes=15)
DAYS_TO_SEARCH = 3


def ensure_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def is_machine_eligible(m: dict) -> bool:
    if m["status"] == "in_repair":
        return False
    if m["service_due_at_hours"] is not None and m["engine_hours"] >= m["service_due_at_hours"]:
        return False
    return True


def _has_conflict(
    bookings: list[dict],
    start_at: datetime,
    end_at: datetime,
    target_village_id: int,
    *,
    machine_id: int | None = None,
    operator_id: int | None = None,
) -> bool:
    for b in bookings:
        matches_resource = False
        if machine_id is not None and (b["machine_id"] == machine_id or b["tractor_id"] == machine_id):
            matches_resource = True
        if operator_id is not None and b["operator_id"] == operator_id:
            matches_resource = True
        if not matches_resource:
            continue

        gap = TRAVEL_GAP if b["village_id"] != target_village_id else timedelta(0)
        b_start = ensure_ist(b["start_at"])
        b_end = ensure_ist(b["end_at"])
        if b_start < end_at + gap and b_end + gap > start_at:
            return True
    return False


def working_hours(day: date) -> tuple[datetime, datetime]:
    return (
        datetime.combine(day, WORK_START, tzinfo=IST),
        datetime.combine(day, WORK_END, tzinfo=IST),
    )


def load_resources(
    conn: psycopg.Connection,
    machine_type_id: int,
    win_start: datetime,
    win_end: datetime,
    exclude_booking_id: int | None = None,
) -> dict | None:
    m_type = bookings_q.get_machine_type(conn, machine_type_id)
    if not m_type or m_type["is_small_tool"]:
        return None
    return {
        "needs_tractor": m_type["needs_tractor"],
        "machines": bookings_q.get_eligible_machines(conn, machine_type_id),
        "tractors": bookings_q.get_eligible_tractors(conn) if m_type["needs_tractor"] else [],
        "operators": bookings_q.get_eligible_operators(conn),
        "bookings": bookings_q.get_active_bookings_in_window(
            conn, win_start - TRAVEL_GAP, win_end + TRAVEL_GAP, exclude_booking_id
        ),
    }


def pick_operator(
    operators: list[dict], bookings: list[dict], village_id: int, start_at: datetime, end_at: datetime
) -> int | None:
    for operator in operators:
        if not _has_conflict(bookings, start_at, end_at, village_id, operator_id=operator["id"]):
            return operator["id"]
    return None


def pick_resources(
    resources: dict,
    village_id: int,
    start_at: datetime,
    end_at: datetime,
    preferred: tuple = (None, None, None),
) -> tuple[int, int | None, int] | None:
    """Return (machine_id, tractor_id, operator_id) if a free combination exists."""

    def first_free(rows, wanted, key, skip=None):
        for row in sorted(rows, key=lambda row: row["id"] != wanted):
            if row["id"] != skip and not _has_conflict(
                resources["bookings"], start_at, end_at, village_id, **{key: row["id"]}
            ):
                return row["id"]
        return None

    machine_id = first_free(resources["machines"], preferred[0], "machine_id")
    operator_id = first_free(resources["operators"], preferred[2], "operator_id")
    if machine_id is None or operator_id is None:
        return None
    if not resources["needs_tractor"]:
        return machine_id, None, operator_id
    tractor_id = first_free(resources["tractors"], preferred[1], "machine_id", skip=machine_id)
    return (machine_id, tractor_id, operator_id) if tractor_id is not None else None


def find_candidate_resources(
    conn: psycopg.Connection,
    machine_type_id: int,
    target_village_id: int,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
    preferred: tuple = (None, None, None),
) -> tuple[int, int | None, int] | None:
    start_at = ensure_ist(start_at)
    end_at = ensure_ist(end_at)
    resources = load_resources(conn, machine_type_id, start_at, end_at, exclude_booking_id)
    if resources is None:
        return None
    return pick_resources(resources, target_village_id, start_at, end_at, preferred)


def find_available_slots(
    conn: psycopg.Connection,
    machine_type_id: int,
    field_id: int,
    target_date: date,
    duration_hours: int,
    step_minutes: int = 60,
    exclude_booking_id: int | None = None,
) -> list[dict]:
    field = bookings_q.get_field_by_id(conn, field_id)
    opens_at, closes_at = working_hours(target_date)
    resources = load_resources(
        conn, machine_type_id, opens_at, closes_at, exclude_booking_id
    )
    if not field or not resources or duration_hours <= 0:
        return []

    slots: list[dict] = []
    duration = timedelta(hours=duration_hours)
    now = datetime.now(IST)
    cursor = opens_at
    while cursor + duration <= closes_at:
        found = None
        if cursor > now:
            found = pick_resources(resources, field["village_id"], cursor, cursor + duration)
        if found:
            machine_id, tractor_id, operator_id = found
            slots.append(
                {
                    "start_at": cursor,
                    "end_at": cursor + duration,
                    "machine_id": machine_id,
                    "tractor_id": tractor_id,
                    "operator_id": operator_id,
                }
            )
        cursor += timedelta(minutes=step_minutes)
    return slots


def find_free_windows(
    conn: psycopg.Connection,
    machine_type_id: int,
    field_id: int,
    target_date: date,
    exclude_booking_id: int | None = None,
) -> list[dict]:
    field = bookings_q.get_field_by_id(conn, field_id)
    opens_at, closes_at = working_hours(target_date)
    resources = load_resources(conn, machine_type_id, opens_at, closes_at, exclude_booking_id)
    if not field or not resources:
        return []

    windows: list[dict] = []
    now = datetime.now(IST)
    cursor = opens_at
    while cursor < closes_at:
        step_end = cursor + WINDOW_STEP
        if cursor > now and pick_resources(resources, field["village_id"], cursor, step_end):
            if windows and windows[-1]["end_at"] == cursor:
                windows[-1]["end_at"] = step_end
            else:
                windows.append({"start_at": cursor, "end_at": step_end})
        cursor = step_end
    return [w for w in windows if w["end_at"] - w["start_at"] >= MIN_DURATION]


def lock_and_verify_resources(
    conn: psycopg.Connection,
    machine_id: int,
    tractor_id: int | None,
    operator_id: int,
    target_village_id: int,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> bool:
    """Lock machine/tractor/operator rows and re-check overlap."""
    start_at = ensure_ist(start_at)
    end_at = ensure_ist(end_at)

    machine_ids = [machine_id] + ([tractor_id] if tractor_id else [])
    locked_machines = bookings_q.lock_machines_for_update(conn, machine_ids)
    if len(locked_machines) != len(machine_ids) or not all(is_machine_eligible(m) for m in locked_machines):
        return False

    locked_op = bookings_q.lock_operator_for_update(conn, operator_id)
    if not locked_op:
        return False

    active = bookings_q.get_locked_conflicts(
        conn,
        machine_ids,
        operator_id,
        start_at - TRAVEL_GAP,
        end_at + TRAVEL_GAP,
        exclude_booking_id=exclude_booking_id,
    )
    if _has_conflict(active, start_at, end_at, target_village_id, machine_id=machine_id, operator_id=operator_id):
        return False
    if tractor_id and _has_conflict(active, start_at, end_at, target_village_id, machine_id=tractor_id):
        return False
    return True


def find_next_free_slot(
    conn: psycopg.Connection,
    machine_type_id: int,
    field_id: int,
    after_dt: datetime,
    duration: timedelta,
    exclude_booking_id: int | None = None,
) -> dict | None:
    after_dt = max(ensure_ist(after_dt), datetime.now(IST))
    field = bookings_q.get_field_by_id(conn, field_id)
    for offset in range(DAYS_TO_SEARCH):
        opens_at, closes_at = working_hours(after_dt.date() + timedelta(days=offset))
        resources = load_resources(conn, machine_type_id, opens_at, closes_at, exclude_booking_id)
        if not field or not resources:
            return None
        cursor = opens_at
        while cursor + duration <= closes_at:
            if cursor >= after_dt and pick_resources(
                resources, field["village_id"], cursor, cursor + duration
            ):
                return {
                    "start_at": cursor.isoformat(), "end_at": (cursor + duration).isoformat()
                }
            cursor += WINDOW_STEP
    return None
