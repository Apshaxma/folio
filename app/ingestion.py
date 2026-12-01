import fcntl
import json
import subprocess
import sys
import threading

from .chunking import chunk
from .embedding import Encoder
from .settings import Settings
from .vectorstore import Store


class Service:
    def __init__(self, cfg: Settings, rebuild: bool = False):
        self.cfg = cfg
        cfg.data.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.guard = (cfg.data / "worker.lock").open("a")
        try:
            fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.encoder = Encoder(cfg)
            self.store = Store(cfg, self.encoder.signature, rebuild)
        except BaseException:
            self.guard.close()
            raise
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.thread = threading.Thread(target=self.loop, name="folio-ingest")

    def loop(self):
        while not self.stop.is_set():
            if not self.process():
                self.wake.wait(1)
                self.wake.clear()

    def close(self):
        self.stop.set()
        self.wake.set()
        if self.thread.is_alive():
            self.thread.join()
        self.guard.close()

    def process(self) -> bool:
        with self.store.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT id,name,body FROM docs WHERE status='queued' ORDER BY rowid LIMIT 1"
            ).fetchone()
            if row is None:
                return False
            uid, name, body = row
            db.execute("UPDATE docs SET status='running' WHERE id=?", (uid,))
        try:
            run = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "app.parsing",
                    name.rsplit(".", 1)[1].lower(),
                    str(self.cfg.max_chars),
                    str(self.cfg.max_pages),
                ],
                input=body,
                capture_output=True,
                timeout=15,
            )
            if run.returncode:
                raise ValueError(
                    run.stderr.decode(errors="replace").strip().splitlines()[-1][:160]
                    if run.stderr.strip()
                    else "Parser resource limit exceeded"
                )
            pieces = chunk(json.loads(run.stdout), self.cfg)
            if not pieces or len(pieces) > 4000:
                raise ValueError("Invalid chunk count")
            vectors = self.encoder.encode([p["text"] for p in pieces])
            with self.store.db() as db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute("SELECT 1 FROM docs WHERE id=?", (uid,)).fetchone():
                    return True
                db.executemany(
                    "INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?)",
                    [
                        (
                            f"{uid}.{i}",
                            uid,
                            p["page"],
                            p["section"],
                            p["start"],
                            p["end"],
                            p["text"],
                            v.astype("<f4").tobytes(),
                        )
                        for i, (p, v) in enumerate(zip(pieces, vectors, strict=True))
                    ],
                )
                db.execute(
                    "UPDATE docs SET status='ready',chunks=? WHERE id=?",
                    (len(pieces), uid),
                )
        except Exception as e:
            detail = (
                str(e)
                if type(e) is ValueError
                else "Processing failed. Check parser limits and model installation."
            )
            with self.store.db() as db:
                db.execute(
                    "UPDATE docs SET status='failed',error=? WHERE id=?",
                    (detail[:200], uid),
                )
        return True
