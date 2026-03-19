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

from app.evaluation.runner import EvalConfig, run_evaluation
from scripts.common import ensure_sample_video


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CineCut-Agent evaluation")
    parser.add_argument("--benchmark", default="sample_data/benchmark.json")
    parser.add_argument("--system", default="full_system")
    parser.add_argument("--ablation", default=None)
    args = parser.parse_args()

    # Ensure benchmark videos exist for quick local reproducibility.
    benchmark_path = ROOT / args.benchmark
    data = json.loads(benchmark_path.read_text(encoding="utf-8"))
    for item in data:
        video = ROOT / item["video_path"]
        ensure_sample_video(video, duration=22)

    cfg = EvalConfig(
        benchmark_path=str(benchmark_path.as_posix()),
        system=args.system,
        ablation=args.ablation,
    )
    result = asyncio.run(run_evaluation(cfg))
    print(json.dumps(result["metrics"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
