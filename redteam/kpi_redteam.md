# LLM-integrated task: red-teaming the KPIs (pass/fail gate)

We used an LLM as a "skeptical staff engineer" to attack the KPI section of the PRD, then
critiqued its response and revised the KPIs. The four required artifacts follow.

---

## 1. The prompt

> You are a skeptical staff ML engineer reviewing a PRD for a RAG "Support Copilot." Here is the
> KPI section. Find every metric that is weak, gameable, or unmeasurable, and every failure mode
> the KPIs miss. Be specific and adversarial. Do not be polite.
>
> [pasted the v0 KPI table: groundedness, answer relevance, retrieval hit-rate, p95 latency,
> cost per query, handle-time reduction]

## 2. The model's response (verbatim, lightly trimmed)

> 1. **Groundedness is scored per *answer*, which is gameable.** A model can produce one true
>    cited sentence plus three uncited ones and still "pass." Score per *claim*, and treat a
>    correct answer with a missing/wrong citation as ungrounded.
> 2. **"Answer relevance" has no rubric.** "Addresses the question" is subjective; two raters will
>    disagree. Define a 1-5 scale with anchors and report inter-rater agreement.
> 3. **Hit-rate has no k and no gold definition.** Hit-rate@? Against what labels? If you write the
>    gold labels after seeing retrieval output, you are grading your own homework.
> 4. **p95 latency over what window and what load?** p95 at 1 QPS is meaningless if production is
>    50 QPS. Specify window and that it is measured under realistic concurrency.
> 5. **Cost per query vs cost per *resolved* query are different.** If 30% of answers are wrong and
>    re-asked, your real cost doubles. Define the denominator.
> 6. **Handle-time reduction has no baseline and no control.** Seasonality or a staffing change can
>    move AHT. Without a control cohort you cannot attribute the change to the copilot.
> 7. **Missing failure modes entirely:** no metric for *refusal correctness* (does it refuse when
>    it should?), no *out-of-scope* rate, no *stale-answer* / freshness metric, no tool-failure
>    handling. A copilot that confidently answers from a stale doc passes all six KPIs.

## 3. Our critique of the response (where it was right, where it was generic/wrong)

**Right and we adopted it:**
- *Per-claim groundedness* (point 1) is the most important catch. We changed K1 to score per claim
  and to count "correct text + bad/absent citation" as not grounded. This directly targets the
  failure leadership fears.
- *Rubric + agreement for relevance* (point 2): adopted a 1-5 rubric with >=4 = pass.
- *Define k and freeze gold labels* (point 3): K3 is now hit-rate@k=3 with gold labels frozen in
  `spike/questions.yaml` and versioned with the corpus, authored from the docs, not from output.
- *Resolved-query denominator* (point 5): K5 is now "cost per **resolved** query."
- *Baseline + control for AHT* (point 6): K6 now mandates an A/B with a control cohort.
- *Stale-answer / freshness* (point 7): we promoted corpus staleness to **R2** in the risk
  register and added a freshness monitor in the deployment sketch.

**Where it was generic or overreached:**
- Point 4 (latency under 50 QPS): generic. Our v1 is an internal agent-assist tool with bounded
  concurrency (tens of agents), not a 50-QPS public endpoint. We *did* tighten K4 to specify a
  rolling 7-day window, but we deliberately did **not** spec a 50-QPS load test for v1 - that is
  premature for an internal pilot and would be scope creep. We noted it as a pre-GA item.
- The model proposed adding a standalone "refusal correctness" KPI. We agree it matters but chose
  to fold it into the **failure-mode table** (`nonfunctional/failure-modes.md`) and the grounding
  gate rather than add a 7th headline KPI - six is already at the upper limit the spec asked for,
  and over-KPI-ing dilutes focus. This is a judgment call, not a dismissal.

## 4. Revised KPI section

The revised KPIs are the ones now in `prd/PRD.md` section 6. Summary of what changed vs v0:

| KPI | v0 | Revised (post red-team) |
|-----|-----|-------------------------|
| K1 Groundedness | per-answer % | **per-claim** %; correct-but-uncited = not grounded |
| K2 Answer relevance | "addresses the question" | **1-5 rubric**, >=4 = pass, report agreement |
| K3 Retrieval hit-rate | "hit-rate" | **hit-rate@k=3** vs **frozen gold labels** |
| K4 p95 latency | "p95 latency" | p95 over **rolling 7-day** window |
| K5 Cost | cost per query | cost per **resolved** query |
| K6 Handle-time | "reduction" | reduction via **A/B vs control cohort** |
| (new) | - | freshness/staleness tracked as **R2**; refusal correctness in failure-mode table |

**Gate status: PASS** - this file contains the prompt, the model's response, our own critique
(including where we disagreed), and the revised KPI section.
