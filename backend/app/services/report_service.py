"""Report generation in Markdown and HTML."""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Template

from app.core.config import settings


HTML_TEMPLATE = """
<!doctype html>
<html>
<head>
  <meta charset=\"utf-8\" />
  <title>CineCut Report</title>
  <style>
    body { font-family: 'Segoe UI', sans-serif; margin: 24px; }
    .card { border: 1px solid #ccc; border-radius: 8px; padding: 12px; margin-bottom: 12px; }
    code { background: #f2f2f2; padding: 2px 4px; }
    pre { background: #f7f7f7; padding: 12px; overflow: auto; }
  </style>
</head>
<body>
  <h1>CineCut-Agent Report</h1>
  <p><strong>Brief:</strong> {{ brief_text }}</p>
  <h2>Structured Plan</h2>
  <pre>{{ plan_json }}</pre>
  <h2>Candidates</h2>
  {% for c in candidates %}
    <div class=\"card\">
      <h3>{{ c.candidate.candidate_id }} - {{ c.candidate.strategy }}</h3>
      <p>Total Duration: {{ '%.2f'|format(c.candidate.total_duration) }}s | Total Score: {{ '%.3f'|format(c.candidate.total_score) }}</p>
      <p>Score Breakdown: <code>{{ c.candidate.score_breakdown }}</code></p>
      <p>Artifacts:</p>
      <ul>
        <li>Video: {{ c.artifacts.video_path }}</li>
        <li>Timeline: {{ c.artifacts.timeline_json_path }}</li>
        <li>SRT: {{ c.artifacts.srt_path }}</li>
      </ul>
      <p>Critique Suggestions:</p>
      <ul>
      {% for s in c.critique.suggestions %}<li>{{ s }}</li>{% endfor %}
      </ul>
    </div>
  {% endfor %}
</body>
</html>
"""


class ReportService:
    """Generate markdown and html explainability report."""

    def __init__(self, job_id: str):
        self.base_dir = settings.output_path / job_id
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def build(self, brief_text: str, plan: dict, candidate_packages: list[dict], tag_stats: dict) -> dict[str, str]:
        """Write report artifacts and return paths."""

        md_path = self.base_dir / "report.md"
        html_path = self.base_dir / "report.html"

        lines = [
            "# CineCut-Agent Report",
            "",
            "## Brief",
            brief_text,
            "",
            "## Structured Plan",
            "```json",
            json.dumps(plan, ensure_ascii=False, indent=2),
            "```",
            "",
            "## Cinematic Tag Stats",
            "```json",
            json.dumps(tag_stats, ensure_ascii=False, indent=2),
            "```",
            "",
            "## Candidates",
        ]

        for pkg in candidate_packages:
            candidate = pkg["candidate"]
            critique = pkg["critique"]
            artifacts = pkg["artifacts"]
            lines.extend(
                [
                    f"### {candidate['candidate_id']} - {candidate['strategy']}",
                    f"- total_duration: {candidate['total_duration']:.2f}",
                    f"- total_score: {candidate['total_score']:.3f}",
                    f"- score_breakdown: `{candidate['score_breakdown']}`",
                    "- selected clips:",
                ]
            )
            for clip in candidate["clips"]:
                lines.append(
                    f"  - {clip['shot_id']} ({clip['start']:.1f}-{clip['end']:.1f}) "
                    f"role={clip['narrative_role']}, reason={clip['reason']}"
                )
            lines.extend(
                [
                    "- suggestions:",
                ]
            )
            for s in critique["suggestions"]:
                lines.append(f"  - {s}")
            lines.extend(
                [
                    "- artifacts:",
                    f"  - video: `{artifacts['video_path']}`",
                    f"  - timeline: `{artifacts['timeline_json_path']}`",
                    f"  - srt: `{artifacts['srt_path']}`",
                    "",
                ]
            )

        lines.extend(
            [
                "## Failure Cases and Improvement Suggestions",
                "- Low-score candidates usually miss brief constraints or over-repeat similar shots.",
                "- Improve retrieval by adding stronger character/entity linking and ASR confidence gating.",
                "- Improve reranker by adding more human preferences.",
            ]
        )

        md_path.write_text("\n".join(lines), encoding="utf-8")

        template = Template(HTML_TEMPLATE)
        html = template.render(
            brief_text=brief_text,
            plan_json=json.dumps(plan, ensure_ascii=False, indent=2),
            candidates=candidate_packages,
        )
        html_path.write_text(html, encoding="utf-8")

        return {"markdown": str(md_path.as_posix()), "html": str(html_path.as_posix())}
