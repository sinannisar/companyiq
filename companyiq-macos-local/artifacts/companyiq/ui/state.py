"""Shared service resource and per-session private state."""

import secrets

import streamlit as st

from companyiq.config import CompanyIQError, Settings
from companyiq.service import CompanyIQService


@st.cache_resource(show_spinner=False)
def get_service() -> CompanyIQService:
    """The only cached object: a stateless shared service. Never owner data."""
    return CompanyIQService(Settings.from_env())


def owner() -> str:
    """Private per-browser-session owner token. Never shown, never from URL/input."""
    if "_ciq_owner" not in st.session_state:
        st.session_state["_ciq_owner"] = secrets.token_hex(32)
    return st.session_state["_ciq_owner"]


def messages() -> list:
    return st.session_state.setdefault("ciq_messages", [])


def clear_messages() -> None:
    st.session_state["ciq_messages"] = []


def safe_call(fn, *args, **kwargs):
    """Run a service call, render a safe error, return None on failure."""
    try:
        return fn(*args, **kwargs)
    except CompanyIQError as exc:
        st.error(str(exc), icon=":material/error:")
    except Exception:
        st.error("Something went wrong while processing this request. Please try again.", icon=":material/error:")
    return None
