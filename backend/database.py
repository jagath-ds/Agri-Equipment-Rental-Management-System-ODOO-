"""
What:  Connects to PostgreSQL and gives each API request its own database session.
Why:   The connection is set up once, here, so no other file has to know about it.
Used by: models.py (Base), main.py (engine), seed.py (SessionLocal), and every
         router in the project (get_db).

Engine  = the shared pool of open connections to the database.
Session = one conversation with the database. Changes in it are saved together
          by commit(), or thrown away together by rollback().
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import settings

engine = create_engine(
    settings.database_url,
    # Checks that a connection is still alive before using it, so restarting
    # Postgres doesn't make the next request fail.
    pool_pre_ping=True,
    # Without this, times come back in the timezone of whichever laptop runs
    # Postgres. With it, everyone always gets UTC.
    connect_args={"options": "-c timezone=UTC"},
)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Every table class inherits from this, which is how SQLAlchemy knows about it."""


def get_db():
    """Give a route a session, and always close it when the request ends.

    Use it in a route like this:  db: Session = Depends(get_db)

    It never commits for you. The route calls db.commit() itself, so a change and
    its audit log line are saved together or not at all.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        # Runs even if the route crashed. Closing also undoes anything that was
        # not committed, so a half-finished change is never saved.
        db.close()
