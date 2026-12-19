"""Documents page: upload, preview, index, sample handbook, library, deletion."""

from html import escape

import streamlit as st

from companyiq.sample import sample_pdf
from ui.components import badge, empty_state, fmt_bytes, fmt_time, page_header, section, setup_banner
from ui.state import clear_messages, get_service, owner, safe_call

SAMPLE_NAME = "CompanyIQ_Sample_Employee_Handbook.pdf"


@st.dialog("Delete document")
def _confirm_delete(doc: dict) -> None:
    st.markdown("This permanently removes the document and **all of its indexed chunks**. "
                "Your current conversation will also be cleared so deleted excerpts are no longer shown.")
    st.markdown(f"**File:** {doc['name']}")
    c1, c2 = st.columns(2)
    if c1.button("Cancel", use_container_width=True):
        st.rerun()
    if c2.button("Delete permanently", type="primary", icon=":material/delete:", use_container_width=True):
        if safe_call(_delete, doc["id"]):
            clear_messages()
            st.session_state["ciq_flash"] = f"Deleted {doc['name']}."
            st.rerun()


def _delete(document_id: str) -> bool:
    get_service().delete_document(owner(), document_id)
    return True


def _delete_session_data() -> bool:
    get_service().delete_session(owner())
    return True


@st.dialog("Delete all session data")
def _confirm_delete_session() -> None:
    st.warning(
        "This permanently deletes every document, indexed passage, question, and activity "
        "record from this browser session. It cannot be undone."
    )
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", use_container_width=True):
        st.rerun()
    if confirm.button("Delete all session data", type="primary", icon=":material/delete:", use_container_width=True):
        if safe_call(_delete_session_data):
            clear_messages()
            st.session_state["ciq_uploader"] = st.session_state.get("ciq_uploader", 0) + 1
            st.session_state.pop("ciq_sample_preview", None)
            st.session_state["ciq_flash"] = "All data for this session was deleted."
            st.rerun()


def _show_preview(name: str, info: dict) -> None:
    with st.container(border=True):
        st.markdown(badge("preview", "PDF preview - not indexed"), unsafe_allow_html=True)
        st.markdown(f"**{name}**")
        st.caption(f"{info['pages']} pages, {info['text_pages']} with extractable text")
        if info.get("preview"):
            st.text(info["preview"])
        else:
            st.caption("No extractable text was found. Scanned PDFs need OCR before they can be indexed.")


def _ingest(files: list[tuple[str, bytes]], size: int, overlap: int) -> None:
    service = get_service()
    ok = 0
    for i, (name, data) in enumerate(files, 1):
        st.caption(f"Processing file {i} of {len(files)}")
        bar = st.progress(0.0, text="Starting")

        def progress(fraction: float, message: str, _bar=bar) -> None:
            _bar.progress(min(max(float(fraction), 0.0), 1.0), text=message)

        doc = safe_call(service.ingest, owner(), name, data, chunk_size=size, chunk_overlap=overlap, progress=progress)
        if doc:
            bar.progress(1.0, text="Complete")
            if doc.get("status") == "ready":
                ok += 1
                st.success(f"Indexed {doc['name']}: {doc['pages']} pages, {doc['chunks']} chunks.", icon=":material/check_circle:")
            else:
                st.error(doc.get("error") or "Indexing failed.", icon=":material/error:")
    if ok:
        st.session_state["ciq_uploader"] = st.session_state.get("ciq_uploader", 0) + 1


