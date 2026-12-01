import argparse
from pathlib import Path

from .ingestion import Service
from .settings import Settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["demo", "rebuild"])
    action = parser.parse_args().action
    s = Service(Settings(), rebuild=action == "rebuild")
    try:
        if action == "demo":
            for path in sorted(Path("data/fieldnotes").glob("*.md")):
                s.store.register("default", path.name, path.read_bytes())
        while s.process():
            pass
        docs = [
            doc for coll in s.store.list_collections() for doc in s.store.documents(coll["name"])
        ]
        for doc in docs:
            print(doc["name"], doc["status"], doc["chunks"], doc["error"] or "")
        if any(doc["status"] != "ready" for doc in docs):
            raise SystemExit(1)
    finally:
        s.close()


if __name__ == "__main__":
    main()
