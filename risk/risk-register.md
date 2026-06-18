# Risk register - Northwind Support Copilot (v1)

Likelihood and impact are rated Low / Med / High. The single **riskiest assumption** is marked
and is what the de-risk spike tests.

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|------------|--------|------------|
| R1 | **Retrieval miss** - the chunk that holds the answer is not in top-k, so the LLM has nothing to ground on. **<- RISKIEST ASSUMPTION** | Med | High | Spike measures hit-rate@k on a labeled gold set; tune k, chunking, and add metadata filters; refuse+escalate when `max_score < tau`. |
| R2 | **Stale corpus** - a doc changed (e.g., rate limits in Q2 2025) but the index is old, so the copilot is confidently wrong. | High | High | Re-index pipeline triggered on doc change; show `updated_at` in citations; freshness monitor (see deployment sketch). |
| R3 | **Hallucinated / uncited claims** - model adds facts not in context. | Med | High | Grounding gate: post-generation citation check; `AnswerResponse` invariant forbids grounded answers without citations; LLM-judge groundedness in CI (K1). |
| R4 | **Latency / cost blowout** - large context or model escalation pushes p95 and $/query past targets. | Med | Med | k=3 cap, ~220-token chunks, gpt-4o-mini default, confidence gate avoids wasted calls; budget alarms on K4/K5. |
| R5 | **PII leakage** - agent pastes customer PII that ends up in logs or crosses regions. | Med | High | Redact PII before logging; region-pinned processing; no PII in eval set; see `nonfunctional/privacy-pii.md`. |

## Riskiest assumption (what the spike tests)

> **"Vector retrieval over our messy help/changelog/policy corpus surfaces the chunk that
> actually holds the answer in the top-k results."**

Why this one: it sits at the root of the metric tree. If R1 is true (retrieval misses), then
groundedness (K1), answer relevance (K2), and ultimately handle-time reduction (K6) all fail -
no prompt engineering can fix a missing context. Every other risk is mitigable *after* we know
retrieval works. So we test it first, with light code, on real-ish data. See `FINDINGS.md`.
