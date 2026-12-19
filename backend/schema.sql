CREATE TABLE IF NOT EXISTS roles (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        VARCHAR(20) NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS permissions (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_id     INTEGER NOT NULL REFERENCES roles(id),
    module      VARCHAR(30) NOT NULL,
    can_create  BOOLEAN NOT NULL DEFAULT FALSE,
    can_read    BOOLEAN NOT NULL DEFAULT FALSE,
    can_update  BOOLEAN NOT NULL DEFAULT FALSE,
    can_delete  BOOLEAN NOT NULL DEFAULT FALSE,
    scope       VARCHAR(10) NOT NULL DEFAULT 'own',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (role_id, module)
);

CREATE TABLE IF NOT EXISTS villages (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    district       VARCHAR(50) NOT NULL,
    bigha_to_acre  NUMERIC(6,4) NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name                VARCHAR(100) NOT NULL,
    name_hi             VARCHAR(100),
    preferred_lang      VARCHAR(2) NOT NULL DEFAULT 'hi',
    phone               VARCHAR(15) NOT NULL UNIQUE,
    password_hash       VARCHAR(255) NOT NULL,
    role_id             INTEGER NOT NULL REFERENCES roles(id),
    village_id          INTEGER REFERENCES villages(id),
    hourly_wage         NUMERIC(10,2),
    on_leave            BOOLEAN NOT NULL DEFAULT FALSE,
    group_discount_pct  NUMERIC(5,2) NOT NULL DEFAULT 0,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fields (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    farmer_id   INTEGER NOT NULL REFERENCES users(id),
    village_id  INTEGER NOT NULL REFERENCES villages(id),
    name        VARCHAR(100) NOT NULL,
    acres       NUMERIC(10,2) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS machine_types (
    id                      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name                    VARCHAR(50) NOT NULL UNIQUE,
    unit                    VARCHAR(10) NOT NULL,
    rate                    NUMERIC(10,2) NOT NULL,
    needs_tractor           BOOLEAN NOT NULL DEFAULT FALSE,
    service_interval_hours  NUMERIC(10,2),
    is_small_tool           BOOLEAN NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS machines (
    id                    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_id               INTEGER NOT NULL REFERENCES machine_types(id),
    code                  VARCHAR(20) NOT NULL UNIQUE,
    status                VARCHAR(20) NOT NULL DEFAULT 'available',
    engine_hours          NUMERIC(10,2) NOT NULL DEFAULT 0,
    service_due_at_hours  NUMERIC(10,2),
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bookings (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    farmer_id           INTEGER NOT NULL REFERENCES users(id),
    field_id            INTEGER NOT NULL REFERENCES fields(id),
    machine_type_id     INTEGER NOT NULL REFERENCES machine_types(id),
    machine_id          INTEGER NOT NULL REFERENCES machines(id),
    tractor_id          INTEGER REFERENCES machines(id),
    operator_id         INTEGER REFERENCES users(id),
    crop                VARCHAR(50),
    start_at            TIMESTAMPTZ NOT NULL,
    end_at              TIMESTAMPTZ NOT NULL,
    rate                NUMERIC(10,2) NOT NULL,
    group_discount_pct  NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (group_discount_pct BETWEEN 0 AND 100),
    status              VARCHAR(20) NOT NULL DEFAULT 'booked',
    job_code            VARCHAR(4) NOT NULL,
    queue_no            INTEGER NOT NULL,
    created_by          INTEGER NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS job_logs (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id          INTEGER NOT NULL UNIQUE REFERENCES bookings(id),
    started_at          TIMESTAMPTZ NOT NULL,
    start_meter         NUMERIC(10,2) NOT NULL,
    ended_at            TIMESTAMPTZ,
    end_meter           NUMERIC(10,2),
    acres_covered       NUMERIC(10,2),
    photo_path          VARCHAR(255),
    paused_at           TIMESTAMPTZ,
    pause_reason        VARCHAR(20),
    paused_meter        NUMERIC(10,2),
    stuck_minutes       INTEGER NOT NULL DEFAULT 0,
    stuck_seconds       NUMERIC(14,6) NOT NULL DEFAULT 0 CHECK (stuck_seconds >= 0),
    billable_hours      NUMERIC(10,2) CHECK (billable_hours >= 0),
    last_event_at       TIMESTAMPTZ,
    last_meter_reading  NUMERIC(10,2),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS diesel_entries (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    machine_id  INTEGER NOT NULL REFERENCES machines(id),
    booking_id  INTEGER REFERENCES bookings(id),
    litres      NUMERIC(10,2) NOT NULL,
    cost        NUMERIC(10,2) NOT NULL,
    added_by    INTEGER NOT NULL REFERENCES users(id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS repairs (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    machine_id          INTEGER NOT NULL REFERENCES machines(id),
    related_booking_id  INTEGER REFERENCES bookings(id),
    type                VARCHAR(20) NOT NULL,
    issue               TEXT NOT NULL,
    cost                NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (cost >= 0),
    status              VARCHAR(20) NOT NULL DEFAULT 'open',
    reported_by         INTEGER NOT NULL REFERENCES users(id),
    completed_at        TIMESTAMPTZ,
    completion_details  TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tool_rentals (
    id               INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    machine_id       INTEGER NOT NULL REFERENCES machines(id),
    farmer_id        INTEGER NOT NULL REFERENCES users(id),
    out_at           TIMESTAMPTZ NOT NULL,
    due_at           TIMESTAMPTZ NOT NULL,
    returned_at      TIMESTAMPTZ,
    booked_days      NUMERIC(10,2) NOT NULL,
    rental_rate      NUMERIC(10,2) NOT NULL,
    late_fee_rate    NUMERIC(10,2) NOT NULL,
    condition_out    TEXT NOT NULL,
    condition_in     TEXT,
    deposit          NUMERIC(10,2) NOT NULL DEFAULT 1000 CHECK (deposit >= 0),
    rental_charge    NUMERIC(10,2),
    late_fee         NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (late_fee >= 0),
    damage_fee       NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (damage_fee >= 0),
    deposit_applied  NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (deposit_applied >= 0),
    refund           NUMERIC(10,2),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bills (
    id              INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    farmer_id       INTEGER NOT NULL REFERENCES users(id),
    booking_id      INTEGER UNIQUE REFERENCES bookings(id),
    tool_rental_id  INTEGER UNIQUE REFERENCES tool_rentals(id),
    description     TEXT NOT NULL,
    qty             NUMERIC(10,2) NOT NULL,
    unit            VARCHAR(10) NOT NULL,
    rate            NUMERIC(10,2) NOT NULL,
    discount        NUMERIC(10,2) NOT NULL DEFAULT 0,
    amount          NUMERIC(10,2) NOT NULL,
    paid_amount     NUMERIC(10,2) NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT 'unpaid',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (paid_amount >= 0 AND paid_amount <= amount)
);

CREATE TABLE IF NOT EXISTS payments (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    bill_id      INTEGER NOT NULL REFERENCES bills(id),
    amount       NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    mode         VARCHAR(10) NOT NULL,
    received_by  INTEGER NOT NULL REFERENCES users(id),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS finances (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type           VARCHAR(20) NOT NULL,
    machine_id     INTEGER REFERENCES machines(id),
    title          VARCHAR(200) NOT NULL,
    amount         NUMERIC(10,2) NOT NULL,
    due_date       DATE NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'pending',
    interest_part  NUMERIC(10,2),
    paid_at        TIMESTAMPTZ,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS callbacks (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    phone       VARCHAR(15) NOT NULL,
    farmer_id   INTEGER REFERENCES users(id),
    note        TEXT,
    tries       INTEGER NOT NULL DEFAULT 0,
    status      VARCHAR(20) NOT NULL DEFAULT 'open',
    booking_id  INTEGER REFERENCES bookings(id),
    created_by  INTEGER REFERENCES users(id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sms_messages (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    direction           VARCHAR(5) NOT NULL,
    phone               VARCHAR(15) NOT NULL,
    user_id             INTEGER REFERENCES users(id),
    text                TEXT NOT NULL,
    status              VARCHAR(20) NOT NULL,
    gateway_message_id  VARCHAR(100) UNIQUE,
    error               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS notifications (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    booking_id  INTEGER REFERENCES bookings(id),
    type        VARCHAR(20) NOT NULL,
    text_hi     TEXT NOT NULL,
    text_en     TEXT NOT NULL,
    response    VARCHAR(20),
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    module      VARCHAR(30) NOT NULL,
    record_id   INTEGER NOT NULL,
    action      VARCHAR(10) NOT NULL,
    details     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE job_logs ADD COLUMN IF NOT EXISTS paused_meter NUMERIC(10,2);

CREATE INDEX IF NOT EXISTS ix_bookings_machine_start ON bookings (machine_id, start_at);
CREATE INDEX IF NOT EXISTS ix_bookings_operator_start ON bookings (operator_id, start_at);
CREATE INDEX IF NOT EXISTS ix_bills_farmer_id ON bills (farmer_id);
CREATE INDEX IF NOT EXISTS ix_bills_status ON bills (status);
CREATE INDEX IF NOT EXISTS ix_payments_bill_id ON payments (bill_id);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_rental_per_tool ON tool_rentals (machine_id) WHERE returned_at IS NULL;
CREATE INDEX IF NOT EXISTS ix_fields_farmer_id ON fields (farmer_id);
CREATE INDEX IF NOT EXISTS ix_bookings_farmer_id ON bookings (farmer_id);
CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications (user_id);
