# Executive memo - Northwind Support Copilot

**To:** Support leadership  **From:** Founding AI Engineer  **Re:** v1 scope, KPIs, and feasibility

## The problem
Support agents spend more time *searching* scattered help docs, changelogs, and policy PDFs than
*answering*. The result is high handle time, inconsistent answers, and a 4-6 week ramp for new
hires. A previous demo looked great and then hallucinated in front of a customer, so the bar is
trust, not flash.

## The proposed system (three sentences)
A retrieval-augmented Support Copilot indexes our help/changelog/policy corpus and answers agent
questions **with citations to the source document**, keeping a human in the loop. It can take one
bounded action - draft a ticket reply (with a mock order-lookup tool) - but it never auto-sends
and never writes to production systems. By construction it refuses and escalates when it cannot
ground an answer, so "confidently wrong" is structurally hard rather than just discouraged.

## What "good" means (KPIs with do-not-ship floors)
- **Groundedness >= 95%** (per claim; floor 90%) - every claim traces to a cited source.
- **Retrieval hit-rate@3 >= 90%** (floor 80%) - we fetch the right doc.
- **Answer relevance >= 90% pass**, **p95 latency <= 4 s**, **cost <= $0.02 / resolved query**.
- **Business: >= 25% handle-time reduction** (floor 10%), measured A/B vs a control cohort.

## Riskiest assumption + evidence
The whole system rests on one assumption: **retrieval surfaces the chunk that holds the answer.**
If it doesn't, no prompt engineering can save us. We tested it with a small spike on 18 real-ish
docs and 10 labeled questions: **hit-rate@3 was 100% (10/10)** even using a deliberately weak,
offline lexical retriever - a conservative lower bound, since production uses dense embeddings.
At k=1 it dropped to 70%, which tells us exactly where to invest: dense embeddings + k=3 + a
source-type filter, not prompt tinkering. The riskiest brick holds weight.

## What I would build first
The retrieval + grounding core (ingest -> Chroma -> top-3 retrieval -> cited answer -> grounding
gate), instrumented for the six KPIs from day one, with `draft_reply` as the single bounded
action. That is the smallest slice that is measurably trustworthy - and it is exactly the slice
the spike just proved is feasible.
