import os
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError

from api.helpers import get_user, load_user
from api.schemas import Credentials, UserOut
from db.db import DB, User
from db.security import (
    DUMMY_HASH,
    TOKEN_LIFE,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)

COOKIE_NAME = "session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") == "1"

auth_router = APIRouter(prefix="/api/auth")


def set_session(response: Response, username: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        create_token(username),
        max_age=int(TOKEN_LIFE.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
    )


async def get_current_user(
    db: DB,
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> User:
    username = decode_token(token) if token is not None else None
    user = await load_user(db, username) if username is not None else None

    if user is None:
        raise HTTPException(status_code=401, detail="Не авторизован.")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


@auth_router.post("/register", response_model=UserOut, status_code=201)
async def register(
    db: DB,
    creds: Credentials,
    response: Response,
):
    user = User(username=creds.username.lower(), password_hash=hash_password(creds.password))
    db.add(user)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Имя уже занято.") from None

    set_session(response, user.username)
    return get_user(user)


@auth_router.post("/login", response_model=UserOut)
async def login(
    db: DB,
    creds: Credentials,
    response: Response,
):
    user = await load_user(db, creds.username)
    password_correct = verify_password(creds.password, user.password_hash if user else DUMMY_HASH)

    if user is None or not password_correct:
        raise HTTPException(status_code=401, detail="Неверный логин или пароль.")

    set_session(response, user.username)
    return get_user(user)


@auth_router.post("/logout", status_code=204)
async def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)


@auth_router.get("/me", response_model=UserOut)
async def me(db: DB, response: Response, user: CurrentUser):
    set_session(response, user.username)
    return get_user(user)
