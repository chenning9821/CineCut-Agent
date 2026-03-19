from __future__ import annotations

from pathlib import Path

from app.services.export_service import ExportService
from app.schemas.timeline import TimelineCandidate, TimelineClip


def test_export_service(tmp_path: Path, monkeypatch) -> None:
    # Avoid global outputs in unit test.
    from app.services import export_service as mod

    monkeypatch.setattr(mod.settings, "output_path", tmp_path)

    src = tmp_path / "input.mp4"
    src.write_bytes(b"not_real_video")

    candidate = TimelineCandidate(
        candidate_id="A-30",
        strategy="semantic",
        target_duration=30,
        clips=[TimelineClip(shot_id="s1", start=0, end=2, reason="hook")],
        total_duration=2,
        total_score=0,
    )
    svc = ExportService("jobx")
    art = svc.export(str(src), candidate)
    assert Path(art.timeline_json_path).exists()
    assert Path(art.srt_path).exists()
    assert Path(art.edl_path).exists()
