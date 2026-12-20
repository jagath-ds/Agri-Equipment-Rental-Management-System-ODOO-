SELECT_USER = """
    SELECT users.id, users.name, users.name_hi, users.phone, users.role_id,
           users.village_id, users.preferred_lang, users.hourly_wage,
           users.group_discount_pct, users.on_leave, users.is_active, users.created_at,
           roles.name AS role,
           villages.name AS village
    FROM users
    JOIN roles ON roles.id = users.role_id
    LEFT JOIN villages ON villages.id = users.village_id
"""


def find_user_by_id(conn, user_id):
    return conn.execute(SELECT_USER + " WHERE users.id = %s", (user_id,)).fetchone()


def find_login_by_phone(conn, phone):
    return conn.execute(
        "SELECT id, password_hash, is_active FROM users WHERE phone = %s",
        (phone,),
    ).fetchone()


def find_farmer_by_phone(conn, phone):
    return conn.execute(
        SELECT_USER + " WHERE users.phone = %s AND users.is_active AND roles.name = 'farmer'",
        (phone,),
    ).fetchone()


def find_preferred_lang(conn, user_id):
    row = conn.execute("SELECT preferred_lang FROM users WHERE id = %s", (user_id,)).fetchone()
    return row["preferred_lang"] if row else None


def list_users(conn, search, role):
    conditions = ["TRUE"]
    values = []
    if search:
        conditions.append("(users.name ILIKE %s OR users.name_hi ILIKE %s OR users.phone LIKE %s)")
        values += [f"%{search}%"] * 3
    if role:
        conditions.append("roles.name = %s")
        values.append(role)
    where = " AND ".join(conditions)
    return conn.execute(
        SELECT_USER + f" WHERE {where} ORDER BY users.name, users.id", values
    ).fetchall()


def find_role_by_name(conn, name):
    return conn.execute("SELECT id, name FROM roles WHERE name = %s", (name,)).fetchone()
