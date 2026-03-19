from __future__ import annotations

from app.schemas.timeline import TimelineCandidate, TimelineClip
from app.services.reranker import SYNTHETIC_NEGATIVE_MODES, synthetic_negative


def test_synthetic_negatives_all_modes() -> None:
    c = TimelineCandidate(
        candidate_id="base",
        strategy="s",
        target_duration=60,
        clips=[
            TimelineClip(shot_id="s1", start=0, end=3, reason="r1", narrative_role="setup"),
            TimelineClip(shot_id="s2", start=3, end=6, reason="r2", narrative_role="payoff"),
        ],
        total_duration=6,
        total_score=0,
    )
    for m in SYNTHETIC_NEGATIVE_MODES:
        neg = synthetic_negative(c, m)
        assert neg.candidate_id.endswith(m)
