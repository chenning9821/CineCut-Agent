"""Brief parsing and planning schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BriefSpec(BaseModel):
    """Structured user intent extracted from natural-language brief."""

    target_duration: int = Field(default=60, ge=10, le=180)
    target_aspect_ratio: str = Field(default="9:16")
    style_preset: str = Field(default="fast_emotional")
    must_include: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)
    preferred_characters: list[str] = Field(default_factory=list)
    pacing: str = Field(default="fast")
    subtitle_style: str = Field(default="bold_high_contrast")
    tone: str = Field(default="dramatic")
    ending_type: str = Field(default="payoff")


class StoryBeat(BaseModel):
    """Director-produced beat plan unit."""

    beat_id: str
    narrative_role: str
    intent: str
    query: str
    weight: float = Field(default=1.0, ge=0.0)


class StoryPlan(BaseModel):
    """Structured beat plan for retrieval/editing."""

    beats: list[StoryBeat]
    global_intent: str


class PipelineOptions(BaseModel):
    """Runtime options for candidate generation."""

    allow_reorder: bool = False
    duration_targets: list[int] = Field(default_factory=lambda: [30, 60, 90])
    duration_tolerance: float = 3.0
    provider: str = "auto"


class PipelineRequest(BaseModel):
    """Input request for rough-cut pipeline."""

    video_path: str
    brief_text: str
    options: PipelineOptions = Field(default_factory=PipelineOptions)
