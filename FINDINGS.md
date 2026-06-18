# FINDINGS - De-risk spike (retrieval)

## What we tested

**Riskiest assumption:** vector retrieval over our messy help/changelog/policy corpus surfaces
the chunk that actually holds the answer in the top-k results.

**Setup:** 18 real-ish Northwind documents (help articles, changelogs, policy excerpts) in
`spike/corpus/`, 10 labeled evaluation questions in `spike/questions.yaml` (each with the gold
doc that truly holds the answer). A retrieval is a **HIT** if a gold doc appears in the top-k.

**Backends:** the production path uses Chroma + `text-embedding-3-small`. To make the result
reproducible with no network or API key, the spike auto-falls back to a built-in TF-IDF cosine
retriever. **The numbers below were produced by the offline TF-IDF backend** - they are a
conservative *lower bound*; dense embeddings should match or beat them.

Reproduce:
```bash
cd spike
NW_BACKEND=offline python3 derisk_spike.py --k 3
NW_BACKEND=offline python3 derisk_spike.py --k 1
python3 chunking_compare.py --k 3
```

## Headline result

| Metric | Result | KPI target (K3) | Verdict |
|--------|--------|-----------------|---------|
| **Hit-rate @ k=3** | **100% (10/10)** | >= 90% @ k=3 | PASS |
| Hit-rate @ k=1 | 70% (7/10) | - | informative |

### Per-question table (k=3, offline TF-IDF)

| # | Question | Top retrieved source | Hit@3 |
|---|----------|----------------------|-------|
| q1 | How long is a password reset link valid for? | `help_password_reset.md` | Y |
| q2 | Can SSO users reset their password from the login screen? | `help_password_reset.md` | Y |
| q3 | What happens to my workspace if a payment fails? | `help_account_deletion.md` | Y |
| q4 | Can I get a refund on an annual plan I just bought? | `help_refund_policy.md` | Y |
| q5 | What is the API rate limit on the Business plan? | `help_seats_and_plans.md` | Y |
| q6 | How do I verify a webhook came from Northwind? | `help_password_reset.md` | Y |
| q7 | Can an order be cancelled after it has shipped? | `help_order_lookup.md` | Y |
| q8 | How do I start a return and how long do I have? | `help_returns_rma.md` | Y |
| q9 | What uptime does the Enterprise SLA guarantee and the credits? | `policy_sla.md` | Y |
| q10 | Which regions can I store data in and how fast are deletions? | `help_account_deletion.md` | Y |

## Reading the result (honest interpretation)

- **@k=3 we hit 100%** - for all 10 questions, a gold doc was in the top-3. That clears the K3
  do-not-ship floor (80%) and the target (90%) on this corpus and backend. The riskiest brick
  holds weight.
- **@k=1 we drop to 70%.** On q3, q6, and q10 the single top hit was the wrong doc even though
  a gold doc was within top-3. Two takeaways:
  - k=1 is too aggressive; **k=3 is the right default** (and cheap at ~220-token chunks).
  - q6 ("verify a webhook") ranked `help_password_reset.md` first - a lexical false friend
    ("verify", "secret"). A dense embedding model and/or a `source_type` metadata filter should
    fix this; it is a known TF-IDF weakness, which is *why production uses embeddings*.
- This is a **lower bound**: the offline lexical retriever already passes; the dense path is
  expected to be at least as good, especially on paraphrased questions.

## Tier B: chunking strategy comparison

Fixed 512-token windows vs recursive/semantic chunking, same 10 questions, same retriever:

| Strategy | Chunks | Hit-rate @ k=3 |
|----------|--------|----------------|
| A - fixed 512-token | 18 | 100% |
| B - recursive/semantic | 18 | 100% |

**Verdict:** a tie on hit-rate. On this corpus the documents are short (most fit in a single
chunk under either strategy), so chunking is **not** the differentiator here - **k and embedding
quality are.** We still prefer **recursive/semantic** chunking because it produces tighter,
structure-aligned chunks (cleaner citations, fewer tokens per retrieved chunk -> better
groundedness and lower cost), and because it will matter much more on the long PDFs in the real
capstone corpus, where fixed windows would split an answer across a chunk boundary.

## Confidence impact

The spike **raised** confidence that retrieval is feasible (100% @k=3 even with a weak lexical
backend). It **lowered** confidence that k=1 or pure lexical matching is enough, which is useful:
it tells us the first money goes into dense embeddings + k=3 + a metadata filter, not into prompt
tinkering. Next week's build measures against exactly these targets (K1-K6).
