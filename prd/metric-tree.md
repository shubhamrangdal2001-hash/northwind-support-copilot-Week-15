# Metric tree (Tier B): technical metrics -> business KPI

This links each technical metric to the business outcome leadership cares about, so we can
reason about *which knob to turn* when the business KPI moves.

```
                          Handle-time reduction (K6, business)
                          requires: trusted, fast, correct answers
                                     |
        +----------------------------+----------------------------+
        |                            |                            |
  Answer trust                 Answer speed                 Answer correctness
  (agents act on it)           (saves seconds/ticket)        (no rework, no escalation)
        |                            |                            |
   Groundedness (K1)            p95 latency (K4)            Answer relevance (K2)
   + citations present          cost/query (K5, budget)            |
        |                            |                     Retrieval hit-rate (K3)
        |                            |                            |
        +-------------+--------------+--------------+-------------+
                      |                             |
              Retrieval hit-rate@k (K3)      Corpus freshness / coverage
              (the spike proves this)        (ingestion + re-index)
```

**Reading the tree (leaf -> root):**

- **Retrieval hit-rate (K3)** is the foundation. If the right chunk is not retrieved, the LLM
  cannot be grounded (K1) and cannot be relevant (K2) - it will either guess or refuse.
- **Groundedness (K1) + citations** drive *answer trust*: an agent only saves time if they can
  trust the answer enough to paste it. Low trust -> agents re-verify manually -> no AHT win.
- **p95 latency (K4)** and **cost (K5)** are *guardrails*: a correct answer that takes 12 s or
  costs $0.10 does not produce a net handle-time or margin win.
- All of it rolls up to **handle-time reduction (K6)**, the business KPI in the A/B test.

**Implication for prioritization:** invest first in retrieval quality (K3), because it is the
bottleneck for K1 and K2 simultaneously. That is exactly why the de-risk spike targets retrieval.
