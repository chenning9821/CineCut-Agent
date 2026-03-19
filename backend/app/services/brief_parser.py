"""Natural language brief parser with LLM + rule fallback."""

from __future__ import annotations

import json
import re

from app.providers.base import ProviderBase
from app.schemas.brief import BriefSpec


class BriefParser:
    """Parse user brief into structured schema with robust fallback."""

    def __init__(self, provider: ProviderBase):
        self.provider = provider

    async def parse(self, brief_text: str) -> BriefSpec:
        """Try model-based parse first; fallback to local rules."""

        try:
            json_prompt = (
                "Return strict JSON for fields: target_duration,target_aspect_ratio,style_preset,"
                "must_include,avoid,preferred_characters,pacing,subtitle_style,tone,ending_type."
            )
            raw = await self.provider.plan_edit(f"{json_prompt}\nBrief: {brief_text}")
            payload = json.loads(raw)
            if "target_duration" not in payload:
                payload["target_duration"] = self._extract_duration(brief_text)
            return BriefSpec(**payload)
        except Exception:
            return self._rule_fallback(brief_text)

    def _extract_duration(self, text: str) -> int:
        m = re.search(r"(\d{2,3})\s*(?:\u79d2|s|sec|seconds?)", text, flags=re.IGNORECASE)
        if m:
            return max(10, min(180, int(m.group(1))))
        return 60

    def _extract_aspect_ratio(self, text: str) -> str:
        lc = text.lower()
        if "9:16" in lc or "vertical" in lc or "\u7ad6\u5c4f" in text:
            return "9:16"
        if "16:9" in lc or "landscape" in lc or "\u6a2a\u5c4f" in text:
            return "16:9"
        if "1:1" in lc or "square" in lc:
            return "1:1"
        return "9:16"

    def _extract_characters(self, text: str) -> list[str]:
        candidates = re.findall(r"character\s*([A-Za-z0-9_\-]+)", text, flags=re.IGNORECASE)
        if not candidates and "\u4eba\u7269" in text:
            m = re.findall(r"\u4eba\u7269\s*([A-Za-z0-9_\-]+)", text)
            candidates.extend(m)
        return list(dict.fromkeys(candidates))

    def _extract_must_include(self, text: str) -> list[str]:
        lc = text.lower()
        must: list[str] = []
        if "conflict" in lc or "\u51b2\u7a81" in text:
            must.append("conflict")
        if "reveal" in lc or "twist" in lc or "\u53cd\u8f6c" in text:
            must.append("reveal")
        if "emotion" in lc or "\u60c5\u7eea" in text:
            must.append("emotion_peak")
        return must

    def _rule_fallback(self, text: str) -> BriefSpec:
        duration = self._extract_duration(text)
        ratio = self._extract_aspect_ratio(text)
        lc = text.lower()
        pacing = "fast" if ("fast" in lc or "\u5feb" in text) else "medium"
        tone = "dramatic" if ("conflict" in lc or "\u51b2\u7a81" in text) else "neutral"
        ending = "payoff" if ("payoff" in lc or "reveal" in lc or "\u53cd\u8f6c" in text) else "outro"

        return BriefSpec(
            target_duration=duration,
            target_aspect_ratio=ratio,
            style_preset="narrative_shortform",
            must_include=self._extract_must_include(text),
            avoid=[],
            preferred_characters=self._extract_characters(text),
            pacing=pacing,
            subtitle_style="bold_high_contrast",
            tone=tone,
            ending_type=ending,
        )
