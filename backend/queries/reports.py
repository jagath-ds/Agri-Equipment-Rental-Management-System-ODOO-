MACHINE_REPORT = """
    WITH work AS (
        SELECT bookings.machine_id, bookings.tractor_id,
               CASE WHEN EXISTS (
                   SELECT 1 FROM repairs
                   WHERE repairs.related_booking_id = bookings.id
                     AND repairs.type = 'breakdown'
               ) AND job_logs.end_meter IS NOT NULL
                    THEN GREATEST(job_logs.end_meter - job_logs.start_meter, 0)
                    ELSE EXTRACT(EPOCH FROM job_logs.ended_at - job_logs.started_at) / 3600
               END AS hours,
               COALESCE(users.hourly_wage, 0) AS wage
        FROM job_logs
        JOIN bookings ON bookings.id = job_logs.booking_id
        LEFT JOIN users ON users.id = bookings.operator_id
        WHERE job_logs.ended_at >= %(from_date)s::date
          AND job_logs.ended_at < %(to_date)s::date + 1
    ),
    used_hours AS (
        SELECT machine_id, SUM(hours) AS total
        FROM (
            SELECT machine_id, hours FROM work
            UNION ALL
            SELECT tractor_id, hours FROM work WHERE tractor_id IS NOT NULL
        ) AS machine_or_tractor
        GROUP BY machine_id
    ),
    operator_pay AS (
        SELECT machine_id, SUM(hours * wage) AS total
        FROM work
        GROUP BY machine_id
    ),
    income AS (
        SELECT bookings.machine_id, SUM(bills.amount) AS total
        FROM bills
        JOIN bookings ON bookings.id = bills.booking_id
        WHERE bills.created_at >= %(from_date)s::date
          AND bills.created_at < %(to_date)s::date + 1
        GROUP BY bookings.machine_id
    ),
    collected AS (
        SELECT bookings.machine_id, SUM(payments.amount) AS total
        FROM payments
        JOIN bills ON bills.id = payments.bill_id
        JOIN bookings ON bookings.id = bills.booking_id
        WHERE payments.created_at >= %(from_date)s::date
          AND payments.created_at < %(to_date)s::date + 1
        GROUP BY bookings.machine_id
    ),
    diesel AS (
        SELECT machine_id, SUM(cost) AS total
        FROM diesel_entries
        WHERE created_at >= %(from_date)s::date
          AND created_at < %(to_date)s::date + 1
        GROUP BY machine_id
    ),
    repair_cost AS (
        SELECT machine_id, SUM(cost) AS total
        FROM repairs
        WHERE created_at >= %(from_date)s::date
          AND created_at < %(to_date)s::date + 1
        GROUP BY machine_id
    ),
    repair_days AS (
        SELECT repairs.machine_id, COUNT(DISTINCT day) AS total
        FROM repairs
        CROSS JOIN LATERAL generate_series(
            GREATEST(repairs.created_at::date, %(from_date)s::date),
            LEAST(
                CASE WHEN repairs.status = 'done'
                     THEN COALESCE(repairs.completed_at, repairs.created_at)::date
                     ELSE CURRENT_DATE END,
                %(to_date)s::date
            ),
            INTERVAL '1 day'
        ) AS day
        GROUP BY repairs.machine_id
    ),
    emis AS (
        SELECT machine_id, SUM(amount) AS total
        FROM finances
        WHERE type = 'loan_emi' AND status = 'paid'
          AND paid_at >= %(from_date)s::date
          AND paid_at < %(to_date)s::date + 1
        GROUP BY machine_id
    )
    SELECT machines.code, machine_types.name,
           COALESCE(income.total, 0) AS income,
           COALESCE(collected.total, 0) AS collected,
           COALESCE(diesel.total, 0) AS diesel,
           COALESCE(repair_cost.total, 0) AS repairs,
           ROUND(COALESCE(operator_pay.total, 0), 2) AS op_pay,
           COALESCE(emis.total, 0) AS emis,
           ROUND(COALESCE(used_hours.total, 0), 2) AS hours,
           COALESCE(repair_days.total, 0) AS repair_days
    FROM machines
    JOIN machine_types ON machine_types.id = machines.type_id
    LEFT JOIN income ON income.machine_id = machines.id
    LEFT JOIN collected ON collected.machine_id = machines.id
    LEFT JOIN diesel ON diesel.machine_id = machines.id
    LEFT JOIN repair_cost ON repair_cost.machine_id = machines.id
    LEFT JOIN operator_pay ON operator_pay.machine_id = machines.id
    LEFT JOIN emis ON emis.machine_id = machines.id
    LEFT JOIN used_hours ON used_hours.machine_id = machines.id
    LEFT JOIN repair_days ON repair_days.machine_id = machines.id
    WHERE NOT machine_types.is_small_tool
    ORDER BY machines.code
"""

