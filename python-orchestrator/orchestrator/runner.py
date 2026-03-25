from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Dict, List

from .anomaly import detect_anomalies
from .correlator import correlate, filter_false_positives


def load_jsonl(path: Path) -> List[Dict]:
    records: List[Dict] = []
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def run_go_fuzzer(project_root: Path, config_path: Path) -> None:
    go_core_dir = project_root / "go-core"
    cmd = [
        "go",
        "run",
        "./cmd/fuzzcore",
        "-config",
        str(config_path),
    ]

    creationflags = 0
    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    proc = subprocess.run(
        cmd,
        cwd=go_core_dir,
        check=False,
        capture_output=True,
        text=True,
        startupinfo=startupinfo,
        creationflags=creationflags,
    )
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        stdout = (proc.stdout or "").strip()
        details = stderr or stdout or "go core failed without output"
        raise RuntimeError(f"Go core fallo (exit={proc.returncode}): {details}")


def run_pipeline(project_root: Path, config_path: Path) -> Dict:
    with config_path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)

    output_path = (project_root / cfg["output_path"]).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    run_go_fuzzer(project_root, config_path)

    records = load_jsonl(output_path)
    records = filter_false_positives(records)

    report = correlate(records)
    report["anomalies"] = detect_anomalies(records)

    report_path = output_path.with_suffix(".report.json")
    with report_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return {
        "results": str(output_path),
        "report": str(report_path),
        "summary": report,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Web Fuzzer Orchestrator")
    parser.add_argument("--project-root", default="..", help="Path to monorepo root")
    parser.add_argument("--config", default="configs/fuzz.json", help="JSON config path")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    config_path = (project_root / args.config).resolve()

    result = run_pipeline(project_root, config_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
