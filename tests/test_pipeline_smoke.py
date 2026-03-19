from __future__ import annotations

import asyncio
from pathlib import Path

from app.schemas.brief import PipelineOptions
from app.services.pipeline import CineCutPipeline


def test_pipeline_smoke(monkeypatch, tmp_path: Path) -> None:
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")

    from app.services import memory_builder as mb

    monkeypatch.setattr(mb.MemoryBuilder, "_probe_duration", lambda self, _: 12.0)
    monkeypatch.setattr(
        mb.MemoryBuilder,
        "_detect_shots",
        lambda self, _v, _d: [(0.0, 4.0), (4.0, 8.0), (8.0, 12.0)],
    )

    pipeline = CineCutPipeline(provider_mode="stub")
    result = asyncio.run(
        pipeline.run(
            video_path=str(video),
            brief_text="Cut to 30 seconds with conflict emphasis",
            options=PipelineOptions(provider="stub", duration_targets=[30]),
            job_id="unit_pipeline",
        )
    )
    assert result["candidates"]
    assert "report" in result
