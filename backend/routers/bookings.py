from datetime import date, datetime, time, timedelta

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from config import IST
from core.rbac import Access, allow, apply_scope
from database import get_db
from queries import bookings as bookings_q
from schemas.booking import (
    AvailabilityResponse,
    BookingCreate,
    BookingOut,
    BookingReschedule,
    MachineScheduleOut,
    ScheduleBoardResponse,
)
from services import bookings as bookings_service
from services.bookings import hide_job_code
from services.scheduling import find_available_slots
from services.sms import send_sms

router = APIRouter(prefix="/api", tags=["bookings"])


def text_farmer(background, booking, text):
    background.add_task(send_sms, booking["farmer_phone"], text, booking["farmer_id"])


@router.get("/availability", response_model=AvailabilityResponse)
def get_availability(
    machine_type_id: int = Query(...),
    field_id: int = Query(...),
    date: date = Query(...),
    duration_hours: int = Query(default=2, ge=1, le=12),
    access: Access = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    field = bookings_q.get_field_by_id(conn, field_id)
    if not field or (access.scope == "own" and field["farmer_id"] != access.user["id"]):
        raise HTTPException(status_code=404, detail="Field not found")

    slots = find_available_slots(conn, machine_type_id, field_id, date, duration_hours)
    return {"slots": slots}


@router.get("/bookings/schedule-board", response_model=ScheduleBoardResponse)
def get_schedule_board(
    date: date = Query(...),
    access: Access = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    day_start = datetime.combine(date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    machines = bookings_q.list_schedule_machines(conn)
    condition, values = apply_scope("bookings", access)
    rows = bookings_q.list_schedule_day_bookings(conn, day_start, day_end, condition, values)
    bookings = [hide_job_code(access, booking) for booking in rows]

    by_machine = [
        MachineScheduleOut(
            machine_id=m["id"],
            code=m["code"],
            bookings=[b for b in bookings if b["machine_id"] == m["id"] or b["tractor_id"] == m["id"]],
        )
        for m in machines
    ]
    return ScheduleBoardResponse(by_machine=by_machine, queue=bookings)


@router.get("/bookings", response_model=list[BookingOut])
def list_bookings(
    status: str | None = Query(default=None),
    date: date | None = Query(default=None),
    farmer_id: int | None = Query(default=None),
    access: Access = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_db),
):
    day_start = datetime.combine(date, time.min, tzinfo=IST) if date else None
    day_end = (day_start + timedelta(days=1)) if day_start else None

    condition, values = apply_scope("bookings", access)
    rows = bookings_q.list_bookings(
        conn,
        condition,
        values,
        farmer_id=farmer_id,
        status=status,
        day_start=day_start,
        day_end=day_end,
    )
    return [hide_job_code(access, booking) for booking in rows]


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreate,
    background: BackgroundTasks,
    access: Access = Depends(allow("bookings", "create")),
    conn: psycopg.Connection = Depends(get_db),
):
    booking, text = bookings_service.create_booking(conn, access, payload)
    text_farmer(background, booking, text)
    return hide_job_code(access, booking)


@router.patch("/bookings/{booking_id}/reschedule", response_model=BookingOut)
def reschedule_booking(
    booking_id: int,
    payload: BookingReschedule,
    background: BackgroundTasks,
    access: Access = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    booking, text = bookings_service.reschedule_booking(
        conn, access, booking_id, payload.start_at, payload.end_at
    )
    text_farmer(background, booking, text)
    return hide_job_code(access, booking)


@router.patch("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    background: BackgroundTasks,
    access: Access = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_db),
):
    booking, text = bookings_service.cancel_booking(conn, access, booking_id)
    text_farmer(background, booking, text)
    return hide_job_code(access, booking)
