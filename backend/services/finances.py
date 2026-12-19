from datetime import datetime

from config import IST
from core.errors import BadRequest
from queries import finances as finances_q
from queries import master_data as master_data_q
from services import crud

FINISHED_STATUS = {"loan_emi": "paid", "subsidy": "received"}


def list_finances(conn):
    return finances_q.list_finances(conn)


def check_rules(conn, finance):
    finished = FINISHED_STATUS[finance["type"]]
    if finance["status"] not in ("pending", finished):
        raise BadRequest(f"The status must be pending or {finished}.")
    if finance["type"] == "subsidy" and finance["interest_part"] not in (None, 0):
        raise BadRequest("A subsidy does not have an interest part.")
    if finance["interest_part"] is not None and finance["interest_part"] > finance["amount"]:
        raise BadRequest("The interest cannot be more than the full amount.")
    if finance["machine_id"] is not None:
        if master_data_q.find_machine(conn, finance["machine_id"]) is None:
            raise BadRequest("This machine does not exist.")


def paid_time(status):
    return None if status == "pending" else datetime.now(IST)


def create_finance(conn, user, values):
    check_rules(conn, values)
    values["paid_at"] = paid_time(values["status"])
    return crud.create(conn, user, "finances", values)


def update_finance(conn, user, finance_id, values):
    with conn.transaction():
        before = crud.get_row(conn, "finances", finance_id)
        after = {**before, **values}
        check_rules(conn, after)
        if after["status"] != before["status"]:
            values["paid_at"] = paid_time(after["status"])
        return crud.update(conn, user, "finances", finance_id, values)
