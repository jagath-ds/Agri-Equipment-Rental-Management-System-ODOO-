from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from decimal import Decimal
from math import ceil
from random import Random

from psycopg.types.json import Jsonb

import seed_data as base
import seed_history_data as data
from config import IST
from core.audit import to_json
from queries import seed as seed_q
from queries.common import insert_many
from rules.tool_rentals import V4_TOOL_PRICING
from seed_tools import DIESEL_PER_HOUR, DIESEL_PRICE, add_months, at, first_name, rupees
from services.reports import season_start
from services.sms_commands import reply_to
from services.tools import describe_charges


class History:
    def __init__(self, conn):
        self.conn = conn
        self.random = Random(data.RANDOM_SEED)
        self.now = datetime.now(IST)
        self.today = self.now.date()
        self.messages = []
        self.audit = []

        seed_q.make_base_rows_older(conn, data.DAYS_OF_HISTORY + 40)
        self.types = {row["name"]: row for row in seed_q.list_machine_types(conn)}
        self.machines = {row["code"]: row for row in seed_q.list_machines(conn)}
        self.villages = {row["name"]: row["id"] for row in seed_q.list_villages(conn)}
        self.office_ids = {
            first_name(row["name"]): row["id"]
            for row in seed_q.list_people(conn, ["staff", "owner"])
        }
        self.operators = {
            first_name(row["name"]): row for row in seed_q.list_people(conn, ["operator"])
        }
        self.farmers = []

        base_days = seed_q.list_used_days(conn, self.today)
        self.jobs_on = Counter(row["days_ago"] for row in base_days)
        self.taken = read_taken_days(base_days)
        self.hours_left = count_hours_left(self.machines)
        idle_since = min(season_start(self.today), self.today - timedelta(days=30))
        self.idle_days = (self.today - idle_since).days

    def staff(self):
        return self.random.choice([self.office_ids["Pooja"], self.office_ids["Neha"]])

    def pick_weighted(self, weights):
        return self.random.choices(list(weights), list(weights.values()))[0]

    def log(self, when, user_id, module, record_id, action, details):
        self.audit.append({
            "user_id": user_id, "module": module, "record_id": record_id, "action": action,
            "details": Jsonb(details, dumps=to_json), "created_at": when,
        })

    def tell(self, sent_at, user_id, kind, booking_id, farmer=None, response=None, **values):
        text_hi, text_en = (text.format(**values) for text in data.TEXTS[kind])
        sms_en = data.RAIN_SMS_EN.format(**values) if kind == "rain" else text_en
        self.messages.append({
            "user_id": user_id, "booking_id": booking_id, "type": kind,
            "text_hi": text_hi, "text_en": text_en, "response": response,
            "is_read": response is not None or self.now - sent_at > timedelta(days=2),
            "created_at": sent_at, "farmer": farmer, "sms_en": sms_en,
        })


def read_taken_days(base_days):
    taken = defaultdict(set)
    for row in base_days:
        taken[row["days_ago"]] |= {row["machine"], row["tractor"], row["operator"]}
    for days_ago, machine, _, _, _, status, _ in base.REPAIRS:
        still_open = range(days_ago + 1) if status == "open" else [days_ago]
        for day in still_open:
            taken[day].add(machine)
    return taken


def count_hours_left(machines):
    used = Counter()
    for job in base.JOBS:
        for code in filter(None, (job[3], job[4])):
            used[code] += Decimal(job[7]) / 60
    return {code: row["engine_hours"] - used[code] - 5 for code, row in machines.items()}


def pick_people(random):
    used = {farmer[0] for farmer in base.FARMERS} | {person[0] for person in base.OPERATORS}
    men = [
        (man, surname) for man in data.MEN for surname in data.SURNAMES
        if f"{man[0]} {surname[0]}" not in used
    ]
    women = [(woman, surname) for woman in data.WOMEN for surname in data.WOMEN_SURNAMES]
    women_count = data.NEW_FARMERS // 6
    people = random.sample(women, women_count)
    people += random.sample(men, data.NEW_FARMERS - women_count)
    random.shuffle(people)
    return people


