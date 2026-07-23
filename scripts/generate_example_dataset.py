#!/usr/bin/env python3
"""Generate deterministic, portfolio-safe human-data examples."""
from __future__ import annotations

import argparse
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

CATEGORIES = ["billing", "technical_support", "account_access", "product_feedback", "cancellation", "other"]
SENTIMENTS = ["positive", "neutral", "negative"]
CHANNELS = ["email", "chat", "phone", "web"]
REGIONS = ["NA", "EU", "APAC"]
TOPICS = [
    "duplicate invoice charge", "password recovery", "slow CSV export", "API gateway timeout",
    "dashboard filter request", "subscription cancellation", "mobile login failure",
    "incorrect tax calculation", "customer import mapping", "scheduled report delivery",
    "missing attachment", "webhook signature validation", "account merge", "role permission issue",
    "data retention question", "OCR accuracy", "multilingual search", "audit export",
]


def generate(documents: int, annotations: int, output: Path) -> None:
    random.seed(20260722)
    output.mkdir(parents=True, exist_ok=True)
    docs = []
    for i in range(documents):
        topic = TOPICS[i % len(TOPICS)]
        docs.append({
            "id": f"doc-{i + 1:06d}",
            "external_id": f"CASE-{i + 1:06d}",
            "filename": f"case-{i + 1:06d}.txt",
            "content_type": "text/plain",
            "text": (
                f"Synthetic {CHANNELS[i % 4]} record about {topic}. "
                f"The issue affects {(i % 31) + 1} users and began {(i % 14) + 1} days ago. "
                "The requester included reproducible evidence and asks for a documented resolution."
            ),
            "metadata": {
                "channel": CHANNELS[i % 4],
                "region": REGIONS[i % 3],
                "language": "en",
                "priority": ["low", "normal", "high", "urgent"][i % 4],
                "synthetic": True,
            },
            "created_at": (datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=i * 17)).isoformat(),
        })

    anns = []
    for i in range(annotations):
        doc = docs[i % len(docs)]
        anns.append({
            "id": f"ann-{i + 1:07d}",
            "document_id": doc["id"],
            "annotator_id": f"annotator-{(i % 24) + 1:03d}",
            "version": (i // len(docs)) + 1,
            "payload": {
                "category": CATEGORIES[i % len(CATEGORIES)],
                "sentiment": SENTIMENTS[i % 3],
                "contains_pii": i % 13 == 0,
                "summary": f"Synthetic label for {TOPICS[i % len(TOPICS)]}.",
                "confidence": round(0.7 + (i % 30) / 100, 2),
            },
            "quality_score": round(0.78 + (i % 22) / 100, 2),
            "submitted": True,
            "review": {
                "decision": "changes_requested" if i % 17 == 0 else "approved",
                "score": 0.66 if i % 17 == 0 else round(0.86 + (i % 13) / 100, 2),
                "reviewer_id": f"reviewer-{(i % 8) + 1:03d}",
            } if i % 2 == 0 else None,
        })

    with (output / "documents.jsonl").open("w", encoding="utf-8") as handle:
        for row in docs:
            handle.write(json.dumps(row) + "\n")
    with (output / "annotations.jsonl").open("w", encoding="utf-8") as handle:
        for row in anns:
            handle.write(json.dumps(row) + "\n")

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "documents": len(docs),
        "annotations": len(anns),
        "synthetic": True,
        "license": "CC0",
        "seed": 20260722,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--documents", type=int, default=500)
    parser.add_argument("--annotations", type=int, default=1200)
    parser.add_argument("--output", type=Path, default=Path("examples/sample-data"))
    args = parser.parse_args()
    generate(args.documents, args.annotations, args.output)


if __name__ == "__main__":
    main()
