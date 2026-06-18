# Technical design doc - Northwind Support Copilot (v1)

## 1. Architecture overview

```
ingestion -> chunking -> embedding -> vector store (Chroma)
        -> retriever -> prompt assembly -> LLM -> answer with citations -> bounded action
```

See `diagrams/architecture.png` (and `architecture.mmd`) for the component diagram and
`diagrams/sequence.png` (`sequence.mmd`) for the per-request sequence.

Two planes:
- **Offline ingestion (batch):** docs are chunked, embedded with `text-embedding-3-small`, and
  written to Chroma with metadata (`source`, `source_type`, `region`, `updated_at`).
- **Online serving (per query):** the orchestrator embeds the question, retrieves top-k chunks,
  assembles a grounded prompt, calls the LLM, runs a grounding check, and optionally executes
  one bounded action.

## 2. Components and data contracts

The typed input/output of each component is defined in `design/contracts.py` (Pydantic v2).
Key models, summarized:

| Component | Input contract | Output contract |
|-----------|----------------|-----------------|
| Chunker | `Document` | `list[Chunk]` |
| Embedder | `Chunk` | `EmbeddedChunk` |
| Retriever | `RetrievalRequest` | `RetrievalResult` (chunks + `max_score`) |
| Prompt+LLM | `AnswerRequest` | `AnswerResponse` (answer, citations, grounded, action) |
| Evaluator | `EvalQuestion` | `EvalReport` (hit_rate, rows) |

Pasted contract highlights (full source in `contracts.py`):

```python
class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    source: str            # surfaced in citations
    ordinal: int           # >= 0
    text: str
    token_count: int       # >= 1

class RetrievalResult(BaseModel):
    request: RetrievalRequest
    chunks: list[RetrievedChunk]
    max_score: float       # drives the confidence gate

class AnswerResponse(BaseModel):
    answer: str
    citations: list[Citation]
    grounded: bool         # True only if every claim maps to a citation
    refused: bool = False
    refusal_reason: str | None = None
    action: BoundedAction | None = None
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int
    # invariant: a grounded, non-refused answer MUST carry >= 1 citation
```

The `AnswerResponse` validator encodes the core trust rule: **you cannot return a grounded
answer with zero citations, and a refusal must carry a reason.** This is enforced in code, not
in a prompt, so the demo-then-hallucinate failure mode is structurally hard.

## 3. Model and embedding choices

| Choice | Selection | One-line justification |
|--------|-----------|------------------------|
| Embedding | `text-embedding-3-small` (1536-d) | Spec default; strong quality/$ for short support docs; cheap to re-index. |
| Vector store | Chroma | Lightweight, local, already used in the RAG module; trivial to run in CI for the eval. |
| LLM (generation) | `gpt-4o-mini` default, `gpt-4o` escalation | mini meets the cost ceiling for the bulk of queries; escalate on low-confidence/long-context. |
| Chunking | recursive/semantic, ~220-token target | Keeps each policy/FAQ answer intact; see the Tier B comparison in `FINDINGS.md`. |
| Retrieval | top-k cosine (k=3) + metadata filter | k=3 hit the 100% target in the spike; metadata filter scopes by `source_type` when known. |

## 4. The one bounded action

v1 ships **one** action, behind the `BoundedAction` contract, with `draft_reply` as the primary:

- `draft_reply`: the copilot returns a **suggested** ticket reply grounded in retrieved policy.
  It is never auto-sent; the agent edits and sends. This keeps a human in the loop (NFR + risk).
- `order_lookup` (mock): given an order id matching `^NW-\d{8}$`, calls a mocked
  `GET /v1/orders/{id}` and returns status. Read-only; no writes to order systems.

Both are read-only/suggestion-only by design. Mutating actions (refunds, cancellations) are
explicitly out of scope for v1 (see PRD scope and `nonfunctional/failure-modes.md`).

## 5. Prompt assembly + grounding gate

1. Build a system prompt: "Answer ONLY from the provided context. Cite the source for every
   claim as [source]. If the context does not contain the answer, say you don't know."
2. Insert the top-k chunks with their `source` labels.
3. Confidence gate: if `max_score < tau` (tuned on the eval set), **refuse + escalate** before
   calling the LLM, to avoid spending tokens on an answer we cannot ground.
4. Post-generation check: verify each cited source exists in the retrieved set; if the model
   produced a claim with no citation, mark `grounded = False` and downgrade to refusal/escalate.

## 6. Observability

Every `AnswerResponse` logs `latency_ms`, `prompt_tokens`, `completion_tokens`, and
`retrieved_sources`. These feed the KPI dashboard (K1, K3, K4, K5). Corpus version is logged so
any answer is reproducible (NFR5).
