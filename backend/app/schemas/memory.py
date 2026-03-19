"""Hierarchical memory schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ShotMemory(BaseModel):
    """Shot-level multimodal memory."""

    shot_id: str
    start: float
    end: float
    keyframe_path: str
    asr_text: str
    ocr_text: str
    audio_energy: float
    motion_intensity: float
    vlm_caption: str
    shot_size: str
    camera_angle: str
    camera_motion: str
    narrative_role: str
    emotion_intensity: float = Field(ge=0.0, le=1.0)
    dialogue_density: float = Field(ge=0.0, le=1.0)


class SceneMemory(BaseModel):
    """Scene-level semantic memory."""

    scene_id: str
    shot_ids: list[str]
    scene_summary: str
    main_characters: list[str]
    dialogue_summary: str
    emotion_trend: list[float]
    narrative_role: str


class EpisodeMemory(BaseModel):
    """Episode-level global narrative memory."""

    episode_id: str
    global_summary: str
    climax_points: list[float]
    reveal_points: list[float]
    character_relations: list[str]
    theme_keywords: list[str]


class MemoryBundle(BaseModel):
    """All hierarchical memories for a video."""

    video_id: str
    shots: list[ShotMemory]
    scenes: list[SceneMemory]
    episodes: list[EpisodeMemory]


class MemoryQuery(BaseModel):
    """Hybrid retrieval query against memory."""

    text: str
    preferred_characters: list[str] = Field(default_factory=list)
    emotion_min: float = 0.0
    narrative_roles: list[str] = Field(default_factory=list)
    shot_tags: list[str] = Field(default_factory=list)
    top_k: int = 10
