"""開発用API。1人分のデモにつき、ローカルの架空データ専用。"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import manual
from .search import clean, search
from .store import ROOT, connect, current, init_db, list_notes


class Text(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=500)


class Entry(Text):
    rule: str = Field(pattern=f"^{manual.RULE_ID}$")
    version: int = Field(ge=1)


class Link(Entry):
    draft: int | None = Field(default=None, ge=1)


class Approval(BaseModel):
    rule: str = Field(pattern=f"^{manual.RULE_ID}$")
    version: int = Field(ge=0)


class Review(BaseModel):
    version: int = Field(ge=1)


def create_app(path: Path = ROOT / "data" / "kayui.sqlite3"):
    @asynccontextmanager
    async def lifespan(_):
        init_db(path)
        yield

    api = FastAPI(title="菓結", lifespan=lifespan, docs_url=None, redoc_url=None)
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
    api.add_middleware(CORSMiddleware, allow_origins=["https://localhost", "capacitor://localhost"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @api.get("/api/health")
    def health():
        with connect(path) as db:
            return {"status": "ok", "rules": len(current(db))}

    @api.get("/api/state")
    def state():
        with connect(path) as db:
            drafts = db.execute("SELECT * FROM drafts ORDER BY id DESC")
            return {"rules": current(db), "notes": list_notes(db), "drafts": [dict(r) for r in drafts]}

    @api.post("/api/drafts", status_code=201)
    def add_draft(body: Text):
        with connect(path) as db:
            draft = db.execute("INSERT INTO drafts(diary) VALUES (?)", (body.text,))
            return {"id": draft.lastrowid}

    @api.post("/api/search")
    def candidates(body: Text):
        with connect(path) as db:
            return search(current(db), body.text)

    def check_version(db, rule, version):
        row = db.execute("SELECT * FROM current_rules WHERE id=?", (rule,)).fetchone()
        if row is None:
            raise HTTPException(404, "手順がありません。")
        if row["version"] != version:
            raise HTTPException(409, "手順が改訂されました。再読み込みして確認してください。")
        return row

    @api.post("/api/notes", status_code=201)
    def save(body: Link):
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            check_version(db, body.rule, body.version)
            if body.draft is not None:
                match = db.execute("DELETE FROM drafts WHERE id=? AND diary=?", (body.draft, body.text))
                if match.rowcount != 1:
                    raise HTTPException(409, "この日報は処理済みか、内容が変更されています。")
            n = db.execute("INSERT INTO notes(diary,rule,version) VALUES (?,?,?)",
                           (body.text, body.rule, body.version))
            return {"id": n.lastrowid}

    @api.post("/api/revisions", status_code=201)
    def publish(body: Entry):
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = check_version(db, body.rule, body.version)
            if row["text"] == body.text or not clean(body.text):
                raise HTTPException(422, "変更した手順を入力してください。")
            db.execute("INSERT INTO rules VALUES (?,?,?)", (body.rule, body.version+1, body.text))
            return {"version": body.version+1}

    @api.post("/api/notes/{note_id}/review")
    def review(note_id: int, body: Review):
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT rule FROM notes WHERE id=?", (note_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "メモがありません。")
            check_version(db, row["rule"], body.version)
            db.execute("UPDATE notes SET version=? WHERE id=?", (body.version, note_id))
            return {"id": note_id}

    @api.post("/api/preview")
    def preview(file: UploadFile):
        return manual.parse(file.file.read(2_000_001))[2]

    @api.post("/api/documents")
    def register_pdf(file: UploadFile):
        with connect(path) as db:
            return manual.register(db, file.file.read(2_000_001))

    @api.get("/api/documents")
    def documents():
        with connect(path) as db:
            return manual.documents(db)

    @api.post("/api/documents/{doc}/approve")
    def approve(doc: int, body: Approval):
        with connect(path) as db:
            return manual.approve(db, doc, body.rule, body.version)

    api.mount("/", StaticFiles(directory=ROOT / "app" / "static", html=True))
    return api


app = create_app()
