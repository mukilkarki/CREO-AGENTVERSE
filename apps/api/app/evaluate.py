"""Score saved answers against JSONL phrase expectations.

Usage: python -m app.evaluate path/to/cases.jsonl
Each line contains answer and expected_phrases.
"""
import argparse
import json
from pathlib import Path

from .intelligence import evaluate_answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    args = parser.parse_args()
    results = []
    with args.cases.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                case = json.loads(line)
                results.append(evaluate_answer(case["answer"], case["expected_phrases"]))
    print(json.dumps({"cases": len(results),
                      "mean_score": sum(r["score"] for r in results) / len(results) if results else None},
                     indent=2))


if __name__ == "__main__":
    main()
