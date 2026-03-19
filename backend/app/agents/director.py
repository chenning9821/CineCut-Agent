"""DirectorAgent converts brief into structured story beats."""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.providers.base import ProviderBase
from app.schemas.brief import BriefSpec, StoryBeat, StoryPlan


class DirectorAgent:
    """Generate beat plan for downstream retrieval and editing."""

    def __init__(self, provider: ProviderBase):
        self.provider = provider

    async def make_plan(self, brief_text: str, brief: BriefSpec) -> StoryPlan:
        """Generate robust JSON plan with fallback template."""

        try:
            raw = await self.provider.plan_edit(brief_text)
            payload: dict[str, Any] = json.loads(raw)
            beats = [StoryBeat(**b) for b in payload.get("beats", [])]
            if not beats:
                raise ValueError("No beats returned")
            return StoryPlan(beats=beats, global_intent=payload.get("global_intent", brief_text))
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError):
            beats = [
                StoryBeat(
                    beat_id="setup",
                    narrative_role="setup",
                    intent="introduce context and character",
                    query="setup and context with main character",
                    weight=1.0,
                ),
                StoryBeat(
                    beat_id="conflict",
                    narrative_role="conflict",
                    intent="highlight strongest conflict",
                    query="conflict emotional tension turning point",
                    weight=1.2,
                ),
                StoryBeat(
                    beat_id="payoff",
                    narrative_role="payoff",
                    intent="resolve with payoff",
                    query="reveal payoff ending",
                    weight=1.1,
                ),
            ]
            return StoryPlan(beats=beats, global_intent=brief_text)
