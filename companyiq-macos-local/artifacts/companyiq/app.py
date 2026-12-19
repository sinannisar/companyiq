"""CompanyIQ Streamlit entry point."""

import streamlit as st

st.set_page_config(page_title="CompanyIQ", page_icon=":material/plagiarism:", layout="wide")

from companyiq.config import CompanyIQError  # noqa: E402
from ui import architecture, assistant, documents, overview  # noqa: E402
from ui.state import get_service, owner  # noqa: E402
from ui.theme import apply_theme  # noqa: E402

apply_theme()
session_owner = owner()

try:
    service = get_service()
    service.touch_session(session_owner)
    configured = service.configuration()["configured"]
except CompanyIQError as exc:
    st.error(str(exc), icon=":material/error:")
    st.stop()
except Exception:
    st.error("CompanyIQ could not initialize local storage. Check storage availability and restart the app.", icon=":material/error:")
    st.stop()

pages = {
    "overview": st.Page(overview.render, title="Overview", icon=":material/space_dashboard:", url_path="overview", default=True),
    "documents": st.Page(documents.render, title="Documents", icon=":material/description:", url_path="documents"),
    "assistant": st.Page(assistant.render, title="AI assistant", icon=":material/forum:", url_path="assistant"),
    "architecture": st.Page(architecture.render, title="Architecture", icon=":material/account_tree:", url_path="architecture"),
}
st.session_state["ciq_pages"] = pages

with st.sidebar:
    st.markdown(
        '<div class="ciq-brand"><div class="ciq-mark">IQ</div><div>'
        '<div class="ciq-brand-name">CompanyIQ</div>'
        '<div class="ciq-brand-sub">Document research</div></div></div>',
        unsafe_allow_html=True,
    )

nav = st.navigation(list(pages.values()), position="hidden")

with st.sidebar:
    for page in pages.values():
        st.page_link(page, label=page.title, icon=page.icon, use_container_width=True)
    status = (
        f'<span class="ciq-dot on"></span><b>{service.configuration()["provider_name"]} API key present</b>'
        if configured else
        f'<span class="ciq-dot off"></span><b>{service.configuration()["provider_name"]} API key not configured</b><br>Preview and sample download still work.'
    )
    st.markdown(f'<div class="ciq-side-note">{status}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="ciq-side-note"><b>Private session, not an account.</b> '
        f"Documents are isolated to this browser session. Erase them from Documents, "
        f"or they are automatically removed after {service.settings.session_retention_days} days of inactivity.</div>",
        unsafe_allow_html=True,
    )

nav.run()
