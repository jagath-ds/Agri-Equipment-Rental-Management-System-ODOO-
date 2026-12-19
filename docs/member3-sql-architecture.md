# Member 3: how the code is organised

| Folder | What is inside |
|---|---|
| `backend/rules/` | Pure calculations: bills, job steps, servicing, tool charges. No database, no web. |
| `backend/services/` | `jobs.py`, `bills.py`, `payments.py`, `repairs.py`, `tools.py`, `diesel.py`: check who may act, call the rules, save everything together |
| `backend/queries/` | The SQL, in files with the same names |
| `backend/routers/`, `backend/schemas/` | The addresses, and the allowed shape of each request |
| `backend/tests/test_rules_*.py` | Tests for the calculations |
| `backend/tests/test_operations.py` | Tests for the whole loop, from booking to payment |
| `backend/tests/test_two_at_once.py` | Two people doing the same thing at the same moment |

## How the SQL is safe

The SQL text and the values are sent to Postgres separately. In
`conn.execute("... WHERE id = %s", (bill_id,))`, the `%s` is a place for a value. Even if someone types
`'; DROP TABLE bills; --`, Postgres receives it as a piece of text, not as a command.

## How two people cannot spoil each other's work

`FOR NO KEY UPDATE` locks a row until the transaction ends. Two payments for one bill take turns, so
together they can never be more than the bill. It is used instead of `FOR UPDATE` because it still lets
other tables point to the row. With `FOR UPDATE`, a breakdown report and a diesel entry for the same job
could block each other forever.

The database adds a second guard: one job log and one bill per booking, one open rental per tool, and no
bill that is paid more than its amount.

## Running the "two at once" tests

They save real rows in a temporary schema, so they run only on a database with "test" in its name:

```bat
"C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres dharti_test
set TEST_DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/dharti_test
python -m pytest tests/test_two_at_once.py
```
