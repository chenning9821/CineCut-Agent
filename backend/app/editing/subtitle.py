"""Subtitle generation helpers."""

from __future__ import annotations

from app.schemas.timeline import TimelineCandidate


def _srt_time(seconds: float) -> str:
    ms = int(max(0.0, seconds) * 1000)
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    milli = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def build_srt_content(candidate: TimelineCandidate) -> str:
    """Build SRT content using clip reasons as rough subtitles."""

    lines: list[str] = []
    for i, clip in enumerate(candidate.clips, start=1):
        lines.extend(
            [
                str(i),
                f"{_srt_time(clip.start)} --> {_srt_time(clip.end)}",
                clip.reason,
                "",
            ]
        )
    return "\n".join(lines)
