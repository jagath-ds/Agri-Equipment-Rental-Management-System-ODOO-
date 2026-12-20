# Dharti Agri Rentals — Backend

FastAPI and PostgreSQL backend with raw parameterized SQL (no ORM).
Covers authentication, DB-driven RBAC, fields, bookings, callbacks, alerts, field jobs, billing, payments, repairs, small-tool rentals, diesel logs, owner reports, and SMS helpline integration (see `docs/operations-api-contract.md`).

## Set up (Command Prompt, from the `backend` folder)

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
"C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres dharti
```

Open `.env` and fill in the database password and `JWT_SECRET`.

## Run

```bat
.venv\Scripts\activate
python seed.py
python -m uvicorn main:app --reload
```

`python seed.py` **wipes the database**, builds the tables again and fills them with demo data.
Run it after every pull that changes `schema.sql`.
All routes are listed at http://127.0.0.1:8000/docs.

## Demo logins

The password for everyone is `password`.

| Role | Phone | Name |
|---|---|---|
| Admin | 9826000001 | Rajesh Tiwari |
| Owner | 9826000002 | Virendra Chouhan |
| Staff | 9826000003 | Pooja Verma |
| Operator | 9826000004 | Rameshwar Patidar |
| Farmer | 9826011001 | Devendra Patidar |

## Test

```bat
python -m pytest
```

The tests undo everything they do, so your data stays as it was. They also print a table of every
role against every route.

## Folders

A request passes through them in this order: `routers` → `services` → `queries` → PostgreSQL.

| Folder | What is inside |
|---|---|
| `routers/` | The web addresses. They read the request and send the answer. No SQL. |
| `services/` | Who may do what, and what happens when. No SQL. |
| `rules/` | Pure calculations for jobs, bills, servicing and tools. No SQL, no web. |
| `queries/` | All the SQL. Values always go through `%s`, so input can never become a command. |
| `schemas/` | The allowed shape of each request and response. |
| `core/` | Shared by everyone: login, permissions (`allow`), own rows (`apply_scope`), history (`log_action`). |
| `tests/` | Automatic checks. |

Everything inside one `with conn.transaction():` block is saved together, or not at all.
SMS are sent only after that block, so nobody gets a message about something that was not saved.

`schema.sql` holds the tables, `seed.py` the demo data script and `seed_data.py` its names and numbers.
`seed_history.py` adds a year of generated history on top: 135 more farmers, 380 more finished jobs and
the bookings for the next two weeks. The amounts and crop seasons are in `seed_history_data.py`.
The tests use only the small set, so they stay fast.

## Real SMS

1. Install **SMS Gateway for Android** (sms-gate.app) on the helpline phone and turn on
   **Cloud server**. The app shows a username and password.
2. In `.env`, fill in:

   ```
   SMS_GATEWAY_URL=https://api.sms-gate.app/3rdparty/v1/messages
   SMS_GATEWAY_USER=from the app
   SMS_GATEWAY_PASSWORD=from the app
   SMS_WEBHOOK_KEY=from the app: Settings > Webhooks > Signing Key
   SMS_ONLY_TO=your team's 10-digit numbers, separated by commas
   ```

3. The phone must be able to reach this server over HTTPS, for example with `ngrok http 8000`.
4. Register the webhook (replace USER, PASSWORD and YOUR-ADDRESS):

   ```bat
   curl -u USER:PASSWORD -H "Content-Type: application/json" -d "{\"url\": \"https://YOUR-ADDRESS/api/sms/incoming\", \"event\": \"sms:received\"}" https://api.sms-gate.app/3rdparty/v1/webhooks
   ```

5. Restart the server, then send `DUE` from a farmer's phone number.

`SMS_ONLY_TO` protects strangers: the demo phone numbers are invented and may belong to real people.
