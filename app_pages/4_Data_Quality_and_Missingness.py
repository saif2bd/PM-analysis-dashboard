"""D. Data quality and missingness."""
import streamlit as st

from src import charts as Ch
from src import content
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
daily, grid, excl = L.load_site_daily(), L.load_missingness(), L.load_exclusions()

ui.page_header(
    "Data quality and missingness", "Where the record has gaps, how long they last, and what preprocessing removed or flagged.",
    fs, ALL, notes="""
**Missing.** A site-day without a valid daily value: no data, or fewer than 18 hourly observations.

**Gap.** A run of consecutive missing days at one site, cut at the edges of the selected period.

**Outliers.** Flagged, never removed. Gaps were measured, never filled.

**Exclusion log.** Covers the raw EPA files for all metros, so it does not respond to the sidebar filters. The 2025
file was only row-counted: none of its PM2.5 values are analysed.""")

g = F.filter_grid(grid, fs)
if g.empty:
    ui.empty_warning()
    st.stop()
obs = F.filter_daily(daily, fs, "observed")
order = F.present(ALL, g)
runs = S.gap_runs(g)
mm = g.groupby("metro").agg(site_days=("available", "size"), missing_days=("available", lambda s: int((~s).sum())))
mm["missing_pct"] = mm["missing_days"] / mm["site_days"] * 100
mm = mm.reset_index().sort_values("missing_pct")
ex_study = excl[excl["ingest_year"].isna() | (excl["ingest_year"] <= 2024)]

longest = None if runs.empty else runs.loc[runs["length"].idxmax()]
n_flag = int(obs["flag_outlier"].sum())
ui.kpis([
    ("Coverage", f"{g['available'].mean():.2%}", f"of {len(g):,} site-days", None),
    ("Missing site-days", f"{int(mm['missing_days'].sum()):,}", f"in {len(runs):,} gaps", None),
    ("Longest gap", "None", "–", None) if longest is None else
    ("Longest gap", f"{int(longest['length'])} days", longest["metro"],
     f"Site {longest['site_id']}, from {longest['start']:%d %b %Y}."),
    ("Flagged outliers", f"{n_flag:,}", f"{n_flag / len(obs):.2%} of observed" if len(obs) else "–",
     "Flagged, not removed." if fs.include_outliers else "Flagged days are excluded by the sidebar filter."),
])
ui.insights(I.quality(mm, runs, ex_study), "quality")

t_cov, t_pat, t_out, t_pre = st.tabs(["Coverage overview", "Missingness patterns", "Outliers and support",
                                      "Preprocessing exclusions"])

# ---------------------------------------------------------------- coverage
with t_cov:
    left, right = st.columns(2)
    with left, ui.card("mmetro"):
        ui.chart(Ch.bar(mm, "metro", "missing_pct", "Missing site-days by metro", None, "Missing site-days (%)",
                        "<b>%{y}</b><br>Missing: %{x:.2f}%<br>Site-days: %{customdata[0]:,}",
                        horizontal=True, text_fmt=".1f", customdata=["missing_days"], height=400), key="mmetro")
    with right, ui.card("gaplen"):
        head = st.container()
        with ui.toolbar("a"):
            view = st.segmented_control("Count", ["Missing site-days", "Number of gaps"], default="Missing site-days",
                                        key="gap_view", required=True, label_visibility="collapsed")
        ui.chart(Ch.bar(S.gap_length_table(runs), "band", "missing_days" if view == "Missing site-days" else "gaps",
                        "Gap lengths", "Consecutive missing days", view, "%{x}: %{y:,}", text_fmt=",", height=344),
                 key="gaplen", slot=head)
    simul = L.load_table("eda_simultaneous_gaps")
    simul = simul[simul["metro"].isin(fs.metros)]
    with st.expander("Do sites in a metro go missing together?"):
        st.caption("Share of a metro's missing site-days on which at least one other site there was also missing. "
                   "Full study period, not filtered by date.")
        st.dataframe(simul[["metro", "missing_site_days", "share_simultaneous", "max_sites_missing_same_day"]]
                     .rename(columns={"metro": "Metro", "missing_site_days": "Missing site-days",
                                      "share_simultaneous": "Share simultaneous",
                                      "max_sites_missing_same_day": "Most sites missing on one day"}),
                     hide_index=True, width="stretch",
                     column_config={"Share simultaneous": st.column_config.ProgressColumn(
                         "Share simultaneous", format="percent", min_value=0, max_value=1)})

# ---------------------------------------------------------------- patterns
with t_pat, ui.card("mheat"):
    head = st.container()
    with ui.toolbar("b"):
        rows = st.segmented_control("Rows", ["Sites", "Metros"], default="Sites", key="mh_rows", required=True,
                                    label_visibility="collapsed")
        res = st.segmented_control("Resolution", ["Week", "Month"], default="Week", key="mh_res", required=True,
                                   label_visibility="collapsed")
    by_site = rows == "Sites"
    mat = S.missing_heatmap_matrix(g, "W" if res == "Week" else "M", "site_label" if by_site else "metro")
    mat = mat.reindex(sorted(mat.index, key=lambda s: (order.index(s.split(" · ")[0]), s)))
    ui.chart(Ch.missing_heatmap(mat, res.lower(), by_site), key=f"mheat_{rows}", slot=head,
             note="White is complete. Long dark streaks are outages lasting weeks."
             + (" Each row is one site; hover for its ID." if by_site else ""))

