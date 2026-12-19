"""
What:  All 19 database tables. One class = one table, one attribute = one column.
Why:   Keeping them in one file means there is one place to see how data is stored.
Used by: every router and service, and seed.py. Only Member 1 edits this file.

How to read a column:
    village_id: Mapped[int | None] = mapped_column(ForeignKey("villages.id"))
    - Mapped[int]         the column must have a value
    - Mapped[int | None]  the column may be empty (NULL)
    - ForeignKey          the value must be the id of a real row in that other table

Rules followed in every table:
    - Money, acres and engine hours use Numeric, never Float. Float stores 0.1 only
      approximately, so totals can be wrong by a paisa. Numeric is exact.
    - Times have a timezone and are kept in UTC. The frontend shows them in IST.
    - Status columns are plain text. The allowed values are written next to them and
      are checked by the Pydantic schemas before anything is saved.
    - created_at is filled in by the database, so every row has one even if the code
      forgets to set it.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

# 10 digits in total, 2 of them after the decimal point: up to 99,999,999.99
MONEY = Numeric(10, 2)
QUANTITY = Numeric(10, 2)  # acres, engine hours, litres
TIMESTAMP = DateTime(timezone=True)


# ---------- People and permissions ----------


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)  # admin, owner, staff, operator, farmer
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Permission(Base):
    """One row = what one role may do in one module (for example staff + bookings)."""

    __tablename__ = "permissions"
    # Two rows for the same role and module could contradict each other, so the
    # database refuses the second one. It also makes the lookup on every request fast.
    __table_args__ = (UniqueConstraint("role_id", "module"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    module: Mapped[str] = mapped_column(String(30))
    # Everything starts as False: a forgotten setting blocks access, never gives it.
    can_create: Mapped[bool] = mapped_column(default=False)
    can_read: Mapped[bool] = mapped_column(default=False)
    can_update: Mapped[bool] = mapped_column(default=False)
    can_delete: Mapped[bool] = mapped_column(default=False)
    scope: Mapped[str] = mapped_column(String(10), default="own")  # all | own
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Village(Base):
    __tablename__ = "villages"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    district: Mapped[str] = mapped_column(String(50))
    # A bigha is a different size from place to place, so each village has its own
    # number. 4 decimals, because a rounding error here would be multiplied by every
    # bigha in a field.
    bigha_to_acre: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class User(Base):
    """Everyone who can log in. Farmers, staff and operators differ only by role."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # Unique because the phone number is the login, and because two accounts for one
    # farmer would split their dues in two.
    phone: Mapped[str] = mapped_column(String(15), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    village_id: Mapped[int | None] = mapped_column(ForeignKey("villages.id"))
    hourly_wage: Mapped[Decimal | None] = mapped_column(MONEY)  # operators only
    on_leave: Mapped[bool] = mapped_column(default=False)
    group_discount_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)  # farmers only
    # We switch users off instead of deleting them, so old bills still have an owner.
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())

    # The role name is needed on every request, so user.role.name saves a join each time.
    role: Mapped["Role"] = relationship()
    # The village name is shown next to the user on most screens.
    village: Mapped["Village | None"] = relationship()


class FarmField(Base):
    """A farmer's field. Saved once, so a returning farmer never repeats its size."""

    # Called FarmField, not Field, because Pydantic already has something named Field
    # and both are often needed in the same file.
    __tablename__ = "fields"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    # The field's own village, because a farmer can own land outside their home village.
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"))
    name: Mapped[str] = mapped_column(String(100))
    acres: Mapped[Decimal] = mapped_column(QUANTITY)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


# ---------- Machines ----------


class MachineType(Base):
    """A kind of machine and its price. All 8 tractors share one row here."""

    __tablename__ = "machine_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    unit: Mapped[str] = mapped_column(String(10))  # hour | acre | day
    rate: Mapped[Decimal] = mapped_column(MONEY)  # price per unit
    # True for seed drills and straw reapers: booking one must also block a tractor.
    needs_tractor: Mapped[bool] = mapped_column(default=False)
    # Empty for small tools, which have no engine-hour service.
    service_interval_hours: Mapped[Decimal | None] = mapped_column(QUANTITY)
    is_small_tool: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Machine(Base):
    """One physical machine or tool."""

    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(primary_key=True)
    type_id: Mapped[int] = mapped_column(ForeignKey("machine_types.id"))
    code: Mapped[str] = mapped_column(String(20), unique=True)  # TR-01, SD-02, SP-05
    status: Mapped[str] = mapped_column(String(20), default="available")  # available | busy | in_repair
    engine_hours: Mapped[Decimal] = mapped_column(QUANTITY, default=0)
    service_due_at_hours: Mapped[Decimal | None] = mapped_column(QUANTITY)  # empty for small tools
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())

    # A machine's name, rate and unit live on its type, so machine.type is used a lot.
    type: Mapped["MachineType"] = relationship()


