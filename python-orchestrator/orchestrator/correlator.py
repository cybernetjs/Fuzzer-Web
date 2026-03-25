from __future__ import annotations

from collections import Counter
from typing import Dict, List


STATIC_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".css",
    ".js",
    ".woff",
    ".woff2",
)


def filter_false_positives(records: List[Dict]) -> List[Dict]:
    filtered = []
    for record in records:
        url = str(record.get("url", "")).lower()
        if url.endswith(STATIC_EXTENSIONS):
            continue
        filtered.append(record)
    return filtered


def correlate(records: List[Dict]) -> Dict:
    status_counter = Counter(r.get("status", "error") for r in records)
    matched = [r for r in records if r.get("matched")]
    by_title = Counter((r.get("response_title") or "<empty>") for r in matched)

    return {
        "total": len(records),
        "matched": len(matched),
        "status_distribution": dict(status_counter),
        "top_titles": by_title.most_common(10),
    }
