"""B. Trends and seasonality."""
import streamlit as st

from src import charts as Ch
from src import config as C
from src import data_loader as L
from src import filters as F
from src import insights as I
from src import statistics as S
from src import ui

fs, ALL = ui.context()
daily, am = L.load_site_daily(), L.load_area_month()

ui.page_header(
    "Trends and seasonality", "When PM2.5 rises and falls in each metro, and how certain the monthly averages are.",
    fs, ALL, notes="""
**Panel mean.** Daily values are averaged per site first, then across sites, so a metro with more monitors does not
weigh more.

**Confidence intervals.** These come from the notebook's fixed reference panel. A site counts in a month only with
at least 20 observed days, and a month needs at least 3 such sites. The band is a t-based 95% interval of the mean
across sites. This panel does not respond to the site or outlier filters.

**Limits.** The data show when levels were high, not why: they hold no information on weather, smoke or emissions.""")

obs = F.filter_daily(daily, fs, "observed")
if obs.empty:
    ui.empty_warning()
    st.stop()
order = F.present(ALL, obs)
ts_month = S.panel_series(obs, "MS")
cal = S.calendar_matrix(obs, "metro", "month", order)

ui.insights(I.trends(ts_month, cal), "trends")

t_time, t_season, t_ci = st.tabs(["Over time", "Seasonality", "Confidence intervals"])

with t_time, ui.card("trend"):
    head = st.container()
    many = len(order) > 3
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        gran = st.segmented_control("Resolution", ["Daily", "Weekly", "Monthly"], default="Monthly", key="tr_gran",
                                    required=True)
        view = st.segmented_control("View", ["Compare", "Small multiples"], default="Compare", key="tr_view",
                                    required=True) if many else "Compare"
        picked = order
        if many and view == "Compare":
            # start with the highest and lowest metro of the selection
            rank = S.metro_summary(obs)["metro"].tolist()
            st.session_state["tr_hi"] = [m for m in st.session_state.get("tr_hi", [rank[0], rank[-1]]) if m in order]
            picked = st.multiselect("Highlight up to three metros", order, key="tr_hi", max_selections=3,
                                    placeholder="Choose metros", width=420)
    freq = {"Daily": "D", "Weekly": "W", "Monthly": "MS"}[gran]
    ts = ts_month if freq == "MS" else S.panel_series(obs, freq)
    compare = view == "Compare"
    ui.chart(Ch.trend_compare(ts, order, gran, picked) if compare else Ch.trend_lines(ts, order, gran),
             key=f"trend_{'compare' if compare else 'multiples'}", slot=head,
             note=None if not many else "Grey lines are the other selected metros; hover to identify them." if compare
             else "Orange dots mark each metro's peak.")

with t_season, ui.card("season"):
    head = st.container()
    by = st.segmented_control("Columns", ["Calendar month", "Year"], default="Calendar month", key="tr_heat",
                              required=True, label_visibility="collapsed")
    if by == "Calendar month":
        fig = Ch.heatmap(cal, "Mean PM2.5 by metro and calendar month (µg/m³)", None, None,
                         x_ticktext=[C.MONTH_NAMES[m - 1] for m in cal.columns])
    else:
        fig = Ch.heatmap(S.calendar_matrix(obs, "metro", "year", order), "Mean PM2.5 by metro and year (µg/m³)", None, None)
    ui.chart(fig, key="heat", slot=head, help="Each cell is the mean of site means, so every site counts equally.")

with t_ci, ui.card("ci"):
    amf = F.filter_area_month(am, fs)
    note = None
    if not amf.empty:
        w = amf.assign(width=amf["ci_high"] - amf["ci_low"]).sort_values("width", ascending=False).iloc[0]
        note = (f"Widest interval: {w['metro']}, {w['month_start']:%B %Y} ({w['ci_low']:.1f}–{w['ci_high']:.1f} µg/m³, "
                f"{int(w['n_sites'])} sites).")
    ui.chart(Ch.panel_ci(amf, order), key="ci", note=note,
             help="Wide bands mean the sites disagree or few contributed. Fixed reference panel: the site and outlier "
                  "filters do not apply.")

with st.expander("Data behind the time series"):
    out = ts.rename(columns={"period": "Period start", "panel_mean": "Panel mean (µg/m³)", "n_sites": "Sites",
                             "n_site_days": "Site-days", "metro": "Metro"})
    st.dataframe(out.round({"Panel mean (µg/m³)": 2}), hide_index=True, width="stretch", height=300,
                 column_config={"Period start": st.column_config.DateColumn(format="YYYY-MM-DD")})
    ui.download(out.round({"Panel mean (µg/m³)": 4}), f"Download {gran.lower()} panel means (CSV)",
                f"panel_means_{gran.lower()}.csv", "dl_ts")
