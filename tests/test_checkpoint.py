from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from io import BytesIO

from app.main import create_app
from app.store import SAMPLES


def upload(c, name):
    return c.post("/api/documents", files={"file": (name, SAMPLES.with_name(name).read_bytes())})


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "demo.db")) as c:
        yield c


def test_store_duplicates_and_sources(tmp_path):
    path = tmp_path / "demo.db"
    with TestClient(create_app(path)) as c:
        assert upload(c,"manual.pdf").json() == {"document":1,"created":True}
        assert upload(c,"manual.pdf").json() == {"document":1,"created":False}
    with TestClient(create_app(path)) as c:
        doc, = c.get("/api/documents").json()
        assert doc["edition"] == "2.0"
        rows = doc["items"]
        assert len(rows) == 20
        assert rows[10]["page"] == 2 and rows[10]["id"] == "R11"
        assert all(r["linked"] == 1 for r in rows)


def test_add_and_change(client):
    c=client
    for rule in ["R01","R02"]:
        c.post("/api/notes",json={"rule":rule,"version":1,"text":"包装"}).raise_for_status()
    upload(c,"update.pdf").raise_for_status()
    doc, = c.get("/api/documents").json()
    assert [i["linked"] for i in doc["items"]] == [None,1,None]
    assert len(c.get("/api/state").json()["rules"]) == 20
    query = {"text":"季節限定の掛け紙の柄と必要枚数"}
    assert all(r["id"]!="R21" for r in c.post("/api/search",json=query).json())
    assert "22円" in c.get("/api/state").json()["rules"][0]["text"]
    url="/api/documents/1/approve"
    for rule,version in [("R01",1),("R21",0)]:
        data={"rule":rule,"version":version}
        assert c.post(url,json=data).json()=={"rule":rule,"version":version+1}
        assert c.post(url,json=data).status_code==409
    state=c.get("/api/state").json()
    assert "33円" in state["rules"][0]["text"]
    assert len(state["rules"])==21
    assert [n["rule"] for n in state["notes"] if n["latest"]!=n["version"]]==["R01"]
    assert c.post("/api/search",json=query).json()[0]["id"]=="R21"
    assert upload(c,"update.pdf").json()["created"] is False
    assert c.get("/api/state").json()["rules"][0]["version"]==2


def test_race(client):
    upload(client,"update.pdf").raise_for_status()
    client.post("/api/revisions",json={"text":"更新済み","version":1,"rule":"R01"}).raise_for_status()
    assert client.post("/api/documents/1/approve",json={"version":1,"rule":"R01"}).status_code==409
    assert client.get("/api/state").json()["rules"][0]["text"]=="更新済み"


def test_diary_reopen(tmp_path):
    path=tmp_path/"test.db"
    body={"text":"のしの名入れ"}
    with TestClient(create_app(path)) as c:
        assert c.post("/api/drafts",json={"text":" "}).status_code==422
        did=c.post("/api/drafts",json=body).json()["id"]
    with TestClient(create_app(path)) as c:
        payload={**body,"draft":did,"rule":"R10","version":1}
        assert c.post("/api/notes",json={**payload,"version":2}).status_code==409
        assert c.post("/api/notes",json={**payload,"text":"別の日報"}).status_code==409
        assert c.get("/api/state").json()["drafts"][0]["diary"]==body["text"]
        assert c.post("/api/notes",json=payload).status_code==201
        assert c.post("/api/notes",json=payload).status_code==409
        state=c.get("/api/state").json()
        assert len(state["notes"])==1 and not state["drafts"]


def test_reject_partial_import(client):
    from pypdf import PdfReader
    reader=PdfReader(SAMPLES.with_name("manual.pdf"))
    for duplicate in [True,False]:
        writer=PdfWriter()
        writer.add_page(reader.pages[0])
        if duplicate:
            writer.add_page(reader.pages[0])
        else:
            writer.add_blank_page(595,842)
        stream=BytesIO()
        writer.write(stream)
        assert client.post("/api/documents",files={"file":("bad.pdf",stream.getvalue())}).status_code==422
    assert client.get("/api/documents").json()==[]


def test_input_limits(client):
    assert client.post("/api/drafts",json={"text":"茶"*501}).status_code==422
    for bad in ["R00","R1","r01","R999"]:
        assert client.post("/api/notes",json={"text":"確認","rule":bad,"version":1}).status_code==422
    assert client.post("/api/search",json={"text":"🥮"}).json()==[]
