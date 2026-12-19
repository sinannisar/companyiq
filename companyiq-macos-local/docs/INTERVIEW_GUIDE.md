# Presenting CompanyIQ honestly

## A short introduction

> “I built CompanyIQ to learn a practical pattern relevant to AI and ERP
> solutions: answering employee questions from existing company PDFs. It uses
> retrieval-augmented generation rather than training a model. I focused on
> preserving source metadata, keeping sessions separate, and refusing answers
> when the evidence cannot be validated.”

Explain what you understand and implemented; do not present this portfolio
project as previous employment or a deployed enterprise product.

## Five-minute demonstration

1. **Architecture:** describe extraction → chunks → embeddings → retrieval →
   grounded generation → citation validation.
2. **Documents:** download the fictional handbook so the interviewer can see
   that page numbers and policies really exist. Explain that the data is synthetic.
3. **Index:** with a configured Gemini API key, click **Index sample handbook**.
   Explain the actual embedding API call and persistent local Chroma store.
4. **Ask:** “How many annual leave days do employees receive?” Open the cited
   source and compare it with PDF page 1.
5. **Abstention:** ask “What is the CEO's salary?” The assistant should not invent
   a number or a reference. If it returns an imperfect answer, discuss the
   limitation rather than hiding it.
6. **Lifecycle:** try indexing the same PDF again to demonstrate duplicate
   detection. Show a confirmed deletion if time allows.
7. **Tests:** show `python -m pytest -q` and explain that API calls are mocked in
   unit tests while Chroma persistence/retrieval are real.

Check the Gemini free-tier quota and model availability before the interview. If there is no API key or provider
access, show PDF extraction, the architecture, and the tests, and state plainly
that live generation is not configured. Never substitute a canned answer.

## Questions you should be ready to answer

**Why RAG instead of fine-tuning?**  
The facts live in changing documents. Retrieval lets the app fetch current
evidence and attach citations without changing model weights.

**What does an embedding do?**  
It maps text into numeric vectors useful for semantic comparison. The same
embedding model must be used for the indexed passages and the query.

**Why keep chunks within a page?**  
It makes page provenance unambiguous. The trade-off is losing context across
page boundaries; more sophisticated chunking can preserve multi-page spans.

**Why overlap?**  
To reduce lost context at chunk boundaries. Larger overlaps increase storage
and API usage and can produce redundant retrieved passages.

**Why ChromaDB?**  
It is an accessible local persistent vector store for a Python portfolio demo.
It is not a claim that local embedded storage is the right production
architecture for every company.

**Does a citation guarantee correctness?**  
No. This app validates source membership and verbatim supporting quotes.
It does not prove that the entire claim logically follows from the quote.
Important answers still need human checking and formal evaluation.

**How do you prevent cross-user access?**  
The current prototype uses server-generated per-Streamlit-session tokens and
owner filters on all operations. It deliberately has no account login.
Production would need authenticated identity, authorization, durable ownership,
rate limits, retention controls and auditability.

**How do you handle prompt injection?**  
Treat document text as untrusted data, keep it out of system instructions,
give the model no execution tools, require structured evidence, and validate
references/quotes. These mitigations reduce risk but are not a guarantee.

**Why mock provider calls in tests?**  
Unit tests should be reproducible, fast, cheap, and independent of network
availability. Live integration tests and grounded-answer evaluations are a
separate step, not something mocks can replace.

**What would you improve next?**  
An evaluation set measuring retrieval recall and answer faithfulness,
authenticated durable document ownership, OCR, token/section-aware chunking,
hybrid search/reranking, background ingestion and production-grade persistence.

## Before saying the project is yours

Read the core modules and explain each trade-off in your own words. Be candid
about using AI assistance to build it, and demonstrate your understanding by
changing a chunk setting, tracing one citation, or explaining a failing test.
