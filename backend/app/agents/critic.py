"""CriticAgent scores and revises candidate timelines."""

from __future__ import annotations

import json

from app.memory.index import MemoryRetriever
from app.providers.base import ProviderBase
from app.schemas.brief import BriefSpec
from app.schemas.memory import MemoryBundle
from app.schemas.timeline import CritiqueResult, TimelineCandidate


class CriticAgent:
    """Critic evaluates brief satisfaction, coherence, and diversity."""

    def __init__(self, provider: ProviderBase, memory: MemoryBundle):
        self.provider = provider
        self.retriever = MemoryRetriever(memory)

    @staticmethod
    def _duration_penalty(candidate: TimelineCandidate) -> float:
        target = candidate.target_duration
        if target <= 0:
            return 0.0
        return min(1.0, abs(candidate.total_duration - target) / target)

    def _brief_coverage(self, candidate: TimelineCandidate, brief: BriefSpec) -> float:
        text = " ".join(c.reason for c in candidate.clips).lower()
        if not brief.must_include:
            return 0.75
        hit = sum(1 for kw in brief.must_include if kw.lower() in text)
        return hit / max(1, len(brief.must_include))

    def _coherence(self, candidate: TimelineCandidate) -> float:
        if len(candidate.clips) < 2:
            return 0.8
        inversions = 0
        for i in range(1, len(candidate.clips)):
            if candidate.clips[i].start < candidate.clips[i - 1].start:
                inversions += 1
        return max(0.0, 1.0 - inversions / max(1, len(candidate.clips) - 1))

    def _pacing(self, candidate: TimelineCandidate) -> float:
        if not candidate.clips:
            return 0.0
        avg_len = candidate.total_duration / len(candidate.clips)
        if avg_len <= 1.5:
            return 0.9
        if avg_len <= 3.5:
            return 0.75
        if avg_len <= 6.0:
            return 0.6
        return 0.4

    def score(self, candidate: TimelineCandidate, brief: BriefSpec) -> CritiqueResult:
        """Score timeline with deterministic critic metrics."""

        shot_ids = [c.shot_id for c in candidate.clips]
        redundancy_ratio = self.retriever.redundancy_ratio(shot_ids)
        diversity = self.retriever.diversity_score(shot_ids)
        brief_cov = self._brief_coverage(candidate, brief)
        coherence = self._coherence(candidate)
        pacing = self._pacing(candidate)
        duration_penalty = self._duration_penalty(candidate)

        total = (
            0.28 * brief_cov
            + 0.22 * coherence
            + 0.2 * pacing
            + 0.18 * diversity
            + 0.12 * (1.0 - redundancy_ratio)
            - 0.1 * duration_penalty
        )
        total = max(0.0, min(1.0, total))

        suggestions: list[str] = []
        if brief_cov < 0.6:
            suggestions.append("Add clips matching must-include keywords or preferred characters.")
        if redundancy_ratio > 0.3:
            suggestions.append("Remove repeated semantic content to reduce redundancy.")
        if diversity < 0.5:
            suggestions.append("Increase shot grammar diversity (size/angle/motion mix).")
        if duration_penalty > 0.2:
            suggestions.append("Re-balance clip lengths to better match target duration.")

        return CritiqueResult(
            brief_satisfaction=brief_cov,
            coherence=coherence,
            pacing=pacing,
            redundancy=1.0 - redundancy_ratio,
            shot_diversity=diversity,
            total_score=total,
            suggestions=suggestions,
        )

    async def score_with_optional_llm(self, candidate: TimelineCandidate, brief: BriefSpec) -> CritiqueResult:
        """Use deterministic scorer first; try LLM enrichment non-blockingly."""

        deterministic = self.score(candidate, brief)
        context = {
            "brief": brief.model_dump(),
            "candidate": candidate.model_dump(),
            "deterministic": deterministic.model_dump(),
        }
        try:
            raw = await self.provider.critique_timeline(json.dumps(context, ensure_ascii=False))
            payload = json.loads(raw)
            merged = deterministic.model_dump()
            for k in ["brief_satisfaction", "coherence", "pacing", "redundancy", "shot_diversity"]:
                if k in payload:
                    merged[k] = float(payload[k])
            if "suggestions" in payload and isinstance(payload["suggestions"], list):
                merged["suggestions"] = list(dict.fromkeys(deterministic.suggestions + payload["suggestions"]))
            merged["total_score"] = (
                0.28 * merged["brief_satisfaction"]
                + 0.22 * merged["coherence"]
                + 0.2 * merged["pacing"]
                + 0.18 * merged["shot_diversity"]
                + 0.12 * merged["redundancy"]
            )
            return CritiqueResult(**merged)
        except Exception:
            return deterministic

    def revise(self, candidate: TimelineCandidate, critique: CritiqueResult) -> TimelineCandidate:
        """Apply lightweight revision rules from critique output."""

        revised = candidate.model_copy(deep=True)
        if critique.total_score < 0.6 and len(revised.clips) > 1:
            # Drop last clip if quality low and candidate too verbose.
            revised.clips = revised.clips[:-1]
            revised.total_duration = sum(max(0.0, c.end - c.start) for c in revised.clips)
        revised.total_score = critique.total_score
        revised.score_breakdown = {
            "brief_satisfaction": critique.brief_satisfaction,
            "coherence": critique.coherence,
            "pacing": critique.pacing,
            "redundancy": critique.redundancy,
            "shot_diversity": critique.shot_diversity,
        }
        return revised
