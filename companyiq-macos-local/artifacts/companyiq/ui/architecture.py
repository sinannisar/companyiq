"""Architecture page: truthful system explanation, configuration and limits."""

import streamlit as st

from ui.components import kv_table, page_header, pipeline, section
from ui.overview import PIPELINE
from ui.state import get_service


def render() -> None:
    config = get_service().configuration()
    page_header("Architecture", "How CompanyIQ works",
                "A retrieval-augmented generation pipeline built with Streamlit, page-aware PDF text extraction, "
                "Gemini models and a persistent Chroma vector store.")
    section("Pipeline")
    pipeline(PIPELINE)

    left, right = st.columns(2, gap="large")
    with left:
        section("Runtime configuration")
        with st.container(border=True):
            kv_table([
                ("API key present", "yes" if config["configured"] else "no"),
                ("Chat model", config["chat_model"]),
                ("Embedding model", config["embedding_model"]),
                ("Max upload", f"{config['max_upload_mb']} MB"),
                ("Max pages per PDF", str(config["max_pages"])),
                ("Max documents", str(config["max_documents"])),
                ("Default chunk size", f"{config['chunk_size']} chars"),
                ("Default overlap", f"{config['chunk_overlap']} chars"),
                ("Retrieved passages (top k)", str(config["top_k"])),
                ("Minimum similarity", f"{config['min_similarity']:.2f}"),
                ("Questions per session / UTC day", str(config["session_daily_question_limit"])),
                ("Questions across demo / UTC day", str(config["global_daily_question_limit"])),
                ("Embedding chunks per session / UTC day", str(config["session_daily_embedding_chunk_limit"])),
                ("Embedding chunks across demo / UTC day", str(config["global_daily_embedding_chunk_limit"])),
                ("Data removal after inactivity", f"{config['session_retention_days']} days"),
            ])
            st.caption(
                "Key presence only; credentials are not verified until a request is made. "
                "Daily limits are hard caps, not a promise of provider cost."
            )
    with right:
        section("Grounding and citations")
        with st.container(border=True):
            st.markdown(
                "- Questions are embedded and matched against your chunks by **cosine similarity**.\n"
                "- Passages below the minimum similarity are discarded; if nothing remains, the "
                "assistant says it cannot answer.\n"
                "- Recent questions help rewrite follow-ups; previous answers are **never** used as evidence.\n"
                "- Citation markers such as [S1] are kept only when the server confirms the source was retrieved.\n"
                "- Every claim also needs an exact supporting quote from that passage; invalid evidence rejects the answer.\n"
                "- Similarity is a retrieval score, not a confidence measure."
            )
        section("Sessions and privacy")
        with st.container(border=True):
            st.markdown(
                "- Each browser session gets a private random identifier. It is **not an account login**.\n"
                "- A new session starts empty. Metadata and embeddings persist on disk but cannot be "
                "recovered without the original session.\n"
                f"- The {config['provider_name']} key is read from app Secrets or the environment and never displayed."
                f"\n- Extracted text is sent to {config['provider_name']} for embeddings; retrieved excerpts are sent for answers. "
                "Only upload documents you are authorized to share with that provider."
                + ("\n- Gemini free-tier content may be used by Google to improve its products. "
                   "Keep this demo to the fictional handbook or other non-sensitive documents."
                   if config["provider"] == "gemini" else "")
            )
        section("Limitations")
        with st.container(border=True):
            st.markdown(
                "- Scanned PDFs without a text layer cannot be indexed (no OCR).\n"
                "- Tables and figures are read as plain text only.\n"
                "- Identical content cannot be indexed twice in one session."
                "\n- Citation checks validate references and quotes, not perfect logical entailment. Review important answers."
                "\n- Local ChromaDB and metadata storage are intended for a single-server portfolio demo, "
                "not a multi-tenant production deployment."
                "\n- Deleting a document removes it from the active index, not necessarily from provider retention or filesystem backups."
            )
