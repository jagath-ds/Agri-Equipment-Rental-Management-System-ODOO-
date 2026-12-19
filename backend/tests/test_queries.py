import pytest

from queries import bills, diesel, jobs, payments, repairs, tools

ATTACK = "x'); DROP TABLE bills; --"


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def execute(self, statement, values=()):
        self.calls.append((statement, values))
        return self

    def fetchone(self):
        return {"id": 1, "stuck_minutes": 0}

    def fetchall(self):
        return []


@pytest.mark.parametrize(
    "query, values",
    [
        (bills.find_bill, (ATTACK, ATTACK)),
        (bills.list_bills, (ATTACK,)),
        (payments.insert_payment, (ATTACK,) * 4),
        (payments.list_payments, (ATTACK,)),
        (jobs.insert_job_log, (ATTACK,) * 3),
        (jobs.find_day_plan, (ATTACK,) * 3),
        (repairs.insert_repair, (ATTACK,) * 7),
        (repairs.list_repairs, (ATTACK,)),
        (tools.lock_rental, (ATTACK,)),
        (diesel.list_diesel, (ATTACK,)),
    ],
)
def test_what_the_user_types_is_sent_as_data_not_as_sql(query, values):
    conn = RecordingConnection()
    query(conn, *values)
    for statement, sent in conn.calls:
        assert "DROP TABLE" not in statement
        assert statement.count("%s") == len(sent)
    assert ATTACK in conn.calls[0][1]
