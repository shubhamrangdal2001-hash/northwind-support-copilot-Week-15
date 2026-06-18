# PRD - Northwind Support Copilot (v1)

**Author:** Founding AI Engineer  **Status:** Draft for review  **Tier:** A (Advanced)

> Drafted here in markdown for the repo. For the clinic's "written in Cloudairy AI Docs"
> requirement, paste this file into Cloudairy AI Docs; it stays editable there.

---

## 1. Problem statement

Northwind's support agents answer the same product and policy questions all day by digging
through scattered help docs, changelogs, and policy PDFs. This creates three measurable costs:

- **High handle time.** Agents spend a large share of each ticket *searching* rather than
  *answering*. Baseline average handle time (AHT) is ~8.5 min/ticket (assumed; to be confirmed
  from the helpdesk export).
- **Inconsistent answers.** Two agents answer the same policy question differently because the
  source of truth is fragmented and sometimes stale (e.g., rate limits changed in Q2 2025).
- **Slow ramp.** New agents take ~4-6 weeks to become fully productive because the knowledge
  lives in tribal memory and scattered docs.

Leadership has been burned by a demo that looked great and then hallucinated in front of a
customer. The mandate is explicit: **ship something measurably trustworthy, not a flashy demo.**

## 2. Users and top user stories

**Primary user:** Support agent (Tier 1 / Tier 2).
**Secondary users:** Support team lead (quality + metrics), new-hire agent (ramping).

1. *As a support agent*, I want to ask a question in plain language and get an answer **with
   citations to the source doc**, so I can trust it and paste a verified reply to the customer.
2. *As a support agent*, I want the copilot to **draft a ticket reply** grounded in policy, so I
   cut handle time without copying boilerplate by hand.
3. *As a support agent*, I want to **look up an order's status** from within the same flow, so I
   answer "where is my order" without switching tools.

(Supporting) *As a team lead*, I want a dashboard of groundedness and deflection metrics so I can
trust the rollout. *As a new hire*, I want answers that link to the doc so I learn the system.

## 3. Scope

**In scope (v1):**
- Retrieval-augmented Q&A over a curated corpus (help docs, changelogs, policy PDFs) with
  inline citations.
- One bounded action, chosen for v1: **draft a ticket reply** (read-only suggestion the agent
  edits and sends). A **mock order-lookup tool** is included behind the same action interface.
- Agent-facing only (human in the loop). Answers are suggestions, never auto-sent.
- English only.

**Explicitly out of scope (v1):**
- Customer-facing / fully autonomous replies (no human in the loop).
- Writing to production systems (issuing refunds, cancelling orders, mutating tickets).
- Multilingual support.
- Live web browsing or answering outside the indexed corpus.
- Fine-tuning a custom model.

## 4. Functional requirements

- FR1: Ingest 15-30 source documents (markdown/PDF), chunk, embed, and index in a vector store.
- FR2: For a question, retrieve top-k relevant chunks and assemble a grounded prompt.
- FR3: Generate an answer that **cites the source document(s)** for every claim.
- FR4: If retrieval confidence is below threshold or no citation can be produced, **refuse and
  escalate** rather than guess.
- FR5: Expose one bounded action (draft reply; mock order lookup by order ID).
- FR6: Re-index when source docs change (see deployment/re-index sketch).
- FR7: Log every query, retrieved sources, answer, latency, and token cost for evaluation.

## 5. Non-functional requirements

- NFR1 (latency): **p95 end-to-end latency <= 4.0 s**; p50 <= 2.0 s.
- NFR2 (cost): **<= $0.02 per resolved query** (retrieval + generation), see cost model.
- NFR3 (privacy): no customer PII sent to the LLM beyond what the agent pastes; PII is redacted
  before logging; data stays in the workspace's region (US/EU). See PII note.
- NFR4 (reliability): graceful degradation - if the vector store or LLM is down, the copilot
  returns "unavailable" rather than a wrong answer.
- NFR5 (auditability): every answer is reproducible from logged inputs (corpus version + prompt).

## 6. Success metrics / KPIs

The heart of the spec. Six KPIs, each with a definition, measurement method, target, and a
**do-not-ship floor**. See `nonfunctional/north-star-guardrail.md` for the north-star + guardrail
and `prd/metric-tree.md` for how technical metrics roll up to the business KPI.

| # | KPI | Definition | How measured | Target | Do-not-ship floor |
|---|-----|------------|--------------|--------|-------------------|
| K1 | **Groundedness / faithfulness** | % of answer claims supported by a retrieved, cited chunk | LLM-as-judge + human spot audit on a 50-Q golden set, scored per claim | >= 95% | < 90% |
| K2 | **Answer relevance** | % of answers that actually address the question (1-5 rubric, >=4 = pass) | Human rubric on golden set; LLM-judge in CI | >= 90% pass | < 80% pass |
| K3 | **Retrieval hit-rate@k** | % of questions where a gold doc is in top-k retrieved chunks | Automated eval vs labeled gold (the spike) | >= 90% @ k=3 | < 80% @ k=3 |
| K4 | **p95 latency** | 95th percentile end-to-end response time | Telemetry over rolling 7 days | <= 4.0 s | > 6.0 s |
| K5 | **Cost per resolved query** | (embedding + LLM token cost) / resolved queries | Token accounting from logs (see cost model) | <= $0.02 | > $0.04 |
| K6 | **Handle-time reduction** *(business)* | % drop in average handle time vs baseline, copilot vs control | A/B: copilot cohort vs control cohort over 2 weeks | >= 25% | < 10% |

Notes on rigor (from the red-team pass, see `redteam/kpi_redteam.md`):
- K1 is scored **per claim**, not per answer, and a "correct answer with a wrong/absent citation"
  counts as **not grounded**. This is the metric that protects against the demo-then-hallucinate
  failure leadership fears.
- K3's gold labels are frozen in `spike/questions.yaml` and versioned with the corpus.
- K6 requires a control cohort; without it, handle-time changes are not attributable.

## 7. Risks and assumptions

See `risk/risk-register.md` for the full table. Headline:
- **Riskiest assumption:** retrieval surfaces the chunk that holds the answer in top-k. If false,
  every downstream KPI collapses. This is what the de-risk spike tests (`spike/`, `FINDINGS.md`).
- Assumes the corpus is reasonably complete and kept current (stale docs -> confidently wrong
  answers). Assumes agents will trust + verify citations rather than blindly paste.
