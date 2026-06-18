# Northwind Support Copilot - Week 15 Mini-Project (Spec & De-risk)

An engineering contract for a measurably trustworthy RAG Support Copilot, plus a spike that
proves the riskiest brick (retrieval) holds weight. **Tier A (Advanced).**

> A reviewer should understand, in ~10 minutes: what we're building, what "good" means in numbers,
> the riskiest assumption, and the evidence (a small table) that retrieval finds the right doc.

## TL;DR
- **What:** agent-facing copilot that answers support questions with citations + one bounded
  action (draft reply / mock order lookup). Human in the loop; never auto-sends.
- **Good =** groundedness >= 95% (per claim), retrieval hit-rate@3 >= 90%, relevance >= 90%,
  p95 <= 4 s, <= $0.02/resolved query, >= 25% handle-time reduction (A/B). Floors in the PRD.
- **Riskiest assumption:** retrieval surfaces the answer-bearing chunk in top-k.
- **Evidence:** **hit-rate@3 = 100% (10/10)** on 18 docs / 10 labeled questions (offline lexical
  lower bound). See `FINDINGS.md`.

## Repo structure
```
.
|- prd/
|   |- PRD.md                  # problem, users, scope, FR/NFR, 6 KPIs w/ do-not-ship floors
|   \- metric-tree.md          # (Tier B) technical metrics -> business KPI
|- design/
|   |- technical-design.md     # architecture, model choices, prompt + grounding gate
|   \- contracts.py            # Pydantic v2 data contracts (validated)
|- diagrams/
|   |- architecture.png/.mmd   # component diagram (+ editable mermaid source)
|   |- sequence.png/.mmd       # request sequence (+ editable mermaid source)
|   \- make_diagrams.py        # regenerates the PNGs offline
|- risk/
|   \- risk-register.md        # top-5 risks; riskiest assumption marked
|- spike/
|   |- corpus/                 # 18 real-ish Northwind docs
|   |- questions.yaml          # 10 labeled eval questions (frozen gold labels)
|   |- derisk_spike.py         # retrieval eval (Chroma+OpenAI, offline TF-IDF fallback)
|   |- chunking_compare.py     # (Tier B) fixed-512 vs recursive chunking
|   |- build_corpus.py         # regenerates the corpus
|   \- requirements.txt
|- nonfunctional/              # (Tier A)
|   |- cost-model.md           # cost per 1,000 queries
|   |- privacy-pii.md          # PII handling + data residency
|   |- failure-modes.md        # retrieval miss / out-of-scope / tool failure / ...
|   |- deployment-reindex.md   # where it runs + how a new doc gets indexed
|   \- north-star-guardrail.md # north-star metric paired with a guardrail
|- redteam/
|   \- kpi_redteam.md           # LLM-as-skeptical-staff-engineer gate (prompt/response/critique/revision)
|- FINDINGS.md                 # spike results + interpretation
|- EXEC_MEMO.md                # one-page, interview-ready case study
\- README.md
```

## Run the spike (no network or API key needed)
PowerShell:
```powershell
cd spike
python build_corpus.py                       # (already committed; regenerates corpus)
$env:NW_BACKEND = "offline"
python derisk_spike.py --k 3                 # -> hit-rate@3 = 100% (10/10)
python derisk_spike.py --k 1                 # -> hit-rate@1 = 70% (7/10)
python chunking_compare.py --k 3             # Tier B: fixed-512 vs recursive
Remove-Item Env:\NW_BACKEND
```

Bash/zsh:
```bash
cd spike
python build_corpus.py                       # (already committed; regenerates corpus)
NW_BACKEND=offline python derisk_spike.py --k 3   # -> hit-rate@3 = 100% (10/10)
NW_BACKEND=offline python derisk_spike.py --k 1   # -> hit-rate@1 = 70% (7/10)
python chunking_compare.py --k 3                  # Tier B: fixed-512 vs recursive
```

### Production retrieval path
Set `OPENAI_API_KEY` and `pip install -r spike/requirements.txt`; the spike auto-selects
Chroma + `text-embedding-3-small`. Force a backend with `NW_BACKEND=offline|production`.

### Regenerate diagrams
```bash
python diagrams/make_diagrams.py
```

## Depth ladder coverage
- **Tier C (Core):** PRD + design doc + architecture diagram + risk register + spike on the
  riskiest assumption + hit-rate observation in `FINDINGS.md`. [done]
- **Tier B (Stretch):** sequence diagram + metric tree (`prd/metric-tree.md`) + two-chunking
  comparison with a verdict (`chunking_compare.py`, `FINDINGS.md`). [done]
- **Tier A (Advanced):** cost model, PII/privacy note, failure-mode table, deployment/re-index
  sketch, and a north-star + guardrail metric (`nonfunctional/`). [done]
- **Bonus / LLM gate:** KPI red-team in `redteam/kpi_redteam.md`. [done]

## Reflection

**Which KPI was hardest to make measurable, and why?**
Groundedness (K1). "The answer is supported by the docs" sounds simple but is only meaningful
per *claim*, not per answer - a mostly-true answer with one fabricated, uncited sentence is
exactly the dangerous case. Making it measurable required scoring each claim against a cited
chunk, treating correct-but-uncited as ungrounded, and combining an LLM judge with a human spot
audit on a frozen golden set. The red-team pass (`redteam/`) is what forced this precision.

**What is your riskiest assumption, and did the spike raise or lower your confidence?**
That retrieval surfaces the answer-bearing chunk in top-k. The spike **raised** my confidence:
hit-rate@3 was 100% even with a weak offline lexical retriever, which is a conservative lower
bound for the dense path. It also usefully **lowered** confidence in shortcuts - k=1 fell to
70%, and one lexical false-friend (a webhook question matching the password-reset doc) showed why
production needs dense embeddings plus a metadata filter rather than k=1 lexical matching.

**If you had to cut scope to ship in half the time, what is the first thing that goes, and why?**
The bounded action's order-lookup tool goes first. The core, defensible value is grounded,
cited answers; the order-lookup is a convenience that adds an integration and a failure mode
(tool errors) without changing whether the copilot is *trustworthy*. I'd ship draft-reply only,
prove the trust KPIs, and add tools later. I would not cut citations or the grounding gate -
those are the product.

## Notes
- The corpus is realistic but synthetic; for a graded submission, swap in genuinely exported docs.
  Structure and spike work unchanged.
- Diagrams are committed as PNG (rendered offline) with editable mermaid sources for Cloudairy.
