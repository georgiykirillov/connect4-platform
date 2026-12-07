import os
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

hasher = PasswordHash.recommended()

SECRET_KEY = os.environ["SECRET_KEY"]
TOKEN_LIFE = timedelta(days=30)
DUMMY_HASH = hasher.hash("correcthorsebatterystaple")


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return hasher.verify(password, hashed)


def create_token(username: int) -> str:
    exp = datetime.now(UTC) + TOKEN_LIFE
    return jwt.encode({"sub": username, "exp": exp}, SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    username = payload.get("sub")
    return username if isinstance(username, str) else None
