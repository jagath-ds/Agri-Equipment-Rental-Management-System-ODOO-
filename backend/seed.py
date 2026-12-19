from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

import seed_data as data
from config import IST
from core.rbac import MODULES
from core.security import hash_password
from database import create_tables, pool
from queries.common import insert_many, insert_row
from queries.seed import drop_all_tables
from rules.tool_rentals import V4_TOOL_PRICING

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


def permission_row(role_id, module, letters, scope):
    return {
        "role_id": role_id, "module": module,
        "can_create": "c" in letters, "can_read": "r" in letters,
        "can_update": "u" in letters, "can_delete": "d" in letters,
        "scope": scope,
    }


def seed_roles(conn):
    role_ids = dict(zip(data.ROLES, insert_many(conn, "roles", [{"name": r} for r in data.ROLES])))
    rows = []
    for module in MODULES:
        admin_letters = "cru" if module == "logs" else "crud"
        owner_letters = "cru" if module in data.OWNER_CAN_EDIT else "r"
        rows.append(permission_row(role_ids["admin"], module, admin_letters, "all"))
        rows.append(permission_row(role_ids["owner"], module, owner_letters, "all"))
    for role, modules in data.PERMISSIONS.items():
        for module, (letters, scope) in modules.items():
            rows.append(permission_row(role_ids[role], module, letters, scope))
    insert_many(conn, "permissions", rows)
    return role_ids


def seed_villages(conn):
    rows = [
        {"name": name, "district": district, "bigha_to_acre": Decimal(ratio)}
        for name, district, ratio in data.VILLAGES
    ]
    return dict(zip([row["name"] for row in rows], insert_many(conn, "villages", rows)))


def seed_users(conn, role_ids, village_ids):
    password_hash = hash_password(data.PASSWORD)

    def user(role, name, name_hi, phone, village, wage=None, discount=0):
        return {
            "name": name, "name_hi": name_hi, "phone": phone,
            "password_hash": password_hash, "role_id": role_ids[role],
            "village_id": village_ids[village], "hourly_wage": wage,
            "group_discount_pct": discount,
            "on_leave": first_name(name) == data.ON_LEAVE,
            "preferred_lang": "hi" if role in ("operator", "farmer") else "en",
        }

    rows = [user(*person) for person in data.OFFICE]
    rows += [
        user("operator", name, name_hi, phone, village, wage=wage)
        for name, name_hi, phone, village, wage in data.OPERATORS
    ]
    rows += [
        user("farmer", name, name_hi, phone, village, discount=discount)
        for name, name_hi, phone, village, discount, _ in data.FARMERS
    ]
    ids = insert_many(conn, "users", rows)
    return {first_name(row["name"]): user_id for row, user_id in zip(rows, ids)}


def seed_fields(conn, user_ids, village_ids):
    rows = [
        {
            "farmer_id": user_ids[first_name(name)], "village_id": village_ids[village],
            "name": field_name, "acres": Decimal(acres),
        }
        for name, _, _, village, _, fields in data.FARMERS
        for field_name, acres in fields
    ]
    main_fields = {}
    for row, field_id in zip(rows, insert_many(conn, "fields", rows)):
        main_fields.setdefault(row["farmer_id"], {"id": field_id, "acres": row["acres"]})
    return main_fields


def seed_machine_types(conn):
    rows = [
        {
            "name": name, "unit": unit, "rate": Decimal(rate), "needs_tractor": needs_tractor,
            "service_interval_hours": interval, "is_small_tool": is_small_tool,
        }
        for name, unit, rate, needs_tractor, interval, is_small_tool in data.MACHINE_TYPES
    ]
    ids = insert_many(conn, "machine_types", rows)
    return {row["name"]: {**row, "id": type_id} for row, type_id in zip(rows, ids)}


def read_meters():
    hours = {code: Decimal(start) for code, _, start, _ in data.FLEET}
    start_meters = []
    for _, _, _, machine, tractor, _, _, minutes, _, _ in data.JOBS:
        start_meters.append(hours[machine])
        for code in filter(None, (machine, tractor)):
            hours[code] += Decimal(minutes) / 60
    return start_meters, hours


