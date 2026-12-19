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
