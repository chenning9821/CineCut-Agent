"""Gradio demo for CineCut-Agent."""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import settings
from app.core.database import init_db
from app.schemas.brief import PipelineOptions
from app.services.pipeline import CineCutPipeline
from app.services.preference_service import PreferenceService


def _save_upload(video_file: str) -> str:
    uploads = settings.output_path / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    src = Path(video_file)
    dst = uploads / src.name
    shutil.copyfile(src, dst)
    return str(dst.as_posix())


def _run_pipeline(video_file: str, brief_text: str, durations: str, provider: str, allow_reorder: bool):
    if not video_file:
        return "No video provided", "{}", None, None, None, "", ""

    path = _save_upload(video_file)
    targets = [int(x.strip()) for x in durations.split(",") if x.strip()]
    options = PipelineOptions(
        provider=provider,
        duration_targets=targets or [30, 60, 90],
        allow_reorder=allow_reorder,
    )

    logs: list[str] = []

    def logger(msg: str) -> None:
        logs.append(msg)

    pipeline = CineCutPipeline(provider_mode=provider)
    result = asyncio.run(
        pipeline.run(
            video_path=path,
            brief_text=brief_text,
            options=options,
            logger=logger,
        )
    )

    candidates = result.get("candidates", [])
    videos = [c["artifacts"]["video_path"] for c in candidates[:3] if c.get("artifacts")]
    timeline_preview = json.dumps(candidates[0]["candidate"], ensure_ascii=False, indent=2) if candidates else "{}"
    explain_preview = json.dumps(
        {
            "brief": result.get("brief", {}),
            "plan": result.get("plan", {}),
            "first_candidate": candidates[0] if candidates else {},
        },
        ensure_ascii=False,
        indent=2,
    )
    job_id = result.get("job_id", "")

    v1 = videos[0] if len(videos) > 0 else None
    v2 = videos[1] if len(videos) > 1 else None
    v3 = videos[2] if len(videos) > 2 else None
    return "\n".join(logs), timeline_preview, v1, v2, v3, explain_preview, job_id


def _submit_preference(job_id: str, candidate_a: str, candidate_b: str, winner: str):
    if not all([job_id, candidate_a, candidate_b, winner]):
        return "Missing fields"
    service = PreferenceService()
    row = service.add(
        job_id=job_id,
        candidate_a=candidate_a,
        candidate_b=candidate_b,
        winner=winner,
        source="human",
    )
    return f"Saved preference: {row.id}"


def build_app() -> gr.Blocks:
    """Construct Gradio app with pipeline and preference tabs."""

    init_db()
    with gr.Blocks(title="CineCut-Agent Demo") as demo:
        gr.Markdown("# CineCut-Agent\nNarrative-aware Multimodal Video Editing Agent")

        with gr.Tab("Rough Cut"):
            with gr.Row():
                video = gr.Video(label="Upload Video")
                brief = gr.Textbox(label="Creative Brief", lines=6)

            with gr.Row():
                durations = gr.Textbox(label="Duration Targets (comma)", value="30,60,90")
                provider = gr.Dropdown(label="Provider", choices=["auto", "stub", "openai"], value="auto")
                allow_reorder = gr.Checkbox(label="Allow Reorder", value=False)

            run_btn = gr.Button("Run Pipeline", variant="primary")
            logs = gr.Textbox(label="Task Progress / Logs", lines=10)
            timeline = gr.Code(label="Candidate Timeline Preview", language="json")

            with gr.Row():
                out_v1 = gr.Video(label="Candidate Video 1")
                out_v2 = gr.Video(label="Candidate Video 2")
                out_v3 = gr.Video(label="Candidate Video 3")

            explain = gr.Code(label="Segment-level Explanation", language="json")
            job_id_box = gr.Textbox(label="Last Job ID")

            run_btn.click(
                fn=_run_pipeline,
                inputs=[video, brief, durations, provider, allow_reorder],
                outputs=[logs, timeline, out_v1, out_v2, out_v3, explain, job_id_box],
            )

        with gr.Tab("A/B Preference"):
            gr.Markdown("Select better cut for lightweight reranker feedback")
            pref_job = gr.Textbox(label="Job ID")
            cand_a = gr.Textbox(label="Candidate A ID", value="A-60")
            cand_b = gr.Textbox(label="Candidate B ID", value="B-60")
            winner = gr.Radio(label="Winner", choices=["A", "B"], value="A")
            submit_pref = gr.Button("Submit Preference")
            pref_status = gr.Textbox(label="Status")
            submit_pref.click(
                fn=_submit_preference,
                inputs=[pref_job, cand_a, cand_b, winner],
                outputs=[pref_status],
            )

    return demo


def launch() -> None:
    """Launch gradio server."""

    app = build_app()
    app.launch(server_name="0.0.0.0", server_port=7860)


if __name__ == "__main__":
    launch()