def seed_machines(conn, types, engine_hours):
    rows = [
        {
            "type_id": types[type_name]["id"], "code": code,
            "status": "in_repair"
            if code == data.IN_REPAIR or engine_hours[code] >= Decimal(due)
            else "available",
            "engine_hours": engine_hours[code], "service_due_at_hours": Decimal(due),
        }
        for code, type_name, _, due in data.FLEET
    ]
    rows += [
        {
            "type_id": types[type_name]["id"], "code": code,
            "status": "busy" if code == data.LATE_TOOL[0] else "available",
            "engine_hours": Decimal("0"), "service_due_at_hours": None,
        }
        for code, type_name in data.SMALL_TOOLS
    ]
    return dict(zip([row["code"] for row in rows], insert_many(conn, "machines", rows)))


def seed_jobs(conn, user_ids, main_fields, types, machine_ids, start_meters):
    type_of = {code: types[type_name] for code, type_name, _, _ in data.FLEET}
    discount_of = {first_name(farmer[0]): farmer[4] for farmer in data.FARMERS}
    bookings, logs, diesel, bills, bill_payments = [], [], [], [], []

    for number, (job, start_meter) in enumerate(zip(data.JOBS, start_meters)):
        (days_ago, hour, farmer, machine, tractor, operator,
         crop, minutes, stuck_minutes, paid_parts) = job
        machine_type = type_of[machine]
        field = main_fields[user_ids[farmer]]
        started_at = at(days_ago, hour)
        ended_at = started_at + timedelta(minutes=minutes)
        hours = Decimal(minutes) / 60

        bookings.append({
            "farmer_id": user_ids[farmer], "field_id": field["id"],
            "machine_type_id": machine_type["id"], "machine_id": machine_ids[machine],
            "tractor_id": machine_ids.get(tractor), "operator_id": user_ids[operator],
            "crop": crop, "start_at": started_at, "end_at": ended_at,
            "rate": machine_type["rate"], "group_discount_pct": discount_of[farmer],
            "status": "done",
            "job_code": f"{(number * 1373 + 4821) % 10000:04d}", "queue_no": 1,
            "created_by": user_ids[farmer if number % 2 else "Pooja"],
            "created_at": started_at - timedelta(days=2),
        })
        logs.append({
            "started_at": started_at, "start_meter": start_meter,
            "ended_at": ended_at, "end_meter": start_meter + hours,
            "acres_covered": field["acres"], "stuck_minutes": stuck_minutes,
            "stuck_seconds": stuck_minutes * 60,
            "billable_hours": rupees(hours - Decimal(stuck_minutes) / 60),
            "last_event_at": ended_at, "last_meter_reading": start_meter + hours,
            "created_at": started_at,
        })

        engine = "harvester" if machine.startswith("CH") else "tractor"
        litres = rupees(hours * DIESEL_PER_HOUR[engine])
        diesel.append({
            "machine_id": machine_ids[tractor or machine], "litres": litres,
            "cost": rupees(litres * DIESEL_PRICE), "added_by": user_ids[operator],
            "created_at": started_at,
        })

        by_hour = machine_type["unit"] == "hour"
        qty = rupees(hours - Decimal(stuck_minutes) / 60) if by_hour else field["acres"]
        full_price = qty * machine_type["rate"]
        discount = rupees(full_price * discount_of[farmer] / 100)
        amount = rupees(full_price) - discount
        payments = [
            {
                "amount": rupees(amount * Decimal(part)), "mode": mode,
                "received_by": user_ids["Pooja"],
                "created_at": ended_at + timedelta(days=days_later, hours=1),
            }
            for days_later, part, mode in paid_parts
        ]
        paid = sum((payment["amount"] for payment in payments), Decimal("0"))
        bills.append({
            "farmer_id": user_ids[farmer],
            "description": f"{machine_type['name']} ({machine})",
            "qty": qty, "unit": machine_type["unit"], "rate": machine_type["rate"],
            "discount": discount, "amount": amount, "paid_amount": paid,
            "status": "paid" if paid >= amount else "partly_paid" if paid else "unpaid",
            "created_at": ended_at,
        })
        bill_payments.append(payments)

    booking_ids = insert_many(conn, "bookings", bookings)
    for rows in (logs, diesel, bills):
        for booking_id, row in zip(booking_ids, rows):
            row["booking_id"] = booking_id
    insert_many(conn, "job_logs", logs)
    insert_many(conn, "diesel_entries", diesel)
    bill_ids = insert_many(conn, "bills", bills)
    insert_many(conn, "payments", [
        {"bill_id": bill_id, **payment}
        for bill_id, payments in zip(bill_ids, bill_payments)
        for payment in payments
    ])


