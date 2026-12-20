"""Shared layout components: page frame, cards, KPI row, insights, downloads.

Every page is built from these so that headers, notes, charts and tables look
and behave the same everywhere.
"""
from __future__ import annotations

import re
import tomllib

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import config as C

# scrollZoom is off so that scrolling the page never zooms the map by accident;
# the map keeps its zoom buttons.
PLOTLY_CONFIG = {"displaylogo": False, "responsive": True, "scrollZoom": False,
                 "modeBarButtonsToRemove": ["lasso2d", "select2d", "zoomIn2d", "zoomOut2d", "autoScale2d"]}


def inject_css() -> None:
    """Small refinements only. Cards and insights are targeted through the
    `st-key-*` classes Streamlit derives from container keys; if any rule stops
    matching after an upgrade the page stays usable, just plainer."""
    st.markdown(f"""
<style>
.block-container {{padding: 2.4rem 2.2rem 2rem; max-width: 1560px;}}
h1, h2, h3 {{color: {C.NAVY}; letter-spacing: -0.01em;}}
h1 {{padding: 0 0 0.3rem !important;}}
[class*="st-key-card_"] {{background: {C.SURFACE};}}
[class*="st-key-toolbar_"] {{min-height: 2.4rem;}}
[data-testid="stCaptionContainer"] {{color: {C.INK2}; opacity: 1;}}
[data-testid="stTable"] td > div {{max-width: 46rem !important; width: auto !important;}}
[data-testid="stTable"] tbody th {{color: {C.INK}; font-weight: 600; min-width: 9rem;}}
[class*="st-key-insight_"] {{border-left: 3px solid {C.TEAL}; padding-left: 0.8rem;}}
/* Narrow windows: stack side-by-side cards and show key figures three per row. */
@media (max-width: 1250px) {{
  [data-testid="stMain"] [data-testid="stColumn"] {{min-width: 340px;}}
  [data-testid="stMain"] .st-key-card_kpis [data-testid="stColumn"] {{min-width: 28%;}}
}}
@media (max-width: 640px) {{
  .block-container {{padding: 2.4rem 1rem 2rem;}}
  [data-testid="stMain"] [data-testid="stColumn"] {{min-width: 100%;}}
  [data-testid="stMain"] .st-key-card_kpis [data-testid="stColumn"] {{min-width: 40%;}}
}}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- page frame
def page_header(title: str, subtitle: str, fs=None, all_metros: list[str] | None = None,
                notes: str | None = None) -> None:
    """Title, one-line subtitle, then the active filters with the page notes
    (method and source detail) in a popover on the right."""
    with st.container(gap="xsmall"):
        st.title(title, anchor=False)
        st.markdown(f":gray[{subtitle}]")
    if fs is None:
        return
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.markdown(fs.badges(all_metros), width="content")
        if notes:
            with st.popover("Notes and source", icon=":material/info:", type="tertiary"):
                st.markdown(notes)


def footer() -> None:
    st.caption(C.SOURCE)


# ---------------------------------------------------------------- cards and charts
def card(key: str):
    """White bordered surface that groups one chart or table with its controls."""
    return st.container(border=True, key=f"card_{key}", height="stretch")


def toolbar(key: str):
    """Row of chart controls; its minimum height keeps neighbouring cards aligned."""
    return st.container(horizontal=True, vertical_alignment="center", gap="medium", key=f"toolbar_{key}")


def chart(fig: go.Figure, key: str, note: str | None = None, help: str | None = None, slot=None) -> None:
    """Show a Plotly figure inside a card.

    The figure's title is rendered as text above the plot, where it can wrap on
    narrow screens and carry a help icon. `slot` places that title above
    controls that were drawn earlier in the same card.
    """
    title = fig.layout.title.text or ""
    facets = any(a.yref == "paper" and a.yanchor == "bottom" for a in fig.layout.annotations)
    fig.update_layout(title_text=None, margin_t=12 + 18 * facets + 24 * bool(fig.layout.showlegend))
    (slot or st).markdown(f"**{title}**", help=help)
    name = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    st.plotly_chart(fig, width="stretch", theme=None, key=key, alt=title,
                    config=PLOTLY_CONFIG | {"toImageButtonOptions": {"format": "png", "scale": 2, "filename": name}})
    if note:
        st.caption(note)


def kpis(items: list[tuple]) -> None:
    """One strip of key figures: (label, value, context line, help)."""
    with st.container(border=True, key="card_kpis"):
        for col, (label, value, sub, hlp) in zip(st.columns(len(items), gap="medium"), items):
            with col.container(gap=None):
                st.metric(label, value, help=hlp)
                st.caption(sub)


def insights(items: list[tuple[str, str]], key: str, stacked: bool = False) -> None:
    """Up to three short findings: a bold statement and one supporting line."""
    items = items[:3]
    if not items:
        return
    holders = [st.container() for _ in items] if stacked else st.columns(len(items), gap="medium")
    for i, (holder, (head, text)) in enumerate(zip(holders, items)):
        with holder.container(key=f"insight_{key}_{i}", gap=None):
            st.markdown(f"**{head}**")
            st.caption(text)


def empty_warning(what: str = "the current filters") -> None:
    st.warning(f"No data matches {what}. Widen the date range, add metros or months, or press "
               "**Reset filters** in the sidebar.", icon=":material/warning:")


# ---------------------------------------------------------------- tables and downloads
def download(df: pd.DataFrame, label: str, file_name: str, key: str) -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=file_name, mime="text/csv",
                       key=key, icon=":material/download:")


def text_table(df: pd.DataFrame, index: str) -> None:
    """Static table that wraps long text instead of truncating it."""
    st.table(df.set_index(index), border="horizontal")


# ---------------------------------------------------------------- app state
def team_info() -> dict:
    """Team details from team_info.toml (filled in by the team)."""
    if not C.TEAM_FILE.is_file():
        return {}
    with open(C.TEAM_FILE, "rb") as fh:
        return tomllib.load(fh)


def context():
    """Active FilterState and metro order set by app.py for this rerun."""
    fs = st.session_state.get("active_filters")
    if fs is None:
        st.error("Open the dashboard through app.py:  python -m streamlit run app.py")
        st.stop()
    return fs, st.session_state["all_metros"]
