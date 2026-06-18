#!/usr/bin/env python3
"""De-risk spike: does retrieval find the right document?

Riskiest assumption (from the risk register): "Vector retrieval over our messy
help/changelog/policy corpus surfaces the chunk that actually holds the answer
in the top-k results." If that is false, every downstream KPI (groundedness,
answer relevance) collapses, because the LLM never sees the right context.

This script tests ONLY that assumption. It does not build the product.

Two retrieval backends:
  * production  : Chroma + OpenAI text-embedding-3-small  (needs network + OPENAI_API_KEY)
  * offline     : built-in TF-IDF cosine retriever (numpy only, no network)

Backend auto-selects: it uses Chroma+OpenAI if importable and a key is set,
otherwise it falls back to TF-IDF so the hit-rate table is always reproducible.

Output: a table  question -> retrieved-chunk-source -> hit (Y/N), plus hit@k.

Usage:
    python derisk_spike.py --k 3 --chunk-tokens 256
    NW_BACKEND=offline python derisk_spike.py     # force offline
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Callable

try:
    import yaml  # PyYAML
except Exception:  # pragma: no cover
    yaml = None

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(HERE, "corpus")
QUESTIONS = os.path.join(HERE, "questions.yaml")


# --------------------------------------------------------------------------- #
# Data contracts (kept consistent with /design/contracts.py)
# --------------------------------------------------------------------------- #
@dataclass
class Chunk:
    chunk_id: str
    source: str        # corpus filename the chunk came from
    text: str
    ordinal: int


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float


@dataclass
class EvalQuestion:
    id: str
    question: str
    gold: list[str]


@dataclass
class EvalRow:
    id: str
    question: str
    gold: list[str]
    retrieved_sources: list[str]
    hit: bool
    top_source: str


# --------------------------------------------------------------------------- #
# Chunking
# --------------------------------------------------------------------------- #
_WORD = re.compile(r"\w+")


def tokenize(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def chunk_document(source: str, text: str, chunk_tokens: int, overlap: int) -> list[Chunk]:
    """Fixed-size token chunking with overlap (the default v1 strategy)."""
    words = text.split()
    if not words:
        return []
    chunks: list[Chunk] = []
    step = max(1, chunk_tokens - overlap)
    ordinal = 0
    for start in range(0, len(words), step):
        window = words[start:start + chunk_tokens]
        if not window:
            break
        chunks.append(Chunk(
            chunk_id=f"{source}::{ordinal}",
            source=source,
            text=" ".join(window),
            ordinal=ordinal,
        ))
        ordinal += 1
        if start + chunk_tokens >= len(words):
            break
    return chunks


def load_corpus(chunk_tokens: int, overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(glob.glob(os.path.join(CORPUS_DIR, "*.md"))):
        with open(path) as f:
            text = f.read()
        chunks.extend(chunk_document(os.path.basename(path), text, chunk_tokens, overlap))
    return chunks


def load_questions() -> list[EvalQuestion]:
    with open(QUESTIONS) as f:
        raw = f.read()
    if yaml is not None:
        data = yaml.safe_load(raw)
    else:  # extremely small fallback parser, good enough for this file
        data = _mini_yaml(raw)
    return [EvalQuestion(id=d["id"], question=d["question"], gold=list(d["gold"])) for d in data]


def _mini_yaml(raw: str) -> list[dict]:
    items, cur = [], None
    for line in raw.splitlines():
        if line.startswith("- id:"):
            if cur:
                items.append(cur)
            cur = {"id": line.split(":", 1)[1].strip()}
        elif cur is not None and line.strip().startswith("question:"):
            cur["question"] = line.split(":", 1)[1].strip().strip('"')
        elif cur is not None and line.strip().startswith("gold:"):
            inside = line.split(":", 1)[1].strip().strip("[]")
            cur["gold"] = [s.strip() for s in inside.split(",") if s.strip()]
    if cur:
        items.append(cur)
    return items


# --------------------------------------------------------------------------- #
# Retriever interface + two backends
# --------------------------------------------------------------------------- #
class Retriever:
    def index(self, chunks: list[Chunk]) -> None: ...
    def query(self, text: str, k: int) -> list[RetrievedChunk]: ...
    name: str = "base"


class TfidfRetriever(Retriever):
    """Dependency-free TF-IDF + cosine. Deterministic, offline, reproducible."""
    name = "offline-tfidf"

    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        self.vectors: list[dict[str, float]] = []
        self.idf: dict[str, float] = {}

    def index(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        df: Counter = Counter()
        tokenized = []
        for c in chunks:
            toks = tokenize(c.text)
            tokenized.append(toks)
            for t in set(toks):
                df[t] += 1
        n = len(chunks)
        self.idf = {t: math.log((1 + n) / (1 + d)) + 1.0 for t, d in df.items()}
        self.vectors = [self._vectorize(toks) for toks in tokenized]

    def _vectorize(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        total = len(toks) or 1
        vec = {t: (cnt / total) * self.idf.get(t, 0.0) for t, cnt in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def query(self, text: str, k: int) -> list[RetrievedChunk]:
        q = self._vectorize(tokenize(text))
        scored = []
        for chunk, vec in zip(self.chunks, self.vectors):
            # cosine = dot product (both normalized)
            score = sum(q.get(t, 0.0) * w for t, w in vec.items())
            scored.append(RetrievedChunk(chunk=chunk, score=score))
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:k]


class ChromaOpenAIRetriever(Retriever):
    """Production path: Chroma vector store + OpenAI text-embedding-3-small."""
    name = "chroma-openai"

    def __init__(self, model: str = "text-embedding-3-small") -> None:
        import chromadb  # noqa
        from openai import OpenAI  # noqa
        self._chromadb = chromadb
        self._client = OpenAI()
        self.model = model
        self.collection = None
        self._by_id: dict[str, Chunk] = {}

    def _embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in resp.data]

    def index(self, chunks: list[Chunk]) -> None:
        client = self._chromadb.Client()
        self.collection = client.create_collection("northwind_spike")
        self._by_id = {c.chunk_id: c for c in chunks}
        embeddings = self._embed([c.text for c in chunks])
        self.collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            metadatas=[{"source": c.source} for c in chunks],
            documents=[c.text for c in chunks],
        )

    def query(self, text: str, k: int) -> list[RetrievedChunk]:
        q_emb = self._embed([text])[0]
        res = self.collection.query(query_embeddings=[q_emb], n_results=k)
        out = []
        for cid, dist in zip(res["ids"][0], res["distances"][0]):
            out.append(RetrievedChunk(chunk=self._by_id[cid], score=1.0 - dist))
        return out


def pick_backend() -> Retriever:
    forced = os.environ.get("NW_BACKEND", "").lower()
    if forced == "offline":
        return TfidfRetriever()
    if forced in ("production", "chroma", "openai") or (
        forced == "" and os.environ.get("OPENAI_API_KEY")
    ):
        try:
            return ChromaOpenAIRetriever()
        except Exception as e:  # pragma: no cover
            print(f"[warn] production backend unavailable ({e}); using offline TF-IDF.")
    return TfidfRetriever()


# --------------------------------------------------------------------------- #
# Eval
# --------------------------------------------------------------------------- #
def evaluate(retriever: Retriever, questions: list[EvalQuestion], k: int) -> list[EvalRow]:
    rows = []
    for q in questions:
        hits = retriever.query(q.question, k)
        sources = [h.chunk.source for h in hits]
        # dedupe preserving order
        seen, ordered = set(), []
        for s in sources:
            if s not in seen:
                seen.add(s)
                ordered.append(s)
        hit = any(s in q.gold for s in sources)
        rows.append(EvalRow(
            id=q.id, question=q.question, gold=q.gold,
            retrieved_sources=ordered, hit=hit,
            top_source=sources[0] if sources else "(none)",
        ))
    return rows


def render_table(rows: list[EvalRow], k: int) -> str:
    lines = []
    lines.append(f"| # | Question | Top retrieved source | Hit@{k} |")
    lines.append("|---|----------|----------------------|--------|")
    for r in rows:
        q = r.question if len(r.question) <= 60 else r.question[:57] + "..."
        lines.append(f"| {r.id} | {q} | `{r.top_source}` | {'Y' if r.hit else 'N'} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--chunk-tokens", type=int, default=256)
    ap.add_argument("--overlap", type=int, default=40)
    args = ap.parse_args()

    chunks = load_corpus(args.chunk_tokens, args.overlap)
    questions = load_questions()
    retriever = pick_backend()
    retriever.index(chunks)
    rows = evaluate(retriever, questions, args.k)

    hit_rate = sum(r.hit for r in rows) / len(rows)
    print(f"backend         : {retriever.name}")
    print(f"docs            : {len(set(c.source for c in chunks))}")
    print(f"chunks          : {len(chunks)} (chunk_tokens={args.chunk_tokens}, overlap={args.overlap})")
    print(f"questions       : {len(questions)}")
    print(f"hit-rate @{args.k}     : {hit_rate:.0%}  ({sum(r.hit for r in rows)}/{len(rows)})")
    print()
    print(render_table(rows, args.k))
    return 0


if __name__ == "__main__":
    sys.exit(main())
