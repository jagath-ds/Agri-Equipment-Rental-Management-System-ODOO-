-- PROPOSAL ONLY — do not apply until Member 1 reviews/approves.
-- Run duplicate preflight queries first. This file is deliberately not included
-- by backend/main.py or backend/schema.sql.

-- Job execution persistence: preserve the pause reason, precise elapsed stuck
-- time, last event/meter for regression checks, and billable time separately
-- from machines.engine_hours.
ALTER TABLE job_logs ADD COLUMN last_event_at TIMESTAMPTZ;
ALTER TABLE job_logs ADD COLUMN last_meter_reading NUMERIC(10,2);
ALTER TABLE job_logs ADD COLUMN pause_reason VARCHAR(20);
ALTER TABLE job_logs ADD COLUMN stuck_seconds NUMERIC(14,6) NOT NULL DEFAULT 0;
ALTER TABLE job_logs ADD COLUMN billable_hours NUMERIC(12,6);

-- Preserve the discount agreed when the booking was made, alongside its rate.
ALTER TABLE bookings ADD COLUMN group_discount_pct NUMERIC(5,2);
UPDATE bookings AS b
SET group_discount_pct = u.group_discount_pct
FROM users AS u
WHERE b.farmer_id = u.id AND b.group_discount_pct IS NULL;
ALTER TABLE bookings ALTER COLUMN group_discount_pct SET DEFAULT 0;
ALTER TABLE bookings ALTER COLUMN group_discount_pct SET NOT NULL;
ALTER TABLE bookings ADD CONSTRAINT bookings_group_discount_valid
    CHECK (group_discount_pct >= 0 AND group_discount_pct <= 100);

UPDATE job_logs
SET last_event_at = COALESCE(ended_at, paused_at, started_at),
    last_meter_reading = COALESCE(end_meter, start_meter),
    stuck_seconds = COALESCE(stuck_minutes, 0) * 60
WHERE last_event_at IS NULL OR last_meter_reading IS NULL;

-- Repair history needs the booking link and explicit completion information.
ALTER TABLE repairs ADD COLUMN related_booking_id INTEGER REFERENCES bookings(id);
ALTER TABLE repairs ADD COLUMN completed_at TIMESTAMPTZ;
ALTER TABLE repairs ADD COLUMN completion_details TEXT;

-- Save the contracted tool price at checkout so later price edits do not
-- rewrite old rentals. These columns remain nullable until legacy rows have an
-- agreed backfill; new checkouts must provide both values.
ALTER TABLE tool_rentals ADD COLUMN booked_days NUMERIC(10,2);
ALTER TABLE tool_rentals ADD COLUMN rental_rate NUMERIC(10,2);
ALTER TABLE tool_rentals ADD COLUMN late_fee_rate NUMERIC(10,2);
ALTER TABLE tool_rentals ADD COLUMN rental_charge NUMERIC(10,2);
ALTER TABLE tool_rentals ADD COLUMN deposit_applied NUMERIC(10,2) NOT NULL DEFAULT 0;

-- Prevent duplicates even if two application instances race. These statements
-- fail safely if legacy duplicate data exists; use the preflight queries below
-- and resolve duplicate rows before creating the indexes.
CREATE UNIQUE INDEX job_logs_one_per_booking ON job_logs (booking_id);
CREATE UNIQUE INDEX bills_one_per_booking ON bills (booking_id) WHERE booking_id IS NOT NULL;
CREATE UNIQUE INDEX bills_one_per_tool_rental ON bills (tool_rental_id) WHERE tool_rental_id IS NOT NULL;
CREATE UNIQUE INDEX tool_rentals_one_open_per_machine
    ON tool_rentals (machine_id) WHERE returned_at IS NULL;

ALTER TABLE payments ADD CONSTRAINT payments_amount_positive CHECK (amount > 0);
ALTER TABLE bills ADD CONSTRAINT bills_amounts_valid
    CHECK (amount >= 0 AND paid_amount >= 0 AND paid_amount <= amount);
ALTER TABLE tool_rentals ADD CONSTRAINT tool_rental_charges_nonnegative
    CHECK (deposit >= 0 AND late_fee >= 0 AND damage_fee >= 0 AND deposit_applied >= 0);
ALTER TABLE job_logs ADD CONSTRAINT job_log_elapsed_valid
    CHECK (stuck_seconds >= 0 AND (billable_hours IS NULL OR billable_hours >= 0));

-- Preflight before applying the unique indexes:
-- SELECT id, group_discount_pct FROM users WHERE group_discount_pct < 0 OR group_discount_pct > 100;
-- SELECT booking_id, count(*) FROM job_logs GROUP BY booking_id HAVING count(*) > 1;
-- SELECT booking_id, count(*) FROM bills WHERE booking_id IS NOT NULL GROUP BY booking_id HAVING count(*) > 1;
-- SELECT tool_rental_id, count(*) FROM bills WHERE tool_rental_id IS NOT NULL GROUP BY tool_rental_id HAVING count(*) > 1;
-- SELECT machine_id, count(*) FROM tool_rentals WHERE returned_at IS NULL GROUP BY machine_id HAVING count(*) > 1;

-- Before making booked_days/rental_rate/late_fee_rate NOT NULL for legacy rentals, Member 1
-- must choose a backfill policy. Current type rates cannot recover historical
-- rates after a price change, and due_at/out_at do not resolve partial-day rules.
