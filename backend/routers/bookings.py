import random
from datetime import date, datetime, time, timedelta

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from queries import bookings_q
from schemas.booking import (
    AvailabilityResponse,
    BookingCreate,
    BookingOut,
    BookingReschedule,
    MachineScheduleOut,
    ScheduleBoardResponse,
)
from services.auth_stub import AccessContext, allow, get_conn, log_audit
from services.notifications import create_notification_and_sms
from services.scheduling import (
    IST,
    ensure_ist,
    find_available_slots,
    find_candidate_resources,
    find_next_free_slot,
    lock_and_verify_resources,
)

router = APIRouter(prefix="/api", tags=["bookings"])


@router.get("/availability", response_model=AvailabilityResponse)
def get_availability(
    machine_type_id: int = Query(...),
    field_id: int = Query(...),
    date: date = Query(...),
    duration_hours: int = Query(default=2, ge=1, le=12),
    access: AccessContext = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    field = bookings_q.get_field_by_id(conn, field_id)
    if not field or (access.scope == "own" and field["farmer_id"] != access.user["id"]):
        raise HTTPException(status_code=404, detail="Field not found")

    slots = find_available_slots(conn, machine_type_id, field_id, date, duration_hours)
    return {"slots": slots}


@router.get("/bookings/schedule-board", response_model=ScheduleBoardResponse)
def get_schedule_board(
    date: date = Query(...),
    access: AccessContext = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    day_start = datetime.combine(date, time.min, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    machines = bookings_q.list_schedule_machines(conn)
    owner_only = access.user["id"] if access.scope == "own" else None
    bookings = bookings_q.list_schedule_day_bookings(conn, day_start, day_end, farmer_id=owner_only)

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
    access: AccessContext = Depends(allow("bookings", "read")),
    conn: psycopg.Connection = Depends(get_conn),
):
    target_farmer = access.user["id"] if access.scope == "own" else farmer_id
    day_start = datetime.combine(date, time.min, tzinfo=IST) if date else None
    day_end = (day_start + timedelta(days=1)) if day_start else None

    return bookings_q.list_bookings(
        conn,
        farmer_id=target_farmer,
        status=status,
        day_start=day_start,
        day_end=day_end,
    )


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(
    payload: BookingCreate,
    access: AccessContext = Depends(allow("bookings", "create")),
    conn: psycopg.Connection = Depends(get_conn),
):
    start_at = ensure_ist(payload.start_at)
    end_at = ensure_ist(payload.end_at)
    if end_at <= start_at:
        raise HTTPException(status_code=400, detail="end_at must be after start_at")

    target_farmer_id = access.user["id"] if access.scope == "own" else payload.farmer_id

    with conn.transaction():
        farmer = bookings_q.get_active_farmer(conn, target_farmer_id)
        if not farmer:
            raise HTTPException(status_code=404, detail="Farmer not found")

        field = bookings_q.get_field_by_id(conn, payload.field_id)
        if not field or field["farmer_id"] != target_farmer_id:
            raise HTTPException(status_code=404, detail="Field not found for farmer")

        m_type = bookings_q.get_machine_type(conn, payload.machine_type_id)
        if not m_type or m_type["is_small_tool"]:
            raise HTTPException(status_code=400, detail="Invalid machine type for slot booking")

        duration_hours = max(1, int((end_at - start_at).total_seconds() // 3600))
        candidate = find_candidate_resources(conn, payload.machine_type_id, field["village_id"], start_at, end_at)
        if candidate is None or not lock_and_verify_resources(
            conn,
            candidate[0],
            candidate[1],
            candidate[2],
            field["village_id"],
            start_at,
            end_at,
        ):
            next_slot = find_next_free_slot(conn, payload.machine_type_id, field["id"], start_at, duration_hours)
            raise HTTPException(
                status_code=409,
                detail={"message": "Slot already taken", "next_free_slot": next_slot},
            )

        machine_id, tractor_id, operator_id = candidate
        day_start = datetime.combine(start_at.date(), time.min, tzinfo=IST)
        day_end = day_start + timedelta(days=1)
        queue_no = bookings_q.get_next_queue_no(conn, day_start, day_end)
        job_code = f"{random.randint(1000, 9999)}"

        booking = bookings_q.insert_booking(
            conn,
            farmer_id=target_farmer_id,
            field_id=field["id"],
            machine_type_id=m_type["id"],
            machine_id=machine_id,
            tractor_id=tractor_id,
            operator_id=operator_id,
            crop=payload.crop,
            start_at=start_at,
            end_at=end_at,
            rate=m_type["rate"],
            job_code=job_code,
            queue_no=queue_no,
            created_by=access.user["id"],
        )

        if payload.callback_id is not None:
            bookings_q.close_callback_with_booking(conn, payload.callback_id, booking["id"])

        text_hi = f"बुकिंग पक्की! क्यू #{queue_no}, कोड {job_code} ({start_at.strftime('%d-%m %H:%M')})"
        text_en = (
            f"Booking confirmed! Queue #{queue_no}, Job Code {job_code} on "
            f"{start_at.strftime('%d-%m %H:%M')}."
        )
        create_notification_and_sms(
            conn,
            user_id=farmer["id"],
            phone=farmer["phone"],
            notif_type="confirm",
            text_hi=text_hi,
            text_en=text_en,
            booking_id=booking["id"],
        )

        log_audit(
            conn,
            user_id=access.user["id"],
            module="bookings",
            record_id=booking["id"],
            action="create",
            details={"machine_id": machine_id, "tractor_id": tractor_id, "queue_no": queue_no},
        )
    return booking


@router.patch("/bookings/{booking_id}/reschedule", response_model=BookingOut)
def reschedule_booking(
    booking_id: int,
    payload: BookingReschedule,
    access: AccessContext = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_conn),
):
    owner_only = access.user["id"] if access.scope == "own" else None

    with conn.transaction():
        existing = bookings_q.get_booking_detail(conn, booking_id, owner_farmer_id=owner_only)
        if not existing:
            raise HTTPException(status_code=404, detail="Booking not found")
        if existing["status"] != "booked":
            raise HTTPException(status_code=400, detail="Only upcoming booked jobs can be rescheduled")

        new_start = ensure_ist(payload.start_at)
        new_end = ensure_ist(payload.end_at)
        if new_end <= new_start:
            raise HTTPException(status_code=400, detail="end_at must be after start_at")

        duration_hours = max(1, int((new_end - new_start).total_seconds() // 3600))
        candidate = find_candidate_resources(
            conn,
            existing["machine_type_id"],
            existing["village_id"],
            new_start,
            new_end,
            exclude_booking_id=booking_id,
        )
        if candidate is None or not lock_and_verify_resources(
            conn,
            candidate[0],
            candidate[1],
            candidate[2],
            existing["village_id"],
            new_start,
            new_end,
            exclude_booking_id=booking_id,
        ):
            next_slot = find_next_free_slot(
                conn, existing["machine_type_id"], existing["field_id"], new_start, duration_hours
            )
            raise HTTPException(
                status_code=409,
                detail={"message": "Slot already taken", "next_free_slot": next_slot},
            )

        updated = bookings_q.update_booking_schedule(
            conn,
            booking_id,
            candidate[0],
            candidate[1],
            candidate[2],
            new_start,
            new_end,
        )

        text_hi = f"बुकिंग #{booking_id} का नया समय: {new_start.strftime('%d-%m %H:%M')}।"
        text_en = f"Booking #{booking_id} rescheduled to {new_start.strftime('%d-%m %H:%M')}."
        create_notification_and_sms(
            conn,
            user_id=existing["farmer_id"],
            phone=existing["farmer_phone"],
            notif_type="confirm",
            text_hi=text_hi,
            text_en=text_en,
            booking_id=booking_id,
        )

        log_audit(
            conn,
            user_id=access.user["id"],
            module="bookings",
            record_id=booking_id,
            action="update",
            details={"rescheduled_to": new_start.isoformat()},
        )
    return updated


@router.patch("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    access: AccessContext = Depends(allow("bookings", "update")),
    conn: psycopg.Connection = Depends(get_conn),
):
    owner_only = access.user["id"] if access.scope == "own" else None

    with conn.transaction():
        existing = bookings_q.get_booking_detail(conn, booking_id, owner_farmer_id=owner_only)
        if not existing:
            raise HTTPException(status_code=404, detail="Booking not found")
        if existing["status"] in ("done", "cancelled"):
            raise HTTPException(status_code=400, detail=f"Cannot cancel booking with status '{existing['status']}'")

        cancelled = bookings_q.cancel_booking(conn, booking_id)

        text_hi = f"बुकिंग #{booking_id} रद्द कर दी गई है।"
        text_en = f"Booking #{booking_id} has been cancelled."
        create_notification_and_sms(
            conn,
            user_id=existing["farmer_id"],
            phone=existing["farmer_phone"],
            notif_type="confirm",
            text_hi=text_hi,
            text_en=text_en,
            booking_id=booking_id,
        )

        log_audit(
            conn,
            user_id=access.user["id"],
            module="bookings",
            record_id=booking_id,
            action="update",
            details={"status": "cancelled"},
        )
    return cancelled