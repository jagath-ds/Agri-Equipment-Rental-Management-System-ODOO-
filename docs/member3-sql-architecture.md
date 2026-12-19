# Member 3 SQL integration notes

## File map

- `member3/business_logic/` is the persistence-free rule layer. Billing, job transitions, diesel validation, machine maintenance, and tool settlements remain ordinary Python and continue to be covered by unit tests.
- `backend/schemas/member3.py` validates request payloads, including Decimal quantities, non-negative charges, allowed payment modes, and a four-digit confirmation code stored as text.
- `backend/routers/member3.py` maps v4 `/api/...` requests to services. Its factory accepts Member 1's `get_db`, `allow(module, action)`, and `log_action` callables, then reads the returned `Access.user` and `Access.scope`. It remains unmounted in `backend/main.py` until the Member 3 schema proposal is approved and applied.
- `backend/services/member3/` coordinates each business action. Services check ownership/state, call pure business rules, group writes in transactions, and write audit records.
- `backend/repositories/member3/` contains static PostgreSQL statements and small `conn.execute(statement, values)` functions. No billing formula or API response logic lives in these repositories.
- `docs/proposed_member3_migration_001.sql` is only a proposal. It is not loaded on application startup and has not been executed.
- `tests/test_member3_postgres_repositories.py` checks that values are bound separately and that the application requests row locks/unique constraints.
- `tests/test_member3_postgres_integration.py` contains real database tests. It requires `MEMBER3_TEST_DATABASE_URL`, verifies the database name contains `test`, then uses and drops only a uniquely named schema created by that test run.

## How the SQL works

Psycopg accepts SQL text and values as separate arguments. A repository call like `conn.execute(GET_BILL_SQL, (bill_id, farmer_id))` uses the fixed SQL text `WHERE id = %s AND farmer_id = %s`; `%s` is a value placeholder. Even if a submitted value contains text such as `'; DROP TABLE bills; --`, PostgreSQL receives that whole string as one value, not as SQL syntax. The code never pastes user input into the query string.

`SELECT ... FOR UPDATE` locks a row until its transaction ends. In `payments.py`, the service locks one bill, checks the current paid amount, inserts the payment, updates the bill status, then records an audit event. If any of those writes fails, the transaction rolls them all back. Two payment requests for the same bill therefore take turns checking the same balance. Tool checkout similarly locks the machine before checking its active rental; a partial unique index is an additional database guard.

The proposed unique booking-bill index is necessary because row locks alone cannot guarantee uniqueness if a separate code path skips the same lock. Member 1 must review existing duplicate rows and approve the migration before it is applied.

## Current integration boundary

Member 1's `backend/database.py` is the one Psycopg 3 pool used by the team. Member 3 does not create another pool. The real JWT/RBAC provider now exists on Member 1's branch; Member 3 routes consume its `allow` dependency and `Access` record scope through explicit own/all checks and bound repository queries. Each write service calls Member 1's shared audit helper when the router supplies it. Member 2's notification hook is represented by a thin injected adapter; the Member 2 package itself is not merged. Member 1's app imports top-level modules from the `backend` working directory, whereas Member 3 currently imports the repo-root `backend` and `member3` packages. The shared launch path/package configuration must be reconciled before `backend.routers.member3` can be mounted. Before mounting, Member 1 must approve/apply the proposed schema migration and the team must settle notification and tool fee policies.

## Verification state

The Member 3 unit/router/repository safety suite can run locally without PostgreSQL. Member 1's integration/RBAC test module requires a real PostgreSQL connection and its test setup writes test rows; it was not run against a dummy or shared database. The three Member 3 PostgreSQL integration tests are opt-in and skipped without a dedicated test URL. A skipped PostgreSQL test is not a pass and does not verify database behavior.
