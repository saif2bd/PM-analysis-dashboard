"""A. Overview and decision support."""
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
sites, daily, grid = L.load_sites(), L.load_site_daily(), L.load_missingness()

ui.page_header(
    C.DASHBOARD_TITLE,
    "Compare fine-particle levels across ten US metros and judge how complete the record is before using it.",
    fs, ALL, notes="""
**Source.** US EPA AirData daily summaries of PM2.5 (parameter 88101, 1-hour sample duration), 2021–2024. Metro
boundaries follow the US Census Bureau delineation of July 2023.

**Reading the numbers.** Means and medians pool every observed site-day in the selection. Coverage is observed
site-days divided by all site-days. Excluding outliers lowers the observed count but not coverage. A day is missing when it has no data or fewer than 18 hourly values.

**Limits.** Values describe air at fixed monitors. They do not measure personal exposure or health effects.

Full detail is on the *Dataset, methods and evaluation* page.""")

obs = F.filter_daily(daily, fs, "observed")
g = F.filter_grid(grid, fs)
if g.empty:
    ui.empty_warning()
    st.stop()

n_obs, n_miss = int(g["available"].sum()), int((~g["available"]).sum())
n_flag = int(obs["flag_outlier"].sum())
n_metros = g["metro"].nunique()
ui.kpis([
    ("Mean PM2.5", f"{obs['pm25'].mean():.2f}" if len(obs) else "–", C.UNIT, None),
    ("Median PM2.5", f"{obs['pm25'].median():.2f}" if len(obs) else "–", C.UNIT, None),
    ("Coverage", f"{n_obs / (n_obs + n_miss):.2%}", f"{n_miss:,} missing",
     "Observed site-days divided by all site-days in the selection."),
    ("Observed site-days", f"{len(obs):,}", f"of {n_obs + n_miss:,}", None),
    ("Flagged outliers", f"{n_flag:,}", f"{n_flag / len(obs):.2%} of observed" if len(obs) else "–",
     "Flagged, not removed. Exclude them under More filters."),
    ("Monitoring sites", f"{g['site_id'].nunique():,}", f"in {n_metros} metro{'s' if n_metros != 1 else ''}", None),
])
if obs.empty:
    ui.empty_warning("the observed-value filters (all matching site-days are missing or excluded)")
    st.stop()

summary = S.metro_summary(obs, g)

left, right = st.columns([1.45, 1])
with left, ui.card("map"):
    ui.chart(Ch.site_map(S.site_summary(obs, g, sites)), key="map",
             help="Darker markers have a higher mean. Larger markers have more complete records.")
with right, ui.card("rank"):
    ui.chart(Ch.metro_rank_bar(summary), key="rank")

left, right = st.columns([1.45, 1])
with left, ui.card("insights"):
    st.markdown("**What stands out**")
    ui.insights(I.overview(summary, n_obs, n_miss, n_flag), "overview")
with right, ui.card("donut"):
    ui.chart(Ch.availability_donut(n_obs, n_miss), key="donut")

with st.expander("Metro summary table"):
    tbl = summary.rename(columns={"metro": "Metro", "mean": "Mean (µg/m³)", "median": "Median (µg/m³)",
                                  "sd": "Std. dev. (µg/m³)", "n_days": "Observed site-days", "n_sites": "Sites",
                                  "n_outliers": "Flagged outliers", "coverage_pct": "Coverage (%)"})
    st.dataframe(tbl.round(2), hide_index=True, width="stretch",
                 column_config={"Observed site-days": st.column_config.NumberColumn(format="localized"),
                                "Flagged outliers": st.column_config.NumberColumn(format="localized")})
    ui.download(tbl.round(4), "Download metro summary (CSV)", "metro_summary.csv", "dl_metro")
