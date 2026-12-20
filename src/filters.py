"""Shared sidebar filters and the pure functions that apply them.

The sidebar is rendered once in app.py (the navigation frame), so the same
widgets and their session-state keys persist across every page.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import pandas as pd
import streamlit as st

from . import config as C

STUDY_START = date.fromisoformat(C.STUDY_START)
STUDY_END = date.fromisoformat(C.STUDY_END)


@dataclass
class FilterState:
    metros: list[str]
    start: date = STUDY_START
    end: date = STUDY_END
    years: list[int] = field(default_factory=lambda: list(C.STUDY_YEARS))
    months: list[int] = field(default_factory=lambda: list(range(1, 13)))
    sites: list[str] = field(default_factory=list)  # empty = all sites of the selected metros
    include_outliers: bool = True

    @property
    def period_label(self) -> str:
        return f"{self.start:%d %b %Y} – {self.end:%d %b %Y}"

    def badges(self, all_metros: list[str]) -> str:
        """Active filters as compact badges: defaults in grey, changes in blue."""
        def badge(text: str, changed: bool) -> str:
            return f":{'blue' if changed else 'gray'}-badge[{text}]"

        all_on = set(self.metros) == set(all_metros)
        if all_on:
            metros = f"All {len(all_metros)} metros"
        elif len(self.metros) > 4:
            metros = f"{len(self.metros)} metros"
        else:
            metros = ", ".join(self.metros) or "No metros"
        out = [badge(metros, not all_on),
               badge(self.period_label, (self.start, self.end) != (STUDY_START, STUDY_END))]
        if len(self.years) < len(C.STUDY_YEARS):
            out.append(badge("Years: " + (", ".join(map(str, sorted(self.years))) or "none"), True))
        if len(self.months) < 12:
            names = ", ".join(C.MONTH_NAMES[m - 1] for m in sorted(self.months)) or "none"
            out.append(badge(f"{len(self.months)} of 12 months" if len(self.months) > 4 else f"Months: {names}", True))
        if self.sites:
            out.append(badge(f"{len(self.sites)} site{'s' if len(self.sites) > 1 else ''}", True))
        out.append(badge("Outliers " + ("included" if self.include_outliers else "excluded"), not self.include_outliers))
        return " ".join(out)


# ---------------------------------------------------------------- pure filters
def _calendar_mask(dates: pd.Series, fs: FilterState) -> pd.Series:
    d = pd.to_datetime(dates)
    return (d >= pd.Timestamp(fs.start)) & (d <= pd.Timestamp(fs.end)) \
        & d.dt.year.isin(fs.years) & d.dt.month.isin(fs.months)


def present(order: list[str], df: pd.DataFrame) -> list[str]:
    """Metros of `order` that occur in `df`, in that order."""
    found = set(df["metro"].unique())
    return [m for m in order if m in found]


def filter_daily(df: pd.DataFrame, fs: FilterState, observed: str = "observed") -> pd.DataFrame:
    """Filter the daily site table.

    observed: 'observed' (rows with a PM2.5 value), 'missing' or 'all'.
    Flagged outliers are dropped only when the user excludes them; missing
    rows are never outliers.
    """
    m = df["metro"].isin(fs.metros) & _calendar_mask(df["date"], fs)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    if observed == "observed":
        m &= df["is_observed"]
    elif observed == "missing":
        m &= ~df["is_observed"]
    if not fs.include_outliers:
        m &= ~df["flag_outlier"]
    return df.loc[m]


def filter_grid(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Filter a site × date table (missingness) by metro, site and calendar."""
    m = df["metro"].isin(fs.metros) & _calendar_mask(df["date"], fs)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    return df.loc[m]


