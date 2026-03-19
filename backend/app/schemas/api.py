"""API request and response schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.brief import PipelineOptions


class JobCreateRequest(BaseModel):
    """HTTP request for new editing job."""

    video_path: str
    brief_text: str
    options: PipelineOptions = Field(default_factory=PipelineOptions)


class JobSummaryResponse(BaseModel):
    """Lightweight job status response."""

    job_id: str
    status: str
    updated_at: datetime


class JobDetailResponse(BaseModel):
    """Detailed job state with logs and result payload."""

    job_id: str
    status: str
    logs: list[str]
    result: dict


class PreferenceCreateRequest(BaseModel):
    """Pairwise annotation request."""

    job_id: str
    candidate_a: str
    candidate_b: str
    winner: str
    source: str = "human"


class EvalRunRequest(BaseModel):
    """Run evaluation with system/ablation selection."""

    benchmark_path: str = "sample_data/benchmark.json"
    system: str = "full_system"
    ablation: str | None = None
