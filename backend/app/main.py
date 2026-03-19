"""FastAPI entrypoint."""

from __future__ import annotations

import uvicorn
from fastapi import FastAPI

from app.api.routes import router
from app.core.database import init_db


app = FastAPI(title="CineCut-Agent", version="0.1.0")
app.include_router(router)


@app.on_event("startup")
def on_startup() -> None:
    """Initialize persistent resources at app startup."""

    init_db()


def run() -> None:
    """Run API server via python -m entrypoint."""

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run()