# ---------- Bookings and jobs ----------


class Booking(Base):
    __tablename__ = "bookings"
    # The double-booking check asks "what else does this machine (or operator) have
    # around this time?". These indexes let Postgres answer without reading every booking.
    __table_args__ = (
        Index("ix_bookings_machine_start", "machine_id", "start_at"),
        Index("ix_bookings_operator_start", "operator_id", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    field_id: Mapped[int] = mapped_column(ForeignKey("fields.id"))
    machine_type_id: Mapped[int] = mapped_column(ForeignKey("machine_types.id"))
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    # The tractor that pulls a seed drill or straw reaper. Empty for other machines.
    tractor_id: Mapped[int | None] = mapped_column(ForeignKey("machines.id"))
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    crop: Mapped[str | None] = mapped_column(String(50))  # empty when booked by SMS, which has no crop
    start_at: Mapped[datetime] = mapped_column(TIMESTAMP)
    end_at: Mapped[datetime] = mapped_column(TIMESTAMP)
    # Copied from machine_types when booked, so a later price change does not alter
    # what this farmer was promised.
    rate: Mapped[Decimal] = mapped_column(MONEY)
    status: Mapped[str] = mapped_column(String(20), default="booked")  # booked | in_progress | done | cancelled
    # Text, not a number, because 0427 as a number would become 427.
    job_code: Mapped[str] = mapped_column(String(4))
    queue_no: Mapped[int]
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))  # the farmer, or staff on a call
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())

    # Booking lists, the schedule board and the operator's day plan all show these names.
    # foreign_keys is needed where a booking points to the same table more than once:
    # it tells SQLAlchemy which of the columns to follow.
    farmer: Mapped["User"] = relationship(foreign_keys=[farmer_id])
    operator: Mapped["User | None"] = relationship(foreign_keys=[operator_id])
    machine: Mapped["Machine"] = relationship(foreign_keys=[machine_id])
    field: Mapped["FarmField"] = relationship()


class JobLog(Base):
    """What really happened in the field. The bill is worked out from this."""

    __tablename__ = "job_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"))
    started_at: Mapped[datetime] = mapped_column(TIMESTAMP)
    start_meter: Mapped[Decimal] = mapped_column(QUANTITY)
    # The columns below stay empty until the operator presses End.
    ended_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)
    end_meter: Mapped[Decimal | None] = mapped_column(QUANTITY)
    acres_covered: Mapped[Decimal | None] = mapped_column(QUANTITY)
    photo_path: Mapped[str | None] = mapped_column(String(255))  # the photo itself is a file on disk
    # paused_at is set while the machine is stuck. On Resume, the time since then is
    # added to stuck_minutes and paused_at is emptied, so many pauses fit in one row.
    paused_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)
    stuck_minutes: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class DieselEntry(Base):
    __tablename__ = "diesel_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id"))  # empty if filled between jobs
    litres: Mapped[Decimal] = mapped_column(QUANTITY)
    cost: Mapped[Decimal] = mapped_column(MONEY)
    added_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Repair(Base):
    """Breakdowns and regular services."""

    __tablename__ = "repairs"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    type: Mapped[str] = mapped_column(String(20))  # breakdown | service
    issue: Mapped[str] = mapped_column(Text)
    cost: Mapped[Decimal] = mapped_column(MONEY, default=0)  # not known yet when first reported
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | done
    reported_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class ToolRental(Base):
    """A sprayer or pump taken home by a farmer."""

    __tablename__ = "tool_rentals"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    out_at: Mapped[datetime] = mapped_column(TIMESTAMP)
    due_at: Mapped[datetime] = mapped_column(TIMESTAMP)
    returned_at: Mapped[datetime | None] = mapped_column(TIMESTAMP)  # empty = still with the farmer
    condition_out: Mapped[str] = mapped_column(Text)
    condition_in: Mapped[str | None] = mapped_column(Text)
    # Saved on each rental, so changing the deposit later does not affect old ones.
    deposit: Mapped[Decimal] = mapped_column(MONEY, default=1000)
    late_fee: Mapped[Decimal] = mapped_column(MONEY, default=0)
    damage_fee: Mapped[Decimal] = mapped_column(MONEY, default=0)
    refund: Mapped[Decimal | None] = mapped_column(MONEY)  # empty until the tool is returned
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


