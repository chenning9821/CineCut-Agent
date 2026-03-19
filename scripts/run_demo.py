from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.database import init_db
from app.schemas.brief import PipelineOptions
from app.services.pipeline import CineCutPipeline
from scripts.common import ensure_sample_video


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CineCut-Agent minimal demo")
    parser.add_argument("--video", default=str((ROOT / "sample_data" / "generated" / "demo_input.mp4").as_posix()))
    parser.add_argument(
        "--brief",
        default="Cut to a 60-second vertical short. Emphasize conflict, reveal, emotion peaks, and character A.",
    )
    parser.add_argument("--provider", default="stub", choices=["auto", "stub", "openai"])
    args = parser.parse_args()

    init_db()
    video_path = ensure_sample_video(Path(args.video), duration=20)

    logs: list[str] = []

    def logger(msg: str) -> None:
        logs.append(msg)
        print(msg)

    pipeline = CineCutPipeline(provider_mode=args.provider)
    result = asyncio.run(
        pipeline.run(
            video_path=str(video_path.as_posix()),
            brief_text=args.brief,
            options=PipelineOptions(provider=args.provider, duration_targets=[30, 60, 90]),
            logger=logger,
            job_id="demo_run",
        )
    )

    out_file = ROOT / "outputs" / "demo_run" / "result.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== Demo Completed ===")
    print(f"Result JSON: {out_file.as_posix()}")
    print(f"Report MD: {result['report']['markdown']}")
    print(f"Report HTML: {result['report']['html']}")


if __name__ == "__main__":
    main()
