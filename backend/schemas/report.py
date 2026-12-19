from datetime import date, datetime

from pydantic import BaseModel

from schemas.common import Number
from schemas.master_data import MachineOut


class MachineReport(BaseModel):
    code: str
    name: str
    income: Number
    collected: Number
    diesel: Number
    repairs: Number
    op_pay: Number
    emis: Number
    cost: Number
    profit: Number
    hours: Number
    repair_days: int
    utilization: Number
    idle: bool


class OperatorPay(BaseModel):
    id: int
    name: str
    hours: Number
    hourly_wage: Number
    pay: Number


class ProfitLoss(BaseModel):
    view: str
    income: Number
    collected: Number
    diesel: Number
    repairs: Number
    operator_pay: Number
    emis_paid: Number
    interest_paid: Number
    subsidies_received: Number = 0
    total_cost: Number
    profit: Number
    true_profit: Number
    true_pl_note: str


class BillDue(BaseModel):
    bill_id: int
    farmer_name: str
    village: str
    due_amount: Number
    created_at: datetime


class FarmerDue(BaseModel):
    farmer_id: int
    farmer_name: str
    phone: str
    village: str
    unpaid_bills: int
    due_amount: Number
    oldest_bill_at: datetime


class VillageDue(BaseModel):
    village: str
    farmers: int
    unpaid_bills: int
    due_amount: Number
    oldest_bill_at: datetime


class ServiceDue(MachineOut):
    blocked: bool


class ToolsSummary(BaseModel):
    deposits_held: Number
    late_returns: int
    damage_collected: Number


class Dashboard(BaseModel):
    from_date: date
    to_date: date
    pnl: ProfitLoss
    total_dues: Number
    per_machine: list[MachineReport]
    dues: list[BillDue]
    operator_pay: list[OperatorPay]
    tools_summary: ToolsSummary
