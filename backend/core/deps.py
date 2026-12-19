from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

from core.security import decode_token
from database import get_db
from queries import users as users_q

bearer = HTTPBearer(auto_error=False)


def get_current_user(credentials=Depends(bearer), conn=Depends(get_db)):
    user_id = decode_token(credentials.credentials) if credentials else None
    user = users_q.find_user_by_id(conn, user_id) if user_id else None
    if user is None or not user["is_active"]:
        raise HTTPException(401, "Please log in again.")
    return user
