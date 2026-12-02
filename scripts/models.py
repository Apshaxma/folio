"""Fetch exactly the two model revisions used by the CPU benchmark."""

from pathlib import Path
from urllib.request import urlretrieve

MODELS = {
    "minilm": (
        "sentence-transformers/all-MiniLM-L6-v2",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    ),
    "tinybert": (
        "cross-encoder/ms-marco-TinyBERT-L2-v2",
        "81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc",
    ),
}

if __name__ == "__main__":
    for name, (repo, rev) in MODELS.items():
        folder = Path(".models") / name / rev
        folder.mkdir(parents=True, exist_ok=True)
        for file in ("tokenizer.json", "onnx/model.onnx"):
            dest = folder / Path(file).name
            if not dest.exists():
                urlretrieve(
                    f"https://huggingface.co/{repo}/resolve/{rev}/{file}?download=true",
                    dest.with_suffix(".part"),
                )
                dest.with_suffix(".part").replace(dest)
