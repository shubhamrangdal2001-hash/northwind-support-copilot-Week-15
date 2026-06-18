#!/usr/bin/env python3
"""Tier B spike: compare two chunking strategies on the same 10 questions.

Strategy A: fixed 512-token windows (with small overlap).
Strategy B: recursive / semantic chunking that splits on markdown structure
            (headings, blank lines, list items) and packs to a soft token budget.

We hold the retriever (offline TF-IDF) and questions constant and compare
hit-rate@k, so the only moving part is chunking. Output: a verdict.
"""
from __future__ import annotations

import argparse
import glob
import os
import re

from derisk_spike import (
    Chunk, EvalQuestion, TfidfRetriever, evaluate, load_questions, tokenize,
)

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(HERE, "corpus")


def fixed_chunks(source: str, text: str, size: int = 512, overlap: int = 64) -> list[Chunk]:
    words = text.split()
    out, ordinal, step = [], 0, max(1, size - overlap)
    for start in range(0, len(words), step):
        window = words[start:start + size]
        if not window:
            break
        out.append(Chunk(f"{source}::f{ordinal}", source, " ".join(window), ordinal))
        ordinal += 1
        if start + size >= len(words):
            break
    return out


def recursive_chunks(source: str, text: str, budget: int = 220) -> list[Chunk]:
    """Split on structure first (## headings, blank lines), then pack to budget."""
    # Split into semantic blocks: headings start new blocks; blank line separates.
    blocks, buf = [], []
    for line in text.splitlines():
        if re.match(r"^#{1,6}\s", line) and buf:
            blocks.append("\n".join(buf).strip())
            buf = [line]
        elif line.strip() == "" and buf:
            blocks.append("\n".join(buf).strip())
            buf = []
        else:
            buf.append(line)
    if buf:
        blocks.append("\n".join(buf).strip())
    blocks = [b for b in blocks if b]

    # Pack adjacent blocks up to the soft token budget.
    out, ordinal, cur, cur_tokens = [], 0, [], 0
    for b in blocks:
        bt = len(tokenize(b))
        if cur and cur_tokens + bt > budget:
            out.append(Chunk(f"{source}::r{ordinal}", source, "\n".join(cur), ordinal))
            ordinal += 1
            cur, cur_tokens = [], 0
        cur.append(b)
        cur_tokens += bt
    if cur:
        out.append(Chunk(f"{source}::r{ordinal}", source, "\n".join(cur), ordinal))
    return out


def build(strategy) -> list[Chunk]:
    chunks = []
    for path in sorted(glob.glob(os.path.join(CORPUS_DIR, "*.md"))):
        with open(path) as f:
            chunks.extend(strategy(os.path.basename(path), f.read()))
    return chunks


def run(strategy, questions, k):
    chunks = build(strategy)
    r = TfidfRetriever()
    r.index(chunks)
    rows = evaluate(r, questions, k)
    return chunks, rows, sum(x.hit for x in rows) / len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args()
    questions = load_questions()

    fc, fr, fh = run(fixed_chunks, questions, args.k)
    rc, rr, rh = run(recursive_chunks, questions, args.k)

    print(f"Strategy A  fixed-512    : chunks={len(fc):3d}  hit-rate@{args.k}={fh:.0%}")
    print(f"Strategy B  recursive    : chunks={len(rc):3d}  hit-rate@{args.k}={rh:.0%}")
    print()
    print("| # | Question | A fixed-512 | B recursive |")
    print("|---|----------|-------------|-------------|")
    for a, b in zip(fr, rr):
        q = a.question if len(a.question) <= 52 else a.question[:49] + "..."
        print(f"| {a.id} | {q} | {'Y' if a.hit else 'N'} | {'Y' if b.hit else 'N'} |")
    print()
    if rh > fh:
        verdict = "Recursive/semantic wins: structure-aware chunks keep each answer intact."
    elif fh > rh:
        verdict = "Fixed-512 wins on this corpus: larger windows capture more context per chunk."
    else:
        verdict = ("Tie on hit-rate; recursive produces tighter, more citable chunks "
                   "(fewer tokens per retrieved chunk), so prefer it for groundedness + cost.")
    print("VERDICT:", verdict)


if __name__ == "__main__":
    main()
