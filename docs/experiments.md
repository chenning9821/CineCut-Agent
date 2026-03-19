# Experiments and Evaluation

## Systems
- **baseline_transcript**: ASR-only retrieval.
- **baseline_transcript_caption**: ASR + VLM caption retrieval.
- **full_system**: multimodal memory + multi-agent + critic + reranker.

## Commands
```bash
python scripts/run_eval.py --benchmark sample_data/benchmark.json --system full_system
python scripts/run_eval.py --benchmark sample_data/benchmark.json --system baseline_transcript
python scripts/run_eval.py --benchmark sample_data/benchmark.json --system baseline_transcript_caption
```

## Ablation Commands
```bash
python scripts/run_eval.py --benchmark sample_data/benchmark.json --ablation no_critic
python scripts/run_eval.py --benchmark sample_data/benchmark.json --ablation no_reranker
python scripts/run_eval.py --benchmark sample_data/benchmark.json --ablation no_cinematic_tags
```

## Metrics
- `duration_error`
- `redundancy_ratio`
- `brief_coverage_score`
- `narrative_coverage_score`
- `shot_diversity_score`
- `judge_preference_win_rate`
- `human_preference_win_rate` (placeholder field if no manual labels)

## Output
- Evaluation results are written to `outputs/eval_results.json`.
- Each run also writes per-item traces to `outputs/eval_traces/`.
