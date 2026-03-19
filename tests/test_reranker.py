from __future__ import annotations

from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate, TimelineClip
from app.services.reranker import (
    CandidateFeatureExtractor,
    PairwiseLogisticReranker,
    PreferencePair,
)


def _cand(cid: str, role: str) -> TimelineCandidate:
    return TimelineCandidate(
        candidate_id=cid,
        strategy="x",
        target_duration=60,
        clips=[TimelineClip(shot_id=f"{cid}-1", start=0, end=6, reason="r", narrative_role=role)],
        total_duration=6,
        total_score=0,
    )


def test_reranker_train_score() -> None:
    brief = BriefSpec()
    c1 = _cand("a", "conflict")
    c2 = _cand("b", "setup")
    f1 = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(c1, brief))
    f2 = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(c2, brief))
    model = PairwiseLogisticReranker()
    model.fit([PreferencePair(winner=f1, loser=f2, source="unit")])
    assert model.score(f1) >= model.score(f2)
