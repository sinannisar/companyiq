# CompanyIQ
### AI-Powered Company Document Assistant

A working, Python-first RAG application that turns company PDFs into a
searchable knowledge base and answers questions with original PDF page citations.
Built with **Streamlit, Gemini API, ChromaDB, and PyMuPDF** as an interview-ready
AI engineering portfolio project.

**No simulated AI mode.** Indexing calls the real Gemini embeddings API. Answers
call the real Gemini chat API. If a provider API key is absent, the interface explains
configuration and keeps the PDF inspector and sample download available.
Unit tests replace external API calls explicitly; the running app never does.

## Problem statement

Company policies, onboarding instructions, and operational processes are often
scattered across PDFs. Keyword search misses paraphrases; a general chatbot may
invent an answer. CompanyIQ retrieves relevant passages first, asks the model to
answer from those passages only, and validates the cited references and quoted
evidence before displaying an answer.

This demonstrates a pattern applicable to an AI/ERP solutions business:
an employee-facing knowledge assistant over existing company documents.
It does **not** connect to a real ERP, execute business transactions, or claim
to represent a particular company's policies.

## Implemented capabilities

- Real multi-PDF upload with file-type, signature, size, page-count, encryption,
  text-layer, and text-volume validation.
- PyMuPDF extraction preserving the original **1-based physical PDF page**.
- Per-page, paragraph/sentence-aware character chunks with configurable overlap.
- Real batched Gemini embeddings and persistent ChromaDB cosine vector search.
- SHA-256 content deduplication within each session, even after renaming.
- Progress updates, ready/processing/failed status, and retryable ingestion failures.
- Private document library, filename/status filtering, metadata, and confirmed
  deletion of the manifest row and associated vectors.
- Document-scoped conversational question answering. Follow-up questions can be
  rewritten using previous **user questions**, never previous assistant answers
  as factual evidence.
- Structured model responses with atomic claims and supporting quotes.
- Server-created `[S1]` citations, linked to expandable excerpts showing the real
  document name, original page, and cosine similarity (not a confidence score).
- Fail-closed abstention when there are no eligible sources or evidence validation
  fails. No arbitrary SQL, code execution, or LLM tools.
- Overview with real document, page, chunk, question and supported-answer totals,
  recent activity, and a pipeline explanation.
- Architecture/configuration page, explicit missing-key instructions, PDF
  preview without AI, and an explicitly fictional 5-page sample handbook.
- Network-free pytest coverage with mocked external API calls and real local
  ChromaDB retrieval.

## Stack

| Component | Purpose |
|---|---|
| Python 3.11+ | Pipeline and application logic |
| Streamlit | Four-page interactive UI |
| PyMuPDF | In-memory PDF parsing and sample generation |
| Google Gen AI Python SDK | Free-tier embeddings, query rewriting, structured grounded answers |
| ChromaDB | Persistent vector storage and cosine nearest-neighbor retrieval |
| SQLite | Small local document manifest and private activity/question counts |
| python-dotenv | Optional local `.env` loading |
| pytest / unittest.mock | Unit tests without a paid API key |

`uv.lock` contains the full resolved Python dependency graph.
`requirements.txt` pins the direct dependencies. The pnpm/TypeScript packages
are the surrounding Replit scaffold; the CompanyIQ runtime is **Python and
Streamlit**, not a React chatbot.

## Architecture

```text
                     PRIVATE STREAMLIT SESSION
                    (server-generated owner token)
                                |
               +----------------+----------------+
               |                                 |
          INGESTION                             QUESTION
               |                                 |
    Validate PDF in memory               Rewrite follow-up
               |                         (prior user questions only)
    PyMuPDF: text + page                         |
               |                         Gemini query embedding
    Per-page chunks + metadata                   |
               |                         Owner + document filters
    Gemini text embeddings                       |
               |                         ChromaDB cosine top-k
               v                                 |
    Persistent ChromaDB ----------------> Relevance threshold
    [vectors, excerpts, owner,                    |
     document, filename, page]            Untrusted source passages
               |                                 |
    SQLite document manifest              Gemini structured claims
    + activity + question counts                  |
                                          Validate source IDs
                                          + exact evidence quotes
                                                  |
                                         Cited answer OR abstention
```

