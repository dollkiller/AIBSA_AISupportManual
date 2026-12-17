"""模擬手順だけを索引化する。日報はクエリにのみ使う。"""
import re
from unicodedata import normalize

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def clean(text: str) -> str:
    return re.sub(r"[\s、。，「」・！？（）]+", "", normalize("NFKC", text))


def search(rules, text, limit=3):
    if not rules or not clean(text):
        return []
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), sublinear_tf=True)
    index = vectorizer.fit_transform([clean(rule["text"]) for rule in rules])
    scores = cosine_similarity(vectorizer.transform([clean(text)]), index)[0]
    order = sorted(range(len(rules)), key=lambda i: -scores[i])
    return [rules[i] for i in order if scores[i] > 0][:limit]
