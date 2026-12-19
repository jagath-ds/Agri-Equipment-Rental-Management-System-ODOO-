from datetime import date, datetime
from typing import NamedTuple

from config import IST
from core.errors import BadRequest
from queries import reports as reports_q
from services.master_data import list_machines

WORKING_HOURS_PER_DAY = 10
IDLE_BELOW_PERCENT = 10

TRUE_PL_NOTE = (
    "Cash view counts the full EMI. True profit counts only the interest, "
    "because the rest of an EMI pays back the loan."
)


class Period(NamedTuple):
    from_date: date
    to_date: date


def season_start(today):
    if 6 <= today.month <= 10:
        return date(today.year, 6, 1)
    return date(today.year if today.month >= 11 else today.year - 1, 11, 1)


def find_period(name, from_date, to_date):
    today = datetime.now(IST).date()
    named_starts = {
        "today": today,
        "week": date.fromordinal(today.toordinal() - today.weekday()),
        "season": season_start(today),
    }
    if name:
        return Period(named_starts[name], today)

    period = Period(from_date or today.replace(day=1), min(to_date or today, today))
    if period.from_date > period.to_date:
        raise BadRequest("from_date must not be in the future or after to_date.")
    return period


def add_profit(machine, days):
    cost = machine["diesel"] + machine["repairs"] + machine["op_pay"] + machine["emis"]
    available_hours = WORKING_HOURS_PER_DAY * (days - machine["repair_days"])
    utilization = round(100 * machine["hours"] / available_hours, 1) if available_hours > 0 else 0
    return {
        **machine,
        "cost": cost,
        "profit": machine["income"] - cost,
        "utilization": utilization,
        "idle": machine["hours"] == 0 or utilization < IDLE_BELOW_PERCENT,
    }


def get_machine_report(conn, period):
    days = (period.to_date - period.from_date).days + 1
    return [add_profit(machine, days) for machine in reports_q.machine_report(conn, period)]


def get_operator_pay(conn, period):
    return reports_q.operator_pay(conn, period)


def build_profit_loss(totals, operator_rows):
    operator_pay = sum(row["pay"] for row in operator_rows)
    running_cost = totals["diesel"] + totals["repairs"] + operator_pay
    total_cost = running_cost + totals["emis_paid"]
    return {
        "view": "Cash view",
        **totals,
        "operator_pay": operator_pay,
        "total_cost": total_cost,
        "profit": totals["income"] - total_cost,
        "true_profit": totals["income"] - running_cost - totals["interest_paid"],
        "true_pl_note": TRUE_PL_NOTE,
    }


def get_profit_loss(conn, period):
    return build_profit_loss(reports_q.totals(conn, period), get_operator_pay(conn, period))


def get_dues_by_farmer(conn):
    return reports_q.dues_by_farmer(conn)


def get_dues_by_village(conn):
    return reports_q.dues_by_village(conn)


def get_service_due(conn):
    return [
        {**machine, "blocked": machine["engine_hours"] >= machine["service_due_at_hours"]}
        for machine in list_machines(conn)
        if machine["service_warning"]
    ]


def get_dashboard(conn, period):
    operator_rows = get_operator_pay(conn, period)
    dues = reports_q.dues_by_bill(conn)
    return {
        **period._asdict(),
        "pnl": build_profit_loss(reports_q.totals(conn, period), operator_rows),
        "total_dues": sum(bill["due_amount"] for bill in dues),
        "per_machine": get_machine_report(conn, period),
        "dues": dues,
        "operator_pay": operator_rows,
        "tools_summary": reports_q.tools_summary(conn, period),
    }