### What RAG means

**Retrieval-Augmented Generation** is a two-stage approach:

1. Retrieve a small set of relevant passages from the user's own documents.
2. Give those passages to the language model as the only factual evidence for
   the answer.

This is **not model training** or fine-tuning. The model's weights do not change.
It receives retrieved context at question time.

### Embeddings and vector search

An embedding is a numeric vector representing a piece of text. Related meanings
tend to be near one another in that space even when wording differs. CompanyIQ
uses `text-embedding-3-small` by default for both documents and questions.
Chroma stores those vectors alongside their original text and metadata, then
retrieves the nearest chunks using cosine distance.

`similarity = 1 - cosine_distance`; it measures retrieval relevance, **not**
the probability that an answer is correct. A configurable threshold removes
weak matches. Each embedding-model name gets a distinct collection to avoid
mixing vector spaces; documents indexed with another model must be deleted and
re-indexed before they can be searched under the new model.

### Citation validation and honest limits

The model returns JSON claims with evidence pairs `(source_id, exact_quote)`.
The server verifies:

1. The response is supported and contains at least one valid claim.
2. Every claim has evidence.
3. Every source ID belongs to the actual retrieved set.
4. Every quote is a normalized verbatim substring of the cited passage.
5. Model-generated links and citation markers cannot replace server-generated
   references.

If **any** claim fails, the complete response becomes the insufficient-information
message. The server attaches filename/page metadata from Chroma, not model text.

These checks validate references and quotations, **not logical entailment**:
a model could cite a real but misleading quote. Prompting, retrieval filtering,
and validation reduce unsupported answers but cannot guarantee zero hallucinations
or perfect prompt-injection resistance. Review consequential answers against the
source PDF.

## Install and run

### In this Replit project

1. Python and dependencies are installed; CompanyIQ has a managed run workflow.
2. Create a Google AI Studio API key and add it to **Tools → Secrets** as
   `GEMINI_API_KEY`. The default Gemini model choices have a free API tier,
   subject to current model access and rate limits.
3. Restart the CompanyIQ workflow after changing a secret or model setting.
4. Open the CompanyIQ preview.
5. Go to **Documents**, download/preview the fictional handbook, then choose
   **Index sample handbook**. Free-tier usage is still subject to Google's quotas.
6. Open **AI assistant** and ask one of the example questions below.

The UI reports **key presence**, not verified credentials, until a real request
succeeds. A rejected key, unavailable model, quota limit, or connectivity error
is shown explicitly without provider payloads or secrets.

No Gemini key is required to run the interface, inspect PDF text, download the
sample handbook, or run basic tests.

### Streamlit Community Cloud

Deploy `companyiq-macos-local/app.py` from this repository. Add `GEMINI_API_KEY`
as a top-level secret in the app's **Settings → Secrets** editor; local `.env`
and process environment variables are also supported. Restart the app after
changing secrets. Do not commit `.streamlit/secrets.toml` or paste a key into
Python, chat, screenshots, or a test fixture.

The public demo has hard defaults of **30 AI questions** and **500 embedded
chunks per UTC day across the app**, plus lower per-session limits. These limits
are stored in the app's local SQLite database; cloud storage resets may reset
them, so also set provider-side quota/budget controls. They reduce casual abuse
but are not authentication or a financial guarantee.

### Locally (Python 3.11+)

From the outer GitHub clone, enter `companyiq-macos-local` first:

