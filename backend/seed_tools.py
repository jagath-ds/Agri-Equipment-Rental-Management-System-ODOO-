from calendar import monthrange
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from config import IST

DIESEL_PRICE = Decimal("92")
DIESEL_PER_HOUR = {"tractor": Decimal("4"), "harvester": Decimal("10")}


def rupees(amount):
    return amount.quantize(Decimal("0.01"), ROUND_HALF_UP)


def first_name(name):
    return name.split()[0]


def at(days_ago, hour):
    day = datetime.now(IST).date() - timedelta(days=days_ago)
    return datetime.combine(day, time(hour), IST)


def add_months(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))
