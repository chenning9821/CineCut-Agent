from __future__ import annotations

from app.agents.critic import CriticAgent
from app.providers.local_stub import LocalStubProvider
from app.schemas.brief import BriefSpec
from app.schemas.memory import EpisodeMemory, MemoryBundle, SceneMemory, ShotMemory
from app.schemas.timeline import TimelineCandidate, TimelineClip


def _memory() -> MemoryBundle:
    shot = ShotMemory(
        shot_id="s1",
        start=0,
        end=5,
        keyframe_path="k.jpg",
        asr_text="",
        ocr_text="",
        audio_energy=0.5,
        motion_intensity=0.5,
        vlm_caption="",
        shot_size="close-up",
        camera_angle="eye-level",
        camera_motion="static",
        narrative_role="conflict",
        emotion_intensity=0.8,
        dialogue_density=0.3,
    )
    return MemoryBundle(
        video_id="v",
        shots=[shot],
        scenes=[
            SceneMemory(
                scene_id="sc",
                shot_ids=["s1"],
                scene_summary="",
                main_characters=[],
                dialogue_summary="",
                emotion_trend=[0.8],
                narrative_role="conflict",
            )
        ],
        episodes=[
            EpisodeMemory(
                episode_id="ep",
                global_summary="",
                climax_points=[],
                reveal_points=[],
                character_relations=[],
                theme_keywords=[],
            )
        ],
    )


def test_critic_score_and_revise() -> None:
    critic = CriticAgent(LocalStubProvider(), _memory())
    candidate = TimelineCandidate(
        candidate_id="A-60",
        strategy="semantic",
        target_duration=60,
        clips=[TimelineClip(shot_id="s1", start=0, end=5, reason="conflict")],
        total_duration=5,
        total_score=0,
    )
    c = critic.score(candidate, BriefSpec())
    assert 0 <= c.total_score <= 1
    revised = critic.revise(candidate, c)
    assert revised.total_score == c.total_score
