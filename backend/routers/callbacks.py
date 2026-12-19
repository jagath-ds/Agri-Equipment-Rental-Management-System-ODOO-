import psycopg
from fastapi import APIRouter, Depends, HTTPException

from queries import callbacks_q
from schemas.callback import CallbackCreate, CallbackOut, CallbackUpdate
from services.auth_stub import AccessContext, allow, get_conn, log_audit

router = APIRouter(prefix="/api/callbacks", tags=["callbacks"])


@router.get("", response_model=list[CallbackOut])
def list_open_callbacks(
    access: AccessContext = Depends(allow("callbacks", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    return callbacks_q.list_open_callbacks(conn)


@router.post("", response_model=CallbackOut, status_code=201)
def create_callback(
    payload: CallbackCreate,
    access: AccessContext = Depends(allow("callbacks", "create")),
    conn: psycopg.Connection = Depends(get_conn),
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
        log_audit(
            conn,
            user_id=access.user["id"],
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
    access: AccessContext = Depends(allow("callbacks", "update")),
    conn: psycopg.Connection = Depends(get_conn),
):
    with conn.transaction():
        existing = callbacks_q.get_callback_by_id(conn, callback_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Callback not found")

        if payload.action == "no_booking":
            cb = callbacks_q.mark_callback_done(conn, callback_id)
        else:
            cb = callbacks_q.increment_callback_tries(conn, callback_id)

        log_audit(
            conn,
            user_id=access.user["id"],
            module="callbacks",
            record_id=cb["id"],
            action="update",
            details={"action": payload.action, "status": cb["status"], "tries": cb["tries"]},
        )
    return cb