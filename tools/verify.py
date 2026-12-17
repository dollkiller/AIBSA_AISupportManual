"""Run from repository root with python -m tools.verify. No production data."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from fastapi.testclient import TestClient
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline

from app.main import create_app
from app.search import clean
from app.store import SAMPLES
from tools.order_check import evaluate


def run():
    data = json.loads(SAMPLES.read_text(encoding="utf8"))
    scores = Counter()
    with TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/"test.db")) as c:
        raw=SAMPLES.with_name("manual.pdf").read_bytes()
        c.post("/api/documents",files={"file":("manual.pdf",raw)}).raise_for_status()
        doc,=c.get("/api/documents").json()
        assert len(doc["items"]) == len(data["manual"]) == 20
        for i,(source,rule) in enumerate(zip(doc["items"],data["manual"])):
            assert source["id"]==rule["id"] and source["text"]==rule["text"]
            assert source["page"]==i//10+1 and source["linked"]==1
        for i, sample in enumerate(data["diary"]):
            rows=c.post("/api/search",json={"text":sample["text"]}).json()
            assert len(rows)<=3
            codes=[r["id"] for r in rows]
            scores["first"]+=sample["expected"] in codes[:1]
            scores["plain" if i<20 else "paraphrase"]+=sample["expected"] in codes
        assert len(data["diary"])==30
        print("PDF: 20/20 | Top1: {first}/30 | Top3: {plain}/20 + {paraphrase}/10".format(**scores))
        assert scores["plain"]+scores["paraphrase"]>=23

    orders=json.loads(SAMPLES.with_name("kayui_cases.json").read_text(encoding="utf8"))
    assert len(orders)==24
    labels=["包装後のし","直のし","要確認"]
    x=[clean(r["text"]) for r in orders]
    y=[f if (f:=r["gold_fields"]["style"]) in labels[:2] else labels[2] for r in orders]
    predictions=[""]*len(y)
    for train,test in LeaveOneGroupOut().split(x,y,groups=[r["pair"] for r in orders]):
        pipe=make_pipeline(TfidfVectorizer(analyzer="char",ngram_range=(2,4)),
                           LogisticRegression(class_weight="balanced",max_iter=500))
        pipe.fit([x[i] for i in train],[y[i] for i in train])
        for idx,pred in zip(test,pipe.predict([x[i] for i in test])):
            predictions[idx]=str(pred)
    print("Order classification Macro-F1: %.4f"%f1_score(y,predictions,labels=labels,average="macro"))
    checks=0
    for order in orders:
        for step in ["旧版","承認待ち","公開","復元後"]:
            key="current_yen" if step=="公開" else "old_yen"
            assert evaluate(order["gold_fields"], order["context"],step)==(
                order["expected"]["decision"],order["expected"][key])
            checks+=1
    print(f"Rule checks: {checks}/96 | Development data only")


if __name__=="__main__":
    run()
