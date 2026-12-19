"""
What:  The starting point of the backend. Creates the app and the database tables.
Why:   uvicorn (the program that runs our server) needs one "app" object to run.
Used by: uvicorn, with the command  uvicorn main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# models looks unused, but importing it is what tells Base about the 19 tables.
# Without this line create_all would create nothing.
import models  # noqa: F401
from config import settings
from database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Code before 'yield' runs once, when the server starts."""
    # Creates only the tables that are missing. It does NOT change a table that
    # already exists, so after editing a column in models.py the old table must
    # be dropped (from Phase 4 on, seed.py does that).
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Dharti Agri Rentals API", lifespan=lifespan)

# Browsers block a page on one address (localhost:5173) from calling an API on
# another (localhost:8000) unless the API allows it. This allows our frontend only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers (groups of API routes) are added here from Phase 2 on.
