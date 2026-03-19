"""Evaluation runner for baselines/full system and ablations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.evaluation.metrics import compute_metrics, human_preference_win_rate, judge_preference_win_rate
from app.schemas.brief import PipelineOptions
from app.schemas.timeline import TimelineCandidate
from app.services.pipeline import CineCutPipeline


@dataclass
class EvalConfig:
    """Evaluation run configuration."""

    benchmark_path: str
    system: str = "full_system"
    ablation: str | None = None


async def run_evaluation(cfg: EvalConfig) -> dict:
    """Run benchmark and produce aggregate results."""

    data = json.loads(Path(cfg.benchmark_path).read_text(encoding="utf-8"))

    enable_critic = True
    enable_reranker = True
    enable_tags = True

    if cfg.ablation == "no_critic":
        enable_critic = False
    elif cfg.ablation == "no_reranker":
        enable_reranker = False
    elif cfg.ablation == "no_cinematic_tags":
        enable_tags = False

    if cfg.system == "baseline_transcript":
        enable_critic = False
        enable_reranker = False
        enable_tags = False
    elif cfg.system == "baseline_transcript_caption":
        enable_critic = False
        enable_reranker = False
        enable_tags = True

    pipeline = CineCutPipeline(
        provider_mode="stub",
        enable_critic=enable_critic,
        enable_reranker=enable_reranker,
        enable_cinematic_tags=enable_tags,
    )

    rows: list[dict] = []
    trace_dir = settings.output_path / "eval_traces"
    trace_dir.mkdir(parents=True, exist_ok=True)

    for idx, item in enumerate(data, start=1):
        options = PipelineOptions(duration_targets=[int(item.get("target_duration", 60))])
        result = await pipeline.run(
            video_path=item["video_path"],
            brief_text=item["brief"],
            options=options,
            job_id=f"eval_{idx:03d}",
        )

        candidates = [TimelineCandidate(**p["candidate"]) for p in result["candidates"]]
        best = max(candidates, key=lambda c: c.total_score)
        brief_obj = result["brief"]
        from app.schemas.brief import BriefSpec

        metrics = compute_metrics(best, BriefSpec(**brief_obj))
        metrics["judge_preference_win_rate"] = judge_preference_win_rate(candidates)
        metrics["human_preference_win_rate"] = human_preference_win_rate()

        row = {
            "item_id": item.get("id", idx),
            "system": cfg.system,
            "ablation": cfg.ablation,
            "best_candidate": best.candidate_id,
            **metrics,
        }
        rows.append(row)
        (trace_dir / f"eval_{idx:03d}.json").write_text(
            json.dumps({"input": item, "result": result, "metrics": metrics}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def avg(key: str) -> float:
        vals = [float(r[key]) for r in rows if r[key] is not None]
        return sum(vals) / max(1, len(vals))

    summary = {
        "config": {"system": cfg.system, "ablation": cfg.ablation},
        "num_items": len(rows),
        "metrics": {
            "duration_error": avg("duration_error"),
            "redundancy_ratio": avg("redundancy_ratio"),
            "brief_coverage_score": avg("brief_coverage_score"),
            "narrative_coverage_score": avg("narrative_coverage_score"),
            "shot_diversity_score": avg("shot_diversity_score"),
            "judge_preference_win_rate": avg("judge_preference_win_rate"),
            "human_preference_win_rate": None,
        },
        "rows": rows,
    }

    out_path = settings.output_path / "eval_results.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary
