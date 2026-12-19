"""Static, controlled design system CSS. No dynamic content is ever injected here."""

import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

:root {
  --navy-950: #07142B;
  --navy-900: #0B1D3D;
  --navy-800: #13294F;
  --navy-600: #2B4675;
  --ink: #0E1A30;
  --ink-soft: #4A5876;
  --ink-faint: #7C88A1;
  --paper: #F6F8FC;
  --card: #FDFEFF;
  --line: #E2E8F2;
  --line-strong: #CBD5E6;
  --signal: #2563EB;
  --signal-soft: #E8EFFE;
  --signal-ink: #1D4ED8;
  --ok: #0F7A5C;
  --ok-soft: #E3F4EE;
  --warn: #A15C07;
  --warn-soft: #FDF2E1;
  --bad: #B42335;
  --bad-soft: #FBE9EC;
}

html, body, .stMarkdown, button, input, textarea, select {
  font-family: 'IBM Plex Sans', system-ui, sans-serif;
}
code, pre, .ciq-mono { font-family: 'IBM Plex Mono', ui-monospace, monospace !important; }

.stApp { background: var(--paper); color: var(--ink); }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1240px; }
header[data-testid="stHeader"] { background: transparent; }

/* Page entrance */
.block-container > div { animation: ciqIn .38s cubic-bezier(.2,.7,.2,1) both; }
@keyframes ciqIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

h1, h2, h3 { color: var(--ink); letter-spacing: -0.015em; }

/* Sidebar */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, var(--navy-900) 0%, var(--navy-950) 100%);
  border-right: 1px solid #0A1834;
}
section[data-testid="stSidebar"] * { color: #C9D4EA; }
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"],
section[data-testid="stSidebar"] [data-testid="stPageLink"] a {
  border-radius: 8px; margin: 1px 0; transition: background .15s ease, transform .15s ease;
}
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {
  background: rgba(120,160,255,.10); transform: translateX(2px);
}
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"][aria-current="page"] {
  background: rgba(37,99,235,.22); box-shadow: inset 3px 0 0 #5B8CFF;
}
section[data-testid="stSidebar"] a[aria-current="page"] span { color: #FFFFFF !important; font-weight: 600; }
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
  background: rgba(120,160,255,.10);
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
  background: rgba(37,99,235,.22); box-shadow: inset 3px 0 0 #5B8CFF;
}

.ciq-brand { display:flex; align-items:center; gap:.65rem; padding:.2rem 0 1rem; }
.ciq-mark {
  width:34px; height:34px; border-radius:9px; display:grid; place-items:center;
  background: linear-gradient(135deg,#3B7BFF,#1E3F8A); color:#fff !important;
  font-weight:700; font-size:.95rem; letter-spacing:-.03em;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,.18);
}
.ciq-brand-name { color:#fff !important; font-weight:700; font-size:1.08rem; letter-spacing:-.01em; line-height:1.1; }
.ciq-brand-sub { color:#8FA2C8 !important; font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; }
.ciq-side-note {
  margin-top:.8rem; padding:.75rem .85rem; border-radius:10px;
  background: rgba(255,255,255,.04); border:1px solid rgba(143,162,200,.18);
  font-size:.78rem; line-height:1.45; color:#AEBBD6 !important;
}
.ciq-side-note b { color:#E4EAF7 !important; }
.ciq-dot { display:inline-block; width:7px; height:7px; border-radius:50%; margin-right:.4rem; vertical-align:middle; }
.ciq-dot.on { background:#34D399; } .ciq-dot.off { background:#F59E0B; }

/* Page header */
.ciq-eyebrow { font-size:.72rem; font-weight:600; letter-spacing:.14em; text-transform:uppercase; color:var(--signal); margin-bottom:.35rem; }
.ciq-title { font-size:2rem; font-weight:700; letter-spacing:-.025em; color:var(--ink); margin:0 0 .35rem; line-height:1.15; }
.ciq-lede { color:var(--ink-soft); font-size:1rem; max-width:720px; margin-bottom:1.4rem; line-height:1.55; }

/* Metric tiles */
.ciq-metrics { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:.75rem; margin-bottom:1.4rem; }
@media (max-width: 900px) { .ciq-metrics { grid-template-columns: repeat(2, minmax(0,1fr)); } }
.ciq-metric {
  background:var(--card); border:1px solid var(--line); border-radius:12px; padding:.95rem 1rem;
  transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
.ciq-metric:hover { transform: translateY(-2px); border-color: var(--line-strong); box-shadow: 0 8px 22px -14px rgba(11,29,61,.35); }
.ciq-metric-label { font-size:.72rem; color:var(--ink-faint); text-transform:uppercase; letter-spacing:.09em; font-weight:600; }
.ciq-metric-value { font-size:1.75rem; font-weight:700; color:var(--navy-900); letter-spacing:-.03em; margin-top:.2rem; font-variant-numeric: tabular-nums; }
.ciq-metric-foot { font-size:.75rem; color:var(--ink-faint); }

/* Cards / panels */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--card); border-color: var(--line) !important; border-radius: 12px !important;
  transition: border-color .18s ease, box-shadow .18s ease;
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover { border-color: var(--line-strong) !important; box-shadow: 0 6px 18px -14px rgba(11,29,61,.3); }

.ciq-section { font-size:.78rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-faint); margin:.4rem 0 .6rem; }

/* Pipeline */
.ciq-pipe { display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap:0; border:1px solid var(--line); border-radius:12px; overflow:hidden; background:var(--card); margin-bottom:1.2rem; }
@media (max-width: 900px) { .ciq-pipe { grid-template-columns: 1fr; } }
.ciq-step { padding:.95rem 1rem; border-right:1px solid var(--line); position:relative; transition: background .18s ease; }
.ciq-step:last-child { border-right:none; }
.ciq-step:hover { background: var(--signal-soft); }
.ciq-step-n { font-family:'IBM Plex Mono',monospace; font-size:.72rem; color:var(--signal); font-weight:500; }
.ciq-step-t { font-weight:600; color:var(--ink); margin:.2rem 0 .15rem; font-size:.95rem; }
.ciq-step-d { font-size:.8rem; color:var(--ink-soft); line-height:1.45; }

/* Badges */
.ciq-badge { display:inline-block; padding:.12rem .5rem; border-radius:999px; font-size:.72rem; font-weight:600; letter-spacing:.02em; }
.ciq-badge.ready { background:var(--ok-soft); color:var(--ok); }
.ciq-badge.failed { background:var(--bad-soft); color:var(--bad); }
.ciq-badge.processing { background:var(--warn-soft); color:var(--warn); }
.ciq-badge.preview { background:var(--signal-soft); color:var(--signal-ink); }
.ciq-badge.fiction { background:#EEF0F5; color:var(--ink-soft); }

.ciq-doc-name { font-weight:600; color:var(--ink); font-size:.98rem; word-break:break-word; }
.ciq-doc-meta { font-size:.8rem; color:var(--ink-faint); font-family:'IBM Plex Mono',monospace; }

/* Setup banner */
.ciq-setup {
  border:1px solid #F3D9B1; background: linear-gradient(180deg,#FFFBF4,#FDF5E8);
  border-radius:12px; padding:1rem 1.15rem; margin-bottom:1.2rem; color:#5B3A06;
}
.ciq-setup-t { font-weight:700; margin-bottom:.25rem; color:#6B4307; }
.ciq-setup ol { margin:.4rem 0 0 1.1rem; padding:0; font-size:.88rem; line-height:1.6; }
.ciq-setup code { background:#fff; border:1px solid #F0DDBF; border-radius:5px; padding:.05rem .35rem; font-size:.8rem; color:#6B4307; }

/* Empty states */
.ciq-empty { text-align:center; padding:2.2rem 1rem; border:1px dashed var(--line-strong); border-radius:12px; background:
  repeating-linear-gradient(135deg, transparent 0 14px, rgba(37,99,235,.025) 14px 15px), var(--card); }
.ciq-empty-glyph { width:44px; height:52px; margin:0 auto .8rem; border:2px solid var(--line-strong); border-radius:4px 12px 4px 4px; position:relative; }
.ciq-empty-glyph:after { content:""; position:absolute; left:8px; right:8px; top:14px; height:2px; background:var(--line-strong); box-shadow:0 7px 0 var(--line-strong), 0 14px 0 var(--signal); }
.ciq-empty-t { font-weight:600; color:var(--ink); }
.ciq-empty-d { color:var(--ink-soft); font-size:.88rem; max-width:440px; margin:.25rem auto 0; }

/* Activity */
.ciq-act { display:flex; gap:.75rem; padding:.6rem 0; border-bottom:1px solid var(--line); }
.ciq-act:last-child { border-bottom:none; }
.ciq-act-k { flex:0 0 auto; font-family:'IBM Plex Mono',monospace; font-size:.68rem; text-transform:uppercase; color:var(--signal-ink); background:var(--signal-soft); border-radius:5px; padding:.15rem .4rem; height:fit-content; margin-top:.1rem; }
.ciq-act-t { font-weight:500; color:var(--ink); font-size:.9rem; word-break:break-word; }
.ciq-act-d { color:var(--ink-faint); font-size:.78rem; }

/* Config table */
.ciq-kv { display:grid; grid-template-columns: 1fr auto; gap:.1rem 1rem; font-size:.88rem; }
.ciq-kv div { padding:.42rem 0; border-bottom:1px solid var(--line); }
.ciq-kv .k { color:var(--ink-soft); } .ciq-kv .v { font-family:'IBM Plex Mono',monospace; color:var(--navy-900); text-align:right; }

/* Buttons
   Set the complete state palette instead of inheriting Streamlit's system theme.
   The data-testid selectors cover newer Streamlit button markup; the class
   selectors retain compatibility with versions that use the older structure. */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button,
button[data-testid^="stBaseButton-"] {
  appearance:none;
  border-radius:8px !important;
  font-family:'IBM Plex Sans', system-ui, sans-serif !important;
  font-weight:500 !important;
  background-color:var(--card) !important;
  border:1px solid var(--line-strong) !important;
  color:var(--ink) !important;
  box-shadow:none;
  transition:transform .12s ease, box-shadow .15s ease, background-color .15s ease, border-color .15s ease, color .15s ease;
}

/* Primary actions keep the same navy/white contrast in every browser theme. */
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
  background-color:var(--navy-900) !important;
  border-color:var(--navy-900) !important;
  color:#FFFFFF !important;
}

/* Hover is limited to devices that actually have a precise hover pointer. */
@media (hover:hover) and (pointer:fine) {
  .stButton > button:not([kind="primary"]):not([data-testid="stBaseButton-primary"]):not(:disabled):hover,
  .stDownloadButton > button:not(:disabled):hover,
  .stFormSubmitButton > button:not([kind="primary"]):not([data-testid="stBaseButton-primary"]):not(:disabled):hover,
  button[data-testid="stBaseButton-secondary"]:not(:disabled):hover {
    background-color:var(--signal-soft) !important;
    border-color:var(--signal) !important;
    color:var(--signal-ink) !important;
    transform:translateY(-1px);
    box-shadow:0 4px 12px -8px rgba(11,29,61,.35);
  }
  .stButton > button[kind="primary"]:not(:disabled):hover,
  .stFormSubmitButton > button[kind="primary"]:not(:disabled):hover,
  button[data-testid="stBaseButton-primary"]:not(:disabled):hover {
    background-color:var(--signal) !important;
    border-color:var(--signal) !important;
    color:#FFFFFF !important;
    transform:translateY(-1px);
    box-shadow:0 6px 16px -8px rgba(37,99,235,.6);
  }
}

.stButton > button:active,
.stDownloadButton > button:active,
.stFormSubmitButton > button:active,
button[data-testid^="stBaseButton-"]:active {
  background-color:var(--signal-soft) !important;
  border-color:var(--signal) !important;
  color:var(--signal-ink) !important;
  transform:translateY(0);
  box-shadow:inset 0 1px 2px rgba(11,29,61,.12);
}
.stButton > button[kind="primary"]:active,
.stFormSubmitButton > button[kind="primary"]:active,
button[data-testid="stBaseButton-primary"]:active {
  background-color:var(--signal-ink) !important;
  border-color:var(--signal-ink) !important;
  color:#FFFFFF !important;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible,
.stFormSubmitButton > button:focus-visible,
button[data-testid^="stBaseButton-"]:focus-visible {
  outline:3px solid var(--signal) !important;
  outline-offset:2px;
  box-shadow:0 0 0 3px rgba(37,99,235,.18);
}

.stButton > button:disabled,
.stDownloadButton > button:disabled,
.stFormSubmitButton > button:disabled,
button[data-testid^="stBaseButton-"]:disabled {
  background-color:#E9EDF4 !important;
  border-color:#D5DDEA !important;
  color:var(--ink-soft) !important;
  cursor:not-allowed;
  opacity:1;
  transform:none;
  box-shadow:none;
}

/* Chat */
div[data-testid="stChatMessage"] { background: var(--card); border:1px solid var(--line); border-radius:12px; padding: .9rem 1rem; }
div[data-testid="stExpander"] details { border-radius:10px; border-color: var(--line); background: var(--card); }
div[data-testid="stExpander"] summary:hover { color: var(--signal-ink); }
.ciq-answer-meta { font-family:'IBM Plex Mono',monospace; font-size:.72rem; color:var(--ink-faint); margin-top:.3rem; }

[data-testid="stFileUploaderDropzone"] { background: var(--signal-soft); border:1.5px dashed #9DB8F5; border-radius:12px; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""


def apply_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
