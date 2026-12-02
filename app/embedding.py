import hashlib
import re
import threading
from typing import Any

import numpy as np

from scripts.models import MODELS

from .settings import Settings


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.casefold())


def normalize(values):
    return values / np.maximum(np.linalg.norm(values, axis=1, keepdims=True), 1e-12)


class Encoder:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self.lock = threading.Lock()
        self.sessions: dict[str, tuple[Any, Any]] = {}
        self.signature = (
            "hash-blake2s-v1:384"
            if cfg.embedding == "offline"
            else f"minilm:{MODELS['minilm'][1]}:384"
        )

    def infer(self, name: str, texts: list):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        with self.lock:
            if name not in self.sessions:
                root = self.cfg.models / name / MODELS[name][1]
                tok = Tokenizer.from_file(str(root / "tokenizer.json"))
                tok.enable_truncation(max_length=256 if name == "minilm" else 512)
                tok.enable_padding()
                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 2
                self.sessions[name] = (
                    tok,
                    ort.InferenceSession(
                        str(root / "model.onnx"),
                        opts,
                        providers=["CPUExecutionProvider"],
                    ),
                )
            tokenizer, session = self.sessions[name]
            batch = tokenizer.encode_batch(texts)
            inputs = {
                k: np.asarray([getattr(x, field) for x in batch], dtype="int64")
                for k, field in (
                    ("input_ids", "ids"),
                    ("attention_mask", "attention_mask"),
                    ("token_type_ids", "type_ids"),
                )
            }
            out = session.run(None, {i.name: inputs[i.name] for i in session.get_inputs()})[0]
            if name == "tinybert":
                return out.flatten()
            mask = inputs["attention_mask"][:, :, None]
            return normalize((out * mask).sum(axis=1) / mask.sum(axis=1)).astype("<f4")

    def encode(self, texts: list[str]):
        if self.cfg.embedding == "minilm":
            return np.concatenate(
                [self.infer("minilm", texts[i : i + 16]) for i in range(0, len(texts), 16)]
            )
        arr = np.zeros((len(texts), 384), dtype="<f4")
        for i, text in enumerate(texts):
            for term in tokens(text):
                n = int.from_bytes(hashlib.blake2s(term.encode(), digest_size=4).digest(), "little")
                arr[i, n % 384] += 1 if n & 0x80000000 else -1
        return normalize(arr)
