"""Retrieval helpers wrapping memory index."""

from __future__ import annotations

from app.memory.index import MemoryRetriever, ScoredShot
from app.schemas.memory import MemoryBundle, MemoryQuery


class IterativeRetriever:
    """Support iterative retrieval by decomposed sub-queries."""

    def __init__(self, bundle: MemoryBundle):
        self.retriever = MemoryRetriever(bundle)

    def multi_round(self, base_query: MemoryQuery, sub_queries: list[str], top_k: int = 12) -> list[ScoredShot]:
        """Run iterative retrieval and merge unique hits."""

        merged: dict[str, ScoredShot] = {}

        first = self.retriever.query(base_query)
        for item in first:
            merged[item.shot.shot_id] = item

        for sq in sub_queries:
            q = base_query.model_copy(update={"text": sq, "top_k": top_k})
            for item in self.retriever.query(q):
                sid = item.shot.shot_id
                if sid not in merged or item.score > merged[sid].score:
                    merged[sid] = item

        values = list(merged.values())
        values.sort(key=lambda x: x.score, reverse=True)
        return values[:top_k]