# ---------------------------------------------------------------- outliers and support
with t_out:
    if obs.empty:
        ui.empty_warning("the observed-value filters")
    else:
        left, right = st.columns(2)
        osum = S.outlier_summary(obs)
        osum = osum.set_index("metro").reindex([m for m in order if m in set(osum["metro"])]).reset_index()
        with left, ui.card("outshare"):
            ui.chart(Ch.bar(osum.sort_values("share_pct"), "metro", "share_pct", "Site-days flagged as outliers", None,
                            "Flagged site-days (%)", "<b>%{y}</b><br>Flagged: %{x:.2f}%<br>Count: %{customdata[0]:,}",
                            horizontal=True, text_fmt=".2f", customdata=["flagged"], height=380), key="outshare",
                     note=None if fs.include_outliers else "Flagged days are excluded by the sidebar filter, so shares are zero.")
        with right, ui.card("obsc"):
            oc = obs["obs_count"].value_counts().sort_index().rename_axis("obs_count").reset_index(name="site_days")
            oc["obs_count"] = oc["obs_count"].astype(int).astype(str)
            ui.chart(Ch.bar(oc, "obs_count", "site_days", "Hourly values behind each daily mean", "Hours with data",
                            "Site-days (log scale)", "%{x} hours: %{y:,} site-days", text_fmt=",", log=True, height=380),
                     key="obsc", help="Days with fewer than 18 hourly values were removed, so the axis starts at 18.")
        with st.expander("Outlier table"):
            st.dataframe(osum.rename(columns={"metro": "Metro", "site_days": "Observed site-days", "flagged": "Flagged",
                                              "share_pct": "Flagged (%)", "median_flagged": "Median of flagged (µg/m³)",
                                              "max_flagged": "Max of flagged (µg/m³)"}).round(2),
                         hide_index=True, width="stretch",
                         column_config={"Observed site-days": st.column_config.NumberColumn(format="localized")})
    with st.expander("Exceptional events and instrument series (all sites, 2021–2024)"):
        fe = L.load_table("eda_freq_event").copy()
        fe["event_type"] = fe["event_type"].fillna("None (no event)")
        fk = L.load_table("eda_freq_series_kind").copy()
        c1, c2 = st.columns(2)
        c1.markdown("**Exceptional-event type**", help="'Included' means the agency flagged an event, such as a wildfire, "
                                                       "and the value was kept.")
        c1.dataframe(fe.rename(columns={"event_type": "Event type"}), hide_index=True, width="stretch")
        c2.markdown("**T640 series kind**", help="Aligned = codes 636/638, corrected = 736/738, other = non-T640 methods.")
        c2.dataframe(fk.rename(columns={"series_kind": "Series kind"}), hide_index=True, width="stretch")

# ---------------------------------------------------------------- preprocessing
with t_pre:
    with ui.card("excl"):
        head = st.container()
        with ui.toolbar("c"):
            logx = st.toggle("Log scale", value=True, key="exlog")
            inc25 = st.toggle("Include 2025 row counts", value=False, key="ex25",
                              help="The 2025 file was only row-counted at ingest. Its PM2.5 values are not analysed.")
        ex = excl if inc25 else ex_study
        agg = ex.groupby("stage", sort=False).agg(rows_removed=("rows_removed", "sum"), reason=("reason", "first")).reset_index()
        nz = agg[agg["rows_removed"] > 0].sort_values("rows_removed")
        ui.chart(Ch.bar(nz, "stage", "rows_removed", "Raw rows removed by preprocessing step", None,
                        "Rows removed" + (" (log scale)" if logx else ""),
                        "<b>%{y}</b><br>Rows removed: %{x:,}<br>%{customdata[0]}", horizontal=True,
                        text_fmt=",", log=logx, customdata=["reason"], height=max(260, 30 * len(nz) + 70)),
                 key="excl", slot=head, note=f"{int(nz['rows_removed'].sum()):,} rows removed in total, across all metros.",
                 help="Steps that removed no rows are in the full log below. Steps 1.5–1.9 pool all downloaded years.")
    with st.expander("Full exclusion log"):
        log = ex[["step", "reason", "rows_removed", "sites_removed"]]
        st.dataframe(log.rename(columns={"step": "Step", "reason": "Reason", "rows_removed": "Rows removed",
                                         "sites_removed": "Sites removed"}), hide_index=True, width="stretch",
                     column_config={"Rows removed": st.column_config.NumberColumn(format="localized")})
        ui.download(log, "Download exclusion log (CSV)", "exclusion_log.csv", "dl_excl")
    with st.expander("Preprocessing record: how each issue was detected and treated"):
        pre = content.preprocessing_record(excl, L.load_table("duplicate_classes"), L.load_sites(),
                                           int(daily["flag_outlier"].sum()))
        ui.text_table(pre, "Issue investigated")
        ui.download(pre, "Download preprocessing record (CSV)", "preprocessing_record.csv", "dl_pre")