def filter_area_month(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Monthly panel means: keep months that overlap the date range."""
    start = pd.Timestamp(fs.start).to_period("M").to_timestamp()
    m = df["metro"].isin(fs.metros) & (df["month_start"] >= start) & (df["month_start"] <= pd.Timestamp(fs.end)) \
        & df["year"].isin(fs.years) & df["month_num"].isin(fs.months)
    return df.loc[m]


def filter_sites(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    m = df["metro"].isin(fs.metros)
    if fs.sites:
        m &= df["site_id"].isin(fs.sites)
    return df.loc[m]


def filter_pairs(df: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Neighbour pairs whose cohort site (site_a) is in the selection."""
    m = df["metro_a"].isin(fs.metros)
    if fs.sites:
        m &= df["site_a"].isin(fs.sites)
    return df.loc[m]


def filter_gaps(gaps: pd.DataFrame, sites: pd.DataFrame, fs: FilterState) -> pd.DataFrame:
    """Natural gap runs whose start date falls inside the selected period."""
    keep = filter_sites(sites, fs)["site_id"]
    return gaps.loc[gaps["site_id"].isin(keep) & _calendar_mask(gaps["start"], fs)]


# ---------------------------------------------------------------- sidebar widgets
ALL_MODE, PICK_MODE = "All metros", "Choose metros"
N_START = 3  # metros preselected on the first switch to "Choose metros"


def _defaults(all_metros: list[str]) -> dict:
    return {"f_metros": list(all_metros), "f_dates": (STUDY_START, STUDY_END), "f_years": list(C.STUDY_YEARS),
            "f_months": list(range(1, 13)), "f_sites": [], "f_outliers": True}


def reset_filters(all_metros: list[str]) -> None:
    for k, v in _defaults(all_metros).items():
        st.session_state[k] = v
    st.session_state["f_mode"] = ALL_MODE
    st.session_state.pop("picked_metros", None)


def _on_mode_change(all_metros: list[str]) -> None:
    """Bring back the last custom selection, or start from a short one, so
    switching modes never shows ten chips or an empty page."""
    if st.session_state["f_mode"] == PICK_MODE:
        st.session_state["f_metros"] = st.session_state.get("picked_metros") or list(all_metros[:N_START])
    else:
        st.session_state["f_metros"] = list(all_metros)


def render_sidebar(sites: pd.DataFrame, all_metros: list[str]) -> FilterState:
    """Render the shared sidebar and return the active FilterState."""
    for k, v in _defaults(all_metros).items():
        st.session_state.setdefault(k, v)
    st.session_state.setdefault(
        "f_mode", ALL_MODE if set(st.session_state["f_metros"]) == set(all_metros) else PICK_MODE)

    sb = st.sidebar
    sb.markdown("### Filters")
    mode = sb.segmented_control("Metropolitan areas", [ALL_MODE, PICK_MODE], key="f_mode", required=True,
                                on_change=_on_mode_change, args=(all_metros,), width="stretch",
                                help="The ten US metros with the most eligible monitors (Census CBSA, July 2023).")
    if mode == PICK_MODE:
        metros = sb.multiselect("Selected metros", all_metros, key="f_metros", label_visibility="collapsed",
                                placeholder="Add a metro")
        st.session_state["picked_metros"] = list(metros)
    else:
        metros = list(all_metros)
    dates = sb.date_input("Date range", min_value=STUDY_START, max_value=STUDY_END, key="f_dates",
                          format="YYYY-MM-DD")
    with sb.expander("More filters", expanded=False):
        years = st.pills("Years", C.STUDY_YEARS, key="f_years", selection_mode="multi")
        months = st.pills("Months", list(range(1, 13)), key="f_months", selection_mode="multi",
                          format_func=lambda m: C.MONTH_NAMES[m - 1])
        site_opts = sites.loc[sites["metro"].isin(metros), "site_id"].tolist()
        labels = sites.set_index("site_id")["site_label"].to_dict()
        # drop sites that no longer belong to the selected metros before rendering
        st.session_state["f_sites"] = [s for s in st.session_state["f_sites"] if s in site_opts]
        sel_sites = st.multiselect("Monitoring sites", site_opts, key="f_sites", placeholder="All sites",
                                   format_func=lambda s: labels.get(s, s),
                                   help="Leave empty to include every site of the selected metros.")
        outliers = st.toggle("Include flagged outliers", key="f_outliers",
                             help="Unusual days were flagged in preprocessing (robust z > 5 within a site-month, or "
                                  "strong disagreement with a neighbour), never removed.")
    sb.button("Reset filters", on_click=reset_filters, args=(all_metros,), width="stretch",
              icon=":material/restart_alt:")

    if isinstance(dates, (tuple, list)) and len(dates) == 2:
        start, end = dates
    elif isinstance(dates, (tuple, list)) and len(dates) == 1:
        start, end = dates[0], STUDY_END  # user is still choosing the end date
    else:
        start, end = STUDY_START, STUDY_END
    return FilterState(metros=list(metros), start=start, end=end, years=list(years), months=list(months),
                       sites=list(sel_sites), include_outliers=bool(outliers))
