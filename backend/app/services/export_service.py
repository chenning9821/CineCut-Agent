"""Export rough-cut artifacts (mp4, json/edl, srt)."""

from __future__ import annotations

import json
from pathlib import Path

from app.core.config import settings
from app.editing.renderer import render_candidate_video
from app.editing.subtitle import build_srt_content
from app.schemas.timeline import ExportArtifacts, TimelineCandidate


class ExportService:
    """Create output artifacts for each candidate."""

    def __init__(self, job_id: str):
        self.base_dir = settings.output_path / job_id
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _edl_text(self, candidate: TimelineCandidate) -> str:
        lines = ["TITLE: CineCut Rough Cut", "FCM: NON-DROP FRAME"]
        for idx, clip in enumerate(candidate.clips, start=1):
            lines.append(
                f"{idx:03d} AX V C {clip.start:08.3f} {clip.end:08.3f} "
                f"{clip.start:08.3f} {clip.end:08.3f}"
            )
        return "\n".join(lines)

    def export(self, input_video: str, candidate: TimelineCandidate) -> ExportArtifacts:
        """Write all export files for one candidate."""

        cid = candidate.candidate_id
        video_path = self.base_dir / f"{cid}.mp4"
        json_path = self.base_dir / f"{cid}.timeline.json"
        edl_path = self.base_dir / f"{cid}.edl"
        srt_path = self.base_dir / f"{cid}.srt"

        render_candidate_video(input_video, candidate, video_path)
        json_path.write_text(json.dumps(candidate.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
        edl_path.write_text(self._edl_text(candidate), encoding="utf-8")
        srt_path.write_text(build_srt_content(candidate), encoding="utf-8")

        return ExportArtifacts(
            candidate_id=cid,
            video_path=str(video_path.as_posix()),
            timeline_json_path=str(json_path.as_posix()),
            edl_path=str(edl_path.as_posix()),
            srt_path=str(srt_path.as_posix()),
        )
