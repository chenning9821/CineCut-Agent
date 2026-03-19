from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.schemas.brief import BriefSpec
from app.schemas.timeline import TimelineCandidate
from app.services.reranker import (
    CandidateFeatureExtractor,
    PairwiseLogisticReranker,
    PreferencePair,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train lightweight pairwise reranker")
    parser.add_argument("--pairs", default="sample_data/preference_pairs.json")
    parser.add_argument("--out", default="outputs/models/reranker.joblib")
    args = parser.parse_args()

    pairs_path = ROOT / args.pairs
    rows = json.loads(pairs_path.read_text(encoding="utf-8"))

    training: list[PreferencePair] = []
    brief = BriefSpec()

    for row in rows:
        winner = TimelineCandidate(**row["winner"])
        loser = TimelineCandidate(**row["loser"])
        fw = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(winner, brief))
        fl = CandidateFeatureExtractor.vectorize(CandidateFeatureExtractor.extract(loser, brief))
        training.append(PreferencePair(winner=fw, loser=fl, source=row.get("source", "synthetic")))

    model = PairwiseLogisticReranker()
    model.fit(training)
    out_path = ROOT / args.out
    model.save(out_path)

    # Training sanity score.
    sample_score = model.score(np.mean([p.winner for p in training], axis=0))
    print(f"saved={out_path.as_posix()}")
    print(f"sample_score={sample_score:.4f}")


if __name__ == "__main__":
    main()
