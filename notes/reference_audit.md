# Reference Audit

## Scope and Rule
- Main repo is fully new implementation.
- Reference repos are used for architecture and evaluation ideas only.
- If license is non-commercial or unclear, we do not copy implementation code.

## 1) bytedance/vidi
- Remote: https://github.com/bytedance/vidi
- Cloned commit: `fc30c870843a8e8e76864702b48b400b712fe0a8`
- License: `LICENSE.txt` present, CC BY-NC 4.0 (non-commercial).
- Repo role: large multimodal video understanding/editing family, with temporal retrieval and grounding benchmarks.
- Borrowable:
  - temporal retrieval task framing and evaluation protocol style;
  - query-to-time-range output schema idea;
  - benchmark folder organization (`VUE_*` style split).
- Not directly reusable:
  - model training/inference code and checkpoints under non-commercial boundary;
  - anything tied to closed internal stack.
- Relation to CineCut-Agent:
  - informs retrieval-oriented editing module and timeline grounding interfaces.

## 2) Vchitect/ShotBench
- Remote: https://github.com/Vchitect/ShotBench
- Cloned commit: `0f337a337a8cf2743e4bf4751d849fc0e8919f44`
- License: no standard license file found in root.
- Repo role: benchmark for cinematic understanding over QA dimensions.
- Borrowable:
  - cinematic dimension taxonomy and score breakdown style;
  - evaluation table/reporting patterns for shot-level capability.
- Not directly reusable:
  - code/data assets without explicit permissive license.
- Relation to CineCut-Agent:
  - drives our cinematic tagging schema and reporting statistics.

## 3) yhy-2000/VideoDeepResearch
- Remote: https://github.com/yhy-2000/VideoDeepResearch
- Cloned commit: `8588b1468420dbf2ba0eb15c96c6da18838c6fed`
- License: no standard license file found in root.
- Repo role: iterative long-video reasoning (sub-question -> locate -> perceive loop).
- Borrowable:
  - iterative retrieval loop and interpretable reasoning trajectory logging;
  - trajectory-level preference optimization concept.
- Not directly reusable:
  - training scripts/code paths lacking clear licensing.
- Relation to CineCut-Agent:
  - motivates RetrieverAgent multi-round sub-query retrieval.

## 4) lscpku/TEMPLE
- Remote: https://github.com/lscpku/TEMPLE
- Cloned commit: `59f135d0448e4b2bf80f29a620d7419e0c92d540`
- License: no standard license file found in root.
- Repo role: temporal understanding alignment and synthetic preference pair generation.
- Borrowable:
  - synthetic negative construction patterns (drop/reverse/shuffle analogs);
  - preference data conversion and training pipeline decomposition.
- Not directly reusable:
  - direct training code/scripts due unclear license boundary.
- Relation to CineCut-Agent:
  - directly inspires lightweight reranker data generation module.

## 5) PRIS-CV/CineTechBench
- Remote: https://github.com/PRIS-CV/CineTechBench
- Cloned commit: `86ac87a1fdc7552ceab6b8a0dccccaf83093fb94`
- License: no standard license file found in root; paper/distribution notes indicate strict media copyright constraints.
- Repo role: cinematographic technique benchmark (shot scale, angle, movement, etc.).
- Borrowable:
  - cinematic dimensions and benchmark decomposition;
  - camera-movement evaluation ideas for report stats.
- Not directly reusable:
  - dataset assets and evaluation scripts without explicit permissive license.
- Relation to CineCut-Agent:
  - informs shot grammar tags and report-level aesthetic metrics.

## 6) Vchitect/VBench
- Remote: https://github.com/Vchitect/VBench
- Cloned commit: `194fdbd3001d54fbf3dc62e145968e97e15c5ee8`
- License: Apache-2.0.
- Repo role: video benchmark suite with modular metric pipelines.
- Borrowable:
  - metric-pipeline modularization pattern;
  - human-aligned evaluation decomposition and dimension naming.
- Not directly reusable:
  - full benchmark stack is generation-focused and heavyweight for rough-cut MVP.
- Relation to CineCut-Agent:
  - informs our baseline/full/ablation eval runner and metrics registry design.

## Final Adoption Policy
- We reuse ideas, not source code, in core pipeline modules.
- We keep all reference repos under `references/` only.
- For uncertain licenses, we mark source as design inspiration and re-implement from scratch.
