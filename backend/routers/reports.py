from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from core.rbac import allow_all
from database import get_db
from schemas.report import (
    Dashboard,
    FarmerDue,
    MachineReport,
    OperatorPay,
    ProfitLoss,
    ServiceDue,
    VillageDue,
)
from services import reports as reports_service
from services.csv_export import to_csv

router = APIRouter(
    prefix="/api/reports",
    tags=["reports"],
    dependencies=[Depends(allow_all("reports", "read"))],
)

Format = Annotated[Literal["json", "csv"], Query(alias="format")]


def get_period(
    period: Literal["today", "week", "season"] | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
):
    return reports_service.find_period(period, from_date, to_date)


def send(rows, schema, name, file_format):
    if file_format == "csv":
        return to_csv(rows, list(schema.model_fields), name)
    return rows


@router.get("", response_model=Dashboard)
def dashboard(period=Depends(get_period), conn=Depends(get_db)):
    return reports_service.get_dashboard(conn, period)


@router.get("/machines", response_model=list[MachineReport])
def machines(file_format: Format = "json", period=Depends(get_period), conn=Depends(get_db)):
    rows = reports_service.get_machine_report(conn, period)
    return send(rows, MachineReport, "machines", file_format)


@router.get("/operator-pay", response_model=list[OperatorPay])
def operator_pay(file_format: Format = "json", period=Depends(get_period), conn=Depends(get_db)):
    rows = reports_service.get_operator_pay(conn, period)
    return send(rows, OperatorPay, "operator-pay", file_format)


@router.get("/profit-loss", response_model=list[ProfitLoss])
def profit_loss(file_format: Format = "json", period=Depends(get_period), conn=Depends(get_db)):
    rows = [reports_service.get_profit_loss(conn, period)]
    return send(rows, ProfitLoss, "profit-loss", file_format)


@router.get("/dues/farmers", response_model=list[FarmerDue])
def dues_by_farmer(file_format: Format = "json", conn=Depends(get_db)):
    rows = reports_service.get_dues_by_farmer(conn)
    return send(rows, FarmerDue, "dues-by-farmer", file_format)


@router.get("/dues/villages", response_model=list[VillageDue])
def dues_by_village(file_format: Format = "json", conn=Depends(get_db)):
    rows = reports_service.get_dues_by_village(conn)
    return send(rows, VillageDue, "dues-by-village", file_format)


@router.get("/service-due", response_model=list[ServiceDue])
def service_due(file_format: Format = "json", conn=Depends(get_db)):
    rows = reports_service.get_service_due(conn)
    return send(rows, ServiceDue, "service-due", file_format)
