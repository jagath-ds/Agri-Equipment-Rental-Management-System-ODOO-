import json

from psycopg.types.json import Jsonb

from queries import audit as audit_q


def to_json(data):
    return json.dumps(data, default=str, ensure_ascii=False)


def log_action(conn, user, module, record_id, action, details=None):
    saved_details = Jsonb(details, dumps=to_json) if details is not None else None
    audit_q.insert_audit_log(conn, user["id"], module, record_id, action, saved_details)
