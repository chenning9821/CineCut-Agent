"""API router for CineCut-Agent."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlmodel import Session, select

from app.core.database import engine
from app.core.jobs import runtime_jobs
from app.evaluation.runner import EvalConfig, run_evaluation
from app.models.entities import JobRecord
from app.schemas.api import (
    EvalRunRequest,
    JobCreateRequest,
    JobDetailResponse,
    JobSummaryResponse,
    PreferenceCreateRequest,
)
from app.schemas.brief import PipelineOptions
from app.services.pipeline import CineCutPipeline
from app.services.preference_service import PreferenceService


router = APIRouter()


async def _run_job(job_id: str, req: JobCreateRequest) -> None:
    runtime_jobs.set_status(job_id, "running")
    runtime_jobs.log(job_id, "Pipeline started")

    with Session(engine) as session:
        row = session.get(JobRecord, job_id)
        if row is None:
            return
        row.status = "running"
        row.updated_at = datetime.now(timezone.utc)
        session.add(row)
        session.commit()

    try:
        pipeline = CineCutPipeline(provider_mode=req.options.provider)
        result = await pipeline.run(
            video_path=req.video_path,
            brief_text=req.brief_text,
            options=req.options,
            logger=lambda m: runtime_jobs.log(job_id, m),
            job_id=job_id,
        )

        runtime_jobs.set_result(job_id, result)
        runtime_jobs.set_status(job_id, "succeeded")

        with Session(engine) as session:
            row = session.get(JobRecord, job_id)
            if row is not None:
                row.status = "succeeded"
                row.result_payload = result
                row.updated_at = datetime.now(timezone.utc)
                session.add(row)
                session.commit()
    except Exception as exc:  # pragma: no cover - runtime safety net
        runtime_jobs.log(job_id, f"ERROR: {exc}")
        runtime_jobs.set_status(job_id, "failed")
        with Session(engine) as session:
            row = session.get(JobRecord, job_id)
            if row is not None:
                row.status = "failed"
                row.error_message = str(exc)
                row.updated_at = datetime.now(timezone.utc)
                session.add(row)
                session.commit()


@router.post("/jobs", response_model=JobSummaryResponse)
async def create_job(req: JobCreateRequest, background_tasks: BackgroundTasks) -> JobSummaryResponse:
    """Create and enqueue a new editing job."""

    row = JobRecord(input_video=req.video_path, brief_text=req.brief_text, status="queued")
    with Session(engine) as session:
        session.add(row)
        session.commit()

    runtime_jobs.create(row.id)
    runtime_jobs.log(row.id, "Job queued")

    # Keep task detached from request lifecycle.
    background_tasks.add_task(lambda: asyncio.run(_run_job(row.id, req)))

    return JobSummaryResponse(job_id=row.id, status="queued", updated_at=row.updated_at)


@router.get("/jobs/{job_id}", response_model=JobDetailResponse)
async def get_job(job_id: str) -> JobDetailResponse:
    """Get job status, logs, and result payload."""

    runtime = runtime_jobs.get(job_id)
    if runtime is not None:
        return JobDetailResponse(
            job_id=job_id,
            status=runtime.status,
            logs=runtime.logs,
            result=runtime.result,
        )

    with Session(engine) as session:
        row = session.get(JobRecord, job_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return JobDetailResponse(
            job_id=job_id,
            status=row.status,
            logs=[],
            result=row.result_payload or {},
        )


@router.get("/jobs/{job_id}/candidates")
async def get_candidates(job_id: str) -> dict:
    """Return candidate list for one job."""

    detail = await get_job(job_id)
    candidates = detail.result.get("candidates", [])
    return {"job_id": job_id, "num_candidates": len(candidates), "candidates": candidates}


@router.post("/preferences")
async def add_preference(req: PreferenceCreateRequest) -> dict:
    """Store pairwise preference annotation."""

    service = PreferenceService()
    row = service.add(
        job_id=req.job_id,
        candidate_a=req.candidate_a,
        candidate_b=req.candidate_b,
        winner=req.winner,
        source=req.source,
    )
    return {"status": "ok", "preference_id": row.id}


@router.post("/eval/run")
async def run_eval(req: EvalRunRequest) -> dict:
    """Run evaluation and return aggregated metrics."""

    cfg = EvalConfig(benchmark_path=req.benchmark_path, system=req.system, ablation=req.ablation)
    result = await run_evaluation(cfg)
    return result


@router.get("/healthz")
async def healthz() -> dict:
    """Health check endpoint."""

    return {"ok": True}
