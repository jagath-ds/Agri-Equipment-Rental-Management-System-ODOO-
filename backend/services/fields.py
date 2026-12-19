from core.audit import log_action
from core.errors import BadRequest, Conflict, NotFound
from queries import bookings as bookings_q
from queries import fields as fields_q
from queries.common import insert_row, update_row


def to_acres(conn, data):
    village = fields_q.get_village_by_id(conn, data.village_id)
    if village is None:
        raise NotFound("Village not found")
    size = data.size * village["bigha_to_acre"] if data.unit == "bigha" else data.size
    acres = round(size, 2)
    if acres <= 0:
        raise BadRequest("This field is too small")
    return acres


def create_field(conn, user, farmer_id, data):
    if farmer_id is None:
        raise BadRequest("Choose a farmer")
    with conn.transaction():
        if not bookings_q.get_active_farmer(conn, farmer_id):
            raise Conflict("This is not an active farmer")
        values = {
            "farmer_id": farmer_id, "village_id": data.village_id, "name": data.name,
            "acres": to_acres(conn, data),
        }
        field_id = insert_row(conn, "fields", values)
        log_action(conn, user, "fields", field_id, "create", {**values, "unit": data.unit})
    return fields_q.get_field(conn, field_id)


def update_field(conn, user, owner_id, field_id, data):
    with conn.transaction():
        existing = fields_q.get_field(conn, field_id, owner_id)
        if existing is None:
            raise NotFound("Field not found")
        acres = to_acres(conn, data)
        statuses = fields_q.field_active_booking_statuses(conn, field_id)
        if statuses and data.village_id != existing["village_id"]:
            raise Conflict("Cannot change village while this field has active bookings")
        if "in_progress" in statuses and acres < existing["acres"]:
            raise Conflict("Cannot reduce field area while a job is running")
        values = {"village_id": data.village_id, "name": data.name, "acres": acres}
        update_row(conn, "fields", field_id, values)
        log_action(conn, user, "fields", field_id, "update", {**values, "unit": data.unit})
    return fields_q.get_field(conn, field_id)
