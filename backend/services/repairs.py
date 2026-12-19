from dataclasses import replace
from datetime import datetime

from config import IST
from core.audit import log_action
from core.errors import Conflict, InvalidInput, NotFound, rule_errors_as
from queries import jobs as jobs_q
from queries import notifications as notifications_q
from queries import repairs as repairs_q
from rules.machine_maintenance import (
    RepairRecord,
    availability_status_for_counts,
    complete_repair,
    complete_service,
    create_machine_maintenance,
    report_breakdown,
    start_service,
)
from services.entry_times import choose_entry_time
from services.notifications import trigger_repair_alerts


def maintenance_state(machine, active_jobs):
    with rule_errors_as(Conflict):
        return create_machine_maintenance(
            machine["id"], machine["engine_hours"], machine["service_interval_hours"],
            machine["service_due_at_hours"], active_jobs,
        )


def find_status(conn, machine):
    open_work = repairs_q.count_open_work(conn, machine["id"])
    state = maintenance_state(machine, open_work["jobs"])
    availability = availability_status_for_counts(
        state.service_status, open_work["breakdowns"], open_work["jobs"], open_work["services"]
    )
    return availability if availability in ("available", "busy") else "in_repair"


def refresh_availability(conn, machine_id):
    status = find_status(conn, repairs_q.lock_machine(conn, machine_id))
    repairs_q.set_machine_status(conn, machine_id, status)
    return status


def list_repairs(conn, reporter_id):
    return repairs_q.list_repairs(conn, reporter_id)


def find_related_booking(affected, operator_id, booking_id):
    if operator_id is None and booking_id is None:
        return None
    running_first = sorted(affected, key=lambda row: row["status"] != "in_progress")
    for row in running_first:
        if booking_id in (None, row["id"]) and operator_id in (None, row["operator_id"]):
            return row["id"]
    raise NotFound("No matching job was found for this machine")


def open_breakdown(conn, user, machine, booking_id, issue, cost, reported_at):
    running = repairs_q.find_running_jobs(conn, machine["id"])
    related_id = booking_id if booking_id is not None else (running[0]["id"] if running else None)
    repair_id = repairs_q.insert_repair(
        conn, machine["id"], related_id, "breakdown", issue, cost, user["id"], reported_at
    )
    repairs_q.set_machine_status(conn, machine["id"], "in_repair")
    jobs_q.stop_for_breakdown(conn, [job["id"] for job in running], datetime.now(IST))
    messages = trigger_repair_alerts(conn, machine, issue)
    details = {"machine_id": machine["id"], "type": "breakdown", "issue": issue}
    log_action(conn, user, "repairs", repair_id, "create", details)
    return repairs_q.find_repair(conn, repair_id), messages


def tell_waiting_operators(conn, machine):
    for job in repairs_q.find_running_jobs(conn, machine["id"]):
        notifications_q.insert_notification(
            conn, job["operator_id"], job["id"], "change",
            f"मशीन {machine['code']} ठीक हो गई। आप काम फिर शुरू कर सकते हैं।",
            f"Machine {machine['code']} is repaired. You can resume your job.",
        )


def report_machine_breakdown(conn, user, operator_id, data):
    reported_at = choose_entry_time(data.reported_at, operator_id is not None)
    cost = data.cost if operator_id is None else 0
    with conn.transaction():
        affected = repairs_q.lock_affected_bookings(conn, data.machine_id)
        booking_id = find_related_booking(affected, operator_id, data.booking_id)
        machine = repairs_q.lock_machine(conn, data.machine_id)
        if machine is None:
            raise NotFound("Machine not found")
        with rule_errors_as(InvalidInput):
            report_breakdown(
                maintenance_state(machine, 0), "new", data.issue, reported_at, booking_id
            )

        repair, messages = open_breakdown(
            conn, user, machine, booking_id, data.issue.strip(), cost, reported_at
        )
    return {**repair, "machine_status": "in_repair", "notified_count": len(messages)}, messages


def start_machine_service(conn, user, data):
    started_at = choose_entry_time(data.reported_at, False)
    with conn.transaction():
        machine = repairs_q.lock_machine(conn, data.machine_id)
        if machine is None:
            raise NotFound("Machine not found")
        open_work = repairs_q.count_open_work(conn, data.machine_id)
        if open_work["services"]:
            raise Conflict("A service is already in progress")
        with rule_errors_as(Conflict):
            start_service(maintenance_state(machine, open_work["jobs"]), "new", started_at)

        repair_id = repairs_q.insert_repair(
            conn, data.machine_id, None, "service", data.issue.strip(), data.cost,
            user["id"], started_at,
        )
        repairs_q.set_machine_status(conn, data.machine_id, "in_repair")
        details = {"machine_id": data.machine_id, "type": "service", "issue": data.issue}
        log_action(conn, user, "repairs", repair_id, "create", details)
        repair = repairs_q.find_repair(conn, repair_id)
    return {**repair, "machine_status": "in_repair", "notified_count": 0}


def complete_machine_repair(conn, user, reporter_id, repair_id, data):
    completed_at = choose_entry_time(data.completed_at, reporter_id is not None)
    with conn.transaction():
        repair = repairs_q.find_repair(conn, repair_id, reporter_id)
        if repair is None or data.machine_id not in (None, repair["machine_id"]):
            raise NotFound("Repair not found")
        machine = repairs_q.lock_machine(conn, repair["machine_id"])
        open_work = repairs_q.count_open_work(conn, machine["id"])
        state = maintenance_state(machine, open_work["jobs"])
        cost = repair["cost"] if data.cost is None else data.cost
        details = data.completion_details.strip()
        with rule_errors_as(Conflict):
            if repair["type"] == "service":
                state = start_service(state, repair_id, repair["created_at"])
                state = complete_service(state, repair_id, completed_at, details, cost)
            else:
                record = RepairRecord(
                    repair_id, machine["id"], repair["issue"], repair["created_at"]
                )
                state = replace(state, repairs=(record,))
                state = complete_repair(state, repair_id, completed_at, details, cost)

        if not repairs_q.complete_repair(conn, repair_id, cost, completed_at, details):
            raise Conflict("This repair is already done")
        repairs_q.set_service_due(conn, machine["id"], state.service_due_at_hours)
        status = refresh_availability(conn, machine["id"])
        if status != "in_repair":
            tell_waiting_operators(conn, machine)
        changes = {"state": "done", "cost": cost, "machine_status": status}
        log_action(conn, user, "repairs", repair_id, "update", changes)
        repair = repairs_q.find_repair(conn, repair_id)
    return {**repair, "machine_status": status}
