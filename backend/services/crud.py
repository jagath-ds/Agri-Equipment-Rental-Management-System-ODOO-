from psycopg.errors import ForeignKeyViolation, UniqueViolation

from core.audit import log_action
from core.errors import Conflict, NotFound
from queries import finances as finances_q
from queries import master_data as master_data_q
from queries.common import delete_row, insert_row, update_row
from services.changes import find_changes

FINDERS = {
    "villages": master_data_q.find_village,
    "machine_types": master_data_q.find_machine_type,
    "machines": master_data_q.find_machine,
    "finances": finances_q.find_finance,
}


def get_row(conn, table, row_id):
    row = FINDERS[table](conn, row_id)
    if row is None:
        raise NotFound("Not found.")
    return row


def create(conn, user, table, values):
    try:
        with conn.transaction():
            row_id = insert_row(conn, table, values)
            log_action(conn, user, table, row_id, "create", values)
    except UniqueViolation:
        raise Conflict("This name or code is already used.")
    return get_row(conn, table, row_id)


def update(conn, user, table, row_id, values):
    try:
        with conn.transaction():
            before = get_row(conn, table, row_id)
            if not values:
                return before
            update_row(conn, table, row_id, values)
            after = get_row(conn, table, row_id)
            changes = find_changes(before, after)
            if changes:
                log_action(conn, user, table, row_id, "update", changes)
    except UniqueViolation:
        raise Conflict("This name or code is already used.")
    return after


def delete(conn, user, table, row_id):
    try:
        with conn.transaction():
            before = get_row(conn, table, row_id)
            delete_row(conn, table, row_id)
            log_action(conn, user, table, row_id, "delete", before)
    except ForeignKeyViolation:
        raise Conflict("This is already used in other records, so it cannot be deleted.")
