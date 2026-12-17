"""定型の模擬PDFを検査し、出典と承認対象を保管する。"""
import hashlib
import re
from io import BytesIO

from fastapi import HTTPException
from pypdf import PdfReader

from .search import clean

RULE_ID = r"R(?:0[1-9]|[1-9][0-9])"
LINE = re.compile(rf"({RULE_ID})\s+(.{{1,500}})")
HEADER = re.compile(r"架空店・検証専用\s+版\s+([0-9]+(?:\.[0-9]+)?)\s+ページ\s+(\d+) / (\d+)")


def parse(raw: bytes):
    if len(raw) > 2_000_000:
        raise HTTPException(413, "2 MB以下のPDFを選択してください。")
    try:
        if not raw.startswith(b"%PDF-"):
            raise ValueError()
        pdf = PdfReader(BytesIO(raw))
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 5:
            raise ValueError()
        pages = [p.extract_text().splitlines() for p in pdf.pages]
    except Exception as exc:
        raise HTTPException(422, "暗号化のない5ページ以内の文字入りPDFを選択してください。") from exc

    entries = {}
    editions = set()
    for i, lines in enumerate(pages, 1):
        count = 0
        for line in lines:
            line = line.strip()
            if not line or line == "菓結　模擬マニュアル　/　販売手順":
                continue
            if match := HEADER.fullmatch(line):
                edition, number, total = match.groups()
                if (int(number), int(total)) != (i, len(pages)):
                    raise HTTPException(422, "ページ番号が一致しません。")
                editions.add(edition)
                continue
            if line == "架空の練習用手順です。実在する和菓子メーカーの社内規定ではありません。":
                continue
            match = LINE.fullmatch(line)
            if not match or not clean(match[2]):
                raise HTTPException(422, f"{i}ページ目に指定書式外の行があります。1行に1手順を記入してください。")
            code, body = match.groups()
            if code in entries:
                raise HTTPException(422, f"{code} が重複しています。登録を中止しました。")
            entries[code] = {"id": code, "text": body.strip(), "page": i}
            count += 1
        if not count:
            raise HTTPException(422, f"{i}ページ目に手順がありません。画像PDFは対象外です。")
    if len(editions) > 1:
        raise HTTPException(422, "PDF内の資料の版が一致しません。")
    return hashlib.sha256(raw).hexdigest(), next(iter(editions), None), list(entries.values())


def register(db, raw):
    sha, edition, items = parse(raw)
    db.execute("BEGIN IMMEDIATE")
    previous = db.execute("SELECT id FROM documents WHERE sha=?", (sha,)).fetchone()
    if previous:
        return {"document": previous[0], "created": False}
    cursor = db.execute("INSERT INTO documents(sha,edition) VALUES (?,?)", (sha, edition))
    doc = cursor.lastrowid
    for r in items:
        old = db.execute("SELECT * FROM current_rules WHERE id=?", (r["id"],)).fetchone()
        base = old["version"] if old else 0
        identical = base if old and old["text"] == r["text"] else None
        db.execute("""INSERT INTO sources(doc,rule,page,body,base,linked)
                      VALUES (?,?,?,?,?,?)""", (doc, r["id"], r["page"], r["text"], base, identical))
    return {"document": doc, "created": True}


def documents(db):
    result = []
    for doc in db.execute("SELECT id,edition,created FROM documents ORDER BY id DESC"):
        rows = db.execute("""
            SELECT s.rule AS id,s.body AS text,s.page,s.base,s.linked,
                   COALESCE(c.version,0) AS version,c.text AS current
            FROM sources s LEFT JOIN current_rules c ON c.id=s.rule
            WHERE doc=? ORDER BY s.page,s.rule""", (doc["id"],))
        result.append({**dict(doc), "items": [dict(r) for r in rows]})
    return result


def approve(db, doc, code, expected):
    db.execute("BEGIN IMMEDIATE")
    source = db.execute("SELECT * FROM sources WHERE doc=? AND rule=?", (doc, code)).fetchone()
    if not source:
        raise HTTPException(404, "登録した資料の手順が見つかりません。")
    if source["linked"] is not None:
        raise HTTPException(409, "既に反映済みです。")
    old = db.execute("SELECT * FROM current_rules WHERE id=?", (code,)).fetchone()
    version = old["version"] if old else 0
    if expected != version:
        raise HTTPException(409, "現行版が変わりました。再読み込みして、差分を確認してください。")
    if not old or old["text"] != source["body"]:
        version += 1
        db.execute("INSERT INTO rules VALUES (?,?,?)", (code, version, source["body"]))
    db.execute("UPDATE sources SET linked=? WHERE doc=? AND rule=?", (version, doc, code))
    return {"rule": code, "version": version}
