"""Build shot/scene/episode memory with multimodal fallbacks."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.core.cache import JsonFileCache
from app.core.config import settings
from app.providers.base import ProviderBase
from app.schemas.memory import EpisodeMemory, MemoryBundle, SceneMemory, ShotMemory


class MemoryBuilder:
    """Create hierarchical memory from long video using optional toolchain."""

    def __init__(self, provider: ProviderBase):
        self.provider = provider
        self.cache = JsonFileCache(settings.cache_path)

    def _probe_duration(self, video_path: str) -> float:
        """Use ffprobe if available; fallback to 120s."""

        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            video_path,
        ]
        try:
            out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True).strip()
            return max(1.0, float(out))
        except Exception:
            return 120.0

    def _detect_shots(self, video_path: str, duration: float) -> list[tuple[float, float]]:
        """Scene detection with PySceneDetect fallback to fixed windows."""

        try:
            from scenedetect import ContentDetector, SceneManager, VideoManager

            video_manager = VideoManager([video_path])
            scene_manager = SceneManager()
            scene_manager.add_detector(ContentDetector(threshold=28.0))
            video_manager.start()
            scene_manager.detect_scenes(frame_source=video_manager)
            scene_list = scene_manager.get_scene_list()
            shots = []
            for start_tc, end_tc in scene_list:
                shots.append((start_tc.get_seconds(), end_tc.get_seconds()))
            if shots:
                return shots
        except Exception:
            pass

        step = 4.0
        shots = []
        start = 0.0
        while start < duration:
            end = min(duration, start + step)
            shots.append((start, end))
            start = end
        return shots

    async def _caption(self, context: str) -> str:
        key = f"caption::{context}"
        cached = self.cache.get(key)
        if cached is not None:
            return str(cached)
        try:
            value = await self.provider.caption_clip(context)
        except Exception:
            value = f"Fallback caption: {context[:80]}"
        self.cache.set(key, value)
        return value

    async def _tag(self, context: str) -> dict[str, str | float]:
        key = f"tag::{context}"
        cached = self.cache.get(key)
        if cached is not None:
            return dict(cached)
        try:
            tags = await self.provider.tag_shot(context)
        except Exception:
            tags = {
                "shot_size": "medium",
                "camera_angle": "eye-level",
                "camera_motion": "static",
                "narrative_role": "setup",
                "emotion_intensity": 0.4,
                "dialogue_density": 0.4,
            }
        self.cache.set(key, tags)
        return tags

    def _asr_stub(self, idx: int, start: float, end: float) -> str:
        return f"Shot {idx} dialogue from {start:.1f}s to {end:.1f}s with conflict and reveal clues."

    def _ocr_stub(self, idx: int) -> str:
        return f"OCR text marker #{idx}"

    async def build(self, video_path: str, video_id: str) -> MemoryBundle:
        """Build complete memory bundle for one video."""

        duration = self._probe_duration(video_path)
        shots_raw = self._detect_shots(video_path, duration)
        keyframe_dir = settings.output_path / "keyframes" / video_id
        keyframe_dir.mkdir(parents=True, exist_ok=True)

        shots: list[ShotMemory] = []
        for idx, (start, end) in enumerate(shots_raw, start=1):
            context = f"video={Path(video_path).name} shot={idx} start={start:.1f} end={end:.1f}"
            caption = await self._caption(context)
            tags = await self._tag(f"{context} {caption}")
            shot = ShotMemory(
                shot_id=f"s{idx:04d}",
                start=float(start),
                end=float(end),
                keyframe_path=str((keyframe_dir / f"s{idx:04d}.jpg").as_posix()),
                asr_text=self._asr_stub(idx, start, end),
                ocr_text=self._ocr_stub(idx),
                audio_energy=min(1.0, 0.3 + (idx % 5) * 0.12),
                motion_intensity=min(1.0, 0.2 + (idx % 4) * 0.18),
                vlm_caption=caption,
                shot_size=str(tags.get("shot_size", "medium")),
                camera_angle=str(tags.get("camera_angle", "eye-level")),
                camera_motion=str(tags.get("camera_motion", "static")),
                narrative_role=str(tags.get("narrative_role", "setup")),
                emotion_intensity=float(tags.get("emotion_intensity", 0.4)),
                dialogue_density=float(tags.get("dialogue_density", 0.4)),
            )
            shots.append(shot)

        scenes: list[SceneMemory] = []
        group = 4
        for i in range(0, len(shots), group):
            chunk = shots[i : i + group]
            if not chunk:
                continue
            joined_caption = " ".join(s.vlm_caption for s in chunk)
            try:
                summary = await self.provider.summarize_scene(joined_caption)
            except Exception:
                summary = f"Scene around {chunk[0].start:.1f}-{chunk[-1].end:.1f}s"
            scenes.append(
                SceneMemory(
                    scene_id=f"sc{i // group + 1:03d}",
                    shot_ids=[s.shot_id for s in chunk],
                    scene_summary=summary,
                    main_characters=["A"] if (i // group) % 2 == 0 else ["B"],
                    dialogue_summary="; ".join(s.asr_text for s in chunk[:2]),
                    emotion_trend=[s.emotion_intensity for s in chunk],
                    narrative_role=chunk[min(1, len(chunk) - 1)].narrative_role,
                )
            )

        episode = EpisodeMemory(
            episode_id="ep001",
            global_summary=f"Video with {len(shots)} shots and {len(scenes)} scenes.",
            climax_points=[s.start for s in shots if s.emotion_intensity > 0.7][:5],
            reveal_points=[s.start for s in shots if s.narrative_role == "reveal"][:5],
            character_relations=["A-B conflict", "A self-growth"],
            theme_keywords=["conflict", "reveal", "emotion"],
        )

        bundle = MemoryBundle(video_id=video_id, shots=shots, scenes=scenes, episodes=[episode])
        out_path = settings.output_path / "memory" / f"{video_id}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(bundle.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
        return bundle
