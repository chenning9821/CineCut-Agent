"""Main orchestration pipeline for CineCut-Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable
from uuid import uuid4

from app.agents.critic import CriticAgent
from app.agents.director import DirectorAgent
from app.agents.editor import EditorAgent
from app.agents.retriever import RetrieverAgent
from app.core.config import settings
from app.providers.router import build_provider
from app.schemas.brief import PipelineOptions
from app.schemas.timeline import CandidatePackage, CritiqueResult
from app.services.brief_parser import BriefParser
from app.services.export_service import ExportService
from app.services.memory_builder import MemoryBuilder
from app.services.report_service import ReportService
from app.services.reranker import (
    CandidateFeatureExtractor,
    PairwiseLogisticReranker,
    PreferencePair,
    SYNTHETIC_NEGATIVE_MODES,
    synthetic_negative,
)


def _tag_stats(shots: list[dict]) -> dict:
    """Aggregate cinematic tag statistics for reporting."""

    stats: dict[str, dict[str, int]] = {
        "shot_size": {},
        "camera_angle": {},
        "camera_motion": {},
        "narrative_role": {},
    }
    for s in shots:
        for k in stats:
            val = s.get(k, "unknown")
            stats[k][val] = stats[k].get(val, 0) + 1
    return stats


class CineCutPipeline:
    """End-to-end rough-cut generation pipeline."""

    def __init__(
        self,
        provider_mode: str = "auto",
        enable_critic: bool = True,
        enable_reranker: bool = True,
        enable_cinematic_tags: bool = True,
    ) -> None:
        self.provider = build_provider(provider_mode)
        self.enable_critic = enable_critic
        self.enable_reranker = enable_reranker
        self.enable_cinematic_tags = enable_cinematic_tags

    async def run(
        self,
        video_path: str,
        brief_text: str,
        options: PipelineOptions | None = None,
        logger: Callable[[str], None] | None = None,
        job_id: str | None = None,
    ) -> dict:
        """Execute plan->retrieve->edit->critique->revise->export workflow."""

        def log(msg: str) -> None:
            if logger:
                logger(msg)

        opt = options or PipelineOptions(
            allow_reorder=settings.allow_reorder_default,
            duration_targets=settings.parsed_target_durations,
            duration_tolerance=settings.max_duration_error,
        )
        job = job_id or str(uuid4())

        log("[1/8] Parsing brief")
        parser = BriefParser(self.provider)
        brief = await parser.parse(brief_text)

        log("[2/8] Building hierarchical memory")
        memory_builder = MemoryBuilder(self.provider)
        bundle = await memory_builder.build(video_path, video_id=job)

        if not self.enable_cinematic_tags:
            for s in bundle.shots:
                s.shot_size = "medium"
                s.camera_angle = "eye-level"
                s.camera_motion = "static"

        log("[3/8] Director planning")
        director = DirectorAgent(self.provider)
        plan = await director.make_plan(brief_text, brief)

        log("[4/8] Retriever iterative search")
        retriever = RetrieverAgent(bundle)
        retrieved = retriever.retrieve_for_plan(plan, brief)

        log("[5/8] Editor candidate generation")
        editor = EditorAgent(allow_reorder=opt.allow_reorder, duration_tolerance=opt.duration_tolerance)
        candidates = editor.build_candidates(retrieved=retrieved, brief=brief, targets=opt.duration_targets)

        log("[6/8] Critique and revise")
        critic = CriticAgent(self.provider, bundle)
        critiqued: list[CandidatePackage] = []

        for c in candidates:
            critique: CritiqueResult
            if self.enable_critic:
                critique = await critic.score_with_optional_llm(c, brief)
            else:
                critique = CritiqueResult(
                    brief_satisfaction=0.65,
                    coherence=0.65,
                    pacing=0.65,
                    redundancy=0.7,
                    shot_diversity=0.6,
                    total_score=0.64,
                    suggestions=["Critic disabled in ablation."],
                )
            revised = critic.revise(c, critique)
            critiqued.append(CandidatePackage(candidate=revised, critique=critique, artifacts=None))

        log("[7/8] Reranking")
        if self.enable_reranker and critiqued:
            reranker = PairwiseLogisticReranker()
            pairs: list[PreferencePair] = []

            # Build weak labels from current critique scores.
            sorted_pkgs = sorted(critiqued, key=lambda x: x.critique.total_score, reverse=True)
            anchor = sorted_pkgs[0].candidate
            anchor_vec = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(anchor, brief))

            for pkg in sorted_pkgs[1:]:
                loser_vec = CandidateFeatureExtractor.vectorize(
                    CandidateFeatureExtractor.extract(pkg.candidate, brief)
                )
                pairs.append(PreferencePair(winner=anchor_vec, loser=loser_vec, source="weak_rule"))

            for mode in SYNTHETIC_NEGATIVE_MODES:
                neg = synthetic_negative(anchor, mode)
                neg_vec = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(neg, brief))
                pairs.append(PreferencePair(winner=anchor_vec, loser=neg_vec, source="synthetic"))

            reranker.fit(pairs)
            model_path = settings.output_path / "models" / "reranker.joblib"
            reranker.save(model_path)

            for pkg in critiqued:
                feats = CandidateFeatureExtractor.extract(pkg.candidate, brief)
                rerank_score = reranker.score(CandidateFeatureExtractor.vectorize(feats))
                pkg.candidate.total_score = 0.6 * pkg.critique.total_score + 0.4 * rerank_score
                pkg.candidate.score_breakdown["reranker"] = rerank_score
        else:
            for pkg in critiqued:
                pkg.candidate.total_score = pkg.critique.total_score

        critiqued.sort(key=lambda x: x.candidate.total_score, reverse=True)

        log("[8/8] Exporting artifacts and report")
        exporter = ExportService(job)
        final_packages: list[CandidatePackage] = []
        for pkg in critiqued[:9]:
            artifacts = exporter.export(video_path, pkg.candidate)
            final_packages.append(
                CandidatePackage(candidate=pkg.candidate, critique=pkg.critique, artifacts=artifacts)
            )

        report = ReportService(job)
        report_paths = report.build(
            brief_text=brief_text,
            plan=plan.model_dump(),
            candidate_packages=[p.model_dump() for p in final_packages],
            tag_stats=_tag_stats([s.model_dump() for s in bundle.shots]),
        )

        result = {
            "job_id": job,
            "brief": brief.model_dump(),
            "plan": plan.model_dump(),
            "memory_path": str((settings.output_path / "memory" / f"{job}.json").as_posix()),
            "candidates": [p.model_dump() for p in final_packages],
            "report": report_paths,
        }

        result_path = settings.output_path / job / "result.json"
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return result
