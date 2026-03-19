"""EditorAgent builds multiple timeline candidates from retrieval outputs."""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate, TimelineClip


class EditorAgent:
    """Construct candidate timelines with different strategies."""

    def __init__(self, allow_reorder: bool = False, duration_tolerance: float = 3.0):
        self.allow_reorder = allow_reorder
        self.duration_tolerance = duration_tolerance

    @staticmethod
    def _duration(item: dict) -> float:
        return max(0.0, float(item["end"]) - float(item["start"]))

    def _pack_clips(self, ranked: Iterable[dict], target: int) -> list[dict]:
        picked: list[dict] = []
        used: set[str] = set()
        acc = 0.0
        for it in ranked:
            sid = it["shot_id"]
            if sid in used:
                continue
            d = self._duration(it)
            if d <= 0.0:
                continue
            if acc + d > target + self.duration_tolerance:
                continue
            picked.append(it)
            used.add(sid)
            acc += d
            if acc >= target - self.duration_tolerance:
                break
        return picked

    def _to_candidate(self, candidate_id: str, strategy: str, target: int, clips: list[dict]) -> TimelineCandidate:
        items = [
            TimelineClip(
                shot_id=c["shot_id"],
                start=c["start"],
                end=c["end"],
                reason=c.get("reason", c.get("rationale", "selected by retrieval")),
                transition=c.get("transition", "cut"),
                narrative_role=c.get("narrative_role", "setup"),
            )
            for c in clips
        ]
        if not self.allow_reorder:
            items.sort(key=lambda x: x.start)

        total_duration = sum(max(0.0, clip.end - clip.start) for clip in items)
        return TimelineCandidate(
            candidate_id=candidate_id,
            strategy=strategy,
            target_duration=target,
            clips=items,
            total_duration=total_duration,
            total_score=0.0,
            score_breakdown={},
        )

    def build_candidates(
        self,
        retrieved: dict[str, list[dict]],
        brief: BriefSpec,
        targets: list[int],
    ) -> list[TimelineCandidate]:
        """Build three strategy candidates for each requested duration target."""

        flat: list[dict] = []
        by_role: dict[str, list[dict]] = defaultdict(list)
        for _, items in retrieved.items():
            for item in items:
                flat.append(item)
                by_role[item.get("narrative_role", "setup")].append(item)

        # Strategy A: semantic score first.
        ranked_a = sorted(flat, key=lambda x: x.get("score", 0.0), reverse=True)

        # Strategy B: pacing and emotion proxy (conflict/reveal first, then high score).
        ranked_b = sorted(
            flat,
            key=lambda x: (
                1 if x.get("narrative_role") in {"conflict", "reveal", "payoff"} else 0,
                x.get("score", 0.0),
            ),
            reverse=True,
        )

        # Strategy C: narrative completeness with role quotas.
        narrative_order = ["setup", "tension", "conflict", "reveal", "payoff", "outro"]
        ranked_c: list[dict] = []
        for role in narrative_order:
            ranked_c.extend(sorted(by_role.get(role, []), key=lambda x: x.get("score", 0.0), reverse=True)[:3])
        if not ranked_c:
            ranked_c = ranked_a

        durations = targets if targets else [brief.target_duration]
        out: list[TimelineCandidate] = []
        for target in durations:
            pick_a = self._pack_clips(ranked_a, target)
            for p in pick_a:
                p["reason"] = f"semantic relevance ({p.get('score', 0.0):.2f})"
            out.append(self._to_candidate(f"A-{target}", "semantic_relevance", target, pick_a))

            pick_b = self._pack_clips(ranked_b, target)
            for p in pick_b:
                p["reason"] = f"pacing/emotion emphasis ({p.get('narrative_role', 'setup')})"
                p["transition"] = "hard-cut"
            out.append(self._to_candidate(f"B-{target}", "pacing_emotion_peak", target, pick_b))

            pick_c = self._pack_clips(ranked_c, target)
            for p in pick_c:
                p["reason"] = f"narrative coverage ({p.get('narrative_role', 'setup')})"
                p["transition"] = "crossfade"
            out.append(self._to_candidate(f"C-{target}", "narrative_completeness", target, pick_c))

        return out
