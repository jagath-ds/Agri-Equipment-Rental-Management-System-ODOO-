"""Member 3 API router factory.

The application must inject the shared database and authenticated RBAC
dependencies. This module deliberately has no permissive/default auth setup
and is not mounted by backend.main until Member 1 supplies those interfaces.
"""

from datetime import date, datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.schemas.member3 import (
    BreakdownCreate, DieselCreate, JobEnd, JobPause, JobStart, PaymentCreate,
    RepairComplete, ServiceComplete, ServiceStart, ToolCheckin, ToolCheckout,
)
from backend.services.member3 import diesel, jobs, maintenance, payments, tools
from backend.services.member3.errors import Member3Error


def create_member3_router(
    *,
    connection_dependency: Callable,
    require_permission: Callable[[str], Callable],
    authenticated_user_id: Callable[[object], int],
    billing_scope: Callable[[object], str],
    authorize_farmer_action: Callable[[object, int, str], bool],
) -> APIRouter:
    """Build routes only after the shared auth/RBAC interface is provided.

    ``require_permission`` must enforce database-backed permission and scope;
    ``authenticated_user_id`` must read identity from its authenticated result,
    never from a request body or query string. ``authorize_farmer_action``
    must enforce own-record scope or an authorized staff action for a farmer ID.
    """
    router = APIRouter(prefix="/api/v1", tags=["member3-operations"])

    def run(call):
        try:
            return call()
        except Member3Error as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    @router.get("/operators/me/day-plan")
    def day_plan(work_date: date = Query(alias="date"), conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.read"))):
        return run(lambda: {"date": work_date, "jobs": jobs.get_operator_day_plan(conn, authenticated_user_id(actor), work_date)})

    @router.get("/jobs/{job_id}")
    def get_job(job_id: int, conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.read"))):
        return run(lambda: jobs.get_operator_job(conn, job_id, authenticated_user_id(actor)))

    @router.post("/jobs/{job_id}/start")
    def start_job(job_id: int, body: JobStart, conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.update"))):
        return run(lambda: jobs.start_operator_job(conn, job_id, authenticated_user_id(actor), body.meter_reading, body.started_at or datetime.now(timezone.utc)))

    @router.post("/jobs/{job_id}/pause")
    def pause_job(job_id: int, body: JobPause, conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.update"))):
        return run(lambda: jobs.pause_operator_job(conn, job_id, authenticated_user_id(actor), body.meter_reading, body.reason, body.paused_at or datetime.now(timezone.utc)))

    @router.post("/jobs/{job_id}/resume")
    def resume_job(job_id: int, conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.update"))):
        return run(lambda: jobs.resume_operator_job(conn, job_id, authenticated_user_id(actor), None, datetime.now(timezone.utc)))

    @router.post("/jobs/{job_id}/end")
    def end_job(job_id: int, body: JobEnd, conn=Depends(connection_dependency), actor=Depends(require_permission("jobs.update"))):
        return run(lambda: jobs.complete_operator_job(conn, job_id, authenticated_user_id(actor), body.meter_reading, body.actual_acres, body.photo_reference, body.confirmation_code, body.ended_at or datetime.now(timezone.utc)))

    @router.get("/machines/{machine_id}/diesel-entries")
    def read_diesel(machine_id: int, conn=Depends(connection_dependency), actor=Depends(require_permission("diesel.read"))):
        return diesel.list_machine_diesel(conn, machine_id)

    @router.post("/machines/{machine_id}/diesel-entries")
    def write_diesel(machine_id: int, body: DieselCreate, conn=Depends(connection_dependency), actor=Depends(require_permission("diesel.create"))):
        if body.machine_id != machine_id:
            raise HTTPException(status_code=422, detail="machine_id in path and body must match")
        return run(lambda: diesel.create_diesel_entry(conn, machine_id=machine_id, booking_id=body.booking_id, litres=body.litres, cost=body.cost, recorded_at=body.recorded_at, actor_id=authenticated_user_id(actor)))

    @router.get("/machines")
    def read_machines(conn=Depends(connection_dependency), actor=Depends(require_permission("machines.read"))):
        return maintenance.list_machines(conn)

    @router.get("/repairs")
    def read_repairs(conn=Depends(connection_dependency), actor=Depends(require_permission("repairs.read"))):
        return maintenance.list_repairs(conn)

    @router.post("/machines/{machine_id}/breakdowns")
    def report_breakdown(machine_id: int, body: BreakdownCreate, conn=Depends(connection_dependency), actor=Depends(require_permission("repairs.create"))):
        if body.machine_id != machine_id:
            raise HTTPException(status_code=422, detail="machine_id in path and body must match")
        return run(lambda: maintenance.report_machine_breakdown(conn, machine_id, body.issue, authenticated_user_id(actor), body.reported_at, body.booking_id))

    @router.post("/machines/{machine_id}/repairs/{repair_id}/complete")
    def complete_repair(machine_id: int, repair_id: int, body: RepairComplete, conn=Depends(connection_dependency), actor=Depends(require_permission("repairs.update"))):
        if body.machine_id != machine_id:
            raise HTTPException(status_code=422, detail="machine_id in path and body must match")
        return run(lambda: maintenance.complete_machine_repair(conn, machine_id, repair_id, body.completed_at or datetime.now(timezone.utc), body.completion_details, body.cost, authenticated_user_id(actor)))

    @router.post("/machines/{machine_id}/services/start")
    def start_service(machine_id: int, body: ServiceStart, conn=Depends(connection_dependency), actor=Depends(require_permission("repairs.create"))):
        return run(lambda: maintenance.start_machine_service(conn, machine_id, body.started_at or datetime.now(timezone.utc), authenticated_user_id(actor)))

    @router.post("/machines/{machine_id}/services/{service_id}/complete")
    def complete_service(machine_id: int, service_id: int, body: ServiceComplete, conn=Depends(connection_dependency), actor=Depends(require_permission("repairs.update"))):
        return run(lambda: maintenance.complete_machine_service(conn, machine_id, service_id, body.completed_at or datetime.now(timezone.utc), body.details, body.cost, authenticated_user_id(actor)))

    @router.get("/tools")
    def read_tools(conn=Depends(connection_dependency), actor=Depends(require_permission("tools.read"))):
        return tools.list_tools_counter(conn)

    @router.post("/tools/{tool_id}/checkouts")
    def checkout_tool(tool_id: int, body: ToolCheckout, conn=Depends(connection_dependency), actor=Depends(require_permission("tools.create"))):
        if body.machine_id != tool_id:
            raise HTTPException(status_code=422, detail="machine_id in path and body must match")
        if not authorize_farmer_action(actor, body.farmer_id, "tools.create"):
            raise HTTPException(status_code=403, detail="Not authorized to check out a tool for this farmer")
        return run(lambda: tools.checkout_small_tool(conn, machine_id=tool_id, farmer_id=body.farmer_id, booked_days=body.days_booked, condition_out=body.condition_out, actor_id=authenticated_user_id(actor)))

    @router.post("/tool-rentals/{rental_id}/check-in")
    def checkin_tool(rental_id: int, body: ToolCheckin, conn=Depends(connection_dependency), actor=Depends(require_permission("tools.update"))):
        return run(lambda: tools.check_in_small_tool(conn, rental_id, condition_in=body.condition_in, damage_charge=body.damage_fee, actor_id=authenticated_user_id(actor), assessed_late_days=body.assessed_late_days, cleared_for_rental=body.cleared_for_rental))

    @router.get("/bills")
    def read_bills(conn=Depends(connection_dependency), actor=Depends(require_permission("bills.read"))):
        user_id = authenticated_user_id(actor)
        scope = billing_scope(actor)
        if scope == "all":
            return payments.list_authorized_bills(conn)
        if scope == "own":
            return payments.list_farmer_bills(conn, user_id)
        raise HTTPException(status_code=403, detail="Billing scope is not authorized")

    @router.get("/bills/{bill_id}")
    def read_bill(bill_id: int, conn=Depends(connection_dependency), actor=Depends(require_permission("bills.read"))):
        return run(lambda: payments.get_bill(conn, bill_id, authenticated_user_id(actor), billing_scope(actor)))

    @router.get("/payments")
    def read_payments(conn=Depends(connection_dependency), actor=Depends(require_permission("payments.read"))):
        if billing_scope(actor) != "all":
            raise HTTPException(status_code=403, detail="Payment history requires all-record billing scope")
        return payments.list_payments(conn)

    @router.post("/payments")
    def create_payment(body: PaymentCreate, conn=Depends(connection_dependency), actor=Depends(require_permission("payments.create"))):
        return run(lambda: payments.record_payment(conn, body.bill_id, body.amount, body.mode, authenticated_user_id(actor)))

    return router
