"""Check the offline demo over HTTP inside its running, network-isolated container."""

import json
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"
for attempt in range(90):
    try:
        with urlopen(base + "/health", timeout=2) as reply:
            assert json.load(reply)["status"] == "ok"
        break
    except URLError:
        if attempt == 89:
            raise
        time.sleep(1)

request = Request(
    base + "/ask",
    data=json.dumps({"question": "When does the survey ferry depart Cedar Landing?"}).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=10) as reply:
    answer = json.load(reply)
    assert answer["status"] == "answered"
    hit_by_id = {h["id"]: h for h in answer["evidence"]}
    assert any(
        "06:40" in fact["text"]
        and any(
            hit_by_id[c]["name"] == "ferry-operations.md" and fact["text"] in hit_by_id[c]["text"]
            for c in fact["citations"]
        )
        for fact in answer["facts"]
    )
print("Offline HTTP answer and ferry citation verified")
