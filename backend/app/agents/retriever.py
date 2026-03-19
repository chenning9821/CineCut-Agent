"""RetrieverAgent performs iterative memory retrieval from beat plans."""

from __future__ import annotations

import re

from app.retrieval.hybrid import IterativeRetriever
from app.schemas.brief import BriefSpec, StoryPlan
from app.schemas.memory import MemoryBundle, MemoryQuery


class RetrieverAgent:
    """Retrieve clip candidates aligned with narrative beats."""

    def __init__(self, bundle: MemoryBundle):
        self.bundle = bundle
        self.iterative = IterativeRetriever(bundle)

    @staticmethod
    def _sub_queries(text: str) -> list[str]:
        """Generate simple sub-queries for iterative retrieval."""

        chunks = [c.strip() for c in re.split(r"[,.;]+", text) if c.strip()]
        if not chunks:
            return [text]
        return chunks[:3]

    def retrieve_for_plan(self, plan: StoryPlan, brief: BriefSpec) -> dict[str, list[dict]]:
        """Retrieve candidate shots for each beat with rationales."""

        out: dict[str, list[dict]] = {}
        for beat in plan.beats:
            base = MemoryQuery(
                text=f"{beat.query} {plan.global_intent}",
                preferred_characters=brief.preferred_characters,
                narrative_roles=[beat.narrative_role],
                emotion_min=0.15 if beat.narrative_role in {"conflict", "reveal", "payoff"} else 0.0,
                top_k=12,
            )
            hits = self.iterative.multi_round(base, self._sub_queries(beat.query), top_k=12)
            out[beat.beat_id] = [
                {
                    "shot_id": h.shot.shot_id,
                    "start": h.shot.start,
                    "end": h.shot.end,
                    "score": h.score,
                    "rationale": h.rationale,
                    "narrative_role": h.shot.narrative_role,
                }
                for h in hits
            ]
        return out
