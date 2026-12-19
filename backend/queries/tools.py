LIST_TOOLS_SQL = """
    SELECT machines.id, machines.code, machines.status, machine_types.name AS type_name,
           machine_types.rate, machine_types.unit
    FROM machines
    JOIN machine_types ON machine_types.id = machines.type_id
    WHERE machine_types.is_small_tool
    ORDER BY machines.code
"""

LIST_OPEN_RENTALS_SQL = """
    SELECT tool_rentals.id AS rental_id, tool_rentals.machine_id, tool_rentals.farmer_id,
           tool_rentals.out_at, tool_rentals.due_at, tool_rentals.condition_out,
           tool_rentals.deposit, tool_rentals.booked_days, tool_rentals.rental_rate,
           machines.code AS tool_code, machine_types.name AS tool_name,
           users.name AS farmer_name, users.phone AS farmer_phone
    FROM tool_rentals
    JOIN machines ON machines.id = tool_rentals.machine_id
    JOIN machine_types ON machine_types.id = machines.type_id
    JOIN users ON users.id = tool_rentals.farmer_id
    WHERE tool_rentals.returned_at IS NULL
    ORDER BY tool_rentals.due_at, tool_rentals.id
"""

LOCK_TOOL_SQL = """
    SELECT machines.id, machines.code, machines.status, machine_types.rate,
           EXISTS (SELECT 1 FROM tool_rentals
                   WHERE machine_id = machines.id AND returned_at IS NULL) AS is_out
    FROM machines
    JOIN machine_types ON machine_types.id = machines.type_id
    WHERE machines.id = %s AND machine_types.is_small_tool
    FOR NO KEY UPDATE OF machines
"""

FIND_FARMER_SQL = """
    SELECT users.id
    FROM users
    JOIN roles ON roles.id = users.role_id
    WHERE users.id = %s AND users.is_active AND roles.name = 'farmer'
"""

INSERT_RENTAL_SQL = """
    INSERT INTO tool_rentals (machine_id, farmer_id, out_at, due_at, condition_out, deposit,
                              booked_days, rental_rate, late_fee_rate)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id, machine_id, farmer_id, out_at, due_at, condition_out, deposit,
              booked_days, rental_rate, late_fee_rate
"""

LOCK_RENTAL_SQL = """
    SELECT tool_rentals.id, tool_rentals.machine_id, tool_rentals.farmer_id,
           tool_rentals.out_at, tool_rentals.due_at, tool_rentals.returned_at,
           tool_rentals.condition_out, tool_rentals.deposit, tool_rentals.booked_days,
           tool_rentals.rental_rate, tool_rentals.late_fee_rate,
           machines.code AS tool_code, machine_types.name AS tool_name
    FROM tool_rentals
    JOIN machines ON machines.id = tool_rentals.machine_id
    JOIN machine_types ON machine_types.id = machines.type_id
    WHERE tool_rentals.id = %s
    FOR NO KEY UPDATE OF tool_rentals, machines
"""

RETURN_TOOL_SQL = """
    UPDATE tool_rentals
    SET returned_at = %s, condition_in = %s, rental_charge = %s, late_fee = %s,
        damage_fee = %s, deposit_applied = %s, refund = %s
    WHERE id = %s
    RETURNING id, machine_id, farmer_id, returned_at, condition_in, rental_charge,
              late_fee, damage_fee, deposit_applied, refund
"""


def list_tools(conn):
    return conn.execute(LIST_TOOLS_SQL).fetchall()


def list_open_rentals(conn):
    return conn.execute(LIST_OPEN_RENTALS_SQL).fetchall()


def lock_tool(conn, machine_id):
    return conn.execute(LOCK_TOOL_SQL, (machine_id,)).fetchone()


def is_active_farmer(conn, farmer_id):
    return conn.execute(FIND_FARMER_SQL, (farmer_id,)).fetchone() is not None


def insert_rental(conn, rental):
    values = (
        rental.tool_id, rental.farmer_id, rental.checked_out_at, rental.expected_return_at,
        rental.condition_out, rental.deposit, rental.booked_days, rental.rental_per_day,
        rental.late_fee_per_day,
    )
    return conn.execute(INSERT_RENTAL_SQL, values).fetchone()


def lock_rental(conn, rental_id):
    return conn.execute(LOCK_RENTAL_SQL, (rental_id,)).fetchone()


def return_tool(conn, rental, charges):
    values = (
        rental.checked_in_at, rental.condition_in, charges["rent"], charges["late_fee"],
        charges["damage_fee"], charges["deposit_applied"], charges["refund"], rental.rental_id,
    )
    return conn.execute(RETURN_TOOL_SQL, values).fetchone()