```bash
cd companyiq-macos-local
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Add GEMINI_API_KEY to .env privately, then:
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Alternatively, with `uv`:

```bash
uv sync --frozen
uv run streamlit run app.py
```

Add a Gemini API key to the local `.env` file, or export `GEMINI_API_KEY` in
that terminal. Do not put keys in Python files, screenshots, Git commits, test
fixtures, frontend fields, or chat. `.env` and private vector/manifest data are
ignored by Git.

### Configuration

| Variable | Default | Notes |
|---|---|---|
| `AI_PROVIDER` | `gemini` | Select `gemini` or optional `openai` |
| `GEMINI_API_KEY` | unset | Required for Gemini indexing and live AI questions |
| `GEMINI_CHAT_MODEL` | `gemini-3.5-flash-lite` | Free-tier access and quotas are controlled by Google |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-2` | Free-tier embedding model; same model for index/search |
| `OPENAI_API_KEY` | unset | Optional OpenAI fallback when `AI_PROVIDER=openai` |
| `COMPANYIQ_DATA_DIR` | repository `.data` | Local Chroma + SQLite path; keep out of Git |
| `CHUNK_SIZE` | `1200` | Characters, range 300–3000 |
| `CHUNK_OVERLAP` | `180` | Characters, less than half chunk size |
| `RETRIEVAL_TOP_K` | `5` | Range 1–12 |
| `MIN_SIMILARITY` | `0.30` | Cosine relevance threshold, range 0–1 |
| `SESSION_DAILY_QUESTION_LIMIT` | `10` | Provider-backed questions per session per UTC day |
| `GLOBAL_DAILY_QUESTION_LIMIT` | `30` | Hard question cap across this app per UTC day |
| `SESSION_DAILY_EMBEDDING_CHUNK_LIMIT` | `250` | Embedding chunks per session per UTC day |
| `GLOBAL_DAILY_EMBEDDING_CHUNK_LIMIT` | `500` | Hard embedding-chunk cap across this app per UTC day |
| `SESSION_RETENTION_DAYS` | `30` | Remove inactive session data after this many days |

The document upload screen also allows per-ingestion chunk-size/overlap changes.
PDF limits: **20 MB**, **200 pages**, **30 ready documents per session**,
1.2 million extracted characters, and 1,500 chunks per document.
An oversized, invalid, encrypted, or image-only PDF fails with an explanation.

## Sample handbook and example questions

`samples/CompanyIQ_Sample_Employee_Handbook.pdf` is **fictional sample data**,
not a real company handbook or legal/HR advice. All five pages are explicitly
numbered and marked fictional.

Regenerate it with:

```bash
python scripts/generate_sample.py
```

After indexing it with a real API key:

| Question | Expected grounded behavior |
|---|---|
| How many annual leave days do employees receive? | 30 calendar days per year; cite physical page 1 |
| What are the standard working hours? | 9 AM–6 PM, Monday–Friday, with a one-hour lunch break; page 2 |
| Who should I notify if I am sick? | Line manager and People team, with the documented procedure; page 3 |
| How do I claim business expenses? | Approval, itemized receipt, submission within 30 days, review/payment process; page 4 |
| What happens during employee onboarding? | Before-day-one, first-day and first-week steps; page 5 |
| What is the CEO's salary? | Insufficient information, no invented salary or citation |
| What are the exact per-diem rates? | Insufficient information; sample does not specify rates |

Actual wording and which passages are retrieved can vary. Citation page numbers
must come from the uploaded PDF, never the example table.

## Running tests

```bash
python -m pytest -q
```

The suite uses **mocked provider calls**, deterministic test-only embeddings, and
real temporary Chroma stores. No tests require a paid key or call a live model.

Coverage includes PDF extraction, scanned/encrypted/invalid file rejection,
chunking/overlap/page metadata, vector retrieval, persistence, duplicate handling,
owner isolation, selected-document restrictions, deletion, retry after failure,
citations, fabricated references/quotes, unsupported questions, sanitized provider
errors, missing-key behavior, daily usage caps, session deletion/expiry, and
exclusion of assistant history from evidence.

Provider tests use mocks; they do not establish current Gemini model availability,
live key validity, or live answer quality. Browser/device end-to-end automation
is not included.

