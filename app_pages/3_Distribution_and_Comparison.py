"""C. Distribution and comparison (exploratory data analysis)."""
import pandas as pd
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
sites, daily, grid, am = L.load_sites(), L.load_site_daily(), L.load_missingness(), L.load_area_month()

ui.page_header(
    "Distribution and comparison", "What a typical day looks like, how extreme the worst days are, and how metros compare.",
    fs, ALL, notes="""
**Box plots.** The box spans the first to third quartile, the line is the median and the dashed line the mean.
Whiskers reach the most extreme value within 1.5 × IQR.

**Outlier flags.** A day is flagged when its robust z-score exceeds 5 within a site-month, or when it strongly
disagrees with the nearest site. Flagged days stay in unless you exclude them.

**Negative values.** A few daily means fall slightly below zero. They are within instrument tolerance and were kept.

**Fixed tables.** EPA method-code counts cover the full study and do not respond to filters. The correlation matrix
uses the monthly reference panel, which ignores the site and outlier filters.""")

obs = F.filter_daily(daily, fs, "observed")
if obs.empty:
    ui.empty_warning()
    st.stop()
g = F.filter_grid(grid, fs)
order = F.present(ALL, obs)
by_metro = S.describe_by(obs, "metro", order=order)

ui.insights(I.distribution(by_metro, "metro"), "distribution")

t_dist, t_stats, t_freq, t_rel = st.tabs(["Distribution", "Statistics", "Frequencies", "Relationships"])

# ---------------------------------------------------------------- histogram + box
with t_dist:
    left, right = st.columns(2)
    with left, ui.card("hist"):
        head = st.container()
        with ui.toolbar("a"):
            log_y = st.toggle("Log counts", value=True, key="hist_log",
                              help="Keeps the rare high days visible next to the common low ones.")
            zoom = st.toggle("Hide top 0.5%", value=False, key="hist_zoom",
                             help="Narrows the axis to the 99.5th percentile. No data are removed.")
        x_max = float(obs["pm25"].quantile(0.995)) if zoom else None
        ui.chart(Ch.histogram(obs["pm25"], obs["flag_outlier"], log_y, x_max), key="hist", slot=head,
                 note=f"{int((obs['pm25'] > x_max).sum()):,} site-days above {x_max:.1f} µg/m³ are outside the view."
                 if zoom else None)
    with right, ui.card("box"):
        head = st.container()
        with ui.toolbar("b"):
            bx = st.segmented_control("Group boxes by", ["Metro", "Calendar month"], default="Metro", key="box_by",
                                      required=True, label_visibility="collapsed")
            show_max = st.toggle("Show maxima", value=False, key="box_max",
                                 help="Extends the axis to the highest day of each group.")
        bcol = "metro" if bx == "Metro" else "month"
        bs, b_order = S.box_stats(obs, bcol), order
        if bcol == "month":
            bs["month"] = bs["month"].map(lambda m: C.MONTH_NAMES[int(m) - 1])
            b_order = C.MONTH_NAMES
        ui.chart(Ch.box_plot(bs, bcol, bx, b_order, focus=not show_max), key="box", slot=head,
                 note=None if show_max else "Days beyond the whiskers are not drawn; hover for each maximum.")

# ---------------------------------------------------------------- descriptive statistics
with t_stats, ui.card("stats"):
    st.markdown("**Descriptive statistics of daily PM2.5 (µg/m³)**",
                help="Count is site-days and skewness has no unit. Q1 and Q3 are the 25th and 75th percentiles; "
                     "IQR = Q3 − Q1.")
    by = st.segmented_control("Group by", ["Metro", "Year", "Calendar month"], default="Metro", key="ds_by",
                              required=True, label_visibility="collapsed")
    col = {"Metro": "metro", "Year": "year", "Calendar month": "month"}[by]
    stats = by_metro if col == "metro" else S.describe_by(obs, col, order=sorted(obs[col].unique()))
    if col == "month":
        stats[col] = stats[col].map(lambda m: C.MONTH_NAMES[int(m) - 1] if m != "All selected" else m)
    show = stats.rename(columns={col: by})
    show[by] = show[by].astype(str)  # years and 'All selected' share this label column
    st.dataframe(show, hide_index=True, width="stretch", height="content",
                 column_config={c: st.column_config.NumberColumn(c, format="%.2f") for c in S.STAT_COLS if c != "Count"}
                 | {"Count": st.column_config.NumberColumn("Count", format="localized")})
    ui.download(show, "Download descriptive statistics (CSV)", f"descriptives_by_{col}.csv", "dl_desc")

