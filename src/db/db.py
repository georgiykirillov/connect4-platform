import os
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

engine = create_async_engine(os.environ["DATABASE_URL"])
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    creation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class GameRecord(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    player1: Mapped[str] = mapped_column(
        ForeignKey("users.username", onupdate="CASCADE"), index=True
    )
    player2: Mapped[str | None] = mapped_column(
        ForeignKey("users.username", onupdate="CASCADE"), index=True
    )
    game_data: Mapped[dict] = mapped_column(JSONB)
    moves: Mapped[list[dict]] = mapped_column(JSON)
    creation_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    finished_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


DB = Annotated[AsyncSession, Depends(get_db)]