def add_farmers(history):
    random = history.random
    near = [name for name, district, _ in base.VILLAGES if district == "Indore"]
    login = seed_q.find_farmer_login(history.conn)
    rows = []
    for number, ((name, name_hi), (surname, surname_hi)) in enumerate(pick_people(random)):
        village = random.choice(near if random.random() < 0.6 else list(history.villages))
        joined_days_ago = random.randint(20, data.DAYS_OF_HISTORY + 30)
        rows.append({
            "name": f"{name} {surname}", "name_hi": f"{name_hi} {surname_hi}",
            "phone": f"5826{11016 + number:06d}", "password_hash": login["password_hash"],
            "role_id": login["role_id"], "village_id": history.villages[village],
            "group_discount_pct": 10 if random.random() < data.GROUP_DISCOUNT_SHARE else 0,
            "preferred_lang": "en" if random.random() < data.ENGLISH_SHARE else "hi",
            "created_at": at(joined_days_ago, random.randint(9, 17)),
        })
    ids = insert_many(history.conn, "users", rows)
    for user_id, row in zip(ids, rows):
        details = {"name": row["name"], "phone": row["phone"], "role": "farmer"}
        history.log(row["created_at"], history.staff(), "users", user_id, "create", details)

    insert_many(history.conn, "fields", [
        {
            "farmer_id": user_id, "village_id": row["village_id"], "name": field_name,
            "acres": Decimal(random.randint(4, 14)) / 2,
            "created_at": row["created_at"] + timedelta(minutes=5),
        }
        for user_id, row in zip(ids, rows)
        for field_name in random.sample(data.FIELD_NAMES, random.choice((1, 1, 2)))
    ])
    history.farmers = seed_q.list_farmers_with_fields(history.conn)


def add_repairs(history):
    random = history.random
    codes = [code for code in history.machines if code[:2] in data.REPAIRS]
    rows = []
    while len(rows) < data.PAST_REPAIRS:
        code = random.choice(codes)
        started = random.randint(12, data.DAYS_OF_HISTORY)
        finished = started - random.choice((0, 0, 1, 1, 2))
        days = range(finished, started + 1)
        if any(code in history.taken[day] for day in days):
            continue
        for day in days:
            history.taken[day].add(code)
        kind, issue, cost = random.choice(data.REPAIRS[code[:2]])
        rows.append({
            "machine_id": history.machines[code]["id"], "type": kind, "issue": issue,
            "cost": Decimal(cost), "status": "done", "reported_by": history.staff(),
            "created_at": at(started, 9), "completed_at": at(finished, 17),
            "completion_details": data.REPAIR_DONE,
        })
    for repair_id, row in zip(insert_many(history.conn, "repairs", rows), rows):
        details = {"machine_id": row["machine_id"], "type": row["type"], "issue": row["issue"]}
        history.log(row["created_at"], row["reported_by"], "repairs", repair_id, "create", details)


def add_finances(history):
    rows = []
    for machine, title, amount, interest, due_in_days in base.LOANS:
        next_due = history.today + timedelta(days=due_in_days)
        for month in range(-11, -3):
            due_date = add_months(next_due, month)
            rows.append({
                "type": "loan_emi", "machine_id": history.machines[machine]["id"],
                "title": f"{title} ({due_date:%b %Y})", "amount": Decimal(amount),
                "due_date": due_date, "status": "paid",
                "interest_part": Decimal(interest - 100 * (month + 3)),
                "paid_at": datetime.combine(due_date, time(12), IST),
            })
    insert_many(history.conn, "finances", rows)


def pick_machine(history, type_name, days_ago, hours):
    choices = [
        code for code, machine in history.machines.items()
        if machine["type_name"] == type_name
        and code not in history.taken[days_ago]
        and history.hours_left[code] >= hours
        and not (code in data.IDLE_MACHINES and days_ago <= history.idle_days)
        and not (days_ago <= 0 and machine["status"] == "in_repair")
    ]
    return history.random.choice(choices) if choices else None