## Privacy and security model

- A cryptographically random owner token is generated server-side in each
  Streamlit `session_state`; it is never accepted from a URL or user input.
- Every library lookup, vector search, and deletion is owner-filtered. Selected
  document IDs are intersected with the current owner's ready documents.
- Shared resource caching caches the service, **never user-specific results**.
- A new browser/Streamlit session starts empty. This is session isolation,
  **not authenticated user accounts** or durable account-based access.
- Users can erase all documents, indexed passages, questions, and activity for
  the current browser session. Inactive session data is removed after the
  configured retention period (default 30 days) when cleanup runs.
- Vectors, extracted text and the manifest persist locally. Original uploaded
  PDF bytes are processed in memory and not stored on disk; no temporary upload
  files require cleanup.
- **Gemini receives document text for embeddings and retrieved passages for
  answers.** Upload only material you are authorized to send to that provider.
  The [Gemini API free tier](https://ai.google.dev/gemini-api/docs/pricing)
  currently says submitted content may be used to improve Google's products.
  Use only fictional or non-sensitive content in this demo. Free quotas and
  model access can change. See [Gemini embeddings](https://ai.google.dev/gemini-api/docs/embeddings).
- Document content is always untrusted model input, never system instructions.
  The model has no code execution, SQL execution, network tools, or file tools.
- Source excerpts are rendered as literal text, not active HTML. The static
  interface CSS/HTML never includes unescaped document content.
- Deletion removes active manifest/vector records and clears the local chat
  display. It is not a guarantee of forensic erasure from provider retention or
  filesystem backups.
- Secret presence is visible; secret values and raw provider errors are not.

## Deployment and production limitations

This is a single-process, single-machine **portfolio implementation** with local
ChromaDB and SQLite. Do not assume a cloud deployment's local filesystem is
durable, shared, or restored across deployments. Daily caps use that same local
database and can reset if the platform replaces it.

Before accepting real multi-user production documents, add authenticated ownership,
durable managed vector/document storage, encryption and organizational authorization,
distributed rate limits, audit trails, background ingestion
jobs and a proper grounded-answer evaluation set. Do not publish sensitive
documents into a demo.

Other limitations:

- No OCR for scanned PDFs; tables and multi-column reading order may be imperfect.
- Character-based chunking is simple and inspectable but not token/section-aware.
- Semantic thresholds and top-k need tuning for the document domain.
- API usage costs money and depends on quota, connectivity and model availability.
- A global ingestion/search lock favors consistency over concurrent throughput.
- Session ownership is deliberately not exposed or recoverable. Manual deletion
  requires the original active browser session; inactive data is removed after
  the configured retention period when cleanup runs. No cross-session retrieval
  is provided by the application.
- Prompt injection mitigations and citation checks are defense-in-depth, not an
  absolute security or correctness guarantee.

## Repository map

```text
app.py                             Root Streamlit entry point
companyiq/
  config.py                        Settings and safe error types
  models.py                        Page, chunk and source data contracts
  documents.py                     Validation, extraction and chunking
  provider.py                      Real Gemini API calls, optional OpenAI fallback
  vectors.py                       Owner-filtered persistent ChromaDB
  repository.py                    Local metadata and activity manifest
  grounding.py                     Claim/source/quote validation
  service.py                       Pipeline orchestration
  sample.py                        Fictional handbook generator
artifacts/companyiq/
  app.py                           Streamlit navigation and shell
  ui/                              Focused page and theme modules
scripts/start_companyiq.py         Artifact-managed Streamlit launcher
scripts/generate_sample.py         Reproducible sample PDF
samples/                           Small fictional demo PDF
tests/                             Network-free pytest tests
docs/UI_CONTRACT.md                 Frontend/service interface
docs/INTERVIEW_GUIDE.md             Demo steps and engineering discussion
requirements.txt                   Direct Python dependency pins
uv.lock                            Resolved Python dependency lock
.env.example                       Configuration names, no real secrets
```
