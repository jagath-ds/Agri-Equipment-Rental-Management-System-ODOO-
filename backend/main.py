from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from core.errors import AppError
from database import pool
from routers import auth, logs, master_data, permissions, system, users

SCHEMA_FILE = Path(__file__).parent / "schema.sql"


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open(wait=True)
    with pool.connection() as conn:
        conn.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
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
    return JSONResponse({"detail": error.message}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
def handle_invalid_request(request, error):
    first = error.errors()[0]
    field = first["loc"][-1]
    message = first["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": f"{field}: {message}"}, status_code=422)


@app.exception_handler(psycopg.DataError)
def handle_invalid_value(request, error):
    return JSONResponse({"detail": "One of the values is not valid."}, status_code=400)


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(permissions.router)
app.include_router(master_data.router)
app.include_router(logs.router)
app.include_router(system.router)
