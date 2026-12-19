from core.errors import BadRequest, Conflict, Forbidden
from core.rbac import can_all
from queries import master_data as master_data_q
from queries import repairs as repairs_q
from services import crud
from services.repairs import find_status

SERVICE_WARNING_HOURS = 10
STAFF_MACHINE_FIELDS = {"status", "mark_serviced"}


def list_villages(conn):
    return master_data_q.list_villages(conn)


def list_machine_types(conn):
    return master_data_q.list_machine_types(conn)


def add_service_warning(machine):
    due = machine["service_due_at_hours"]
    warning = due is not None and machine["engine_hours"] >= due - SERVICE_WARNING_HOURS
    return {**machine, "service_warning": warning}


def list_machines(conn):
    return [add_service_warning(machine) for machine in master_data_q.list_machines(conn)]


def get_machine_type(conn, type_id):
    machine_type = master_data_q.find_machine_type(conn, type_id)
    if machine_type is None:
        raise BadRequest("This machine type does not exist.")
    return machine_type


def check_service_hours(interval, due):
    if interval is None and due is not None:
        raise BadRequest("This machine type has no service schedule, so it cannot have service hours.")
    if interval is not None and due is None:
        raise BadRequest("This machine type has a service schedule, so it needs service hours.")


def update_machine_type(conn, user, type_id, values):
    before = crud.get_row(conn, "machine_types", type_id)
    if master_data_q.type_has_machines(conn, type_id):
        if "service_interval_hours" in values:
            had_schedule = before["service_interval_hours"] is not None
            has_schedule = values["service_interval_hours"] is not None
            if had_schedule != has_schedule:
                raise Conflict("Machines of this type exist, so a schedule cannot be added or removed.")
        for field in ("unit", "is_small_tool", "needs_tractor"):
            if field in values and values[field] != before[field]:
                raise Conflict(f"Machines of this type exist, so {field} cannot be changed.")
    return crud.update(conn, user, "machine_types", type_id, values)


def create_machine(conn, user, values):
    interval = get_machine_type(conn, values["type_id"])["service_interval_hours"]
    if values["service_due_at_hours"] is None and interval is not None:
        values["service_due_at_hours"] = values["engine_hours"] + interval
    check_service_hours(interval, values["service_due_at_hours"])
    return add_service_warning(crud.create(conn, user, "machines", values))


def update_machine(conn, user, machine_id, values):
    only_staff_fields = set(values) <= STAFF_MACHINE_FIELDS
    if not only_staff_fields and not can_all(conn, user, "machines", "create"):
        raise Forbidden("You may only change the status or mark the service as done.")

    mark_serviced = values.pop("mark_serviced", False)
    with conn.transaction():
        repairs_q.lock_machine(conn, machine_id)
        machine = crud.get_row(conn, "machines", machine_id)
        if "type_id" in values and values["type_id"] != machine["type_id"]:
            if master_data_q.machine_has_active_work(conn, machine_id):
                raise Conflict("Finish active jobs or tool rentals before changing machine type.")
        if "engine_hours" in values and values["engine_hours"] < machine["engine_hours"]:
            raise BadRequest("Engine hours cannot be lower than the current reading.")
        if mark_serviced and repairs_q.count_open_work(conn, machine_id)["services"]:
            raise Conflict("Finish the open service in Repairs first.")
        set_service_hours(conn, machine, values, mark_serviced)
        set_status(conn, {**machine, **values}, values, mark_serviced)
        updated = crud.update(conn, user, "machines", machine_id, values)
    return add_service_warning(updated)


def set_service_hours(conn, machine, values, mark_serviced):
    if "type_id" in values:
        machine_type = get_machine_type(conn, values["type_id"])
        machine["service_interval_hours"] = machine_type["service_interval_hours"]
    interval = machine["service_interval_hours"]
    hours = values.get("engine_hours", machine["engine_hours"])

    if mark_serviced:
        if interval is None:
            raise BadRequest("This machine has no service schedule.")
        values["service_due_at_hours"] = hours + interval
    elif "type_id" in values and "service_due_at_hours" not in values:
        if interval is None:
            values["service_due_at_hours"] = None
        elif machine["service_due_at_hours"] is None:
            values["service_due_at_hours"] = hours + interval
    if "service_due_at_hours" in values:
        check_service_hours(interval, values["service_due_at_hours"])


def set_status(conn, machine, values, mark_serviced):
    if mark_serviced:
        values["status"] = find_status(conn, machine)
    elif values.get("status") in ("available", "busy"):
        actual = find_status(conn, machine)
        if actual == "in_repair":
            raise Conflict("Finish the open repair or the due service first.")
        if actual == "busy" and values["status"] == "available":
            raise Conflict("This machine is being used in a job.")
    elif "status" not in values and ("engine_hours" in values or "service_due_at_hours" in values):
        due = machine["service_due_at_hours"]
        if due is not None and machine["engine_hours"] >= due:
            values["status"] = "in_repair"
