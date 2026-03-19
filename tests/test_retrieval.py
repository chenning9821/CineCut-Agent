from __future__ import annotations

from app.memory.index import MemoryRetriever
from app.schemas.memory import EpisodeMemory, MemoryBundle, MemoryQuery, SceneMemory, ShotMemory


def _bundle() -> MemoryBundle:
    shots = [
        ShotMemory(
            shot_id="s1",
            start=0,
            end=3,
            keyframe_path="k1.jpg",
            asr_text="character A conflict",
            ocr_text="",
            audio_energy=0.8,
            motion_intensity=0.7,
            vlm_caption="close conflict",
            shot_size="close-up",
            camera_angle="eye-level",
            camera_motion="static",
            narrative_role="conflict",
            emotion_intensity=0.9,
            dialogue_density=0.6,
        ),
        ShotMemory(
            shot_id="s2",
            start=3,
            end=6,
            keyframe_path="k2.jpg",
            asr_text="calm setup",
            ocr_text="",
            audio_energy=0.2,
            motion_intensity=0.2,
            vlm_caption="wide street",
            shot_size="wide",
            camera_angle="high",
            camera_motion="pan",
            narrative_role="setup",
            emotion_intensity=0.2,
            dialogue_density=0.2,
        ),
    ]
    return MemoryBundle(
        video_id="v1",
        shots=shots,
        scenes=[
            SceneMemory(
                scene_id="sc1",
                shot_ids=["s1", "s2"],
                scene_summary="summary",
                main_characters=["A"],
                dialogue_summary="summary",
                emotion_trend=[0.9, 0.2],
                narrative_role="conflict",
            )
        ],
        episodes=[
            EpisodeMemory(
                episode_id="ep1",
                global_summary="g",
                climax_points=[1.0],
                reveal_points=[2.0],
                character_relations=["A-B"],
                theme_keywords=["conflict"],
            )
        ],
    )


def test_retrieval_query() -> None:
    ret = MemoryRetriever(_bundle())
    q = MemoryQuery(text="conflict", top_k=1, emotion_min=0.3)
    hits = ret.query(q)
    assert len(hits) == 1
    assert hits[0].shot.shot_id == "s1"
