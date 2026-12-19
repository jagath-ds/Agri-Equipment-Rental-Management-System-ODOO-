# Member 3: jobs, billing, repairs and tools

All routes start with `/api`. Times are Indian time (`+05:30`) and amounts are numbers.
"Own" means the operator's own jobs and reports, or the farmer's own bills.

| Method and path | Permission | What it does |
|---|---|---|
| `GET /jobs` | jobs: read | Today's jobs, plus any job that is still running |
| `GET /jobs/{booking_id}` | jobs: read | One job |
| `POST /jobs/{booking_id}/start` | jobs: update | `{meter_reading}` |
| `POST /jobs/{booking_id}/pause` | jobs: update | `{reason: "stuck" or "breakdown", meter_reading?}` |
| `POST /jobs/{booking_id}/resume` | jobs: update | No body |
| `POST /jobs/{booking_id}/end` | jobs: update | `{meter_reading, actual_acres, confirmation_code, photo_reference?}`, makes the bill |
| `GET /diesel`, `POST /diesel` | diesel: read, create | `{machine_id, litres, cost, booking_id?, recorded_at?}` |
| `GET /repairs` | repairs: read | Open repairs first |
| `POST /repairs` | repairs: create | `{machine_id, type: "breakdown" or "service", issue, cost?, booking_id?}` |
| `POST /repairs/{repair_id}/done` | repairs: update | `{cost?, completion_details?}` |
| `GET /tools` | tools: read, all rows | `{tools, rentals}`, with `late_days` for every tool that is out |
| `POST /tools/checkout` | tools: create | `{machine_id, farmer_id, days_booked, condition_out}` |
| `POST /tools/rentals/{rental_id}/checkin` | tools: update, all rows | `{condition_in, damage_fee?, assessed_late_days?, cleared_for_rental?}` |
| `GET /bills`, `GET /bills/{bill_id}` | bills: read | The list comes with `{summary: {total_due, total_paid, count}, items}` |
| `POST /bills/remind` | bills: update, all rows | `{bill_id}`, sends an app message and an SMS |
| `GET /payments`, `POST /payments` | payments: read, create | `{bill_id, amount, mode: "cash" or "upi"}` |

The machine list and "mark serviced" are in `routers/master_data.py`.

## Rules

- Only the operator who has the job can start, pause, resume or end it. Times come from the server,
  because the operator's pay is worked out from them.
- Ending a job needs the farmer's 4-digit code. It makes the bill, frees the machines, adds the hours
  to the machine **and** the tractor that pulled it, and sends the farmer the amount by SMS.
- An hourly bill is (end meter - start meter - stuck time) x rate. An acre bill is acres x rate. The
  farmer's group discount is the one saved with the booking. GST is 0.
- Stuck time counts in steps of 0.01 hour, so quantity x rate - discount is always exactly the amount.
- A machine is in repair while a breakdown or service is open, or when its service is due.
- A breakdown asks every farmer with a later booking on that machine: KEEP, NEW or CANCEL.
- An operator can report a breakdown only for a machine they have a job with. The job is found for them.
- A tool's deposit pays for rent, late days and damage. In the plan's example that is
  Rs 600 + 900 + 500 = 2,000, so the Rs 1,000 deposit is kept and Rs 1,000 goes on a bill.

## To confirm with the team

- Every day that has started after the due time counts as a full late day. Staff can send another number.
- A damaged tool stays "in repair" until staff mark it as available.