def pick_operator(history, type_name, days_ago):
    choices = [
        name for name, operator in history.operators.items()
        if name not in history.taken[days_ago]
        and not (days_ago <= 0 and operator["on_leave"])
        and (type_name != data.HARVESTER or name in data.HARVESTER_OPERATORS)
    ]
    return history.random.choice(choices) if choices else None


def pick_farmer(history, days_ago, jobs_of=None):
    joined_before = at(days_ago, 0) - timedelta(days=4)
    choices = [
        farmer for farmer in history.farmers
        if farmer["created_at"] < joined_before
        and not (days_ago <= 0 and first_name(farmer["name"]) in data.DEMO_FARMERS)
    ]
    if jobs_of is None:
        return history.random.choice(choices)
    few = history.random.sample(choices, 3)
    return min(few, key=lambda farmer: jobs_of[farmer["id"]])


def plan_job(history, days_ago, jobs_of):
    random = history.random
    month = (history.today - timedelta(days=days_ago)).month
    type_name = history.pick_weighted(data.MONTHS[month][1])
    farmer = pick_farmer(history, days_ago, jobs_of)
    tenths = round((0.5 + float(farmer["acres"]) * data.HOURS_PER_ACRE[type_name]) * 10)
    hours = Decimal(max(15, min(55, tenths + random.randint(-4, 6)))) / 10

    needs_tractor = type_name in (data.DRILL, data.REAPER)
    machine = pick_machine(history, type_name, days_ago, hours)
    operator = pick_operator(history, type_name, days_ago)
    tractor = pick_machine(history, data.ROTAVATOR, days_ago, hours) if needs_tractor else None
    if machine is None or operator is None or (needs_tractor and tractor is None):
        return None

    for code in filter(None, (machine, tractor)):
        history.hours_left[code] -= hours
    history.taken[days_ago] |= {machine, tractor, operator}
    history.jobs_on[days_ago] += 1
    jobs_of[farmer["id"]] += 1
    start_at = at(days_ago, random.choice((7, 8, 8, 9, 9, 10, 11, 13)))
    created_at = start_at - timedelta(days=random.randint(1, 3), minutes=random.randint(10, 170))
    if days_ago <= 0:
        created_at = min(created_at, history.now - timedelta(hours=random.randint(2, 60)))
    return {
        "farmer": farmer, "type": history.types[type_name], "machine": machine,
        "tractor": tractor, "operator": operator, "days_ago": days_ago, "hours": hours,
        "start_at": start_at, "end_at": start_at + timedelta(hours=ceil(hours * 2) / 2),
        "ended_at": start_at + timedelta(hours=float(hours)), "created_at": created_at,
        "crop": random.choice(data.CROPS[type_name][month]),
        "code": f"{random.randrange(1000, 10000)}", "queue_no": history.jobs_on[days_ago],
        "created_by": history.staff() if random.random() < 0.6 else farmer["id"],
    }


def plan_jobs(history, days, count, most_a_day, jobs_of):
    weights = {
        day: data.MONTHS[(history.today - timedelta(days=day)).month][0] for day in days
    }
    jobs = []
    while len(jobs) < count:
        day = history.pick_weighted(weights)
        if history.jobs_on[day] < most_a_day:
            job = plan_job(history, day, jobs_of)
            if job:
                jobs.append(job)
    return sorted(jobs, key=lambda job: job["start_at"])


def save_bookings(history, jobs, status):
    rows = [
        {
            "farmer_id": job["farmer"]["id"], "field_id": job["farmer"]["field_id"],
            "machine_type_id": job["type"]["id"],
            "machine_id": history.machines[job["machine"]]["id"],
            "tractor_id": history.machines[job["tractor"]]["id"] if job["tractor"] else None,
            "operator_id": history.operators[job["operator"]]["id"], "crop": job["crop"],
            "start_at": job["start_at"], "end_at": job["end_at"], "rate": job["type"]["rate"],
            "group_discount_pct": job["farmer"]["group_discount_pct"], "status": status,
            "job_code": job["code"], "queue_no": job["queue_no"],
            "created_by": job["created_by"], "created_at": job["created_at"],
        }
        for job in jobs
    ]
    for job, row, booking_id in zip(jobs, rows, insert_many(history.conn, "bookings", rows)):
        job["id"] = booking_id
        details = {name: row[name] for name in ("machine_id", "tractor_id", "queue_no")}
        history.log(
            job["created_at"], job["created_by"], "bookings", booking_id, "create", details
        )
        if job["days_ago"] <= data.DAYS_OF_MESSAGES:
            history.tell(
                job["created_at"], job["farmer"]["id"], "confirm", booking_id, job["farmer"],
                queue=job["queue_no"], code=job["code"], when=f"{job['start_at']:%d-%m %H:%M}",
            )


