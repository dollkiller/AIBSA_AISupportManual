import json

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.search import search
from app.store import SAMPLES


@pytest.fixture()
def client(tmp_path):
    with TestClient(create_app(tmp_path / "unit.db")) as c:
        yield c


def test_start(client):
    assert client.get("/api/health").json() == {"status": "ok", "rules": 20}
    assert "今日の振り返り" in client.get("/").text
    assert client.get("/api/state").json()["notes"] == []
    assert client.get("/api/health", headers={"host": "example.invalid"}).status_code == 400


def test_search(client):
    hit = client.post("/api/search", json={"text": "詰め替え袋の個別包装を無料と案内した。"})
    assert len(hit.json()) == 3
    assert hit.json()[0]["id"] == "R01"
    assert client.post("/api/search", json={"text": "   "}).status_code == 422


def test_baseline():
    data = json.loads(SAMPLES.read_text(encoding="utf-8"))
    hit = sum(d["expected"] in [r["id"] for r in search(data["manual"], d["text"])]
              for d in data["diary"])
    assert hit >= 23, f"復元した検索結果は {hit}/30"


def test_review(client):
    note = {"text": "料金に迷った", "rule": "R01", "version": 1}
    for rule in ["R01", "R02"]:
        assert client.post("/api/notes", json={**note, "rule": rule}).status_code == 201
    change = {**note, "text": "模擬料金を店長に確認する。"}
    assert client.post("/api/revisions", json=change).status_code == 201
    assert client.post("/api/revisions", json=change).status_code == 409
    assert client.post("/api/notes", json=note).status_code == 409
    notes = client.get("/api/state").json()["notes"]
    assert [n["rule"] for n in notes if n["version"] != n["latest"]] == ["R01"]
    assert "22円" in notes[-1]["original"]
    assert client.post("/api/notes/1/review", json={"version": 1}).status_code == 409
    assert client.post("/api/notes/1/review", json={"version": 2}).status_code == 200
    assert client.get("/api/state").json()["notes"][-1]["version"] == 2


def test_persistence(tmp_path):
    path = tmp_path / "persist.db"
    with TestClient(create_app(path)) as c:
        c.post("/api/notes", json={"text": "名入れ", "rule": "R10", "version": 1}).raise_for_status()
    with TestClient(create_app(path)) as c:
        assert c.get("/api/state").json()["notes"][0]["diary"] == "名入れ"


def test_pdf(client):
    data = json.loads(SAMPLES.read_text(encoding="utf-8"))
    raw = SAMPLES.with_name("manual.pdf").read_bytes()
    rows = client.post("/api/preview", files={"file": ("sample.pdf", raw)}).json()
    assert rows == [{**r, "page": 1+i//10} for i, r in enumerate(data["manual"])]
    assert client.post("/api/preview", files={"file": ("bad.pdf", b"bad")}).status_code == 422
    assert client.post("/api/preview", files={"file": ("big.pdf", b"x"*2000001)}).status_code == 413
    assert client.get("/api/state").json()["rules"][0]["version"] == 1
