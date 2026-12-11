import os
from typing import Annotated

from fastapi import Path, Query

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",")
COOKIE_NAME = "session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") == "1"

Limit = Annotated[int, Query(ge=1, le=50)]
Offset = Annotated[int, Query(ge=0)]
Username = Annotated[str, Path(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")]
