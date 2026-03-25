from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List

from orchestrator.runner import run_pipeline

DEFAULT_EXTENSIONS = [
    "php",
    "asp",
    "aspx",
    "jsp",
    "js",
    "json",
    "txt",
    "xml",
    "bak",
    "old",
    "zip",
    "tar.gz",
    "sql",
    "env",
    "yml",
    "yaml",
]


def _parse_extensions(raw: str) -> List[str]:
    items = [item.strip().lstrip(".") for item in raw.split(",") if item.strip()]
    if not items:
        return DEFAULT_EXTENSIONS

    dedup: List[str] = []
    seen = set()
    for item in items:
        if item not in seen:
            seen.add(item)
            dedup.append(item)
    return dedup


def _build_runtime_wordlist(wordlist_path: Path, runtime_wordlist_path: Path, extensions: List[str]) -> None:
    base_entries: List[str] = []
    with wordlist_path.open("r", encoding="utf-8") as f:
        for line in f:
            value = line.strip()
            if not value or value.startswith("#"):
                continue
            base_entries.append(value)

    expanded: List[str] = []
    seen = set()
    for entry in base_entries:
        variants = [entry]
        if not entry.endswith("/"):
            for ext in extensions:
                variants.append(f"{entry}.{ext}")
        for variant in variants:
            if variant not in seen:
                seen.add(variant)
                expanded.append(variant)

    runtime_wordlist_path.parent.mkdir(parents=True, exist_ok=True)
    with runtime_wordlist_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(expanded) + "\n")


def main() -> None:
    project_root = Path(os.getenv("PROJECT_ROOT", "/app")).resolve()

    target_url = os.getenv("TARGET_URL", "").strip().rstrip("/")
    if not target_url:
        raise ValueError("TARGET_URL es requerido")
    if "FUZZ" not in target_url:
        target_url = f"{target_url}/FUZZ"

    wordlist_path = Path(os.getenv("WORDLIST_PATH", "/app/wordlists/common.txt")).resolve()
    if not wordlist_path.exists():
        raise FileNotFoundError(f"WORDLIST_PATH no existe: {wordlist_path}")

    extensions = _parse_extensions(os.getenv("EXTENSIONS", ""))

    runtime_wordlist_path = (project_root / "results" / "runtime_wordlist.txt").resolve()
    _build_runtime_wordlist(wordlist_path, runtime_wordlist_path, extensions)

    output_path = os.getenv("OUTPUT_PATH", "/app/results/fuzz_results.jsonl")
    concurrency = int(os.getenv("CONCURRENCY", "30"))
    rate_per_second = int(os.getenv("RATE_PER_SECOND", "40"))
    timeout_seconds = int(os.getenv("TIMEOUT_SECONDS", "10"))

    config = {
        "target_url": target_url,
        "method": "GET",
        "headers": {
            "User-Agent": "FuzzerWebDocker/0.1 (authorized-security-testing)",
            "Accept": "*/*",
        },
        "concurrency": concurrency,
        "rate_per_second": rate_per_second,
        "timeout_seconds": timeout_seconds,
        "wordlist_path": str(runtime_wordlist_path),
        "match_status": [200, 204, 301, 302, 401, 403],
        "match_regex": ["admin", "token", "debug", "sql", "exception"],
        "output_path": output_path,
        "follow_redirects": False,
        "proxy": "",
        "max_body_bytes": 1048576,
        "include_response_body": False,
    }

    config_path = (project_root / "configs" / "fuzz_docker.json").resolve()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with config_path.open("w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    result = run_pipeline(project_root, config_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
