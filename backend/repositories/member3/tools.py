"""Parameterized small-tool rental queries with row-locking primitives."""

LOCK_TOOL_SQL = """
SELECT m.id, m.code, m.status, m.type_id, m.engine_hours, m.service_due_at_hours,
       mt.name, mt.rate, mt.unit, mt.is_small_tool
FROM machines AS m
JOIN machine_types AS mt ON mt.id = m.type_id
WHERE m.id = %s
FOR UPDATE OF m
"""

LOCK_OPEN_TOOL_RENTAL_SQL = """
SELECT id, machine_id, farmer_id, out_at, due_at, returned_at,
       condition_out, condition_in, deposit, late_fee, damage_fee, refund,
       booked_days, rental_rate, late_fee_rate, rental_charge, deposit_applied
FROM tool_rentals
WHERE machine_id = %s AND returned_at IS NULL
FOR UPDATE
"""

INSERT_TOOL_RENTAL_SQL = """
INSERT INTO tool_rentals
    (machine_id, farmer_id, out_at, due_at, condition_out, deposit,
     booked_days, rental_rate, late_fee_rate)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING id, machine_id, farmer_id, out_at, due_at, condition_out,
          deposit, booked_days, rental_rate, late_fee_rate, returned_at
"""

LOCK_TOOL_RENTAL_SQL = """
SELECT r.id, r.machine_id, r.farmer_id, r.out_at, r.due_at, r.returned_at,
       r.condition_out, r.condition_in, r.deposit, r.late_fee, r.damage_fee,
       r.refund, r.booked_days, r.rental_rate, r.late_fee_rate, r.rental_charge,
       mt.rate AS current_type_rate
FROM tool_rentals AS r
JOIN machines AS m ON m.id = r.machine_id
JOIN machine_types AS mt ON mt.id = m.type_id
WHERE r.id = %s
FOR UPDATE OF r, m
"""

RETURN_TOOL_SQL = """
UPDATE tool_rentals
SET returned_at = %s, condition_in = %s, late_fee = %s,
    damage_fee = %s, refund = %s, deposit_applied = %s,
    rental_charge = %s
WHERE id = %s AND returned_at IS NULL
RETURNING id, machine_id, farmer_id, returned_at, condition_in,
          late_fee, damage_fee, refund, deposit_applied, rental_charge
"""

LIST_OPEN_TOOL_RENTALS_SQL = """
SELECT r.id AS rental_id, r.machine_id, r.farmer_id, r.out_at, r.due_at,
       r.condition_out, r.deposit, r.booked_days, r.rental_rate,
       m.code AS tool_code, mt.name AS tool_name, u.name AS farmer_name, u.phone AS farmer_phone
FROM tool_rentals AS r
JOIN machines AS m ON m.id = r.machine_id
JOIN machine_types AS mt ON mt.id = m.type_id
JOIN users AS u ON u.id = r.farmer_id
WHERE r.returned_at IS NULL
ORDER BY r.due_at, r.id
"""

LOCK_FARMER_SQL = """
SELECT u.id, u.is_active, r.name AS role_name
FROM users AS u JOIN roles AS r ON r.id = u.role_id
WHERE u.id = %s
FOR UPDATE OF u
"""

LIST_TOOLS_SQL = """
SELECT m.id, m.code, m.status, m.engine_hours, m.service_due_at_hours,
       mt.name AS type_name, mt.rate, mt.unit, mt.is_small_tool,
       mt.service_interval_hours
FROM machines AS m JOIN machine_types AS mt ON mt.id = m.type_id
WHERE mt.is_small_tool = TRUE
ORDER BY m.code, m.id
"""


def lock_tool(conn, machine_id: int):
    return conn.execute(LOCK_TOOL_SQL, (machine_id,)).fetchone()


def lock_open_rental(conn, machine_id: int):
    return conn.execute(LOCK_OPEN_TOOL_RENTAL_SQL, (machine_id,)).fetchone()


def insert_tool_rental(conn, values: tuple):
    return conn.execute(INSERT_TOOL_RENTAL_SQL, values).fetchone()


def lock_tool_rental(conn, rental_id: int):
    return conn.execute(LOCK_TOOL_RENTAL_SQL, (rental_id,)).fetchone()


def return_tool(conn, values: tuple):
    return conn.execute(RETURN_TOOL_SQL, values).fetchone()


def list_open_tool_rentals(conn):
    return conn.execute(LIST_OPEN_TOOL_RENTALS_SQL).fetchall()


def lock_farmer(conn, farmer_id: int):
    return conn.execute(LOCK_FARMER_SQL, (farmer_id,)).fetchone()


def list_tools(conn):
    return conn.execute(LIST_TOOLS_SQL).fetchall()
