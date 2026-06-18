# Deployment & re-index sketch (Tier A)

## Where it runs
- **Orchestrator + retriever:** a small stateless service (container) per region (US/EU), behind
  the internal agent console. Scales horizontally; bounded concurrency (tens of agents in v1).
- **Vector store (Chroma):** persistent volume per region. v1 uses a single instance with backups;
  GA can move to a managed/clustered vector DB if corpus or QPS grows.
- **Models:** embedding + generation via the LLM provider's region-pinned endpoints (zero-retention
  setting). No model hosting in v1.
- **Eval harness:** runs in CI (the offline TF-IDF path needs no secrets) and as a scheduled job
  against the live index (dense path).

## How a new document gets indexed
```
source doc added/edited (CMS / repo)
   -> ingestion job: load -> chunk (recursive) -> embed (text-embedding-3-small)
   -> upsert into Chroma by chunk_id (stable: doc_id::ordinal)
   -> stamp updated_at + corpus_version
   -> run eval smoke test (hit-rate on golden set) before promoting the index
```
- **Incremental upsert**, not full rebuild: only changed docs are re-embedded (keyed by content
  hash), so re-index is cheap (< $0.001, see cost model).
- **Triggers:** (a) webhook/commit on the docs source, (b) nightly catch-up job, (c) manual
  "re-index now" button for urgent policy changes.
- **Freshness guard:** if a doc's `updated_at` is newer than the indexed copy, answers citing it
  are flagged and the doc is queued for re-index (addresses R2 - stale corpus).
- **Safe promotion:** a new index version must pass the hit-rate smoke test (>= K3 floor) before
  it replaces the live one; otherwise roll back to the previous version.

## Versioning & rollback
Each index carries a `corpus_version`. Answers log the version used, so any answer is reproducible
(NFR5) and a bad index can be rolled back instantly.
