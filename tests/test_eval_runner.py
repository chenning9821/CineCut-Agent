from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.evaluation.runner import EvalConfig, run_evaluation


def test_eval_runner(monkeypatch, tmp_path: Path) -> None:
    video = tmp_path / "demo.mp4"
    video.write_bytes(b"fake")
    benchmark = tmp_path / "benchmark.json"
    benchmark.write_text(
        json.dumps(
            [{"id": "x", "video_path": str(video.as_posix()), "brief": "Cut to 30 seconds conflict", "target_duration": 30}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    from app.services import memory_builder as mb

    monkeypatch.setattr(mb.MemoryBuilder, "_probe_duration", lambda self, _: 8.0)
    monkeypatch.setattr(
        mb.MemoryBuilder,
        "_detect_shots",
        lambda self, _v, _d: [(0.0, 4.0), (4.0, 8.0)],
    )

    out = asyncio.run(run_evaluation(EvalConfig(benchmark_path=str(benchmark), system="full_system")))
    assert out["num_items"] == 1
    assert "duration_error" in out["metrics"]
