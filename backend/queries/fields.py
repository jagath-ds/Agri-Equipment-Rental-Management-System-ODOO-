from decimal import Decimal

import psycopg


def list_fields(conn: psycopg.Connection, farmer_id: int | None = None) -> list[dict]:
    if farmer_id is not None:
        sql = """
            SELECT id, farmer_id, village_id, name, acres
            FROM fields
            WHERE farmer_id = %s
            ORDER BY id DESC
        """
        params = (farmer_id,)
    else:
        sql = """
            SELECT id, farmer_id, village_id, name, acres
            FROM fields
            ORDER BY id DESC
        """
        params = ()

    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def get_village_by_id(conn: psycopg.Connection, village_id: int) -> dict | None:
    sql = "SELECT id, bigha_to_acre FROM villages WHERE id = %s"
    with conn.cursor() as cur:
        cur.execute(sql, (village_id,))
        return cur.fetchone()


def insert_field(
    conn: psycopg.Connection,
    farmer_id: int,
    village_id: int,
    name: str,
    acres: Decimal,
) -> dict:
    sql = """
        INSERT INTO fields (farmer_id, village_id, name, acres)
        VALUES (%s, %s, %s, %s)
        RETURNING id, farmer_id, village_id, name, acres
    """
    with conn.cursor() as cur:
        cur.execute(sql, (farmer_id, village_id, name, acres))
        return cur.fetchone()


def delete_field(
    conn: psycopg.Connection,
    field_id: int,
    owner_farmer_id: int | None = None,
) -> dict | None:
    if owner_farmer_id is not None:
        sql = "DELETE FROM fields WHERE id = %s AND farmer_id = %s RETURNING id, name"
        params = (field_id, owner_farmer_id)
    else:
        sql = "DELETE FROM fields WHERE id = %s RETURNING id, name"
        params = (field_id,)

    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()
