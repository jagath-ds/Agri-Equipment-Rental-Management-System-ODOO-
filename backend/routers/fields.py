import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from core.audit import log_action
from core.rbac import Access, allow
from database import get_db
from queries import fields as fields_q
from schemas.field import FieldCreate, FieldOut, FieldUpdate
from services import fields as fields_service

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
    farmer_id = access.user["id"] if access.scope == "own" else payload.farmer_id
    return fields_service.create_field(conn, access.user, farmer_id, payload)


@router.patch("/{field_id}", response_model=FieldOut)
def update_field(
    field_id: int,
    payload: FieldUpdate,
    access: Access = Depends(allow("fields", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    owner_id = access.user["id"] if access.scope == "own" else None
    return fields_service.update_field(conn, access.user, owner_id, field_id, payload)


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
