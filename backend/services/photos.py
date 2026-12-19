import re
from pathlib import Path
from uuid import uuid4

from core.errors import InvalidInput, NotFound

UPLOADS = Path(__file__).parent.parent / "uploads"
MAX_BYTES = 10 * 1024 * 1024
SAVED_NAME = re.compile(r"[0-9a-f]{32}\.(jpg|png|webp)")


def find_type(content):
    if content.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    raise InvalidInput("Send a JPG, PNG or WEBP photo")


def save_photo(content):
    if len(content) > MAX_BYTES:
        raise InvalidInput("The photo is larger than 10 MB")
    name = f"{uuid4().hex}.{find_type(content)}"
    UPLOADS.mkdir(exist_ok=True)
    (UPLOADS / name).write_bytes(content)
    return name


def is_saved(name):
    return bool(name and SAVED_NAME.fullmatch(name) and (UPLOADS / name).is_file())


def find_photo(name):
    if not is_saved(name):
        raise NotFound("There is no photo for this job")
    return UPLOADS / name


def remove_photo(name):
    if is_saved(name):
        (UPLOADS / name).unlink()
