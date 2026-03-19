"""Preference data management and pairwise labels."""

from __future__ import annotations

from sqlmodel import select

from app.core.database import session_scope
from app.models.entities import PreferenceAnnotation


class PreferenceService:
    """Persist and read pairwise preference annotations."""

    def add(
        self,
        job_id: str,
        candidate_a: str,
        candidate_b: str,
        winner: str,
        source: str = "human",
    ) -> PreferenceAnnotation:
        """Insert one preference row."""

        row = PreferenceAnnotation(
            job_id=job_id,
            candidate_a=candidate_a,
            candidate_b=candidate_b,
            winner=winner,
            source=source,
        )
        with session_scope() as session:
            session.add(row)
        return row

    def list_all(self) -> list[PreferenceAnnotation]:
        """List all stored preferences."""

        with session_scope() as session:
            return list(session.exec(select(PreferenceAnnotation)).all())
