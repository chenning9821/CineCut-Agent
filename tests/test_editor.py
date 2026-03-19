from __future__ import annotations

from app.agents.editor import EditorAgent
from app.schemas.brief import BriefSpec


def test_editor_candidates() -> None:
    editor = EditorAgent(allow_reorder=False, duration_tolerance=2)
    retrieved = {
        "setup": [
            {"shot_id": "s1", "start": 10.0, "end": 20.0, "score": 0.9, "narrative_role": "setup"},
            {"shot_id": "s2", "start": 0.0, "end": 8.0, "score": 0.8, "narrative_role": "conflict"},
        ]
    }
    out = editor.build_candidates(retrieved, BriefSpec(), [30])
    assert len(out) == 3
    assert out[0].candidate_id.startswith("A-")
    if out[0].clips:
        assert out[0].clips[0].start <= out[0].clips[-1].start
