"""Reusable presentational pieces. Every dynamic value is html-escaped."""

from datetime import datetime
from html import escape

import streamlit as st


def page_header(eyebrow: str, title: str, lede: str) -> None:
    st.markdown(
        f'<div class="ciq-eyebrow">{escape(eyebrow)}</div>'
        f'<div class="ciq-title">{escape(title)}</div>'
        f'<div class="ciq-lede">{escape(lede)}</div>',
        unsafe_allow_html=True,
    )


def section(label: str) -> None:
    st.markdown(f'<div class="ciq-section">{escape(label)}</div>', unsafe_allow_html=True)


def metric_row(items: list[tuple[str, int | str, str]]) -> None:
    tiles = "".join(
        f'<div class="ciq-metric"><div class="ciq-metric-label">{escape(label)}</div>'
        f'<div class="ciq-metric-value">{escape(str(value))}</div>'
        f'<div class="ciq-metric-foot">{escape(foot)}</div></div>'
        for label, value, foot in items
    )
    st.markdown(f'<div class="ciq-metrics">{tiles}</div>', unsafe_allow_html=True)


def empty_state(title: str, detail: str) -> None:
    st.markdown(
        f'<div class="ciq-empty"><div class="ciq-empty-glyph"></div>'
        f'<div class="ciq-empty-t">{escape(title)}</div>'
        f'<div class="ciq-empty-d">{escape(detail)}</div></div>',
        unsafe_allow_html=True,
    )


def badge(kind: str, label: str | None = None) -> str:
    cls = kind if kind in {"ready", "failed", "processing", "preview", "fiction"} else "processing"
    return f'<span class="ciq-badge {cls}">{escape(label or kind.capitalize())}</span>'


def setup_banner(compact: bool = False, provider_name: str = "Gemini", key_name: str = "GEMINI_API_KEY") -> None:
    steps = (
        "<ol><li>Open this app's <b>Settings → Secrets</b> in Streamlit Community Cloud "
        "(or use an environment variable locally).</li>"
        f"<li>Add a secret named <code>{escape(key_name)}</code> from your AI provider's API console.</li>"
        "<li>Restart the app. The key is never shown in the interface.</li></ol>"
    )
    st.markdown(
        f'<div class="ciq-setup"><div class="ciq-setup-t">{escape(provider_name)} API key not configured</div>'
        "You can still preview PDFs and download the fictional sample handbook. "
        "Indexing documents and asking questions require an API key."
        + ("" if compact else steps)
        + ("<p>Free-tier API limits apply. Use only synthetic or non-sensitive documents; "
           "the provider may use free-tier content to improve its products.</p>"
           if provider_name == "Gemini" else "")
        + "</div>",
        unsafe_allow_html=True,
    )


def pipeline(steps: list[tuple[str, str]]) -> None:
    cells = "".join(
        f'<div class="ciq-step"><div class="ciq-step-n">{i:02d}</div>'
        f'<div class="ciq-step-t">{escape(t)}</div><div class="ciq-step-d">{escape(d)}</div></div>'
        for i, (t, d) in enumerate(steps, 1)
    )
    st.markdown(f'<div class="ciq-pipe">{cells}</div>', unsafe_allow_html=True)


def kv_table(rows: list[tuple[str, str]]) -> None:
    body = "".join(f'<div class="k">{escape(k)}</div><div class="v">{escape(v)}</div>' for k, v in rows)
    st.markdown(f'<div class="ciq-kv">{body}</div>', unsafe_allow_html=True)


def fmt_bytes(n: int) -> str:
    size = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def fmt_time(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return dt.strftime("%b %d, %H:%M")
    except (TypeError, ValueError):
        return str(iso or "")
