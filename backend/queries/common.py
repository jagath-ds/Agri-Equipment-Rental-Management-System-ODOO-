from psycopg import sql


def insert_row(conn, table, values):
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(column) for column in values),
        sql.SQL(", ").join(sql.Placeholder() for _ in values),
    )
    return conn.execute(query, list(values.values())).fetchone()["id"]


def update_row(conn, table, row_id, changes):
    query = sql.SQL("UPDATE {} SET {} WHERE id = %s").format(
        sql.Identifier(table),
        sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column)) for column in changes
        ),
    )
    conn.execute(query, [*changes.values(), row_id])


def delete_row(conn, table, row_id):
    query = sql.SQL("DELETE FROM {} WHERE id = %s").format(sql.Identifier(table))
    conn.execute(query, (row_id,))
