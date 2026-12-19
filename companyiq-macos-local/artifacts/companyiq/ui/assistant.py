"""AI assistant: grounded conversation with validated source citations."""

import streamlit as st

from ui.components import empty_state, page_header, setup_banner
from ui.state import clear_messages, get_service, messages, owner, safe_call

SUGGESTIONS = [
    "Summarize the key points of these documents.",
    "What policies or rules are described?",
    "What deadlines or time periods are mentioned?",
]


def _reset(service) -> bool:
    service.clear_questions(owner())
    return True


def _render_sources(sources: list[dict], message_index: int) -> None:
    for source_index, s in enumerate(sources):
        # Anchors contain only server-owned integers, never user or model text.
        st.markdown(f'<span id="evidence-{message_index}-{source_index}"></span>', unsafe_allow_html=True)
        label = f"[{s['id']}] {s['filename']} - page {s['page']}"
        with st.expander(label, icon=":material/description:"):
            st.caption(f"Cosine similarity {s['similarity']:.3f} (retrieval relevance, not confidence)")
            st.text(s["text"])


def _render_message(msg: dict, message_index: int) -> None:
    role = msg["role"]
    with st.chat_message(role, avatar=":material/person:" if role == "user" else ":material/auto_stories:"):
        content = msg["content"]
        if role == "assistant":
            for source_index, source in enumerate(msg.get("sources", [])):
                marker = f"[{source['id']}]"
                content = content.replace(marker, f"{marker}(#evidence-{message_index}-{source_index})")
        st.markdown(content)
        if role == "assistant":
            if not msg.get("supported", True):
                st.caption("The selected passages did not support a reliably cited answer.")
            if msg.get("sources"):
                _render_sources(msg["sources"], message_index)
            st.caption(f"{msg.get('model', '')} · {msg.get('retrieved_count', 0)} passages retrieved · "
                       f"{msg.get('elapsed_ms', 0)} ms")


def _ask(question: str, document_ids) -> None:
    history = [{"role": m["role"], "content": m["content"]} for m in messages()][-8:]
    messages().append({"role": "user", "content": question})
    with st.spinner("Searching documents and drafting a grounded answer"):
        result = safe_call(get_service().ask, owner(), question, history=history, document_ids=document_ids)
    if result is None:
        messages().pop()
        return
    messages().append({
        "role": "assistant", "content": result["answer"], "supported": result["supported"],
        "sources": result["sources"], "retrieved_count": result["retrieved_count"],
        "model": result["model"], "elapsed_ms": result["elapsed_ms"],
    })
    st.rerun()


def render() -> None:
    service = get_service()
    config = service.configuration()
    page_header("AI assistant", "Ask your documents",
                "Answers are drawn only from your indexed PDFs. Each citation opens the exact excerpt and page.")
    if not config["configured"]:
        setup_banner(provider_name=config["provider_name"], key_name=config["api_key_name"])
        empty_state("Assistant unavailable", f"Configure {config['api_key_name']} to index documents and ask questions.")
        return

    docs = safe_call(service.list_documents, owner())
    if docs is None:
        if st.button("Retry", icon=":material/refresh:"):
            st.rerun()
        return
    ready = [
        d for d in docs
        if d["status"] == "ready" and d["indexed_model"] == config["embedding_model"]
    ]
    if any(d["status"] == "ready" and d["indexed_model"] != config["embedding_model"] for d in docs):
        st.warning("Some documents use a different embedding model. Delete and re-index them to include them in this search.")
    if not ready:
        empty_state("No indexed documents yet", "Index a PDF or the fictional sample handbook to start asking questions.")
        if st.button("Go to documents", icon=":material/description:", type="primary"):
            st.switch_page(st.session_state["ciq_pages"]["documents"])
        return

    c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="bottom")
    names = {d["id"]: d["name"] for d in ready}
    chosen = c1.multiselect("Restrict to documents", list(names), format_func=names.get,
                            placeholder="All documents in this session")
    document_ids = chosen or None
    if c2.button("New conversation", icon=":material/add_comment:", use_container_width=True,
                 help="Clears messages on screen. Question totals are kept."):
        clear_messages()
        st.rerun()
    if c3.button("Reset history", icon=":material/restart_alt:", use_container_width=True,
                 help="Clears messages and this session's question history and totals."):
        if safe_call(_reset, service):
            clear_messages()
            st.rerun()

    pending = None
    if not messages():
        st.caption("Try a starting question")
        cols = st.columns(len(SUGGESTIONS))
        for col, text in zip(cols, SUGGESTIONS):
            if col.button(text, use_container_width=True):
                pending = text
    for message_index, msg in enumerate(messages()):
        _render_message(msg, message_index)

    typed = st.chat_input("Ask a question about your documents")
    question = (typed or pending or "").strip()
    if question:
        _ask(question, document_ids)