# ---------- Money ----------


class Bill(Base):
    """One bill for one job or one tool rental. The khata is simply all unpaid bills."""

    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # A bill comes from a job or from a tool rental, so one of these two is filled in.
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id"))
    tool_rental_id: Mapped[int | None] = mapped_column(ForeignKey("tool_rentals.id"))
    description: Mapped[str] = mapped_column(Text)
    qty: Mapped[Decimal] = mapped_column(QUANTITY)
    unit: Mapped[str] = mapped_column(String(10))  # hour | acre | day
    rate: Mapped[Decimal] = mapped_column(MONEY)
    discount: Mapped[Decimal] = mapped_column(MONEY, default=0)  # in rupees, not percent
    # The final amount to pay. No GST column, because machine hire for farming has no GST.
    amount: Mapped[Decimal] = mapped_column(MONEY)
    # Total of this bill's payments, kept here so finding dues does not need to add up
    # payments every time. It must be updated together with each new payment.
    paid_amount: Mapped[Decimal] = mapped_column(MONEY, default=0)
    status: Mapped[str] = mapped_column(String(20), default="unpaid", index=True)  # unpaid | partly_paid | paid
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Payment(Base):
    """One row per payment, so a bill can be paid in several parts."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    bill_id: Mapped[int] = mapped_column(ForeignKey("bills.id"))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    mode: Mapped[str] = mapped_column(String(10))  # cash | upi
    received_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Finance(Base):
    """The owner's loan EMIs (monthly instalments) and the harvester subsidy claim."""

    __tablename__ = "finances"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(20))  # loan_emi | subsidy
    machine_id: Mapped[int | None] = mapped_column(ForeignKey("machines.id"))
    title: Mapped[str] = mapped_column(String(200))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    due_date: Mapped[date] = mapped_column(Date)  # a day, not a moment, so no time or timezone
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | paid | received
    # Only the interest in an EMI is a real cost. The rest pays back the loan itself.
    interest_part: Mapped[Decimal | None] = mapped_column(MONEY)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


# ---------- Calls and messages ----------


class Callback(Base):
    """A missed call, or an SMS we could not understand, that staff must call back."""

    __tablename__ = "callbacks"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(15))
    farmer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # empty if the number is unknown
    note: Mapped[str | None] = mapped_column(Text)
    tries: Mapped[int] = mapped_column(default=0)  # goes up each time the farmer cannot be reached
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | done
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id"))  # set if the call led to a booking
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # empty when an incoming SMS created it
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class SmsMessage(Base):
    """Every SMS in or out, including failed ones, so nothing is lost silently."""

    __tablename__ = "sms_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    direction: Mapped[str] = mapped_column(String(5))  # in | out
    phone: Mapped[str] = mapped_column(String(15))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20))  # sent | failed | received
    # The gateway may deliver the same SMS twice. Because this is unique, the second
    # copy cannot create a second booking. (Many rows may still leave it empty.)
    gateway_message_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


class Notification(Base):
    """A message shown inside the app, in Hindi and English."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id"))
    type: Mapped[str] = mapped_column(String(20))  # confirm | rain | repair | straw_reaper | reminder
    text_hi: Mapped[str] = mapped_column(Text)
    text_en: Mapped[str] = mapped_column(Text)
    response: Mapped[str | None] = mapped_column(String(20))  # keep | reschedule | cancel, empty = no reply yet
    is_read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())


# ---------- History ----------


class AuditLog(Base):
    """Who changed what, and when."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    module: Mapped[str] = mapped_column(String(30))
    # Not a ForeignKey, because it can point to any table, depending on module.
    record_id: Mapped[int]
    action: Mapped[str] = mapped_column(String(10))  # create | update | delete
    # JSON, because each kind of change has different details to remember.
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.now())
