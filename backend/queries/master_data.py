SELECT_VILLAGE = "SELECT id, name, district, bigha_to_acre FROM villages"

SELECT_MACHINE_TYPE = """
    SELECT id, name, unit, rate, needs_tractor, service_interval_hours, is_small_tool
    FROM machine_types
"""

SELECT_MACHINE = """
    SELECT machines.id, machines.code, machines.type_id, machines.status,
           machines.engine_hours, machines.service_due_at_hours,
           machine_types.name AS type_name,
           machine_types.is_small_tool AS is_tool,
           machine_types.service_interval_hours
    FROM machines
    JOIN machine_types ON machine_types.id = machines.type_id
"""


def list_villages(conn):
    return conn.execute(SELECT_VILLAGE + " ORDER BY name, id").fetchall()


def find_village(conn, village_id):
    return conn.execute(SELECT_VILLAGE + " WHERE id = %s", (village_id,)).fetchone()


def find_villages_by_name(conn, name):
    return conn.execute(SELECT_VILLAGE + " WHERE lower(name) = lower(%s)", (name,)).fetchall()


def list_machine_types(conn):
    return conn.execute(SELECT_MACHINE_TYPE + " ORDER BY id").fetchall()


def find_machine_type(conn, type_id):
    return conn.execute(SELECT_MACHINE_TYPE + " WHERE id = %s", (type_id,)).fetchone()


def find_machine_type_by_name(conn, name):
    return conn.execute(SELECT_MACHINE_TYPE + " WHERE name = %s", (name,)).fetchone()


def type_has_machines(conn, type_id):
    query = "SELECT 1 FROM machines WHERE type_id = %s LIMIT 1"
    return conn.execute(query, (type_id,)).fetchone() is not None


def machine_has_active_work(conn, machine_id):
    query = """
        SELECT 1 FROM bookings
        WHERE (machine_id = %s OR tractor_id = %s) AND status IN ('booked', 'in_progress')
        UNION ALL
        SELECT 1 FROM tool_rentals
        WHERE machine_id = %s AND returned_at IS NULL
        LIMIT 1
    """
    return conn.execute(query, (machine_id, machine_id, machine_id)).fetchone() is not None


def list_machines(conn):
    return conn.execute(SELECT_MACHINE + " ORDER BY machines.code").fetchall()


def find_machine(conn, machine_id):
    return conn.execute(SELECT_MACHINE + " WHERE machines.id = %s", (machine_id,)).fetchone()
