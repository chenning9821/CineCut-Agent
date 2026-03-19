"""Evaluation metric implementations."""

from __future__ import annotations

from collections import Counter

from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate


def duration_error(candidate: TimelineCandidate) -> float:
    """Absolute duration error."""

    return abs(candidate.total_duration - candidate.target_duration)


def redundancy_ratio(candidate: TimelineCandidate) -> float:
    """Ratio of duplicated shot ids."""

    clips = candidate.clips
    if not clips:
        return 0.0
    unique = len({c.shot_id for c in clips})
    return max(0.0, 1.0 - unique / len(clips))


def brief_coverage_score(candidate: TimelineCandidate, brief: BriefSpec) -> float:
    """Rule-based score for brief constraints coverage."""

    if not brief.must_include:
        return 0.8
    text = " ".join(c.reason.lower() for c in candidate.clips)
    hit = sum(1 for kw in brief.must_include if kw.lower() in text)
    return hit / len(brief.must_include)


def narrative_coverage_score(candidate: TimelineCandidate) -> float:
    """Coverage across narrative roles."""

    if not candidate.clips:
        return 0.0
    roles = {c.narrative_role for c in candidate.clips}
    target = {"setup", "conflict", "reveal", "payoff"}
    return len(roles.intersection(target)) / len(target)


def shot_diversity_score(candidate: TimelineCandidate) -> float:
    """Diversity proxy using transitions and role distribution."""

    if not candidate.clips:
        return 0.0
    transitions = {c.transition for c in candidate.clips}
    roles = [c.narrative_role for c in candidate.clips]
    role_entropy_proxy = len(Counter(roles)) / max(1, len(roles))
    return min(1.0, 0.6 * role_entropy_proxy + 0.4 * (len(transitions) / 3))


def judge_preference_win_rate(candidates: list[TimelineCandidate]) -> float:
    """Proxy from normalized candidate scores."""

    if not candidates:
        return 0.0
    best = max(c.total_score for c in candidates)
    if best <= 0:
        return 0.0
    return min(1.0, best)


def human_preference_win_rate() -> float | None:
    """Placeholder until manual annotations are available."""

    return None


def compute_metrics(candidate: TimelineCandidate, brief: BriefSpec) -> dict[str, float | None]:
    """Compute all required metrics for one candidate."""

    return {
        "duration_error": duration_error(candidate),
        "redundancy_ratio": redundancy_ratio(candidate),
        "brief_coverage_score": brief_coverage_score(candidate, brief),
        "narrative_coverage_score": narrative_coverage_score(candidate),
        "shot_diversity_score": shot_diversity_score(candidate),
    }
