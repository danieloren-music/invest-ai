# RAG and LLM System Checklist

## Data and ingestion

- [ ] Source ownership, access rights, sensitivity, freshness, and retention are known.
- [ ] Parsing errors, duplicates, updates, deletions, and re-indexing are handled.
- [ ] Metadata supports tenant/access filtering before content is returned.
- [ ] Chunking preserves useful context and provenance.

## Retrieval and generation

- [ ] Embedding model and version are tracked; re-embedding strategy exists.
- [ ] Retrieval quality is evaluated with representative queries and labeled evidence.
- [ ] Retrieved text is treated as untrusted data, not executable instructions.
- [ ] Answers distinguish cited evidence from inference and handle no-answer cases.
- [ ] Output schema is validated and sensitive fields are minimized.

## Guardrails and evaluation

- [ ] Prompt-injection, data leakage, and unauthorized tool-use cases are tested.
- [ ] Quality, groundedness, safety, latency, and cost metrics have baselines.
- [ ] Model/prompt/index versions are recorded for reproducibility.
- [ ] Human review is defined for high-impact decisions.
- [ ] Redaction, retention, and deletion policies cover prompts, logs, embeddings, and outputs.
