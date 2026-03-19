"""Script helpers for demo/eval."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def ensure_sample_video(path: Path, duration: int = 18) -> Path:
    """Create a tiny synthetic mp4 if path does not exist."""

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0:
        return path

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg,
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"testsrc=size=720x1280:rate=24:duration={duration}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:duration={duration}",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return path

    try:
        from moviepy.editor import ColorClip

        clip = ColorClip((720, 1280), color=(20, 40, 80), duration=duration)
        clip.write_videofile(str(path), fps=24, codec="libx264", audio=False, verbose=False, logger=None)
        clip.close()
        return path
    except Exception:
        path.write_bytes(b"placeholder")
        return path
