# Contributing

Use a topic branch and Python 3.12. Install the pinned development environment with `uv sync --frozen --extra semantic`. Run `uv run --no-sync ruff check app scripts tests evaluation`, `uv run --no-sync mypy` and `uv run --no-sync python -m pytest --cov=app` before proposing changes.

Use synthetic inputs for tests. Describe user-visible changes, migration requirements and the evidence for retrieval changes. Tune on dev only. Establish a fresh held-out split before any further performance-driven changes. Keep provider keys and personal documents outside version control.
