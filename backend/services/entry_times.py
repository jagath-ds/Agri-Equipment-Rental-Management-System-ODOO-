from datetime import datetime

from config import IST
from core.errors import InvalidInput
from services.scheduling import ensure_ist


def choose_entry_time(sent, from_operator):
    now = datetime.now(IST)
    if sent is None or from_operator:
        return now
    sent = ensure_ist(sent)
    if sent > now:
        raise InvalidInput("The time cannot be in the future")
    return sent
