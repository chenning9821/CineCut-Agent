"""Hierarchical memory index and retrieval helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from app.schemas.memory import MemoryBundle, MemoryQuery, ShotMemory


def hash_embedding(text: str, dim: int = 128) -> np.ndarray:
    """Create deterministic lightweight embedding from text."""

    vec = np.zeros(dim, dtype=np.float32)
    if not text:
        return vec
    for token in text.lower().split():
        idx = abs(hash(token)) % dim
        vec[idx] += 1.0
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec


@dataclass
class ScoredShot:
    """Shot with retrieval score and rationale."""

    shot: ShotMemory
    score: float
    rationale: str


class VectorIndex:
    """Vector index with optional FAISS acceleration."""

    def __init__(self) -> None:
        self._use_faiss = False
        self._faiss_index = None
        self._matrix = np.zeros((0, 128), dtype=np.float32)
        self._ids: list[str] = []
        try:
            import faiss  # type: ignore

            self._faiss = faiss
            self._use_faiss = True
        except Exception:
            self._faiss = None

    def build(self, shots: list[ShotMemory]) -> None:
        """Build index from shot memory list."""

        self._ids = [s.shot_id for s in shots]
        embs = [hash_embedding(f"{s.asr_text} {s.ocr_text} {s.vlm_caption}") for s in shots]
        if embs:
            self._matrix = np.vstack(embs).astype(np.float32)
        else:
            self._matrix = np.zeros((0, 128), dtype=np.float32)

        if self._use_faiss and len(shots) > 0:
            dim = self._matrix.shape[1]
            self._faiss_index = self._faiss.IndexFlatIP(dim)
            self._faiss_index.add(self._matrix)

    def search(self, query_text: str, top_k: int = 10) -> list[tuple[str, float]]:
        """Search ids and scores by cosine similarity."""

        if len(self._ids) == 0:
            return []
        q = hash_embedding(query_text).reshape(1, -1).astype(np.float32)
        if self._use_faiss and self._faiss_index is not None:
            scores, idx = self._faiss_index.search(q, min(top_k, len(self._ids)))
            return [(self._ids[i], float(s)) for i, s in zip(idx[0], scores[0]) if i >= 0]

        scores = (self._matrix @ q.T).reshape(-1)
        top_idx = np.argsort(-scores)[:top_k]
        return [(self._ids[i], float(scores[i])) for i in top_idx]


class MemoryRetriever:
    """Hybrid retriever over vector + structured cinematic filters."""

    def __init__(self, bundle: MemoryBundle) -> None:
        self.bundle = bundle
        self._shots = {s.shot_id: s for s in bundle.shots}
        self._index = VectorIndex()
        self._index.build(bundle.shots)

    def query(self, query: MemoryQuery) -> list[ScoredShot]:
        """Retrieve candidate shots ranked by hybrid score."""

        hits = self._index.search(query.text, top_k=max(query.top_k * 3, query.top_k))
        out: list[ScoredShot] = []
        for shot_id, vec_score in hits:
            shot = self._shots[shot_id]
            score = vec_score
            rationale: list[str] = [f"semantic={vec_score:.3f}"]

            if query.preferred_characters:
                char_match = any(c.lower() in shot.asr_text.lower() for c in query.preferred_characters)
                score += 0.1 if char_match else 0.0
                if char_match:
                    rationale.append("character_match")

            if query.narrative_roles and shot.narrative_role in query.narrative_roles:
                score += 0.1
                rationale.append("narrative_role_match")

            if query.emotion_min > 0:
                if shot.emotion_intensity < query.emotion_min:
                    continue
                score += 0.05 * (shot.emotion_intensity - query.emotion_min)

            if query.shot_tags:
                tags = {shot.shot_size, shot.camera_angle, shot.camera_motion}
                overlap = len([t for t in query.shot_tags if t in tags])
                if overlap:
                    score += min(0.15, 0.05 * overlap)
                    rationale.append(f"tag_overlap={overlap}")

            out.append(ScoredShot(shot=shot, score=score, rationale=", ".join(rationale)))

        out.sort(key=lambda x: x.score, reverse=True)
        return out[: query.top_k]

    def redundancy_ratio(self, shot_ids: list[str]) -> float:
        """Simple redundancy measure based on repeated shot ids."""

        if not shot_ids:
            return 0.0
        unique_ratio = len(set(shot_ids)) / len(shot_ids)
        return max(0.0, 1.0 - unique_ratio)

    def diversity_score(self, shot_ids: list[str]) -> float:
        """Diversity over cinematic tags for selected shots."""

        if not shot_ids:
            return 0.0
        tags = set()
        for sid in shot_ids:
            shot = self._shots[sid]
            tags.add((shot.shot_size, shot.camera_motion, shot.narrative_role))
        return min(1.0, len(tags) / max(1, math.ceil(len(shot_ids) * 0.7)))
