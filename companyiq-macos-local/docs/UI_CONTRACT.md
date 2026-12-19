# CompanyIQ Streamlit contract

This app is **Python / Streamlit**, not React. UI lives in
`artifacts/companyiq/app.py` and focused `artifacts/companyiq/ui/` modules.
Backend package is `companyiq` at workspace root. No HTTP API or React hooks.
Parent builds all `companyiq/` modules; designer builds all Streamlit UI modules.
Parent owns root launcher, configuration, documentation, tests, sample PDF.

## Service use

```python
from companyiq.config import Settings, CompanyIQError
from companyiq.service import CompanyIQService
settings = Settings.from_env()
service = CompanyIQService(settings)
```

The service can be cached with `@st.cache_resource`, but **owner IDs must not
be cached**. Generate `secrets.token_hex(32)` in each Streamlit session's
`st.session_state` once; pass it to every service call. Never take it from URL
parameters or a user-entered field. Do not expose it.
Session private, not an account login. A new browser session starts empty;
metadata and embeddings persist on disk but cannot be recovered without that
session. Display this plainly in a sidebar note and architecture page.

All service exceptions inherit `CompanyIQError` and have safe messages for
`st.error(str(exc))`. Do not render tracebacks or provider messages.

`service.configuration()` → dict:
`configured: bool, chat_model: str, embedding_model: str, max_upload_mb: int,
max_pages: int, max_documents: int, chunk_size: int, chunk_overlap: int,
top_k: int, min_similarity: float`.
This reports presence only, NOT that credentials have been verified.
Missing key: app still loads; uploads can be inspected/extracted, but indexing
and asking questions need a configured key. For default Gemini, explain setup
for `GEMINI_API_KEY`; never build a key input field. Gemini free-tier content may
be used to improve Google's products; use only synthetic/non-sensitive documents.

`service.list_documents(owner)` → list[dict], newest first:
`id: str, name: str, pages: int, chunks: int, size_bytes: int,
status: "ready"|"failed"|"processing", uploaded_at: ISO string,
error: str|None, indexed_model: str, chunk_size: int, chunk_overlap: int`.
Failed uploads do not block retry. Ready documents with the same content
are rejected for this session; another owner may index identical content.

`service.dashboard(owner)` → dict:
`documents: int` (ready docs), `pages: int`, `chunks: int`,
`questions: int` (all submitted nonempty questions), `answered: int`,
`recent_activity: list[dict]` (up to 8; fields `kind, title, detail, created_at`).
Empty session has genuine zeroes, never invented demo metrics.

`service.ingest(owner, filename, data: bytes, chunk_size=1200,
chunk_overlap=180, progress=None)` → document dict.
`progress` is optional callable `(fraction: float, message: str) -> None`.
PDF validation, page-aware chunking, provider embeddings, real Chroma storage.
No API key means explicit error. User may upload multiple PDFs via UI, processed
one by one. Never auto-ingest sample without user clicking.

`service.inspect_pdf(filename, data: bytes)` → dict:
`pages: int, text_pages: int, preview: str` (first 1500 chars).
Works without key and does not save/index the document. Label it "PDF preview",
not ready/indexed. Include this flow so uploads remain useful before config.

`service.delete_document(owner, document_id)` → None.
UI requires a confirmation; explain removes all indexed chunks. Also clear chat
history from Streamlit session state on deletion so deleted excerpts aren't shown.

`service.ask(owner, question: str, history=None, document_ids=None)` → dict:
`question: str, answer: str, supported: bool, sources: list[dict],
retrieved_count: int, model: str, elapsed_ms: int`.
`history` is list of `{"role":"user"|"assistant","content":str}`. Only recent
user questions are used for retrieval-query rewriting; answers never evidence.
`document_ids`: optional list of ready document IDs to restrict search (empty
list means no documents, None means all session documents).
Source dict: `id` e.g. S1, `chunk_id, document_id, filename, page, text,
similarity: float`. Similarity is cosine similarity, **not confidence**.
Answers contain `[S1]` etc only if server validated actual source membership.
Show cited sources with full filename, original 1-based PDF page, retrieved
excerpt. Use source expanders or clickable in-page anchors, no invented links.
Render all user/model text with ordinary `st.markdown` (unsafe HTML OFF).
Only static controlled UI HTML/CSS may use unsafe HTML.

`service.clear_questions(owner)` → None resets question/activity-question
history. UI "New conversation" can clear just local chat messages without
resetting dashboard total. Do not expose global/session-list admin tools.

## Demo PDF

`from companyiq.sample import sample_pdf`
`sample_pdf() -> bytes` generates 5-page numbered fictional employee handbook.
Download and "Index sample handbook" actions both functional.
Name: `CompanyIQ_Sample_Employee_Handbook.pdf`.
Clearly label it fictional. Never show its policy answers until it is indexed
and a real provider response is returned. It can be previewed without a key.

## Pages (via navigation or session state)

- Overview: real metrics / activity; getting started; ingestion pipeline.
- Documents: upload, configurable chunk size+overlap, progress, preview without
  a key, sample download/index, search, document details, confirmed deletion.
- AI assistant: actual question submission, optional document filter,
  conversation history, grounded answer and source excerpts, suggestion buttons.
- Architecture: truthful system explanation, pipeline, configuration and
  limitations. No fake integration statuses or user avatars/accounts.

User wants "polished, modern enterprise SaaS", "Clean white and dark navy
design with subtle blue accents", "Sidebar navigation", professional typography,
responsive. They specifically request custom design, so CSS is permitted.
