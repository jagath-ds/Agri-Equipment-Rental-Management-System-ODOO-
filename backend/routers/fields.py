import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from core.audit import log_action
from core.rbac import Access, allow
from database import get_db
from queries import bookings as bookings_q
from queries import fields as fields_q
from schemas.field import FieldCreate, FieldOut

router = APIRouter(prefix="/api/fields", tags=["fields"])


@router.get("", response_model=list[FieldOut])
def list_fields(
    farmer_id: int | None = Query(default=None),
    access: Access = Depends(allow("fields", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    target_farmer_id = access.user["id"] if access.scope == "own" else farmer_id
    return fields_q.list_fields(conn, farmer_id=target_farmer_id)


@router.post("", response_model=FieldOut, status_code=201)
def create_field(
    payload: FieldCreate,
    access: Access = Depends(allow("fields", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    target_farmer_id = access.user["id"] if access.scope == "own" else payload.farmer_id

    with conn.transaction():
        if not bookings_q.get_active_farmer(conn, target_farmer_id):
            raise HTTPException(status_code=409, detail="This is not an active farmer")
        village = fields_q.get_village_by_id(conn, payload.village_id)
        if not village:
            raise HTTPException(status_code=404, detail="Village not found")

        acres = (
            round(payload.size * village["bigha_to_acre"], 2)
            if payload.unit == "bigha"
            else round(payload.size, 2)
        )

        field = fields_q.insert_field(
            conn,
            farmer_id=target_farmer_id,
            village_id=payload.village_id,
            name=payload.name,
            acres=acres,
        )
        log_action(
            conn,
            user=access.user,
            module="fields",
            record_id=field["id"],
            action="create",
            details={"name": field["name"], "acres": str(field["acres"]), "unit": payload.unit},
        )
    return field


@router.delete("/{field_id}", status_code=204)
def delete_field(
    field_id: int,
    access: Access = Depends(allow("fields", "delete")),
    conn: psycopg.Connection = Depends(get_db),
):
    owner_only = access.user["id"] if access.scope == "own" else None

    with conn.transaction():
        deleted = fields_q.delete_field(conn, field_id, owner_farmer_id=owner_only)
        if not deleted:
            raise HTTPException(status_code=404, detail="Field not found")

        log_action(
            conn,
            user=access.user,
            module="fields",
            record_id=deleted["id"],
            action="delete",
            details={"name": deleted["name"]},
        )