def choose_paid_share(history, farmer, days_ago):
    if first_name(farmer["name"]) in data.DEMO_FARMERS:
        return 1
    if days_ago > 120:
        chances = {"1": 94, "0.5": 3, "0": 3}
    elif days_ago > 30:
        chances = {"1": 80, "0.5": 12, "0": 8}
    else:
        chances = {"1": 60, "0.4": 20, "0": 20}
    return Decimal(history.pick_weighted(chances))


def choose_payments(history, farmer, amount, billed_at):
    random = history.random
    days_ago = (history.today - billed_at.date()).days
    share = choose_paid_share(history, farmer, days_ago)
    if not share:
        return []

    total = amount if share == 1 else Decimal(round(amount * share))
    parts = [total]
    if share == 1 and total > 3000 and random.random() < 0.25:
        first = Decimal(round(total / 2))
        parts = [first, total - first]

    payments = []
    earliest = billed_at + timedelta(minutes=30)
    for part in parts:
        paid_days_ago = random.randint(max(1, days_ago - 15), days_ago)
        paid_at = max(at(paid_days_ago, random.randint(10, 18)), earliest)
        earliest = paid_at + timedelta(minutes=10)
        days_ago = (history.today - paid_at.date()).days
        payments.append({
            "amount": part, "mode": random.choice(("cash", "upi", "upi")),
            "received_by": history.staff(), "created_at": paid_at,
        })
    return payments


def finish_jobs(history, jobs):
    random = history.random
    logs, diesel, bills = [], [], []
    for job in jobs:
        farmer, hours, machine_type = job["farmer"], job["hours"], job["type"]
        operator_id = history.operators[job["operator"]]["id"]
        stuck_minutes = random.choice((12, 18, 24, 30, 48)) if random.random() < 0.12 else 0
        billable = rupees(hours - Decimal(stuck_minutes) / 60)
        logs.append({
            "booking_id": job["id"], "started_at": job["start_at"], "start_meter": 0,
            "ended_at": job["ended_at"], "end_meter": 0, "acres_covered": farmer["acres"],
            "stuck_minutes": stuck_minutes, "stuck_seconds": stuck_minutes * 60,
            "billable_hours": billable, "last_event_at": job["ended_at"], "last_meter_reading": 0,
            "created_at": job["start_at"],
        })

        is_harvest = machine_type["name"] == data.HARVESTER
        per_hour = DIESEL_PER_HOUR["harvester" if is_harvest else "tractor"]
        litres = rupees(hours * per_hour * random.randint(90, 110) / 100)
        diesel.append({
            "booking_id": job["id"],
            "machine_id": history.machines[job["tractor"] or job["machine"]]["id"],
            "litres": litres, "cost": rupees(litres * DIESEL_PRICE), "added_by": operator_id,
            "created_at": job["start_at"],
        })

        qty = billable if machine_type["unit"] == "hour" else farmer["acres"]
        full_price = rupees(qty * machine_type["rate"])
        discount = rupees(full_price * farmer["group_discount_pct"] / 100)
        bill = {
            "farmer_id": farmer["id"], "booking_id": job["id"], "tool_rental_id": None,
            "description": f"{machine_type['name']} ({job['machine']})", "qty": qty,
            "unit": machine_type["unit"], "rate": machine_type["rate"], "discount": discount,
            "amount": full_price - discount, "created_at": job["ended_at"],
        }
        payments = choose_payments(history, farmer, bill["amount"], job["ended_at"])
        bills.append((bill, payments))

        details = {"state": "done", "engine_hours": hours, "billable_hours": billable}
        history.log(job["ended_at"], operator_id, "jobs", job["id"], "update", details)
        if job["days_ago"] <= data.DAYS_OF_MESSAGES:
            tell_about_finished_job(history, job, bill["amount"], is_harvest, bool(payments))
    insert_many(history.conn, "job_logs", logs)
    insert_many(history.conn, "diesel_entries", diesel)
    return bills


