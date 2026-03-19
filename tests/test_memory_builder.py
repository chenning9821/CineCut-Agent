from __future__ import annotations

import asyncio
from pathlib import Path

from app.providers.local_stub import LocalStubProvider
from app.services.memory_builder import MemoryBuilder


def test_memory_builder_fallback(monkeypatch, tmp_path: Path) -> None:
    video = tmp_path / "dummy.mp4"
    video.write_bytes(b"fake")

    builder = MemoryBuilder(LocalStubProvider())

    monkeypatch.setattr(builder, "_probe_duration", lambda _: 12.0)
    monkeypatch.setattr(builder, "_detect_shots", lambda _v, _d: [(0.0, 4.0), (4.0, 8.0), (8.0, 12.0)])

    bundle = asyncio.run(builder.build(str(video), "unit_memory"))
    assert len(bundle.shots) == 3
    assert len(bundle.scenes) >= 1
    assert len(bundle.episodes) == 1
