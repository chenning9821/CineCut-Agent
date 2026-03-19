# Landscape Review (2025-2026 Focus)

## Why CineCut-Agent Instead of Pure Video Generation
- Job target is multimodal creation agent engineering, where core value is planning, retrieval, memory, orchestration, and evaluation.
- Rough-cut editing is practical for interview demos: deterministic output, measurable quality, and explainable decisions.
- Pure generation requires high-cost model training/infrastructure and is harder to evaluate causally in a single project cycle.

## Recent Papers and How We Use Them

## Long Video Understanding
1. **Vidi** (arXiv:2504.15681)  
   Takeaway: temporal retrieval and grounding are first-class skills for video editing agents.  
   Adoption: timeline grounding interfaces and retrieval score decomposition.

2. **Think with Videos / VideoExplorer** (arXiv:2506.10821)  
   Takeaway: iterative sub-question reasoning improves long-context evidence collection.  
   Adoption: RetrieverAgent iterative sub-query loop.

3. **GCAgent** (arXiv:2511.12027)  
   Takeaway: dynamic memory hierarchy is key for long videos.  
   Adoption: shot/scene/episode memory layering.

4. **WorldMM** (arXiv:2512.02425)  
   Takeaway: episodic + semantic memory supports long-horizon reasoning.  
   Adoption: retrievable memory views for narrative and character constraints.

## Temporal Retrieval for Editing
5. **TimeScope** (arXiv:2509.26360)  
   Takeaway: query-conditioned temporal grounding should align with task intent.  
   Adoption: brief-aware retrieval scoring and multi-round refinement.

## Cinematic Understanding
6. **ShotBench** (arXiv:2506.21356)  
   Takeaway: camera grammar dimensions need explicit evaluation, not generic captioning.  
   Adoption: shot-size/angle/motion tags and report stats.

7. **CineTechBench** (arXiv:2505.15145)  
   Takeaway: cinematography dimensions can be represented as compositional labels.  
   Adoption: hybrid VLM + rule fallback tagging and diversity metrics.

## Preference Optimization / Reranking
8. **Sharpening Video LLM with DPO** (arXiv:2507.22658)  
   Takeaway: preference-driven optimization can improve ranking quality without full model retrain.  
   Adoption: lightweight pairwise reranker over engineered features.

9. **TEMPLE** (AAAI 2026 code release)  
   Takeaway: synthetic negatives and progressive temporal alignment are practical.  
   Adoption: seven synthetic negative strategies for preference data generation.

10. **M3-Agent** (arXiv:2508.09736)  
    Takeaway: memory-augmented multi-agent workflows benefit from explicit critique loops.  
    Adoption: Director/Retriever/Editor/Critic closed loop.

## Reference Repositories (Used as Design Input)
- bytedance/vidi
- Vchitect/ShotBench
- yhy-2000/VideoDeepResearch
- lscpku/TEMPLE
- PRIS-CV/CineTechBench
- Vchitect/VBench

## Selected Engineering Strategy
- Build a runnable rough-cut system with:
  - multimodal memory,
  - iterative retrieval,
  - multi-agent planning/critique,
  - lightweight preference reranker,
  - baseline/full/ablation evaluation.
- Keep model provider abstracted so API and local stub are interchangeable.
- Optimize for interview explainability: every selected clip carries explicit rationale and metrics.
