from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from core.errors import AppError
from database import create_tables, pool
from routers import (
    auth,
    bills,
    bookings,
    callbacks,
    diesel,
    farmers,
    fields,
    finances,
    jobs,
    logs,
    master_data,
    notifications,
    payments,
    permissions,
    repairs,
    reports,
    sms,
    system,
    tools,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open(wait=True)
    with pool.connection() as conn:
        create_tables(conn)
    yield
    pool.close()


app = FastAPI(title="Dharti Agri Rentals API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
def handle_app_error(request, error):
    return JSONResponse({"detail": error.message, **error.extra}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
def handle_invalid_request(request, error):
    first = error.errors()[0]
    field = first["loc"][-1]
    message = first["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": f"{field}: {message}"}, status_code=422)


@app.exception_handler(psycopg.errors.ForeignKeyViolation)
def handle_broken_link(request, error):
    message = "This is linked to a record that does not exist, or is still used by others."
    return JSONResponse({"detail": message}, status_code=409)


@app.exception_handler(psycopg.DataError)
def handle_invalid_value(request, error):
    return JSONResponse({"detail": "One of the values is not valid."}, status_code=400)


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(permissions.router)
app.include_router(master_data.router)
app.include_router(logs.router)
app.include_router(system.router)
app.include_router(farmers.router)
app.include_router(fields.router)
app.include_router(bookings.router)
app.include_router(callbacks.router)
app.include_router(notifications.router)
app.include_router(jobs.router)
app.include_router(diesel.router)
app.include_router(repairs.router)
app.include_router(tools.router)
app.include_router(bills.router)
app.include_router(payments.router)
app.include_router(reports.router)
app.include_router(finances.router)
app.include_router(sms.router)
