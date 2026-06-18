# Failure-mode table (Tier A)

How the system behaves when things go wrong. Guiding principle: **fail toward refusal + human
escalation, never toward a confident wrong answer.**

| Failure mode | Detection | System behavior | Metric / guardrail |
|--------------|-----------|-----------------|--------------------|
| **Retrieval miss** (no relevant chunk) | `max_score < tau` from `RetrievalResult` | Refuse before calling LLM; tell agent "no source found" and escalate to human. | Hit-rate@k (K3); refusal-correctness audit |
| **Out-of-scope question** (not in corpus) | Low retrieval score + LLM "don't know" | Refuse with "outside my knowledge base"; suggest the doc area or escalate. | Out-of-scope refusal rate |
| **Hallucination / uncited claim** | Post-gen citation check: claim with no source in retrieved set | Mark `grounded=False`; downgrade to refusal/escalate; do not surface the answer. | Groundedness K1 (per claim) |
| **Stale answer** (doc changed, index old) | Freshness monitor: `updated_at` vs index timestamp | Flag answer as "may be outdated"; trigger re-index; prefer newest doc on conflict. | Freshness lag (R2) |
| **Tool failure** (order API down/timeout) | Non-2xx or timeout from mock order API | Return the grounded text answer **without** the action; tell agent the lookup is unavailable; never fabricate order status. | Tool success rate |
| **LLM / vector store outage** | Health check + exception | Return "copilot temporarily unavailable"; agent falls back to manual. No partial/garbled output. | Uptime; NFR4 |
| **Latency spike** | p95 telemetry breach | Shed escalation to gpt-4o; serve mini or cached; alarm. | p95 latency K4 |
| **PII in input** | Redactor (regex + NER) | Redact before LLM + before logging; only order id passed to tool. | PII-leak audit (R5) |

**Refusal correctness** (folded in here rather than as a 7th KPI, per the red-team critique): on
the golden set we also measure how often the system refuses when it *should* (no supporting doc)
and answers when it *should*. A copilot that never refuses is as dangerous as one that always does.
