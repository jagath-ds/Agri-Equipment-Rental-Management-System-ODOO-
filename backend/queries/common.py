from psycopg import sql


def build_insert(table, values):
    return sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(column) for column in values),
        sql.SQL(", ").join(sql.Placeholder() for _ in values),
    )


def insert_row(conn, table, values):
    query = build_insert(table, values)
    return conn.execute(query, list(values.values())).fetchone()["id"]


def insert_many(conn, table, rows):
    query = build_insert(table, rows[0])
    with conn.cursor() as cursor:
        cursor.executemany(query, [list(row.values()) for row in rows], returning=True)
        return [result.fetchone()["id"] for result in cursor.results()]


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