def tell_about_finished_job(history, job, amount, is_harvest, has_paid):
    farmer = job["farmer"]
    history.tell(job["ended_at"], farmer["id"], "bill", job["id"], farmer, amount=amount)
    if is_harvest:
        history.tell(job["ended_at"], farmer["id"], "straw_reaper", job["id"], farmer)
    if not has_paid and job["days_ago"] > 7:
        history.tell(at(job["days_ago"] - 7, 11), farmer["id"], "reminder", job["id"], farmer)


def plan_rentals(history):
    random = history.random
    codes = [code for code, _ in base.SMALL_TOOLS]
    away_days = defaultdict(set)
    away_days[base.LATE_TOOL[0]] = set(range(8))
    rentals = []
    while len(rentals) < data.PAST_RENTALS:
        code, days = random.choice(codes), random.randint(1, 4)
        out_days_ago = random.randint(days + 4, data.DAYS_OF_HISTORY)
        late_days = random.choice((0, 0, 0, 0, 1, 2))
        away = set(range(out_days_ago - days - late_days, out_days_ago + 1))
        if not away & away_days[code]:
            away_days[code] |= away
            rentals.append((out_days_ago, code, days, late_days))
    return sorted(rentals, reverse=True), away_days


def add_rentals(history):
    random = history.random
    rentals, away_days = plan_rentals(history)
    rows, farmers = [], []
    for out_days_ago, code, days, late_days in rentals:
        farmers.append(pick_farmer(history, out_days_ago))
        tool = history.machines[code]
        out_at = at(out_days_ago, random.randint(9, 12))
        due_at = out_at + timedelta(days=days)
        rent, late_fee = tool["rate"] * days, V4_TOOL_PRICING.late_fee_per_day * late_days
        damage = Decimal(random.choice((200, 350, 500)) if random.random() < 0.12 else 0)
        kept = min(rent + late_fee + damage, V4_TOOL_PRICING.deposit)
        rows.append({
            "machine_id": tool["id"], "farmer_id": farmers[-1]["id"], "out_at": out_at,
            "due_at": due_at, "returned_at": due_at + timedelta(days=late_days, hours=-1),
            "booked_days": days, "rental_rate": tool["rate"],
            "late_fee_rate": V4_TOOL_PRICING.late_fee_per_day,
            "condition_out": random.choice(data.TOOL_CONDITIONS),
            "condition_in": random.choice(data.TOOL_DAMAGE if damage else data.TOOL_CONDITIONS),
            "deposit": V4_TOOL_PRICING.deposit, "rental_charge": rent, "late_fee": late_fee,
            "damage_fee": damage, "deposit_applied": kept,
            "refund": V4_TOOL_PRICING.deposit - kept, "created_at": out_at,
        })

    bills = []
    ids = insert_many(history.conn, "tool_rentals", rows)
    for rental_id, row, farmer, (_, code, _, _) in zip(ids, rows, farmers, rentals):
        details = {"tool": code, "farmer_id": farmer["id"], "booked_days": row["booked_days"]}
        history.log(row["out_at"], history.staff(), "tools", rental_id, "create", details)
        details = {"state": "returned", "refund": row["refund"]}
        history.log(row["returned_at"], history.staff(), "tools", rental_id, "update", details)
        extra = row["rental_charge"] + row["late_fee"] + row["damage_fee"] - row["deposit_applied"]
        if extra > 0:
            tool = {"tool_name": history.machines[code]["type_name"], "tool_code": code}
            description = describe_charges(tool, {**row, "rent": row["rental_charge"]})
            bills.append(({
                "farmer_id": farmer["id"], "booking_id": None, "tool_rental_id": rental_id,
                "description": description, "qty": 1, "unit": "lot", "rate": extra,
                "discount": 0, "amount": extra, "created_at": row["returned_at"],
            }, choose_payments(history, farmer, extra, row["returned_at"])))
    add_open_rentals(history, away_days)
    return bills


