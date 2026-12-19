"""Overview page: real session statistics, activity, getting started."""

from html import escape

import streamlit as st

from ui.components import empty_state, fmt_time, metric_row, page_header, pipeline, section, setup_banner
from ui.state import get_service, owner, safe_call

PIPELINE = [
    ("Validate", "PDF type, size and page limits are checked before any processing."),
    ("Extract", "Text is read page by page so every passage keeps its original page number."),
    ("Chunk", "Pages are split into overlapping, page-aware chunks you can tune."),
    ("Embed & store", "The selected provider's embeddings are written to a persistent Chroma collection."),
    ("Retrieve & cite", "Relevant chunks ground each answer; citations are validated server-side."),
]


def render() -> None:
    service = get_service()
    config = service.configuration()
    page_header(
        "Overview",
        "Answers you can trace to the page",
        "CompanyIQ indexes your company PDFs and answers questions only from what they say, "
        "citing the exact file and page for every claim.",
    )
    if not config["configured"]:
        setup_banner(provider_name=config["provider_name"], key_name=config["api_key_name"])

    stats = safe_call(service.dashboard, owner())
    if stats is None:
        if st.button("Retry", icon=":material/refresh:"):
            st.rerun()
        return

    metric_row([
        ("Documents", stats["documents"], "ready in this session"),
        ("Pages", stats["pages"], "extracted and indexed"),
        ("Chunks", stats["chunks"], "searchable passages"),
        ("Questions", stats["questions"], "submitted"),
        ("Answered", stats["answered"], "grounded in sources"),
    ])

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section("Getting started")
        with st.container(border=True):
            done_docs = stats["documents"] > 0
            done_q = stats["questions"] > 0
            steps = [
                (config["configured"], f"Configure the {config['provider_name']} key",
                 f"Add {config['api_key_name']} in this app's Settings → Secrets."),
                (done_docs, "Index a document", "Upload a PDF or index the fictional sample handbook."),
                (done_q, "Ask a question", "Every answer cites the source file and page."),
            ]
            for ok, title, detail in steps:
                icon = ":material/check_circle:" if ok else ":material/radio_button_unchecked:"
                c1, c2 = st.columns([0.07, 0.93])
                c1.markdown(icon)
                c2.markdown(f"**{title}**  \n{detail}")
            b1, b2 = st.columns(2)
            if b1.button("Go to documents", icon=":material/description:", use_container_width=True):
                st.switch_page(st.session_state["ciq_pages"]["documents"])
            if b2.button(
                "Open assistant", icon=":material/forum:", type="primary", use_container_width=True,
                disabled=not done_docs,
                help=None if done_docs else "Index at least one document first.",
            ):
                st.switch_page(st.session_state["ciq_pages"]["assistant"])

    with right:
        section("Recent activity")
        activity = stats.get("recent_activity") or []
        if not activity:
            empty_state("No activity yet", "Uploads, indexing results and questions from this session appear here.")
        else:
            with st.container(border=True):
                rows = "".join(
                    f'<div class="ciq-act"><div class="ciq-act-k">{escape(str(a.get("kind", "")))}</div>'
                    f'<div><div class="ciq-act-t">{escape(str(a.get("title", "")))}</div>'
                    f'<div class="ciq-act-d">{escape(str(a.get("detail") or ""))} &middot; '
                    f'{escape(fmt_time(a.get("created_at", "")))}</div></div></div>'
                    for a in activity
                )
                st.markdown(rows, unsafe_allow_html=True)

    section("Ingestion pipeline")
    pipeline(PIPELINE)
