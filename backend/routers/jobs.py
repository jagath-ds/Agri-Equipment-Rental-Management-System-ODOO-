from fastapi import APIRouter, BackgroundTasks, Body, Depends

from core.rbac import allow, own_id
from database import get_db
from schemas.job import JobEnd, JobPause, JobResume, JobStart
from services import jobs as jobs_service
from services.sms import send_all

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("")
def list_jobs(conn=Depends(get_db), access=Depends(allow("jobs", "read"))):
    return jobs_service.list_todays_jobs(conn, own_id("jobs", access))


@router.get("/{booking_id}")
def get_job(booking_id: int, conn=Depends(get_db), access=Depends(allow("jobs", "read"))):
    return jobs_service.get_job(conn, booking_id, own_id("jobs", access))


@router.post("/{booking_id}/start")
def start_job(
    booking_id: int,
    data: JobStart,
    conn=Depends(get_db),
    access=Depends(allow("jobs", "update")),
):
    return jobs_service.start_operator_job(conn, access.user, booking_id, data.meter_reading)


@router.post("/{booking_id}/pause")
def pause_job(
    booking_id: int,
    data: JobPause,
    background: BackgroundTasks,
    conn=Depends(get_db),
    access=Depends(allow("jobs", "update")),
):
    result, messages = jobs_service.pause_operator_job(conn, access.user, booking_id, data)
    background.add_task(send_all, messages)
    return result


@router.post("/{booking_id}/resume")
def resume_job(
    booking_id: int,
    data: JobResume | None = None,
    conn=Depends(get_db),
    access=Depends(allow("jobs", "update")),
):
    meter = data.meter_reading if data else None
    return jobs_service.resume_operator_job(conn, access.user, booking_id, meter)


@router.post("/{booking_id}/photo")
def add_photo(
    booking_id: int,
    photo: bytes = Body(media_type="image/jpeg"),
    conn=Depends(get_db),
    access=Depends(allow("jobs", "update")),
):
    return jobs_service.add_job_photo(conn, access.user, booking_id, photo)


@router.post("/{booking_id}/end")
def end_job(
    booking_id: int,
    data: JobEnd,
    background: BackgroundTasks,
    conn=Depends(get_db),
    access=Depends(allow("jobs", "update")),
):
    result, messages = jobs_service.complete_operator_job(conn, access.user, booking_id, data)
    background.add_task(send_all, messages)
    return result
