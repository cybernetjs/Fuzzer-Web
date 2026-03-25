from __future__ import annotations

from statistics import mean, pstdev
from typing import Dict, List


def detect_anomalies(records: List[Dict], z_threshold: float = 2.5) -> List[Dict]:
    if not records:
        return []

    sizes = [r.get("size", 0) for r in records if isinstance(r.get("size"), int)]
    times = [r.get("duration_ms", 0) for r in records if isinstance(r.get("duration_ms"), int)]
    if len(sizes) < 2 or len(times) < 2:
        return []

    mean_size, std_size = mean(sizes), max(pstdev(sizes), 1.0)
    mean_time, std_time = mean(times), max(pstdev(times), 1.0)

    anomalies = []
    for record in records:
        size = record.get("size", 0)
        duration = record.get("duration_ms", 0)
        z_size = abs((size - mean_size) / std_size)
        z_time = abs((duration - mean_time) / std_time)
        if z_size >= z_threshold or z_time >= z_threshold:
            enriched = dict(record)
            enriched["anomaly_score"] = round(max(z_size, z_time), 3)
            anomalies.append(enriched)

    return anomalies