TOTALS = """
    SELECT
        tools.deposits_kept + (
            SELECT COALESCE(SUM(amount), 0) FROM bills
            WHERE created_at >= %(from_date)s::date
              AND created_at < %(to_date)s::date + 1) AS income,
        tools.deposits_kept + (
            SELECT COALESCE(SUM(amount), 0) FROM payments
            WHERE created_at >= %(from_date)s::date
              AND created_at < %(to_date)s::date + 1) AS collected,
        (SELECT COALESCE(SUM(cost), 0) FROM diesel_entries
         WHERE created_at >= %(from_date)s::date
           AND created_at < %(to_date)s::date + 1) AS diesel,
        (SELECT COALESCE(SUM(cost), 0) FROM repairs
         WHERE created_at >= %(from_date)s::date
           AND created_at < %(to_date)s::date + 1) AS repairs,
        emis.paid AS emis_paid,
        emis.interest AS interest_paid,
        subsidies.received AS subsidies_received
    FROM (
        SELECT COALESCE(SUM(amount), 0) AS paid, COALESCE(SUM(interest_part), 0) AS interest
        FROM finances
        WHERE type = 'loan_emi' AND status = 'paid'
          AND paid_at >= %(from_date)s::date
          AND paid_at < %(to_date)s::date + 1
    ) AS emis
    CROSS JOIN (
        SELECT COALESCE(SUM(amount), 0) AS received
        FROM finances
        WHERE type = 'subsidy' AND status = 'received'
          AND paid_at >= %(from_date)s::date
          AND paid_at < %(to_date)s::date + 1
    ) AS subsidies
    CROSS JOIN (
        SELECT COALESCE(SUM(deposit_applied), 0) AS deposits_kept
        FROM tool_rentals
        WHERE returned_at >= %(from_date)s::date
          AND returned_at < %(to_date)s::date + 1
    ) AS tools
"""

OPERATOR_PAY = """
    WITH work AS (
        SELECT bookings.operator_id,
               SUM(CASE WHEN EXISTS (
                   SELECT 1 FROM repairs
                   WHERE repairs.related_booking_id = bookings.id
                     AND repairs.type = 'breakdown'
               ) AND job_logs.end_meter IS NOT NULL
                    THEN GREATEST(job_logs.end_meter - job_logs.start_meter, 0)
                    ELSE EXTRACT(EPOCH FROM job_logs.ended_at - job_logs.started_at) / 3600
               END) AS hours
        FROM job_logs
        JOIN bookings ON bookings.id = job_logs.booking_id
        WHERE job_logs.ended_at >= %(from_date)s::date
          AND job_logs.ended_at < %(to_date)s::date + 1
        GROUP BY bookings.operator_id
    )
    SELECT users.id, users.name,
           COALESCE(users.hourly_wage, 0) AS hourly_wage,
           ROUND(COALESCE(work.hours, 0), 2) AS hours,
           ROUND(COALESCE(work.hours * users.hourly_wage, 0), 2) AS pay
    FROM users
    JOIN roles ON roles.id = users.role_id
    LEFT JOIN work ON work.operator_id = users.id
    WHERE roles.name = 'operator' OR work.hours > 0
    ORDER BY pay DESC, users.name
"""

DUES_BY_BILL = """
    SELECT bills.id AS bill_id, users.name AS farmer_name,
           COALESCE(villages.name, 'No village') AS village,
           bills.amount - bills.paid_amount AS due_amount, bills.created_at
    FROM bills
    JOIN users ON users.id = bills.farmer_id
    LEFT JOIN villages ON villages.id = users.village_id
    WHERE bills.amount > bills.paid_amount
    ORDER BY bills.created_at
"""

DUES_BY_FARMER = """
    SELECT users.id AS farmer_id, users.name AS farmer_name, users.phone,
           COALESCE(villages.name, 'No village') AS village,
           COUNT(*) AS unpaid_bills,
           SUM(bills.amount - bills.paid_amount) AS due_amount,
           MIN(bills.created_at) AS oldest_bill_at
    FROM bills
    JOIN users ON users.id = bills.farmer_id
    LEFT JOIN villages ON villages.id = users.village_id
    WHERE bills.amount > bills.paid_amount
    GROUP BY users.id, villages.name
    ORDER BY oldest_bill_at
"""

DUES_BY_VILLAGE = """
    SELECT COALESCE(villages.name, 'No village') AS village,
           COUNT(DISTINCT users.id) AS farmers,
           COUNT(*) AS unpaid_bills,
           SUM(bills.amount - bills.paid_amount) AS due_amount,
           MIN(bills.created_at) AS oldest_bill_at
    FROM bills
    JOIN users ON users.id = bills.farmer_id
    LEFT JOIN villages ON villages.id = users.village_id
    WHERE bills.amount > bills.paid_amount
    GROUP BY villages.id, villages.name
    ORDER BY oldest_bill_at
"""

TOOLS_SUMMARY = """
    SELECT
        COALESCE(SUM(tool_rentals.deposit) FILTER (WHERE tool_rentals.returned_at IS NULL), 0)
            AS deposits_held,
        COUNT(*) FILTER (WHERE tool_rentals.returned_at IS NULL AND tool_rentals.due_at < now())
            AS late_returns,
        COALESCE(SUM(
            LEAST(
                tool_rentals.damage_fee,
                GREATEST(
                    tool_rentals.deposit_applied
                    - COALESCE(tool_rentals.rental_charge, 0)
                    - tool_rentals.late_fee,
                    0
                ) + COALESCE(bills.paid_amount, 0)
            )
        ) FILTER (
            WHERE tool_rentals.returned_at >= %(from_date)s::date
              AND tool_rentals.returned_at < %(to_date)s::date + 1
        ), 0) AS damage_collected
    FROM tool_rentals
    LEFT JOIN bills ON bills.tool_rental_id = tool_rentals.id
"""


def machine_report(conn, period):
    return conn.execute(MACHINE_REPORT, period._asdict()).fetchall()


def totals(conn, period):
    return conn.execute(TOTALS, period._asdict()).fetchone()


def operator_pay(conn, period):
    return conn.execute(OPERATOR_PAY, period._asdict()).fetchall()


def dues_by_bill(conn):
    return conn.execute(DUES_BY_BILL).fetchall()


def dues_by_farmer(conn):
    return conn.execute(DUES_BY_FARMER).fetchall()


def dues_by_village(conn):
    return conn.execute(DUES_BY_VILLAGE).fetchall()


def tools_summary(conn, period):
    return conn.execute(TOOLS_SUMMARY, period._asdict()).fetchone()
