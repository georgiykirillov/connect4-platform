import json

from fastapi import HTTPException
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas import (
    BoardSettings,
    BoardState,
    GameMeta,
    GameStateResponse,
    GameStatus,
    GameSummary,
    MoveOut,
    PlayerOut,
    UserOut,
)
from db.db import GameRecord, User
from engine.game import Game


async def load_user(db: AsyncSession, username: str | None) -> User | None:
    if username is None:
        return None

    user = await db.scalar(select(User).where(User.username == username.lower()))

    return user


async def load_record(db: AsyncSession, game_id: int, lock: bool = False) -> GameRecord:
    query = select(GameRecord).where(GameRecord.id == game_id)
    if lock:
        query = query.with_for_update()
    record = await db.scalar(query)

    if record is None:
        raise HTTPException(status_code=404, detail="Игра не найдена.")

    return record


def get_user(user: User) -> UserOut:
    return UserOut(username=user.username)


def get_player(username: str | None) -> PlayerOut | None:
    if username is None:
        return None
    return PlayerOut(username=username)


def get_settings(record: GameRecord) -> BoardSettings:
    board = Game.from_dict(record.game_data).board
    return BoardSettings(width=board.width, height=board.height, modifiers=board.modifiers)


def parse_settings(
    width: int | None = None, height: int | None = None, modifiers: str | None = None
) -> BoardSettings:
    try:
        modifiers_parsed = json.loads(modifiers) if modifiers is not None else None
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="Неверный формат модификаторов.") from None

    if modifiers_parsed is not None and not isinstance(modifiers_parsed, dict):
        raise HTTPException(status_code=422, detail="Неверный формат модификаторов.")

    return BoardSettings(width=width, height=height, modifiers=modifiers_parsed)


def get_board(record: GameRecord) -> BoardState:
    board = Game.from_dict(record.game_data).board
    return BoardState(**get_settings(record).model_dump(), cells=board.cells)


def get_status(record: GameRecord) -> GameStatus:
    game = Game.from_dict(record.game_data)
    if record.player2 is None:
        return GameStatus.WAITING
    if game.finished:
        return GameStatus.FINISHED
    return GameStatus.IN_PROGRESS


def get_meta(record: GameRecord) -> GameMeta:
    game = Game.from_dict(record.game_data)
    return GameMeta(
        status=get_status(record),
        current_player=game.current_player,
        winner=game.winner,
        draw_offer=game.draw_offer,
    )


def get_summary(record: GameRecord) -> GameSummary:
    return GameSummary(
        game_id=record.id,
        game_meta=get_meta(record),
        board=get_board(record),
        player1=get_player(record.player1),
        player2=get_player(record.player2),
        creation_time=record.creation_time,
        finished_time=record.finished_time,
    )


def get_moves(record: GameRecord) -> list[MoveOut]:
    return [MoveOut(**move) for move in record.moves]


def get_state(record: GameRecord) -> GameStateResponse:
    return GameStateResponse(**get_summary(record).model_dump(), moves=get_moves(record))


async def load_list(db: AsyncSession, query: Select, limit: int, offset: int) -> list[GameSummary]:
    records = (
        await db.scalars(
            query.order_by(GameRecord.creation_time.desc()).limit(limit).offset(offset)
        )
    ).all()

    return [get_summary(record) for record in records]


def with_settings(query: Select, board_settings: BoardSettings) -> Select:
    if board_settings.width is not None:
        query = query.where(GameRecord.game_data["board"].contains({"width": board_settings.width}))

    if board_settings.height is not None:
        query = query.where(
            GameRecord.game_data["board"].contains({"height": board_settings.height})
        )

    if board_settings.modifiers is not None:
        for key, value in board_settings.modifiers.items():
            query = query.where(GameRecord.game_data["board"]["modifiers"].contains({key: value}))

    return query


async def load_open(
    db: AsyncSession,
    board_settings: BoardSettings,
    limit: int,
    offset: int,
) -> list[GameSummary]:
    query = with_settings(select(GameRecord).where(GameRecord.player2.is_(None)), board_settings)

    return await load_list(db, query, limit, offset)


async def load_user_games(
    db: AsyncSession,
    username: str,
    board_settings: BoardSettings,
    limit: int,
    offset: int,
    status: GameStatus | None,
) -> list[GameSummary]:
    query = with_settings(
        select(GameRecord).where(
            or_(GameRecord.player1 == username, GameRecord.player2 == username)
        ),
        board_settings,
    )

    if status == GameStatus.WAITING:
        query = query.where(GameRecord.player2.is_(None))
    elif status == GameStatus.IN_PROGRESS:
        query = query.where(GameRecord.player2.is_not(None), GameRecord.finished_time.is_(None))
    elif status == GameStatus.FINISHED:
        query = query.where(GameRecord.finished_time.is_not(None))

    return await load_list(db, query, limit, offset)
