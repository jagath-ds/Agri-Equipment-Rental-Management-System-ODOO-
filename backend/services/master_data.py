from psycopg.errors import ForeignKeyViolation, UniqueViolation

from core.audit import log_action
from core.errors import BadRequest, Conflict, Forbidden, NotFound
from core.rbac import can_all
from queries import master_data as master_data_q
from queries.common import delete_row, insert_row, update_row
from services.changes import find_changes

SERVICE_WARNING_HOURS = 10
STAFF_MACHINE_FIELDS = {"status", "mark_serviced"}

FINDERS = {
    "villages": master_data_q.find_village,
    "machine_types": master_data_q.find_machine_type,
    "machines": master_data_q.find_machine,
}


def get_row(conn, table, row_id):
    row = FINDERS[table](conn, row_id)
    if row is None:
        raise NotFound("Not found.")
    return row


def create(conn, user, table, values):
    try:
        row_id = insert_row(conn, table, values)
    except UniqueViolation:
        raise Conflict("This name or code is already used.")
    log_action(conn, user, table, row_id, "create", values)
    conn.commit()
    return get_row(conn, table, row_id)


def update(conn, user, table, row_id, values):
    before = get_row(conn, table, row_id)
    if not values:
        return before
    try:
        update_row(conn, table, row_id, values)
    except UniqueViolation:
        raise Conflict("This name or code is already used.")
    after = get_row(conn, table, row_id)
    changes = find_changes(before, after)
    if changes:
        log_action(conn, user, table, row_id, "update", changes)
    conn.commit()
    return after


def delete(conn, user, table, row_id):
    before = get_row(conn, table, row_id)
    try:
        delete_row(conn, table, row_id)
    except ForeignKeyViolation:
        raise Conflict("This is already used in other records, so it cannot be deleted.")
    log_action(conn, user, table, row_id, "delete", before)
    conn.commit()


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


def create_machine(conn, user, values):
    interval = get_machine_type(conn, values["type_id"])["service_interval_hours"]
    if values["service_due_at_hours"] is None and interval is not None:
        values["service_due_at_hours"] = values["engine_hours"] + interval
    return add_service_warning(create(conn, user, "machines", values))


def update_machine(conn, user, machine_id, values):
    only_staff_fields = set(values) <= STAFF_MACHINE_FIELDS
    if not only_staff_fields and not can_all(conn, user, "machines", "create"):
        raise Forbidden("You may only change the status or mark the service as done.")

    machine = get_row(conn, "machines", machine_id)
    if "type_id" in values:
        get_machine_type(conn, values["type_id"])
    if values.pop("mark_serviced", False):
        if machine["service_interval_hours"] is None:
            raise BadRequest("This machine has no service schedule.")
        hours = values.get("engine_hours", machine["engine_hours"])
        values["service_due_at_hours"] = hours + machine["service_interval_hours"]
    return add_service_warning(update(conn, user, "machines", machine_id, values))
