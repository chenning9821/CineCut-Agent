"""Abstract multimodal provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderBase(ABC):
    """Unified provider methods used across pipeline."""

    @abstractmethod
    async def caption_clip(self, context: str) -> str:
        """Generate clip caption."""

    @abstractmethod
    async def tag_shot(self, context: str) -> dict[str, str | float]:
        """Return cinematic tags for one shot."""

    @abstractmethod
    async def summarize_scene(self, context: str) -> str:
        """Return scene-level summary."""

    @abstractmethod
    async def plan_edit(self, brief_text: str) -> str:
        """Return structured planning JSON as string."""

    @abstractmethod
    async def critique_timeline(self, context: str) -> str:
        """Return critique text or JSON string."""

    @abstractmethod
    async def judge_pairwise(self, context: str) -> str:
        """Choose winner between A/B candidate."""