# ---------------------------------------------------------------- frequency analysis
with t_freq:
    f1, f2, f3 = st.columns([1, 1, 2])
    with f1, ui.card("f_obs"):
        freq_obs = pd.DataFrame({"status": ["Observed", "Missing"],
                                 "site_days": [int(g["available"].sum()), int((~g["available"]).sum())]})
        ui.chart(Ch.bar(freq_obs, "status", "site_days", "Observed and missing days", None, "Site-days",
                        "%{x}: %{y:,} site-days", text_fmt=","), key="f_obs")
    with f2, ui.card("f_out"):
        of = obs.groupby("flag_outlier").size().rename(index={False: "Not flagged", True: "Flagged"})
        of = of.reindex(["Not flagged", "Flagged"]).fillna(0).astype(int).reset_index()
        of.columns = ["flag", "site_days"]
        ui.chart(Ch.bar(of, "flag", "site_days", "Outlier flags", None, "Site-days (log scale)",
                        "%{x}: %{y:,} site-days", text_fmt=",", log=True), key="f_out")
    with f3, ui.card("f_meth"):
        ce = L.load_table("eda_freq_method")
        ce = ce[ce["method_code"].astype(str) != "All"][["method_code", "All"]].rename(columns={"All": "site_days"})
        ce["method_code"] = ce["method_code"].astype(str)
        ui.chart(Ch.bar(ce.sort_values("site_days", ascending=False), "method_code", "site_days",
                        "EPA method codes (all sites, 2021–2024)", "Method code", "Site-days",
                        "Method %{x}: %{y:,} site-days", text_fmt=","), key="f_meth",
                 help="Not filtered. 636/638 are aligned T640 series and 736/738 corrected T640 series. The original "
                      "T640 codes 236/238 were excluded in preprocessing.")

# ---------------------------------------------------------------- relationships
with t_rel:
    left, right = st.columns(2)
    with left, ui.card("scatter"):
        head = st.container()
        options = {"Elevation": ("elevation_m", "Elevation (m above sea level)"), "Coverage": ("coverage_pct", "Coverage (%)"),
                   "Latitude": ("lat", "Latitude (°N)")}
        with ui.toolbar("c"):
            pick = st.segmented_control("Site attribute", list(options), default="Elevation", key="sc_x", required=True,
                                        label_visibility="collapsed")
        xcol, xlab = options[pick]
        ss = S.site_summary(obs, g, sites)
        ok = ss[[xcol, "mean_pm25"]].dropna()
        rho = S.spearman(ok[xcol], ok["mean_pm25"])
        note = (f"{len(ok)} sites: too few for a rank correlation." if pd.isna(rho) else
                f"Spearman ρ = {rho:.2f} across {len(ok)} sites. Association, not cause.")
        n0 = int(ss["elevation_m"].isna().sum())
        if xcol == "elevation_m" and n0:
            note += f" {n0} sites without a recorded elevation are omitted."
        ui.chart(Ch.site_scatter(ss, xcol, xlab), key="sc", note=note, slot=head,
                 help="One point per site, coloured and shaped by location setting. The EPA register lists some inland "
                      "sites at exactly 0 m; these placeholders are treated as not recorded.")
    with right, ui.card("corr"):
        corr = S.monthly_correlation(F.filter_area_month(am, fs))
        keep = [m for m in order if m in corr.index]
        title = "Correlation of monthly means between metros"
        ui.chart(Ch.heatmap(corr.reindex(index=keep, columns=keep), title, None, None, z_label="r", fmt=".2f",
                            colorscale=C.DIVERGING, zmin=-1, zmax=1, hover_z="Pearson r: %{z:.2f}", height=450)
                 if len(keep) >= 2 else Ch.empty_figure(title, "Select at least two metros"), key="corr",
                 help="Pearson r of the monthly panel means. Values near 1 mean two metros rise and fall in the same months.")
