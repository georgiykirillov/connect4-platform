import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Path, Query
from fastapi.responses import FileResponse

from db.db import Base, engine
from web.auth import auth_router
from web.tables import games_router, ws_router
from web.users import users_router

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",")
COOKIE_NAME = "session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") == "1"

Limit = Annotated[int, Query(ge=1, le=50)]
Offset = Annotated[int, Query(ge=0)]
Username = Annotated[str, Path(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")]


@asynccontextmanager
async def lifespan(app):
    async with engine.begin() as con:
        await con.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Connect Four", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(games_router)
app.include_router(ws_router)

BASE_DIR = Path(__file__).resolve().parent


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "index.html")


@app.get("/style.css", include_in_schema=False)
def stylesheet() -> FileResponse:
    return FileResponse(
        BASE_DIR / "style.css",
        media_type="text/css",
    )


@app.get("/script.js", include_in_schema=False)
def javascript() -> FileResponse:
    return FileResponse(
        BASE_DIR / "script.js",
        media_type="text/javascript",
    )
