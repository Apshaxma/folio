import re

from .settings import Settings


def chunk(parts: list[dict], cfg: Settings) -> list[dict]:
    result = []
    for part in parts:
        text = part["text"]
        heads = list(re.finditer(r"(?m)^#{1,6}[ \t]+(.+)$", text))
        boundaries = sorted(
            {0, len(text), *(h.start() for h in heads if cfg.strategy == "metadata")}
        )
        for lo, hi in zip(boundaries, boundaries[1:], strict=False):
            units = (
                [(i, i + 1) for i in range(lo, hi)]
                if cfg.strategy == "fixed"
                else [(m.start() + lo, m.end() + lo) for m in re.finditer(r"\S+", text[lo:hi])]
            )
            pos = 0
            while pos < len(units):
                stop = min(len(units), pos + cfg.size)
                if stop < len(units) and cfg.strategy in ("sentence", "metadata"):
                    for j in range(stop - 1, pos + max(cfg.overlap, cfg.size // 2), -1):
                        end = units[j][1]
                        if text[end - 1] in ".!?" or "\n" in text[end : units[j + 1][0]]:
                            stop = j + 1
                            break
                a, b = units[pos][0], units[stop - 1][1]
                section = next((h.group(1) for h in reversed(heads) if h.start() <= a), None)
                if text[a:b].strip():
                    result.append(
                        dict(
                            page=part["page"],
                            section=section,
                            start=a,
                            end=b,
                            text=text[a:b],
                        )
                    )
                if len(result) > 4000:
                    raise ValueError("Chunk limit exceeded")
                if stop == len(units):
                    break
                pos = stop - cfg.overlap
    return result
