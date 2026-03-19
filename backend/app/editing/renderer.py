"""Video rendering utilities with ffmpeg fallback."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.schemas.timeline import TimelineCandidate


def _ffmpeg_exists() -> bool:
    return shutil.which("ffmpeg") is not None


def render_candidate_video(input_video: str, candidate: TimelineCandidate, output_path: Path) -> None:
    """Render rough cut from timeline clips into mp4.

    Falls back to copying source video when ffmpeg fails.
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not candidate.clips:
        output_path.write_bytes(b"")
        return

    if not _ffmpeg_exists():
        # Graceful fallback: preserve demo continuity.
        shutil.copyfile(input_video, output_path)
        return

    temp_dir = output_path.parent / f"tmp_{candidate.candidate_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    segments: list[Path] = []

    try:
        for idx, clip in enumerate(candidate.clips, start=1):
            seg = temp_dir / f"seg_{idx:03d}.mp4"
            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{clip.start}",
                "-to",
                f"{clip.end}",
                "-i",
                input_video,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-c:a",
                "aac",
                str(seg),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            segments.append(seg)

        concat_file = temp_dir / "concat.txt"
        concat_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in segments), encoding="utf-8")

        concat_cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(output_path),
        ]
        subprocess.run(concat_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        shutil.copyfile(input_video, output_path)
    finally:
        for p in segments:
            if p.exists():
                p.unlink()
        if temp_dir.exists():
            for f in temp_dir.glob("*"):
                try:
                    f.unlink()
                except Exception:
                    pass
            try:
                temp_dir.rmdir()
            except Exception:
                pass
