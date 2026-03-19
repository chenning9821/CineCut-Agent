"""Local deterministic provider fallback used when API is unavailable."""

from __future__ import annotations

import json
import re

from app.providers.base import ProviderBase


class LocalStubProvider(ProviderBase):
    """Simple heuristic provider with deterministic outputs."""

    async def caption_clip(self, context: str) -> str:
        text = context.strip() or "video clip"
        return f"Clip summary: {text[:120]}"

    async def tag_shot(self, context: str) -> dict[str, str | float]:
        lc = context.lower()
        shot_size = "close-up" if any(k in lc for k in ["face", "close", "emotion"]) else "medium"
        shot_size = "wide" if any(k in lc for k in ["crowd", "street", "landscape"]) else shot_size

        if "low" in lc:
            angle = "low"
        elif "high" in lc:
            angle = "high"
        else:
            angle = "eye-level"

        if any(k in lc for k in ["pan", "left", "right"]):
            motion = "pan"
        elif any(k in lc for k in ["tilt", "up", "down"]):
            motion = "tilt"
        elif "zoom" in lc:
            motion = "zoom"
        elif "shake" in lc or "handheld" in lc:
            motion = "handheld-like"
        else:
            motion = "static"

        narrative_role = "conflict" if any(k in lc for k in ["argue", "fight", "conflict"]) else "setup"
        if any(k in lc for k in ["reveal", "truth", "turning"]):
            narrative_role = "reveal"
        if any(k in lc for k in ["final", "ending", "payoff"]):
            narrative_role = "payoff"

        emotion = 0.8 if any(k in lc for k in ["cry", "angry", "scream", "shock"]) else 0.45
        dialogue = 0.7 if re.search(r"\b(say|talk|dialogue|conversation)\b", lc) else 0.3

        return {
            "shot_size": shot_size,
            "camera_angle": angle,
            "camera_motion": motion,
            "narrative_role": narrative_role,
            "emotion_intensity": emotion,
            "dialogue_density": dialogue,
        }

    async def summarize_scene(self, context: str) -> str:
        return f"Scene summary: {context[:180]}"

    async def plan_edit(self, brief_text: str) -> str:
        plan = {
            "global_intent": brief_text[:120],
            "beats": [
                {
                    "beat_id": "b1",
                    "narrative_role": "setup",
                    "intent": "introduce context",
                    "query": "introduce main conflict context",
                    "weight": 1.0,
                },
                {
                    "beat_id": "b2",
                    "narrative_role": "conflict",
                    "intent": "show tension",
                    "query": "high tension emotional conflict",
                    "weight": 1.2,
                },
                {
                    "beat_id": "b3",
                    "narrative_role": "payoff",
                    "intent": "close with payoff",
                    "query": "reveal and payoff ending",
                    "weight": 1.1,
                },
            ],
        }
        return json.dumps(plan, ensure_ascii=False)

    async def critique_timeline(self, context: str) -> str:
        out = {
            "brief_satisfaction": 0.72,
            "coherence": 0.75,
            "pacing": 0.78,
            "redundancy": 0.22,
            "shot_diversity": 0.7,
            "suggestions": [
                "Strengthen opening hook with an earlier conflict cue.",
                "Remove one semantically duplicated clip.",
            ],
        }
        return json.dumps(out)

    async def judge_pairwise(self, context: str) -> str:
        return "A" if "emotion_peak" in context else "B"
