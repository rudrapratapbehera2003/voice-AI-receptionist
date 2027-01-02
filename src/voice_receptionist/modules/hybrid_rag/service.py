from collections import Counter
import math
from .schemas import HybridQuery, HybridResult, RetrievedChunk, Citation


def _terms(value): return [x.lower() for x in value.split() if x.strip()]


def bm25_search(query, documents, k=10, k1=1.5, b=.75):
    terms = _terms(query)
    n = len(documents)
    if not n: return []
    lengths = [len(_terms(d["text"])) for d in documents]
    avg = sum(lengths) / max(n, 1)
    df = Counter(t for d in documents for t in set(_terms(d["text"])))
    scored = []
    for doc, length in zip(documents, lengths):
        freq = Counter(_terms(doc["text"]))
        score = 0.0
        for term in terms:
            if df[term]:
                idf = math.log(1 + (n - df[term] + .5) / (df[term] + .5))
                score += idf * (freq[term] * (k1 + 1)) / (freq[term] + k1 * (1 - b + b * length / max(avg, 1)))
        scored.append(({**doc, "score": score}, score))
    return [doc for doc, _ in sorted(scored, key=lambda pair: pair[1], reverse=True)[:k]]


def reciprocal_rank_fusion(*ranked_lists, constant=60):
    scores = {}
    items = {}
    for rows in ranked_lists:
        for rank, item in enumerate(rows, 1):
            key = item["id"]
            scores[key] = scores.get(key, 0) + 1 / (constant + rank)
            items[key] = item
    return [{**items[key], "score": scores[key]} for key in sorted(scores, key=scores.get, reverse=True)]


class HybridRAG:
    def __init__(self, repository, embed,rerank=None):
        self.repository = repository
        self.embed = embed
        self.rerank = rerank

    def search(self, request: HybridQuery) -> HybridResult:
        vector = self.embed(request.query)
        dense = self.repository.dense_search(vector, request.filters, request.top_k * 3)
        corpus = self.repository.filtered_chunks(request.filters)
        lexical = bm25_search(request.query, corpus, request.top_k * 3)
        fused = reciprocal_rank_fusion(dense, lexical)[:request.top_k]
        if self.rerank: fused = self.rerank(request.query, fused)[:request.top_k]
        chunks = [RetrievedChunk(text=x["text"], score=float(x.get("score", 0)), metadata=x.get("metadata", {}),
                                 citation=Citation(document=x.get("metadata", {}).get("filename", "unknown"),
                                                   page=int(x.get("metadata", {}).get("page", 0)),
                                                   chunk_ref=str(x["id"]))) for x in fused]
        return HybridResult(chunks=chunks, citations=[x.citation for x in chunks])
