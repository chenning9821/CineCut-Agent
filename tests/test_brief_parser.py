from __future__ import annotations

import asyncio

from app.providers.local_stub import LocalStubProvider
from app.services.brief_parser import BriefParser


def test_brief_parser_rule_fallback() -> None:
    class BrokenProvider(LocalStubProvider):
        async def plan_edit(self, brief_text: str) -> str:  # type: ignore[override]
            raise RuntimeError("fail")

    parser = BriefParser(BrokenProvider())
    brief = asyncio.run(parser.parse("Cut to 60 seconds vertical. keep character A."))
    assert brief.target_duration == 60
    assert brief.target_aspect_ratio == "9:16"


def test_brief_parser_llm_path() -> None:
    parser = BriefParser(LocalStubProvider())
    brief = asyncio.run(parser.parse("make 30 sec vertical teaser"))
    assert 10 <= brief.target_duration <= 180
