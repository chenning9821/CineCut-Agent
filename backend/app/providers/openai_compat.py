"""OpenAI-compatible API provider."""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.providers.base import ProviderBase


class OpenAICompatProvider(ProviderBase):
    """Calls OpenAI-compatible `/chat/completions` endpoints."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 40.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def _chat(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        url = f"{self.base_url}/chat/completions"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("No completion choices returned")
        return choices[0]["message"]["content"]

    async def caption_clip(self, context: str) -> str:
        return await self._chat(
            "You are a concise video clip captioner.",
            f"Caption this clip context in one sentence:\n{context}",
        )

    async def tag_shot(self, context: str) -> dict[str, str | float]:
        out = await self._chat(
            "Return strict JSON for cinematic tagging.",
            (
                "Given clip context, output JSON with keys: shot_size, camera_angle, "
                "camera_motion, narrative_role, emotion_intensity (0-1), dialogue_density (0-1).\n"
                f"Context:\n{context}"
            ),
        )
        return json.loads(out)

    async def summarize_scene(self, context: str) -> str:
        return await self._chat("Summarize scene for editing.", context)

    async def plan_edit(self, brief_text: str) -> str:
        return await self._chat(
            "You output only valid JSON.",
            (
                "Convert brief to plan JSON with fields global_intent and beats[]; each beat has "
                "beat_id,narrative_role,intent,query,weight.\nBrief:\n"
                f"{brief_text}"
            ),
        )

    async def critique_timeline(self, context: str) -> str:
        return await self._chat(
            "You output only JSON.",
            (
                "Critique timeline and return JSON keys: brief_satisfaction,coherence,pacing,"
                "redundancy,shot_diversity,suggestions.\n"
                f"{context}"
            ),
        )

    async def judge_pairwise(self, context: str) -> str:
        return await self._chat(
            "Answer only A or B.",
            f"Choose better timeline for brief satisfaction and pacing:\n{context}",
        )