def add_open_rentals(history, away_days):
    free = [code for code, _ in base.SMALL_TOOLS if not away_days[code] & {0, 1, 2}]
    out_at = history.now - timedelta(days=1, hours=3)
    rows = [
        {
            "machine_id": history.machines[code]["id"],
            "farmer_id": pick_farmer(history, 0)["id"], "out_at": out_at,
            "due_at": out_at + timedelta(days=3), "booked_days": 3,
            "rental_rate": history.machines[code]["rate"],
            "late_fee_rate": V4_TOOL_PRICING.late_fee_per_day,
            "condition_out": data.TOOL_CONDITIONS[0], "deposit": V4_TOOL_PRICING.deposit,
            "created_at": out_at,
        }
        for code in (free[0], free[-1])
    ]
    insert_many(history.conn, "tool_rentals", rows)
    seed_q.set_busy(history.conn, [row["machine_id"] for row in rows])


def save_bills(history, bills):
    bills = sorted(bills, key=lambda item: item[0]["created_at"])
    rows = []
    for bill, payments in bills:
        paid = sum((payment["amount"] for payment in payments), Decimal("0"))
        status = "paid" if paid >= bill["amount"] else "partly_paid" if paid else "unpaid"
        rows.append({**bill, "paid_amount": paid, "status": status})
    payment_rows = [
        {"bill_id": bill_id, **payment}
        for bill_id, (_, payments) in zip(insert_many(history.conn, "bills", rows), bills)
        for payment in payments
    ]
    payment_rows.sort(key=lambda row: row["created_at"])
    payment_ids = insert_many(history.conn, "payments", payment_rows)
    for payment_id, row in zip(payment_ids, payment_rows):
        details = {name: row[name] for name in ("bill_id", "amount", "mode")}
        history.log(
            row["created_at"], row["received_by"], "payments", payment_id, "create", details
        )


def make_meters_match(history):
    readings = {row["id"]: row["engine_hours"] for row in history.machines.values()}
    rows = []
    for log in seed_q.list_job_logs_newest_first(history.conn):
        end_meter = readings[log["meter_owner"]]
        start_meter = end_meter - rupees(log["seconds"] / 3600)
        readings[log["meter_owner"]] = start_meter
        rows.append((start_meter, end_meter, end_meter, log["id"]))
    seed_q.save_meters(history.conn, rows)


def add_callbacks(history, jobs):
    random = history.random
    booked_by_staff = [job for job in jobs if job["created_by"] != job["farmer"]["id"]]
    rows = [
        {
            "phone": job["farmer"]["phone"], "farmer_id": job["farmer"]["id"],
            "note": random.choice(data.CALLBACK_NOTES), "tries": random.choice((0, 0, 1, 2)),
            "status": "done", "booking_id": job["id"], "created_by": job["created_by"],
            "created_at": job["created_at"] - timedelta(minutes=random.randint(15, 300)),
        }
        for job in random.sample(booked_by_staff, 25)
    ]
    for number, (days_ago, hour, is_known, note, tries, staff) in enumerate(data.OPEN_CALLBACKS):
        farmer = pick_farmer(history, 0) if is_known else None
        rows.append({
            "phone": farmer["phone"] if farmer else f"5826{90001 + number * 37:06d}",
            "farmer_id": farmer["id"] if farmer else None, "note": note, "tries": tries,
            "status": "open", "booking_id": None, "created_by": history.office_ids.get(staff),
            "created_at": min(at(days_ago, hour), history.now - timedelta(minutes=25)),
        })
    insert_many(history.conn, "callbacks", sorted(rows, key=lambda row: row["created_at"]))


