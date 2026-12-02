import hashlib
import re
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from .settings import Settings


class Problem(Exception):
    def __init__(self, code: int, message: str):
        self.code, self.message = code, message


PUBLIC = "id,name,status,id AS job_id,chunks,error,collection,sha256"


class Store:
    def __init__(self, cfg: Settings, signature: str, rebuild: bool = False):
        cfg.data.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.cfg = cfg
        self.path = cfg.data / "folio.sqlite3"
        with self.db() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS collections(name TEXT PRIMARY KEY);
            INSERT OR IGNORE INTO collections VALUES ('default');
            CREATE TABLE IF NOT EXISTS config(signature TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY,collection TEXT REFERENCES collections,
              name TEXT,sha256 TEXT,body BLOB,status TEXT,error TEXT,chunks INTEGER DEFAULT 0,
              UNIQUE(collection,sha256));
            CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY,document_id TEXT REFERENCES docs ON DELETE CASCADE,
              page INTEGER,section TEXT,start INTEGER,end INTEGER,text TEXT,vector BLOB);
            CREATE INDEX IF NOT EXISTS chunk_document ON chunks(document_id);
            """)
            key = f"{signature}/{cfg.strategy}/{cfg.size}/{cfg.overlap}"
            old = db.execute("SELECT signature FROM config").fetchone()
            if old and old[0] != key and not rebuild:
                raise ValueError(
                    "Index configuration changed. Stop service and run python -m app.cli rebuild"
                )
            if rebuild:
                db.execute("DELETE FROM chunks")
                db.execute("DELETE FROM config")
                db.execute("UPDATE docs SET status='queued',error=NULL,chunks=0")
            db.execute("INSERT OR IGNORE INTO config VALUES (?)", (key,))
            db.execute("UPDATE docs SET status='queued' WHERE status='running'")

    @contextmanager
    def db(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def list_collections(self):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT name FROM collections ORDER BY name")]

    def collection(self, db, name):
        if not db.execute("SELECT 1 FROM collections WHERE name=?", (name,)).fetchone():
            raise Problem(404, "Collection not found")

    def register(self, collection: str, name: str, raw: bytes):
        if (
            not name
            or len(name) > 180
            or re.search(r"[/\\:\x00-\x1f\x7f]", name)
            or name.startswith(".")
        ):
            raise Problem(422, "Invalid display name")
        if (
            name.rsplit(".", 1)[-1].lower() not in {"pdf", "docx", "md", "markdown", "txt"}
            or "." not in name
        ):
            raise Problem(415, "Unsupported document type")
        if not raw:
            raise Problem(422, "Empty document")
        if len(raw) > self.cfg.upload_bytes:
            raise Problem(413, "Document too large")
        digest = hashlib.sha256(raw).hexdigest()
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            self.collection(db, collection)
            row = db.execute(
                f"SELECT {PUBLIC} FROM docs WHERE collection=? AND sha256=?",
                (collection, digest),
            ).fetchone()
            if row:
                return dict(row), False
            count, size = db.execute(
                "SELECT count(*), coalesce(sum(length(body)),0) FROM docs"
            ).fetchone()
            if count >= self.cfg.max_documents or size + len(raw) > self.cfg.max_source_bytes:
                raise Problem(507, "Source storage limit reached. Remove a document and retry.")
            uid = uuid.uuid4().hex
            db.execute(
                "INSERT INTO docs(id,collection,name,sha256,body,status) VALUES (?,?,?,?,?,'queued')",
                (uid, collection, name, digest, raw),
            )
            return dict(
                db.execute(f"SELECT {PUBLIC} FROM docs WHERE id=?", (uid,)).fetchone()
            ), True

    def documents(self, collection):
        with self.db() as db:
            self.collection(db, collection)
            return [
                dict(x)
                for x in db.execute(
                    f"SELECT {PUBLIC} FROM docs WHERE collection=? ORDER BY rowid DESC",
                    (collection,),
                )
            ]

    def rows(self, collection, document_id=None, section=None):
        with self.db() as db:
            self.collection(db, collection)
            return [
                dict(r)
                for r in db.execute(
                    """SELECT c.*,d.name FROM chunks c JOIN docs d ON d.id=c.document_id
            WHERE d.collection=? AND d.status='ready' AND (? IS NULL OR d.id=?) AND (? IS NULL OR c.section=?)
            ORDER BY d.name,d.sha256,c.page,c.start""",
                    (collection, document_id, document_id, section, section),
                )
            ]
