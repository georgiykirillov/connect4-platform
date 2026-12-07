from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from api.helpers import get_player, load_user, load_user_games
from api.schemas import BoardSettings, GameStatus, GameSummary, PlayerOut
from db.db import DB
from web.tables import Limit, Offset

users_router = APIRouter(prefix="/api/users")

Username = Annotated[str, Path(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")]


@users_router.get("/{username}", response_model=PlayerOut)
async def read_user(db: DB, username: Username):
    user = await load_user(db, username)

    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")

    return get_player(user.username)


@users_router.get("/{username}/games", response_model=list[GameSummary])
async def list_user_games(
    db: DB,
    username: Username,
    board_settings: Annotated[BoardSettings, Depends()],
    limit: Limit = 10,
    offset: Offset = 0,
    status: GameStatus | None = None,
):
    user = await load_user(db, username)

    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")

    return await load_user_games(db, user.username, board_settings, limit, offset, status)