def seed_today(conn, user_ids, main_fields, types, machine_ids):
    hour, farmer, machine, tractor, operator, crop, job_code = data.TODAYS_JOB
    type_of = {code: types[type_name] for code, type_name, _, _ in data.FLEET}
    start_at = at(0, hour)
    insert_row(conn, "bookings", {
        "farmer_id": user_ids[farmer], "field_id": main_fields[user_ids[farmer]]["id"],
        "machine_type_id": type_of[machine]["id"], "machine_id": machine_ids[machine],
        "tractor_id": machine_ids[tractor], "operator_id": user_ids[operator], "crop": crop,
        "start_at": start_at, "end_at": start_at + timedelta(hours=2),
        "rate": type_of[machine]["rate"], "job_code": job_code, "queue_no": 1,
        "created_by": user_ids[farmer], "created_at": start_at - timedelta(days=2),
    })

    tool, farmer, days, condition = data.LATE_TOOL
    due_at = datetime.now(IST) - timedelta(days=2, hours=6)
    insert_row(conn, "tool_rentals", {
        "machine_id": machine_ids[tool], "farmer_id": user_ids[farmer],
        "out_at": due_at - timedelta(days=days), "due_at": due_at, "condition_out": condition,
        "booked_days": days, "rental_rate": types["Sprayer"]["rate"],
        "late_fee_rate": V4_TOOL_PRICING.late_fee_per_day, "deposit": V4_TOOL_PRICING.deposit,
    })


def seed_repairs(conn, user_ids, machine_ids):
    insert_many(conn, "repairs", [
        {
            "machine_id": machine_ids[machine], "type": kind, "issue": issue,
            "cost": Decimal(cost), "status": status, "reported_by": user_ids[reporter],
            "created_at": at(days_ago, 10),
            "completed_at": at(days_ago, 16) if status == "done" else None,
        }
        for days_ago, machine, kind, issue, cost, status, reporter in data.REPAIRS
    ])


def seed_finances(conn, machine_ids):
    today = datetime.now(IST).date()
    rows = []
    for machine, title, amount, interest, due_in_days in data.LOANS:
        next_due = today + timedelta(days=due_in_days)
        for month in range(-3, 2):
            due_date = add_months(next_due, month)
            is_paid = month < 0
            rows.append({
                "type": "loan_emi", "machine_id": machine_ids[machine],
                "title": f"{title} ({due_date:%b %Y})", "amount": Decimal(amount),
                "due_date": due_date, "status": "paid" if is_paid else "pending",
                "interest_part": Decimal(interest - 100 * (month + 3)),
                "paid_at": datetime.combine(due_date, time(12), IST) if is_paid else None,
            })
    machine, title, amount, due_in_days = data.SUBSIDY
    rows.append({
        "type": "subsidy", "machine_id": machine_ids[machine], "title": title,
        "amount": Decimal(amount), "due_date": today + timedelta(days=due_in_days),
        "status": "pending", "interest_part": None, "paid_at": None,
    })
    insert_many(conn, "finances", rows)


def fill(conn):
    with conn.transaction():
        drop_all_tables(conn)
        create_tables(conn)
        role_ids = seed_roles(conn)
        village_ids = seed_villages(conn)
        user_ids = seed_users(conn, role_ids, village_ids)
        main_fields = seed_fields(conn, user_ids, village_ids)
        types = seed_machine_types(conn)
        start_meters, engine_hours = read_meters()
        machine_ids = seed_machines(conn, types, engine_hours)
        seed_jobs(conn, user_ids, main_fields, types, machine_ids, start_meters)
        seed_today(conn, user_ids, main_fields, types, machine_ids)
        seed_repairs(conn, user_ids, machine_ids)
        seed_finances(conn, machine_ids)


def print_logins():
    logins = defaultdict(list)
    for role, name, _, phone, _ in data.OFFICE:
        logins[role].append((name, phone))
    for name, _, phone, *_ in data.OPERATORS:
        logins["operator"].append((name, phone))
    for name, _, phone, *_ in data.FARMERS:
        logins["farmer"].append((name, phone))
    print(f"\nDatabase filled. Password for everyone: {data.PASSWORD}\n")
    for role in data.ROLES:
        for name, phone in logins[role]:
            print(f"  {role:<10}{phone}  {name}")


if __name__ == "__main__":
    with pool:
        with pool.connection() as conn:
            fill(conn)
    print_logins()
