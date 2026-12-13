import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "chat"))

import embedder  

PAIRS = Path(__file__).resolve().parent / "cache_pairs.json"


def similarity(model, a, b):
    # the vectors are normalised, so the dot product is the cosine similarity
    return sum(x * y for x, y in zip(embedder.embed_question(model, a), embedder.embed_question(model, b)))


def main():
    parser = argparse.ArgumentParser(description="Score question pairs to choose CACHE_SIMILARITY.")
    parser.add_argument("--threshold", type=float, default=0.95)
    args = parser.parse_args()

    model = embedder.load_model()
    pairs = json.loads(PAIRS.read_text())
    wrong = 0
    print(f"| Kind | Question A | Question B | Similarity | At {args.threshold} |")
    print("|---|---|---|---|---|")
    for kind, should_hit in (("paraphrase", True), ("near_miss", False)):
        for a, b in pairs[kind]:
            score = similarity(model, a, b)
            hit = score >= args.threshold
            mark = "" if hit == should_hit else " (wrong)"
            wrong += hit != should_hit
            print(f"| {kind} | {a} | {b} | {score:.4f} | {'hit' if hit else 'miss'}{mark} |")
    print(f"\n{wrong} of {sum(len(rows) for rows in pairs.values())} pairs on the wrong side of {args.threshold}")


if __name__ == "__main__":
    main()