def _upload_panel(config: dict) -> None:
    configured = config["configured"]
    section("Add documents")
    with st.container(border=True):
        files = st.file_uploader(
            "Upload PDFs", type=["pdf"], accept_multiple_files=True,
            key=f"uploader_{st.session_state.get('ciq_uploader', 0)}",
            help="Files are processed one at a time.",
        )
        with st.expander("Chunking settings", icon=":material/tune:"):
            size = st.slider("Chunk size (characters)", 300, 3000, config["chunk_size"], 1)
            overlap = st.slider("Chunk overlap (characters)", 0, size // 2 - 1,
                                min(config["chunk_overlap"], size // 2 - 1), 1,
                                help="Must be less than half the chunk size.")
        c1, c2 = st.columns(2)
        preview = c1.button("Preview PDF", icon=":material/visibility:", use_container_width=True, disabled=not files)
        index = c2.button("Index documents", icon=":material/upload:", type="primary", use_container_width=True,
                          disabled=not files or not configured,
                          help=None if configured else f"Requires {config['api_key_name']} in app Settings → Secrets.")
        if preview and files:
            for f in files:
                info = safe_call(get_service().inspect_pdf, f.name, f.getvalue())
                if info:
                    _show_preview(f.name, info)
        if index and files:
            _ingest([(f.name, f.getvalue()) for f in files], size, overlap)


def _sample_panel(configured: bool) -> None:
    section("Sample handbook")
    with st.container(border=True):
        st.markdown(badge("fiction", "Fictional content"), unsafe_allow_html=True)
        st.markdown("**Employee handbook, 5 pages**")
        st.caption("A generated, entirely fictional handbook for trying CompanyIQ. "
                   "It is only indexed when you choose to index it.")
        data = sample_pdf()
        st.download_button("Download PDF", data, file_name=SAMPLE_NAME, mime="application/pdf",
                           icon=":material/download:", use_container_width=True)
        if st.button("Preview sample", icon=":material/visibility:", use_container_width=True):
            info = safe_call(get_service().inspect_pdf, SAMPLE_NAME, data)
            if info:
                st.session_state["ciq_sample_preview"] = info
        if st.button("Index sample handbook", icon=":material/library_add:", type="primary",
                     use_container_width=True, disabled=not configured,
                     help=None if configured else f"Requires {get_service().configuration()['api_key_name']} in app Settings → Secrets."):
            config = get_service().configuration()
            _ingest([(SAMPLE_NAME, data)], config["chunk_size"], config["chunk_overlap"])
    if st.session_state.get("ciq_sample_preview"):
        _show_preview(SAMPLE_NAME, st.session_state["ciq_sample_preview"])


def _library(docs: list[dict]) -> None:
    section("Library")
    c1, c2 = st.columns([2, 1])
    query = c1.text_input("Search documents", placeholder="Filter by filename", label_visibility="collapsed")
    status = c2.selectbox("Status", ["All statuses", "ready", "failed", "processing"], label_visibility="collapsed")
    shown = [
        d for d in docs
        if query.lower() in d["name"].lower() and (status == "All statuses" or d["status"] == status)
    ]
    if not docs:
        empty_state("No documents in this session", "Upload a PDF or index the sample handbook to build your library.")
        return
    if not shown:
        empty_state("No matches", "No documents match this search and status filter.")
        return
    for d in shown:
        with st.container(border=True):
            a, b = st.columns([5, 1], vertical_alignment="center")
            a.markdown(
                f'<div class="ciq-doc-name">{escape(d["name"])}</div>'
                f'<div class="ciq-doc-meta">{badge(d["status"])} &nbsp;{d["pages"]} pages &middot; '
                f'{d["chunks"]} chunks &middot; {escape(fmt_bytes(d["size_bytes"]))} &middot; '
                f'{escape(fmt_time(d["uploaded_at"]))}</div>',
                unsafe_allow_html=True,
            )
            if b.button("Delete", key=f"del_{d['id']}", icon=":material/delete:", use_container_width=True):
                _confirm_delete(d)
            if d.get("error"):
                st.error(d["error"], icon=":material/error:")
            with st.expander("Details"):
                st.markdown(
                    f"- **Embedding model:** {d.get('indexed_model') or 'n/a'}\n"
                    f"- **Chunk size / overlap:** {d['chunk_size']} / {d['chunk_overlap']} characters\n"
                    f"- **Size:** {fmt_bytes(d['size_bytes'])}\n"
                    f"- **Uploaded:** {fmt_time(d['uploaded_at'])}"
                )


def render() -> None:
    service = get_service()
    config = service.configuration()
    page_header(
        "Documents",
        "Document library",
        f"Upload PDFs up to {config['max_upload_mb']} MB and {config['max_pages']} pages, "
        f"with up to {config['max_documents']} documents per session.",
    )
    if flash := st.session_state.pop("ciq_flash", None):
        st.toast(flash, icon=":material/check_circle:")
    if not config["configured"]:
        setup_banner(provider_name=config["provider_name"], key_name=config["api_key_name"])

    left, right = st.columns([1.6, 1], gap="large")
    with left:
        _upload_panel(config)
    with right:
        _sample_panel(config["configured"])

    docs = safe_call(service.list_documents, owner())
    if docs is None:
        if st.button("Retry loading library", icon=":material/refresh:"):
            st.rerun()
        return
    _library(docs)

    with st.expander("Privacy and session data", icon=":material/lock:"):
        st.caption(
            f"This browser session is not an account. Its stored data is automatically "
            f"removed after {service.settings.session_retention_days} days of inactivity."
        )
        if st.button("Delete all session data", icon=":material/delete:", key="delete_session_data"):
            _confirm_delete_session()
