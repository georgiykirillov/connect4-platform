from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    username: str


class PlayerOut(BaseModel):
    username: str


class MoveRequest(BaseModel):
    column: int


class MoveOut(BaseModel):
    player: Literal[1, 2]
    column: int
    creation_time: datetime


class BoardSettings(BaseModel):
    width: int | None = None
    height: int | None = None
    modifiers: dict[str, Any] | None = None


class BoardState(BoardSettings):
    cells: list[list[Literal[0, 1, 2]]]


class GameStatus(str, Enum):
    WAITING = "waiting"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"


class GameMeta(BaseModel):
    status: GameStatus
    current_player: Literal[1, 2]
    winner: Literal[0, 1, 2]
    draw_offer: Literal[0, 1, 2]


class GameSummary(BaseModel):
    game_id: int
    game_meta: GameMeta
    board: BoardState
    player1: PlayerOut | None
    player2: PlayerOut | None
    creation_time: datetime
    finished_time: datetime | None


class GameStateResponse(GameSummary):
    moves: list[MoveOut]
