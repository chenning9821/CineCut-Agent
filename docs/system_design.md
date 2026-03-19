# System Design

## 1) Architecture Overview

```mermaid
graph TD
  A[Upload Video + Brief] --> B[Brief Parser]
  B --> C[Memory Builder]
  C --> D[Shot Memory]
  C --> E[Scene Memory]
  C --> F[Episode Memory]
  B --> G[DirectorAgent]
  G --> H[RetrieverAgent]
  D --> H
  E --> H
  F --> H
  H --> I[EditorAgent]
  I --> J[Candidate A/B/C]
  J --> K[CriticAgent]
  K --> L[Revise]
  L --> M[Reranker]
  M --> N[Export mp4/json/srt]
  M --> O[Markdown+HTML Report]
  N --> P[Eval Runner]
  O --> P
```

## 2) Data Flow

```mermaid
sequenceDiagram
  participant U as User
  participant API as FastAPI
  participant Q as Job Queue
  participant PL as Pipeline
  participant DB as SQLModel
  U->>API: POST /jobs (video, brief)
  API->>DB: create Job row
  API->>Q: enqueue job
  Q->>PL: run plan->retrieve->edit->critique->revise
  PL->>DB: stage logs + status
  PL->>DB: save candidates + report paths
  U->>API: GET /jobs/{id}
  API-->>U: status + logs + outputs
```

## 3) Key Components
- **Brief Parser**: LLM parse to `BriefSpec`, fallback to regex/rules, default-safe values.
- **Memory Builder**:
  - shot-level: start/end/keyframe/asr/ocr/audio/motion/caption/tags;
  - scene-level: summary/characters/dialogue/emotion trend/narrative role;
  - episode-level: global narrative metadata.
- **RetrieverAgent**: iterative retrieval with sub-queries and hybrid vector + structured filters.
- **EditorAgent**: generates three strategies:
  - A semantic relevance,
  - B pacing + emotion peak,
  - C narrative completeness.
- **CriticAgent**: multi-dimension scoring + revision suggestions.
- **Reranker**: pairwise logistic ranking with synthetic negatives + weak/human labels.

## 4) Memory Schema

```mermaid
classDiagram
  class ShotMemory {
    string shot_id
    float start
    float end
    string keyframe_path
    string asr_text
    string ocr_text
    float audio_energy
    float motion_intensity
    string vlm_caption
    string shot_size
    string camera_angle
    string camera_motion
    string narrative_role
    float emotion_intensity
    float dialogue_density
  }

  class SceneMemory {
    string scene_id
    list shot_ids
    string scene_summary
    list main_characters
    string dialogue_summary
    list emotion_trend
    string narrative_role
  }

  class EpisodeMemory {
    string episode_id
    string global_summary
    list climax_points
    list reveal_points
    list character_relations
    list theme_keywords
  }
```

## 5) Eval and Ablation
- Systems:
  - Baseline1: transcript-only retrieval,
  - Baseline2: transcript+caption retrieval,
  - Full: multimodal memory + multi-agent + critic + reranker.
- Metrics:
  - duration error,
  - redundancy ratio,
  - brief coverage,
  - narrative coverage,
  - shot diversity,
  - judge preference win rate,
  - human preference interface.
- Ablations:
  - remove critic,
  - remove reranker,
  - remove cinematic tags.
