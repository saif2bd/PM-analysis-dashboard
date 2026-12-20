"""E. Spatial relationships between monitoring sites."""
import pandas as pd
import streamlit as st

from src import charts as Ch
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
pairs = L.load_pairs()

ui.page_header(
    "Spatial relationships", "How similar daily PM2.5 is at two monitors, and how that similarity fades with distance.",
    fs, ALL, notes="""
**Pairs.** Each pair links a site in the selected metros to another monitor within 500 km: a second cohort site, or a
donor site outside the ten metros. Pairs of cohort sites are counted once.

**Correlation.** Pearson r of daily means on days both sites observed, 2021–2023, with at least 100 shared days.
Monitors in the same co-location group are not paired.

**Filters.** These are fixed exports. They respond to the metro and site filters, not to dates, months or outliers.""")

TYPES = ["Same metro", "Different metros", "Cohort–donor"]
with st.container(horizontal=True, vertical_alignment="bottom", gap="large"):
    types = st.pills("Pair types", TYPES, default=TYPES, selection_mode="multi", key="sp_types",
                     help="Cohort–donor pairs link a metro site to a monitor outside the ten metros.")
    min_ov = st.slider("Minimum shared days", 100, 1000, 100, step=50, key="sp_ov", width=280,
                       help="Raise to keep only correlations that rest on more shared days.")

p = F.filter_pairs(pairs, fs)
p = p[p["pair_type"].isin(types) & (p["n_overlap"] >= min_ov)]
if p.empty:
    ui.empty_warning("the current metro and pair filters")
    st.stop()

bands = S.distance_band_summary(p)
rho = S.spearman(p["distance_km"], p["correlation"])
by_band = bands.set_index("Distance band")["Median r"]


def r_txt(v: float) -> str:
    return "–" if pd.isna(v) else f"{v:.2f}"


ui.kpis([
    ("Site pairs", f"{len(p):,}", f"{int((p['distance_km'] < 50).sum()):,} under 50 km", None),
    ("Median r, under 25 km", r_txt(by_band.iloc[0]), f"{int(bands['Pairs'].iloc[0]):,} pairs", None),
    ("Median r, 300–500 km", r_txt(by_band.iloc[-1]), f"{int(bands['Pairs'].iloc[-1]):,} pairs", None),
    ("Distance effect (ρ)", r_txt(rho), "−1 = steady decline",
     "Spearman rank correlation between distance and r over all pairs shown."),
])

left, right = st.columns([2.4, 1])
with left, ui.card("dscatter"):
    ui.chart(Ch.distance_scatter(p, S.distance_bins(p)), key="dscatter")
with right, ui.card("sp_insights"):
    st.markdown("**What stands out**")
    ui.insights(I.spatial(p, bands, rho), "spatial", stacked=True)

left, right = st.columns(2)
with left, ui.card("bandbox"):
    pb = p.assign(band=pd.cut(p["distance_km"], S.DIST_BANDS, labels=S.DIST_BAND_LABELS, right=False))
    ui.chart(Ch.band_box(pb, S.DIST_BAND_LABELS), key="bandbox",
             help="Boxes span the middle 50% of pairs, the line is the median and whiskers reach the lowest and highest r.")
with right, ui.card("bands"):
    st.markdown("**Distance-band summary**")
    st.dataframe(bands, hide_index=True, width="stretch", height="content",
                 column_config={"Distance band": st.column_config.TextColumn("Distance", width=95),
                                "Pairs": st.column_config.NumberColumn(format="localized", width=55),
                                "Median r": st.column_config.NumberColumn(format="%.2f", width=65),
                                "Q1": st.column_config.NumberColumn(format="%.2f", width=45),
                                "Q3": st.column_config.NumberColumn(format="%.2f", width=45),
                                "Share r ≥ 0.8": st.column_config.ProgressColumn(format="percent", min_value=0,
                                                                                  max_value=1)})
    ui.download(bands, "Download distance bands (CSV)", "distance_bands.csv", "dl_bands")

with st.expander("Pair data"):
    out = p[["site_a", "metro_a", "site_b", "metro_b", "pair_type", "distance_km", "correlation", "n_overlap"]]
    st.dataframe(out.round(3).rename(columns={
        "site_a": "Site A", "metro_a": "Metro A", "site_b": "Site B", "metro_b": "Metro B", "pair_type": "Pair type",
        "distance_km": "Distance (km)", "correlation": "r", "n_overlap": "Shared days"}),
        hide_index=True, width="stretch", height=300)
    ui.download(out.round(4), "Download filtered pairs (CSV)", "neighbour_pairs_filtered.csv", "dl_pairs")