def send_rain_alert(history, job, when, response):
    history.tell(
        when, job["farmer"]["id"], "rain", job["id"], job["farmer"], response,
        day=f"{job['start_at']:%d-%m}", booking=job["id"],
    )


def add_alerts(history, done, upcoming):
    recent = [job for job in done if 5 < job["days_ago"] < 40]
    for job in history.random.sample(recent, 6):
        send_rain_alert(history, job, job["start_at"] - timedelta(hours=14), "keep")
    for job, response in zip(upcoming[3:5], ("keep", None)):
        send_rain_alert(history, job, history.now - timedelta(hours=1), response)
    for job in upcoming:
        history.tell(
            job["created_at"], history.operators[job["operator"]]["id"], "change", job["id"],
            farmer_name=job["farmer"]["name"], village=job["farmer"]["village"],
            when=f"{job['start_at']:%d-%m %H:%M}",
        )


def sms_row(farmer, text, created_at, direction="out", status="sent"):
    return {
        "direction": direction, "phone": farmer["phone"], "user_id": farmer["id"], "text": text,
        "status": status, "error": None, "created_at": created_at,
    }


def ask_for_dues(history):
    dues = seed_q.list_dues(history.conn)
    rows = []
    for farmer in history.random.sample(history.farmers, 14):
        asked_at = at(history.random.randint(1, 3), history.random.randint(8, 20))
        due = dues.get(farmer["id"])
        reply = reply_to(farmer, "due", due=due) if due else reply_to(farmer, "no_due")
        rows.append(sms_row(farmer, "DUE", asked_at, "in", "received"))
        rows.append(sms_row(farmer, reply, asked_at + timedelta(seconds=4)))
    return rows


def add_messages(history):
    sms = []
    for message in history.messages:
        farmer, sms_en = message.pop("farmer"), message.pop("sms_en")
        if farmer:
            is_english = farmer["preferred_lang"] == "en"
            text = sms_en.replace("₹", "Rs ") if is_english else message["text_hi"]
            sms.append(sms_row(farmer, text, message["created_at"]))
    older = [row for row in sms if history.now - row["created_at"] > timedelta(days=10)]
    for row in history.random.sample(older, 3):
        row.update(status="failed", error="ConnectTimeout: the SMS phone was offline")
    sms += ask_for_dues(history)
    insert_many(history.conn, "sms_messages", sorted(sms, key=lambda row: row["created_at"]))

    office = [
        {
            "user_id": user_id, "booking_id": None, "type": kind, "text_hi": text_hi,
            "text_en": text_en, "response": None, "is_read": False, "created_at": at(days_ago, 10),
        }
        for days_ago, kind, text_hi, text_en in data.OFFICE_NOTES
        for user_id in history.office_ids.values()
    ]
    rows = sorted(history.messages + office, key=lambda row: row["created_at"])
    insert_many(history.conn, "notifications", rows)


def add_history(conn):
    history = History(conn)
    add_farmers(history)
    add_repairs(history)
    add_finances(history)

    jobs_of = Counter()
    past = range(1, data.DAYS_OF_HISTORY + 1)
    done = plan_jobs(history, past, data.PAST_JOBS, data.MOST_JOBS_A_DAY, jobs_of)
    cancelled = plan_jobs(history, past, data.CANCELLED_JOBS, data.MOST_JOBS_A_DAY, jobs_of)
    todays = plan_jobs(history, [0], data.TODAYS_EXTRA_JOBS, data.MOST_JOBS_A_DAY, jobs_of)
    upcoming = plan_jobs(
        history, range(-14, 0), data.UPCOMING_JOBS, data.MOST_UPCOMING_A_DAY, jobs_of
    )
    save_bookings(history, done, "done")
    save_bookings(history, cancelled, "cancelled")
    save_bookings(history, todays + upcoming, "booked")

    save_bills(history, finish_jobs(history, done) + add_rentals(history))
    make_meters_match(history)
    add_callbacks(history, done)
    add_alerts(history, done, upcoming)
    add_messages(history)
    insert_many(conn, "audit_logs", sorted(history.audit, key=lambda row: row["created_at"]))
