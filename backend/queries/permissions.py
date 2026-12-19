def find_permission(conn, role_id, module):
    return conn.execute(
        """
        SELECT can_create, can_read, can_update, can_delete, scope
        FROM permissions
        WHERE role_id = %s AND module = %s
        """,
        (role_id, module),
    ).fetchone()


def list_permissions(conn, role_id):
    return conn.execute(
        """
        SELECT module, can_create, can_read, can_update, can_delete, scope
        FROM permissions
        WHERE role_id = %s
        ORDER BY id
        """,
        (role_id,),
    ).fetchall()


def list_roles(conn):
    return conn.execute("SELECT id, name FROM roles ORDER BY id").fetchall()


def save_permission(conn, role_id, row):
    return conn.execute(
        """
        INSERT INTO permissions
            (role_id, module, can_create, can_read, can_update, can_delete, scope)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (role_id, module) DO UPDATE
        SET can_create = EXCLUDED.can_create,
            can_read = EXCLUDED.can_read,
            can_update = EXCLUDED.can_update,
            can_delete = EXCLUDED.can_delete,
            scope = EXCLUDED.scope
        RETURNING id
        """,
        (
            role_id, row["module"], row["can_create"], row["can_read"],
            row["can_update"], row["can_delete"], row["scope"],
        ),
    ).fetchone()["id"]
