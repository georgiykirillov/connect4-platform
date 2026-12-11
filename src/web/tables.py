from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.helpers import (
    get_state,
    get_status,
    load_open,
    load_record,
    parse_settings,
)
from api.schemas import BoardSettings, GameStateResponse, GameStatus, GameSummary, MoveRequest
from db.db import DB, GameRecord, SessionLocal, User
from db.security import decode_token
from engine.game import Game
from web.auth import CurrentUser
from web.config import ALLOWED_ORIGINS, COOKIE_NAME, Limit, Offset

games_router = APIRouter(prefix="/api/games")
ws_router = APIRouter(prefix="/ws")


connections: dict[int, set[WebSocket]] = {}


def get_seat(record: GameRecord, username: str) -> Literal[1, 2] | None:
    if record.player1 == username:
        return 1
    if record.player2 == username:
        return 2
    return None


async def load_active_game(db: AsyncSession, username: str) -> GameRecord | None:
    return await db.scalar(
        select(GameRecord).where(
            GameRecord.finished_time.is_(None),
            or_(GameRecord.player1 == username, GameRecord.player2 == username),
        )
    )


async def load_running(
    db: AsyncSession, game_id: int, username: str
) -> tuple[GameRecord, Game, Literal[1, 2]]:
    record = await load_record(db, game_id, lock=True)
    game = Game.from_dict(record.game_data)
    seat = get_seat(record, username)
    status = get_status(record)

    if seat is None:
        raise HTTPException(status_code=403, detail="Вы не участвуете в этой игре.")
    if status == GameStatus.WAITING:
        raise HTTPException(status_code=400, detail="Ожидание второго игрока.")
    if status == GameStatus.FINISHED:
        raise HTTPException(status_code=400, detail="Игра завершена.")

    return record, game, seat


async def broadcast(game_id: int, state: GameStateResponse) -> None:
    payload = {"type": "state", "state": state.model_dump(mode="json")}
    for websocket in list(connections.get(game_id, set())):
        try:
            await websocket.send_json(payload)
        except Exception:
            connections.get(game_id, set()).discard(websocket)


async def broadcast_delete(game_id: int) -> None:
    payload = {"type": "delete"}
    for websocket in list(connections.get(game_id, set())):
        try:
            await websocket.send_json(payload)
            await websocket.close(code=4004)
        except Exception:
            connections.get(game_id, set()).discard(websocket)


async def save_state(db: AsyncSession, record: GameRecord, game: Game) -> GameStateResponse:
    record.game_data = game.to_dict()
    if game.finished:
        record.finished_time = datetime.now(UTC)

    await db.commit()

    state = get_state(record)
    await broadcast(record.id, state)
    return state


async def lock_user(db: AsyncSession, user_id: int) -> None:
    await db.execute(select(User.id).where(User.id == user_id).with_for_update())


@games_router.post("", response_model=GameStateResponse)
async def create_game(db: DB, user: CurrentUser):
    await lock_user(db, user.id)

    record = await load_active_game(db, user.username)
    if record is None:
        record = GameRecord(player1=user.username, game_data=Game().to_dict(), moves=[])
        db.add(record)
        await db.commit()

    return get_state(record)


@games_router.get("", response_model=list[GameSummary])
async def list_games(
    db: DB,
    board_settings: Annotated[BoardSettings, Depends(parse_settings)],
    limit: Limit = 10,
    offset: Offset = 0,
):
    return await load_open(db, board_settings, limit, offset)


@games_router.get("/{game_id}", response_model=GameStateResponse)
async def read_game(db: DB, game_id: int):
    return get_state(await load_record(db, game_id))


@games_router.post("/{game_id}/join", response_model=GameStateResponse)
async def join_game(db: DB, user: CurrentUser, game_id: int):
    await lock_user(db, user.id)

    record = await load_record(db, game_id, lock=True)

    if record.player1 == user.username:
        raise HTTPException(status_code=400, detail="Нельзя играть против себя.")
    if record.player2 is not None:
        raise HTTPException(
            status_code=409, detail="Эта комната уже заполнена, вы можете наблюдать."
        )
    if await load_active_game(db, user.username) is not None:
        raise HTTPException(status_code=409, detail="Сначала закончите текущую игру.")

    record.player2 = user.username
    await db.commit()

    state = get_state(record)
    await broadcast(game_id, state)
    return state


@games_router.post("/{game_id}/move", response_model=GameStateResponse)
async def make_move(db: DB, user: CurrentUser, game_id: int, request: MoveRequest):
    record, game, seat = await load_running(db, game_id, user.username)

    if game.current_player != seat:
        raise HTTPException(status_code=403, detail="Сейчас ход другого игрока.")
    if not game.make_move(request.column):
        raise HTTPException(status_code=400, detail="Сюда нельзя поставить фишку.")

    move = {
        "player": seat,
        "column": request.column,
        "creation_time": datetime.now(UTC).isoformat(),
    }
    record.moves = [*record.moves, move]

    return await save_state(db, record, game)


@games_router.post("/{game_id}/resign", response_model=GameStateResponse)
async def resign_game(db: DB, user: CurrentUser, game_id: int):
    record, game, seat = await load_running(db, game_id, user.username)

    game.resign(seat)
    return await save_state(db, record, game)


@games_router.post("/{game_id}/draw", response_model=GameStateResponse)
async def offer_draw(db: DB, user: CurrentUser, game_id: int):
    record, game, seat = await load_running(db, game_id, user.username)

    if game.draw_offer == seat:
        raise HTTPException(status_code=409, detail="Вы уже предложили ничью.")
    if game.draw_offer != 0:
        raise HTTPException(status_code=409, detail="Соперник уже предложил ничью, прими её.")

    game.offer_draw(seat)
    return await save_state(db, record, game)


@games_router.post("/{game_id}/draw/accept", response_model=GameStateResponse)
async def accept_draw(db: DB, user: CurrentUser, game_id: int):
    record, game, seat = await load_running(db, game_id, user.username)

    if game.draw_offer in (0, seat):
        raise HTTPException(status_code=409, detail="Соперник не предлагал ничью.")

    game.accept_draw(seat)
    return await save_state(db, record, game)


@games_router.delete("/{game_id}", status_code=204)
async def cancel_game(db: DB, user: CurrentUser, game_id: int):
    record = await load_record(db, game_id, lock=True)
    status = get_status(record)

    if record.player1 != user.username:
        raise HTTPException(status_code=403, detail="Отменить можно только свою игру.")
    if status != GameStatus.WAITING:
        raise HTTPException(status_code=409, detail="Игра уже началась.")

    await db.delete(record)
    await db.commit()
    await broadcast_delete(game_id)


@ws_router.websocket("/games/{game_id}")
async def game_ws(websocket: WebSocket, game_id: int):
    username = decode_token(websocket.cookies.get(COOKIE_NAME, ""))

    if username is None or websocket.headers.get("origin") not in ALLOWED_ORIGINS:
        await websocket.close(code=4401)
        return

    await websocket.accept()

    try:
        connections.setdefault(game_id, set()).add(websocket)

        async with SessionLocal() as db:
            record = await db.get(GameRecord, game_id)

            if record is None:
                await websocket.close(code=4404)
                return

            state = get_state(record)

        await websocket.send_json({"type": "init", "state": state.model_dump(mode="json")})

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        pass

    finally:
        group = connections.get(game_id)
        if group is not None:
            group.discard(websocket)
            if not group:
                connections.pop(game_id)
