"""Lightweight pairwise reranker and synthetic negative generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression

from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate


FEATURE_NAMES = [
    "semantic_relevance",
    "narrative_coverage",
    "emotion_peak_coverage",
    "dialogue_density",
    "shot_diversity",
    "aesthetic_score",
    "redundancy_penalty",
    "duration_penalty",
    "brief_constraint_satisfaction",
]


@dataclass
class PreferencePair:
    """Pairwise preference training record."""

    winner: np.ndarray
    loser: np.ndarray
    source: str


class CandidateFeatureExtractor:
    """Compute reranker features from timeline candidates."""

    @staticmethod
    def extract(candidate: TimelineCandidate, brief: BriefSpec) -> dict[str, float]:
        """Return feature dict required by reranker."""

        clips = candidate.clips
        if not clips:
            return {k: 0.0 for k in FEATURE_NAMES}

        semantic = min(1.0, 0.4 + 0.06 * len(clips))
        role_set = {c.narrative_role for c in clips}
        narrative = min(1.0, len(role_set) / 4.0)
        emotion_peak = 1.0 if any(r in {"conflict", "reveal", "payoff"} for r in role_set) else 0.5
        dialogue = min(1.0, sum(1 for c in clips if "dialog" in c.reason.lower()) / max(1, len(clips)))
        transitions = {c.transition for c in clips}
        diversity = min(1.0, (len(role_set) + len(transitions)) / 6.0)
        aesthetic = 0.45 + 0.25 * diversity
        redundancy_penalty = max(0.0, 1.0 - len({c.shot_id for c in clips}) / len(clips))
        duration_penalty = min(1.0, abs(candidate.total_duration - candidate.target_duration) / max(1.0, candidate.target_duration))
        brief_sat = 0.7 if not brief.must_include else min(1.0, 0.4 + 0.2 * len(brief.must_include))

        return {
            "semantic_relevance": semantic,
            "narrative_coverage": narrative,
            "emotion_peak_coverage": emotion_peak,
            "dialogue_density": dialogue,
            "shot_diversity": diversity,
            "aesthetic_score": aesthetic,
            "redundancy_penalty": redundancy_penalty,
            "duration_penalty": duration_penalty,
            "brief_constraint_satisfaction": brief_sat,
        }

    @staticmethod
    def vectorize(features: dict[str, float]) -> np.ndarray:
        """Convert feature dict to consistent vector order."""

        return np.array([float(features.get(k, 0.0)) for k in FEATURE_NAMES], dtype=np.float32)


class PairwiseLogisticReranker:
    """Pairwise ranking using logistic regression on feature differences."""

    def __init__(self) -> None:
        self.model = LogisticRegression(max_iter=500)

    def fit(self, pairs: Iterable[PreferencePair]) -> None:
        """Train model from winner-loser feature vectors."""

        x: list[np.ndarray] = []
        y: list[int] = []
        for p in pairs:
            x.append(p.winner - p.loser)
            y.append(1)
            x.append(p.loser - p.winner)
            y.append(0)
        if not x:
            return
        self.model.fit(np.vstack(x), np.array(y))

    def score(self, feature_vec: np.ndarray) -> float:
        """Score single feature vector (higher is better)."""

        if not hasattr(self.model, "coef_"):
            # Neutral default before training.
            return float(np.mean(feature_vec))
        zeros = np.zeros_like(feature_vec)
        diff = feature_vec - zeros
        proba = self.model.predict_proba(diff.reshape(1, -1))[0, 1]
        return float(proba)

    def save(self, path: Path) -> None:
        """Persist model state."""

        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, path)

    def load(self, path: Path) -> None:
        """Load model state."""

        self.model = joblib.load(path)


def synthetic_negative(candidate: TimelineCandidate, mode: str) -> TimelineCandidate:
    """Create synthetic negative variants for preference training."""

    neg = candidate.model_copy(deep=True)
    clips = neg.clips

    if not clips:
        return neg

    if mode == "wrong_order":
        clips.reverse()
    elif mode == "too_redundant":
        clips.extend(clips[: max(1, len(clips) // 2)])
    elif mode == "weak_opening":
        clips = clips[1:] + clips[:1]
    elif mode == "weak_ending":
        clips = clips[:-1] + clips[-1:]
        if clips:
            clips[-1].narrative_role = "setup"
    elif mode == "slow_pacing":
        for c in clips:
            c.end = c.start + max(4.0, c.end - c.start)
    elif mode == "brief_miss":
        for c in clips:
            c.reason = "generic visual content"
    elif mode == "low_diversity":
        first = clips[0]
        clips = [first.model_copy(deep=True) for _ in clips]

    neg.clips = clips
    neg.total_duration = sum(max(0.0, c.end - c.start) for c in neg.clips)
    neg.candidate_id = f"{candidate.candidate_id}-neg-{mode}"
    return neg


SYNTHETIC_NEGATIVE_MODES = [
    "wrong_order",
    "too_redundant",
    "weak_opening",
    "weak_ending",
    "slow_pacing",
    "brief_miss",
    "low_diversity",
]
