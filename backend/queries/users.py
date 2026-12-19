def find_user_by_id(conn, user_id):
    return conn.execute(
        """
        SELECT users.id, users.name, users.phone, users.role_id, users.village_id,
               users.is_active,
               roles.name AS role,
               villages.name AS village
        FROM users
        JOIN roles ON roles.id = users.role_id
        LEFT JOIN villages ON villages.id = users.village_id
        WHERE users.id = %s
        """,
        (user_id,),
    ).fetchone()


def find_login_by_phone(conn, phone):
    return conn.execute(
        "SELECT id, password_hash, is_active FROM users WHERE phone = %s",
        (phone,),
    ).fetchone()
