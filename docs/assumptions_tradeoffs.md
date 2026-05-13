# Assumptions and Tradeoffs

## Assumptions
- Source files may include OCR artifacts, missing fields, and partial illegibility.
- Draft quality is evaluated for usefulness and evidence grounding, not legal correctness.
- Operator edits are available at least occasionally to drive an improvement loop.

## Tradeoffs
- Retrieval uses BM25 lexical scoring instead of embeddings.
  - Benefit: simple, transparent, deterministic.
  - Cost: weaker semantic matching versus embedding retrieval.

- Draft generation is template-driven with extractive summarization.
  - Benefit: strong grounding and low hallucination risk.
  - Cost: less fluent than a large generative model.

- Improvement loop learns line-level replacement patterns.
  - Benefit: easy to audit and deploy quickly.
  - Cost: does not yet model deeper structural preferences or long-range style constraints.

## Failure Modes and Mitigations
- Very low text extraction quality can reduce retrieval quality.
  - Mitigation: extraction quality metrics and explicit unknown markers are surfaced in the draft.

- Retrieval misses semantically similar evidence due to lexical mismatch.
  - Mitigation: overlap chunking and query terms tuned to target entities and timeline words.

- Learned replacement rules can overfit if edits are noisy.
  - Mitigation: rules are persisted with frequency counts and can be reviewed/curated.
