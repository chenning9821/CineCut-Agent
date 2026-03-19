"""Database entities for jobs and preferences."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


class JobRecord(SQLModel, table=True):
    """Persisted job metadata and outputs."""

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    status: str = Field(default="queued", index=True)
    input_video: str
    brief_text: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    error_message: str | None = None
    result_payload: dict | None = Field(default=None, sa_column=Column(JSON))


class PreferenceAnnotation(SQLModel, table=True):
    """User or synthetic pairwise preference records."""

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    job_id: str = Field(index=True)
    candidate_a: str
    candidate_b: str
    winner: str
    source: str = Field(default="human")
    created_at: datetime = Field(default_factory=utc_now)
