from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from core.audit import log_action
from core.rbac import Access, allow, apply_scope
from database import get_db
from queries import callbacks as callbacks_q
from schemas.callback import CallbackCreate, CallbackOut, CallbackUpdate

router = APIRouter(prefix="/api/callbacks", tags=["callbacks"])


@router.get("", response_model=list[CallbackOut])
def list_callbacks(
    status: Literal["open", "done"] = "open",
    access: Access = Depends(allow("callbacks", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    condition, values = apply_scope("callbacks", access)
    return callbacks_q.list_callbacks(conn, status, condition, values)


@router.post("", response_model=CallbackOut, status_code=201)
def create_callback(
    payload: CallbackCreate,
    access: Access = Depends(allow("callbacks", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    with conn.transaction():
        farmer_id = callbacks_q.find_farmer_id_by_phone(conn, payload.phone)
        cb = callbacks_q.insert_callback(
            conn,
            phone=payload.phone,
            farmer_id=farmer_id,
            note=payload.note,
            created_by=access.user["id"],
        )
        log_action(
            conn,
            user=access.user,
            module="callbacks",
            record_id=cb["id"],
            action="create",
            details={"phone": cb["phone"]},
        )
    return cb


@router.patch("/{callback_id}", response_model=CallbackOut)
def update_callback(
    callback_id: int,
    payload: CallbackUpdate,
    access: Access = Depends(allow("callbacks", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    condition, values = apply_scope("callbacks", access)
    with conn.transaction():
        existing = callbacks_q.lock_callback(conn, callback_id, condition, values)
        if not existing:
            raise HTTPException(status_code=404, detail="Callback not found")
        if existing["status"] != "open":
            raise HTTPException(status_code=409, detail="This callback is already closed")

        if payload.action == "no_booking":
            cb = callbacks_q.mark_callback_done(conn, callback_id)
        else:
            cb = callbacks_q.increment_callback_tries(conn, callback_id)

        log_action(
            conn,
            user=access.user,
            module="callbacks",
            record_id=cb["id"],
            action="update",
            details={"action": payload.action, "status": cb["status"], "tries": cb["tries"]},
        )
    return cb
