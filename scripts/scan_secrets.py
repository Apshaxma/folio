"""Check tracked text with detect-secrets. Report candidate locations only."""

import json
import subprocess
import sys
from pathlib import Path

files = subprocess.check_output(["git", "ls-files", "-z"]).decode().strip("\0").split("\0")
paths = [p for p in files if p and not p.endswith((".png", ".lock"))]
report = json.loads(subprocess.check_output(["detect-secrets", "scan", "--all-files", *paths]))
# Reviewed public upstream identifiers. Only allow their known fields in the expected files.
revisions = {
    "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",  # pragma: allowlist secret
    "81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc",  # pragma: allowlist secret
}
model_digest = (
    "a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67"  # pragma: allowlist secret
)
findings = []
for path, hits in report["results"].items():
    lines = Path(path).read_text().splitlines()
    for hit in hits:
        line = lines[hit["line_number"] - 1].strip()
        if path == "scripts/models.py" and line in {f'"{rev}",' for rev in revisions}:
            continue
        if path in {
            "evaluation/results/audit/warm-latency.json",
            "evaluation/results/audit/workshop-semantic.json",
        } and line in {f'"{rev}"' for rev in revisions}:
            continue
        if (
            path
            in (
                "evaluation/results/ollama-initial.json",
                "evaluation/results/ollama-smoke.json",
                "evaluation/results/audit/ollama-candidate.json",
            )
            and line == f'"digest": "{model_digest}",'
        ):
            continue
        findings.append((path, hit["line_number"]))
print("Unreviewed candidate locations:", findings)
sys.exit(bool(findings))
