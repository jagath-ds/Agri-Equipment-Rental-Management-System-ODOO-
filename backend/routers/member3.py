"""Member 3 routes wired to Member 1's auth/RBAC/audit interfaces.

The application must pass Member 1's ``get_db``, ``allow``, and ``log_action``
functions plus Member 2's repair notification hook. This router stays unmounted
until the Member 3 schema migration and notification policies are approved.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException

from backend.repositories.member3 import maintenance as maintenance_repo
from backend.schemas.member3 import (
    DieselCreate,
    BillReminder,
    JobEnd,
    JobPause,
    JobStart,
    MarkServiced,
    PaymentCreate,
    RepairComplete,
    RepairCreate,
    ToolCheckin,
    ToolCheckout,
)
from backend.services.member3 import diesel, jobs, maintenance, payments, tools
from backend.services.member3.errors import Member3Error


def _wire_value(value):
    """Keep v4 JSON timestamps in UTC and Decimal fields out of floats."""
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if value.tzinfo else value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: _wire_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_wire_value(item) for item in value]
    return value


def create_member3_router(
    *,
    connection_dependency: Callable,
    allow_dependency: Callable[[str, str], Callable],
    shared_log_action: Callable,
    repair_notification_hook: Callable,
) -> APIRouter:
    """Create routes using actual Member 1 ``allow`` and ``Access`` semantics.

    ``allow_dependency`` must be Member 1's ``core.rbac.allow`` function. It
    supplies JWT authentication and returns ``Access(user, scope)``. The
    notification hook must be Member 2's ``trigger_repair_alerts(conn, id)``.
    """
    router = APIRouter(prefix="/api", tags=["member3-operations"])

    def access_dep(module: str, action: str):
        return allow_dependency(module, action)

    def actor_id(access) -> int:
        return access.user["id"]

    def own_id(access, module: str, roles: set[str]) -> int | None:
        if access.scope == "all":
            return None
        if access.scope != "own" or access.user.get("role") not in roles:
            raise HTTPException(status_code=403, detail=f"No own-record scope for {module}")
        return actor_id(access)

    def require_all(access, module: str):
        if access.scope != "all":
            raise HTTPException(status_code=403, detail=f"All-record scope is required for {module}")

    def run(call):
        try:
            return _wire_value(call())
        except Member3Error as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    @router.get("/jobs")
    def list_jobs(conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "read"))):
        if access.user.get("role") != "operator":
            raise HTTPException(status_code=403, detail="Operator job plan is only available to operators")
        return _wire_value(jobs.get_operator_day_plan(conn, actor_id(access), datetime.now(jobs.IST).date()))

    @router.get("/jobs/{job_id}")
    def get_job(job_id: int, conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "read"))):
        scope = access.scope
        if scope == "own" and access.user.get("role") != "operator":
            raise HTTPException(status_code=403, detail="No own-job scope for this role")
        return run(lambda: jobs.get_operator_job(conn, job_id, actor_id(access), scope))

    @router.post("/jobs/{job_id}/start")
    def start_job(job_id: int, body: JobStart, conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "update"))):
        return run(lambda: jobs.start_operator_job(conn, job_id, actor_id(access), body.meter_reading, body.started_at or datetime.now(timezone.utc), audit_logger=shared_log_action))

    @router.post("/jobs/{job_id}/pause")
    def pause_job(job_id: int, body: JobPause, conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "update"))):
        return run(lambda: jobs.pause_operator_job(conn, job_id, actor_id(access), body.meter_reading, body.reason, body.paused_at or datetime.now(timezone.utc), audit_logger=shared_log_action))

    @router.post("/jobs/{job_id}/resume")
    def resume_job(job_id: int, conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "update"))):
        return run(lambda: jobs.resume_operator_job(conn, job_id, actor_id(access), None, datetime.now(timezone.utc), audit_logger=shared_log_action))

    @router.post("/jobs/{job_id}/end")
    def end_job(job_id: int, body: JobEnd, conn=Depends(connection_dependency), access=Depends(access_dep("jobs", "update"))):
        return run(lambda: jobs.complete_operator_job(conn, job_id, actor_id(access), body.meter_reading, body.actual_acres, body.photo_reference, body.confirmation_code, body.ended_at or datetime.now(timezone.utc), audit_logger=shared_log_action))

    @router.get("/diesel")
    def list_diesel(conn=Depends(connection_dependency), access=Depends(access_dep("diesel", "read"))):
        reporter_id = own_id(access, "diesel", {"operator"})
        return _wire_value(diesel.list_diesel_entries(conn, reporter_id))

    @router.post("/diesel")
    def create_diesel(body: DieselCreate, conn=Depends(connection_dependency), access=Depends(access_dep("diesel", "create"))):
        allowed_operator_id = own_id(access, "diesel", {"operator"})
        return run(lambda: diesel.create_diesel_entry(
            conn,
            machine_id=body.machine_id,
            booking_id=body.booking_id,
            litres=body.litres,
            cost=body.cost,
            recorded_at=body.recorded_at or datetime.now(timezone.utc),
            actor_id=actor_id(access),
            allowed_operator_id=allowed_operator_id,
            audit_logger=shared_log_action,
        ))

    @router.get("/machines")
    def list_machines(conn=Depends(connection_dependency), access=Depends(access_dep("machines", "read"))):
        require_all(access, "machines")
        return _wire_value(maintenance.list_machines(conn))

    @router.get("/repairs")
    def list_repairs(conn=Depends(connection_dependency), access=Depends(access_dep("repairs", "read"))):
        reporter_id = own_id(access, "repairs", {"operator"})
        return _wire_value(maintenance.list_repairs_for_scope(conn, reporter_id=reporter_id))

    @router.post("/repairs")
    def create_repair(body: RepairCreate, conn=Depends(connection_dependency), access=Depends(access_dep("repairs", "create"))):
        allowed_operator_id = own_id(access, "repairs", {"operator"})
        if body.type == "breakdown":
            if allowed_operator_id is not None and body.booking_id is None:
                raise HTTPException(status_code=403, detail="An operator must associate a breakdown with an assigned booking")
            return run(lambda: maintenance.report_machine_breakdown(
                conn, body.machine_id, body.issue, actor_id(access), body.reported_at or datetime.now(timezone.utc),
                body.booking_id, audit_logger=shared_log_action, notification_hook=repair_notification_hook,
                allowed_operator_id=allowed_operator_id, estimated_cost=body.cost,
            ))
        require_all(access, "service scheduling")
        return run(lambda: maintenance.start_machine_service(
            conn, body.machine_id, body.reported_at or datetime.now(timezone.utc), actor_id(access),
            body.issue, body.cost, audit_logger=shared_log_action,
        ))

    @router.post("/repairs/{repair_id}/done")
    def complete_repair(repair_id: int, body: RepairComplete, conn=Depends(connection_dependency), access=Depends(access_dep("repairs", "update"))):
        allowed_reporter_id = own_id(access, "repairs", {"operator"})
        record = maintenance_repo.repair_machine(conn, repair_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Repair not found")
        if allowed_reporter_id is not None and record["reported_by"] != allowed_reporter_id:
            raise HTTPException(status_code=404, detail="Repair not found")
        if body.machine_id is not None and body.machine_id != record["machine_id"]:
            raise HTTPException(status_code=422, detail="machine_id does not match repair")
        if record["type"] == "service":
            return run(lambda: maintenance.complete_machine_service(
                conn, record["machine_id"], repair_id, body.completed_at or datetime.now(timezone.utc),
                body.completion_details, body.cost, actor_id(access),
                allowed_reporter_id=allowed_reporter_id, audit_logger=shared_log_action,
            ))
        return run(lambda: maintenance.complete_machine_repair(
            conn, record["machine_id"], repair_id, body.completed_at or datetime.now(timezone.utc),
            body.completion_details, body.cost, actor_id(access),
            allowed_reporter_id=allowed_reporter_id, audit_logger=shared_log_action,
        ))

    @router.patch("/machines/{machine_id}")
    def mark_machine_serviced(machine_id: int, body: MarkServiced, conn=Depends(connection_dependency), access=Depends(access_dep("repairs", "update"))):
        require_all(access, "machine servicing")
        return run(lambda: maintenance.complete_machine_service(
            conn, machine_id, body.service_id, body.completed_at or datetime.now(timezone.utc),
            body.completion_details, body.cost, actor_id(access),
            audit_logger=shared_log_action,
        ))

    @router.get("/tools")
    def list_tools(conn=Depends(connection_dependency), access=Depends(access_dep("tools", "read"))):
        require_all(access, "tools")
        return _wire_value(tools.list_tools_counter(conn))

    @router.post("/tools/checkout")
    def checkout_tool(body: ToolCheckout, conn=Depends(connection_dependency), access=Depends(access_dep("tools", "create"))):
        if access.scope == "own":
            if access.user.get("role") != "farmer" or body.farmer_id != actor_id(access):
                raise HTTPException(status_code=403, detail="Farmers may only check out tools for themselves")
        elif access.scope != "all":
            raise HTTPException(status_code=403, detail="Tool checkout scope is not authorized")
        return run(lambda: tools.checkout_small_tool(
            conn, machine_id=body.machine_id, farmer_id=body.farmer_id, booked_days=body.days_booked,
            condition_out=body.condition_out, actor_id=actor_id(access), audit_logger=shared_log_action,
        ))

    @router.post("/tools/rentals/{rental_id}/checkin")
    def checkin_tool(rental_id: int, body: ToolCheckin, conn=Depends(connection_dependency), access=Depends(access_dep("tools", "update"))):
        allowed_farmer_id = own_id(access, "tools", {"farmer"})
        return run(lambda: tools.check_in_small_tool(
            conn, rental_id, condition_in=body.condition_in, damage_charge=body.damage_fee,
            actor_id=actor_id(access), assessed_late_days=body.assessed_late_days,
            cleared_for_rental=body.cleared_for_rental, allowed_farmer_id=allowed_farmer_id,
            audit_logger=shared_log_action,
        ))

    @router.get("/bills")
    def list_bills(conn=Depends(connection_dependency), access=Depends(access_dep("bills", "read"))):
        farmer_id = own_id(access, "bills", {"farmer"})
        items = payments.list_bills_for_scope(conn, farmer_id=farmer_id)
        total_paid = sum((row["paid_amount"] for row in items), Decimal("0"))
        total_due = sum((row["amount"] - row["paid_amount"] for row in items), Decimal("0"))
        return _wire_value({"summary": {"total_due": total_due, "total_paid": total_paid, "count": len(items)}, "items": items})

    @router.get("/bills/{bill_id}")
    def read_bill(bill_id: int, conn=Depends(connection_dependency), access=Depends(access_dep("bills", "read"))):
        own_id(access, "bills", {"farmer"})
        return run(lambda: payments.get_bill(conn, bill_id, actor_id(access), access.scope))

    @router.post("/bills/remind")
    def remind_bill(body: BillReminder, conn=Depends(connection_dependency), access=Depends(access_dep("bills", "update"))):
        require_all(access, "bill reminders")
        return run(lambda: payments.send_bill_reminder(conn, body.bill_id, actor_id(access), audit_logger=shared_log_action))

    @router.get("/payments")
    def list_payments(conn=Depends(connection_dependency), access=Depends(access_dep("payments", "read"))):
        farmer_id = own_id(access, "payments", {"farmer"})
        return _wire_value(payments.list_payments_for_scope(conn, farmer_id=farmer_id))

    @router.post("/payments")
    def create_payment(body: PaymentCreate, conn=Depends(connection_dependency), access=Depends(access_dep("payments", "create"))):
        require_all(access, "payments")
        return run(lambda: payments.record_payment(conn, body.bill_id, body.amount, body.mode, actor_id(access), audit_logger=shared_log_action))

    return router
