"""Scores question pairs with chat's embedder and cache guard, to choose CACHE_SIMILARITY (T2-7).

Run from the repo root with chat's requirements installed:
    python eval/tune_cache.py --threshold 0.92
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "chat"))

import embedder  # noqa: E402  chat's own code, so these are the scores and checks chat uses
from cache_guard import same_details  # noqa: E402

PAIRS = Path(__file__).resolve().parent / "cache_pairs.json"


def similarity(model, a, b):
    # the vectors are normalised, so the dot product is the cosine similarity
    return sum(x * y for x, y in zip(embedder.embed_question(model, a), embedder.embed_question(model, b)))


def main():
    parser = argparse.ArgumentParser(description="Score question pairs to choose CACHE_SIMILARITY.")
    parser.add_argument("--threshold", type=float, default=0.92)
    args = parser.parse_args()

    model = embedder.load_model()
    sets = json.loads(PAIRS.read_text())
    counts = {}
    print(f"| Set | Kind | Question A | Question B | Similarity | Same details | At {args.threshold} |")
    print("|---|---|---|---|---|---|---|")
    for set_name, kinds in sets.items():
        for kind, should_hit in (("paraphrase", True), ("near_miss", False)):
            hits = 0
            for a, b in kinds[kind]:
                score = similarity(model, a, b)
                same = same_details(a, b)
                hit = score >= args.threshold and same
                hits += hit
                mark = "" if hit == should_hit else " (wrong)"
                print(f"| {set_name} | {kind} | {a} | {b} | {score:.4f} | {same} | {'hit' if hit else 'miss'}{mark} |")
            counts[set_name, kind] = (hits, len(kinds[kind]))

    print()
    for (set_name, kind), (hits, total) in counts.items():
        print(f"{set_name} {kind}: {hits}/{total} hit")


if __name__ == "__main__":
    main()
