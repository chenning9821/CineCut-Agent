from __future__ import annotations

from app.evaluation.metrics import compute_metrics
from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate, TimelineClip


def test_metrics_keys() -> None:
    candidate = TimelineCandidate(
        candidate_id="A-60",
        strategy="semantic",
        target_duration=60,
        clips=[TimelineClip(shot_id="s1", start=0, end=10, reason="conflict", narrative_role="conflict")],
        total_duration=10,
        total_score=0,
    )
    metrics = compute_metrics(candidate, BriefSpec())
    assert "duration_error" in metrics
    assert "shot_diversity_score" in metrics
