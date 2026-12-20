"""F. Dataset, methods, findings and evaluation."""
import pandas as pd
import streamlit as st

from src import config as C
from src import content
from src import data_loader as L
from src import filters as F
from src import statistics as S
from src import ui

fs, ALL = ui.context()
sites, daily, grid, pairs, excl = (L.load_sites(), L.load_site_daily(), L.load_missingness(), L.load_pairs(),
                                   L.load_exclusions())
raw = L.raw_profile_summary()
dic = L.load_table("data_dictionary")
kpis = L.load_json("kpis")

ui.page_header("Dataset, methods and evaluation",
               "What the data are, how they were prepared, and how well the dashboard supports decisions.")
st.caption("Figures here cover the full study (2021–2024, all ten metros) and do not change with the sidebar filters.")

t_data, t_dict, t_pre, t_design, t_find, t_eval, t_rubric, t_prov = st.tabs([
    "Dataset", "Data dictionary", "Preprocessing", "Design rationale", "Findings", "Evaluation", "Rubric map",
    "Sources and team"])

# ---------------------------------------------------------------- 1 dataset
with t_data:
    obs_all = daily[daily["is_observed"]]
    n_raw_study = int(raw.loc[raw["year"].between(2021, 2024), "rows"].sum())
    n_raw_all = int(raw["rows"].sum())
    n_vars_raw = int(raw["columns"].iloc[0])
    daily_vars = dic[~dic["name"].str.contains(r"\(aqs_sites\)")]
    n_loaded = int((daily_vars["dtype"] != "not loaded").sum())
    n_states = sites["site_id"].str[:2].nunique()
    ui.kpis([
        ("Raw records, 2021–2024", f"{n_raw_study:,}", "in four EPA yearly files", None),
        ("Raw variables", f"{n_vars_raw}", f"{n_loaded} loaded for analysis", None),
        ("Analysed site-days", f"{len(obs_all):,}", f"of {len(daily):,} possible",
         f"{daily['site_id'].nunique()} sites × {daily['date'].nunique():,} days."),
        ("Cohort sites", f"{len(sites)}", f"{sites['metro'].nunique()} metros, {n_states} states", None),
    ])
    left, right = st.columns(2)
    with left, ui.card("ds_source"):
        st.markdown(f"""
**Source.** US Environmental Protection Agency [AirData daily summary files](https://aqs.epa.gov/aqsweb/airdata/download_files.html)
for PM2.5 local conditions (parameter 88101), plus the EPA site register for elevation, land use and setting.

**Metro definition.** US Census Bureau CBSA delineation file, July 2023, not the older names inside the EPA files.

**Scope.** 1 January 2021 to 31 December 2024, for the ten metros with the most eligible monitoring locations:
{", ".join(ALL)}.""")
    with right, ui.card("ds_size"):
        st.markdown(f"""
**Size.** {n_raw_study:,} raw records with {n_vars_raw} variables became {len(obs_all):,} observed site-days from
{len(sites)} cohort sites, {grid['available'].mean():.2%} of the site × day grid.

**Donor sites.** A further {pairs.loc[pairs['pair_type'] == 'Cohort–donor', 'site_b'].nunique():,} monitors within 500 km
appear only as correlation partners on *Spatial relationships*.

**About 2025.** The 2025 file ({int(raw.loc[raw['year'] == 2025, 'rows'].sum()):,} rows) was counted at ingest, making
{n_raw_all:,} raw rows in total. No 2025 PM2.5 value is analysed or shown.""")
    left, right = st.columns(2)
    with left, ui.card("ds_left"):
        st.markdown("**Raw records per EPA yearly file**")
        rt = raw.assign(used=raw["year"].map(lambda y: "Analysed (2021–2024)" if y <= 2024 else "Row count only"))
        st.dataframe(rt.rename(columns={"file": "File", "year": "Year", "rows": "Rows", "columns": "Variables",
                                        "used": "Use in dashboard"}), hide_index=True, width="stretch",
                     column_config={"Rows": st.column_config.NumberColumn("Rows", format="localized"),
                                    "Year": st.column_config.NumberColumn("Year", format="%d")})
    with right, ui.card("ds_right"):
        st.markdown("**Metros selected, ranked by eligible locations**")
        cm = L.load_table("cohort_metros")
        st.dataframe(cm[["rank", "cbsa_title", "cbsa_code", "n_locations"]].rename(columns={
            "rank": "Rank", "cbsa_title": "CBSA title (Census 2023)", "cbsa_code": "CBSA code",
            "n_locations": "Eligible locations"}), hide_index=True, width="stretch", height="content")
    st.caption(f"Cross-check with the notebook's KPI export: {kpis.get('n_sites')} sites, {kpis.get('n_site_days'):,} "
               f"site-days, coverage {kpis.get('coverage_pct')}%, mean {kpis.get('mean_pm25')} µg/m³ "
               f"({kpis.get('date_min')} to {kpis.get('date_max')}).")

# ---------------------------------------------------------------- 2 dictionary
DASH_VARS = pd.DataFrame([
    ["site_id", "AQS site identifier (state + county + site number, 9 digits)", "string", "Nominal", "Key; map and table labels", "420910013"],
    ["metro", "Metropolitan area (first principal city of the CBSA title)", "category", "Nominal", "Grouping; filter", "Philadelphia"],
    ["cbsa_code", "Census CBSA code of the metro", "string", "Nominal", "Join key", "37980"],
    ["date", "Calendar date of the daily summary (local standard time)", "date", "Interval", "Time axis; date filter", "2021-01-01"],
    ["pm25", "Daily mean PM2.5 concentration (µg/m³), the 'Arithmetic Mean' of the reference series", "float", "Ratio", "Main measure", "11.06"],
    ["obs_count", "Hourly values behind the daily mean (18–24 after the support rule)", "integer", "Ratio (discrete)", "Data-quality frequency", "24"],
    ["flag_outlier", "True if robust z > 5 within site-month or neighbour disagreement", "boolean", "Nominal (binary)", "Outlier filter and summaries", "False"],
    ["is_observed / available", "True if the site-day has a valid daily value", "boolean", "Nominal (binary)", "Coverage, missingness", "True"],
    ["gap_len", "Length (days) of the missing run a missing day belongs to; 0 if observed", "integer", "Ratio", "Gap analysis", "7"],
    ["lat, lon", "Site latitude / longitude (decimal degrees)", "float", "Interval", "Map; distances", "39.9228, -75.1868"],
    ["elevation", "Site elevation (m above mean sea level); exactly 0 m is treated as not recorded (placeholder)", "float", "Ratio", "Scatter (site attribute)", "333.0"],
    ["land_use", "Predominant land use within 1/4 mile", "category", "Nominal", "Hover detail", "Residential"],
    ["setting", "Location setting (urban and center city, suburban, rural)", "category", "Ordinal", "Scatter grouping", "Suburban"],
    ["coverage_pct", "Share of the site's 2021–2024 days with a valid value (%)", "float", "Ratio", "Map marker size", "97.9"],
    ["panel_mean", "Mean of site-month means in a metro-month (≥ 20 days per site, ≥ 3 sites)", "float", "Ratio", "Trend with CI", "6.47"],
    ["ci_low, ci_high", "t-based 95% confidence interval of panel_mean", "float", "Ratio", "CI band", "5.69, 7.26"],
    ["n_sites", "Sites contributing to a metro-month panel mean", "integer", "Ratio (discrete)", "Hover; reliability", "8"],
    ["distance_km", "Great-circle distance between two sites (km)", "float", "Ratio", "Spatial scatter x-axis", "12.4"],
    ["correlation", "Pearson r of the two sites' daily PM2.5 (2021–2023 overlap)", "float", "Interval (−1 to 1)", "Spatial scatter y-axis", "0.92"],
    ["n_overlap", "Days both sites observed (≥ 100)", "integer", "Ratio (discrete)", "Pair filter; hover", "1015"],
    ["rows_removed / sites_removed", "Records / sites removed by a preprocessing step", "integer", "Ratio", "Exclusions chart", "426325"],
], columns=["Variable", "Description", "Data type", "Measurement level", "Analytical role", "Example value"])

with t_dict:
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        which = st.segmented_control("Dictionary", ["Raw EPA variables", "Analytical variables"],
                                     default="Raw EPA variables", key="dict_which", required=True)
        q = st.text_input("Search variables", placeholder="e.g. date, nominal, outlier", key="dict_q", width=320)
    raw_dic = dic.rename(columns={"name": "Variable", "description": "Description", "dtype": "Data type",
                                  "measurement_level": "Measurement level", "role": "Analytical role",
                                  "example": "Example value"})
    raw_dic["Measurement level"] = raw_dic["Measurement level"].str.capitalize()
    raw_dic = raw_dic.fillna("")

    def search(df: pd.DataFrame) -> pd.DataFrame:
        if not q:
            return df
        return df[df.astype(str).apply(lambda r: r.str.contains(q, case=False, regex=False)).any(axis=1)]

    found = search(raw_dic if which == "Raw EPA variables" else DASH_VARS)
    if found.empty:
        st.caption(f"No variable matches “{q}”.")
    else:
        with ui.card("dict"):
            ui.text_table(found, "Variable")
    lv = raw_dic["Measurement level"].str.split(" ").str[0].value_counts()
    st.caption("Measurement levels of the raw variables: " + ", ".join(f"{k} {v}" for k, v in lv.items())
               + ". Variables marked 'not loaded' were read for checks only or dropped as redundant.")
    ui.download(DASH_VARS, "Download analytical data dictionary (CSV)", "analytical_data_dictionary.csv", "dl_dict")

# ---------------------------------------------------------------- 3 preprocessing
with t_pre:
    pre = content.preprocessing_record(excl, L.load_table("duplicate_classes"), sites, int(daily["flag_outlier"].sum()))
    st.markdown("Every data issue investigated, how it was detected, and what was done. Missing days were never filled "
                "and outliers were flagged, not removed.")
    with ui.card("pre"):
        ui.text_table(pre, "Issue investigated")
    ui.download(pre, "Download preprocessing record (CSV)", "preprocessing_record.csv", "dl_pre6")

# ---------------------------------------------------------------- 4 rationale
RAT = pd.DataFrame([
    ["Site map (Overview)", "Where are the monitors, which have high PM2.5 or poor coverage?", "Geographic position matters for pollution and for gap filling", "Position = location; colour = mean PM2.5; size = coverage", "Hover, zoom, filters"],
    ["Ranked bar (Overview)", "Which metros are highest and lowest?", "Bars from zero allow accurate length comparison; ranking speeds reading", "Length = mean; diamond = median", "Hover, filters"],
    ["Donut (Overview)", "How complete is the record?", "Part-to-whole with only two parts", "Angle = share observed / missing", "Hover, filters"],
    ["Time-series lines (Trends)", "How does PM2.5 change over time?", "Lines show continuity and peaks; highlighting three metros over grey context, or small multiples, avoids ten overlapping colours", "x = time; y = panel mean; hue + dash = highlighted metro", "Compare/small-multiples switch, highlight picker, resolution, hover"],
    ["CI panel (Trends)", "How certain are the monthly means?", "A band shows uncertainty without clutter", "Line = mean; band = 95% CI", "Hover with site count, filters"],
    ["Heatmap (Trends)", "Which months / years are high in which metro?", "Compact matrix for two categorical axes", "Cell colour + printed value", "Month/year switch, hover"],
    ["Histogram (Distribution)", "What is the shape of daily PM2.5?", "Shows skew and tail", "x = PM2.5 bins; y = site-days; colour = outlier flag", "Log scale, zoom to 99.5th percentile, filters"],
    ["Box plot (Distribution)", "How do spread and extremes differ by metro or month?", "Five-number summary per group", "Box/whisker positions; × = maximum", "Metro/month switch, maxima toggle"],
    ["Frequency bars (Distribution, Quality)", "How common are missing days, outlier flags, method codes, hourly support levels?", "Counts of categories", "Bar length", "Hover, filters"],
    ["Site scatter (Distribution)", "Is site mean PM2.5 related to elevation, coverage or latitude?", "Relationship between two quantitative variables", "x = attribute; y = mean; hue + shape = setting", "Attribute selector, hover"],
    ["Correlation matrix (Distribution)", "Do metros rise and fall together?", "Pairwise r for many variables at once", "Diverging colour + printed r", "Hover, filters"],
    ["Missingness heatmap (Quality)", "Where and when are data missing?", "Site × time grid exposes outage streaks", "Colour = share missing", "Site/metro and week/month switches, hover, filters"],
    ["Gap-length bars (Quality)", "Are gaps short or long?", "Binned lengths are easier to read than a skewed histogram", "Bar length", "Days/gaps switch, filters"],
    ["Exclusions bar (Quality)", "Which preprocessing steps removed most data?", "Ranked horizontal bars fit long step names", "Bar length (log option)", "2025 toggle, log toggle, hover reason"],
    ["Distance–correlation scatter (Spatial)", "Does similarity fall with distance?", "Two quantitative variables plus a binned median trend", "x = km; y = r; line = binned median", "Pair-type and overlap filters, hover"],
    ["Band box plot (Spatial)", "How does r vary within distance bands and pair types?", "Compares distributions of grouped data", "Box positions; colour = pair type", "Hover, legend toggling"],
], columns=["Visualisation", "Analytical question", "Why this chart type", "Main encoding", "Interaction"])
TOOLS = pd.DataFrame([
    ["Python, pandas, PyArrow", "The preprocessing pipeline is already in Python. Parquet exports load quickly and keep "
     "their types (dates, booleans, nullable integers)."],
    ["Streamlit", "Turns Python analysis into a multi-page web app with filters that persist across pages, cached data "
     "loading and one-command or Community Cloud deployment."],
    ["Plotly", "Interactive charts with hover, zoom and PNG export. Covers maps without tokens, heatmaps, box plots from "
     "precomputed statistics and WebGL scatter for about 10,000 points."],
    ["pytest, Streamlit AppTest", "Automated checks of the data contract, calculations, filters, charts and every page."],
], columns=["Tool", "Why it fits this project"])
with t_design:
    with ui.card("tools"):
        st.markdown("**Tool justification**")
        ui.text_table(TOOLS, "Tool")
    with ui.card("rationale"):
        st.markdown("**Visualisation rationale**")
        ui.text_table(RAT, "Visualisation")
    with ui.card("colour"):
        st.markdown("**Colour rule.** Ten metros cannot be told apart reliably by hue, especially with colour-vision "
                    "deficiency. Metros are therefore identified by position, labels, small multiples or grey context "
                    "lines. Hue marks at most three series at once, always with a line style, marker shape or label.")

# ---------------------------------------------------------------- 5 findings
with t_find:
    full = F.FilterState(metros=ALL)
    o = F.filter_daily(daily, full, "observed")
    ms = S.metro_summary(o, grid)
    cal = S.calendar_matrix(o, "metro", "month", ALL)
    mon = cal.mean(axis=0)
    ts = S.panel_series(o, "MS")
    pk = ts.loc[ts["panel_mean"].idxmax()]
    yr = S.calendar_matrix(o, "metro", "year", ALL).mean(axis=0)
    runs = S.gap_runs(grid)
    bands = S.distance_band_summary(pairs)
    rho = S.spearman(pairs["distance_km"], pairs["correlation"])
    a = S.describe(o["pm25"])
    hi, lo = ms.iloc[0], ms.iloc[-1]
    wc = ms.sort_values("coverage_pct").iloc[0]
    exs = excl[excl["ingest_year"].isna() | (excl["ingest_year"] <= 2024)].groupby("stage")["rows_removed"].sum()
    FIND = pd.DataFrame([
        ["Metro levels", f"Mean daily PM2.5 ranges from {lo['mean']:.2f} µg/m³ ({lo['metro']}) to {hi['mean']:.2f} µg/m³ "
         f"({hi['metro']}).", "Differences between metros are a few µg/m³; all metro means are within the same order of magnitude."],
        ["Skewed distribution", f"Overall mean {a['Mean']:.2f} vs median {a['Median']:.2f} µg/m³; skewness {a['Skewness']:.1f}; "
         f"maximum {a['Max']:.1f} µg/m³.", "Rare very high days pull averages up; medians and percentiles describe a typical day better."],
        ["Seasonality", f"Calendar-month means (averaged over metros) peak in {C.MONTH_NAMES[int(mon.idxmax()) - 1]} "
         f"({mon.max():.2f}) and are lowest in {C.MONTH_NAMES[int(mon.idxmin()) - 1]} ({mon.min():.2f} µg/m³).",
         "Monitoring and communication resources could be planned around the high months; the data do not show causes."],
        ["Episodes", f"Highest monthly panel mean: {pk['metro']}, {pk['period']:%B %Y} ({pk['panel_mean']:.2f} µg/m³).",
         "Single months can dominate annual averages; episode months should be examined separately."],
        ["Year to year", "Mean of metro means by year: " + ", ".join(f"{int(y)} {v:.2f}" for y, v in yr.items()) + " µg/m³.",
         "Four years are too few to call a trend."],
        ["Completeness", f"{grid['available'].mean():.2%} of site-days observed; lowest metro coverage {wc['metro']} "
         f"({wc['coverage_pct']:.1f}%); longest gap {int(runs['length'].max())} days.",
         "The record is largely complete, but a few long outages hold a large share of missing days and need gap-aware methods."],
        ["Outliers", f"{int(o['flag_outlier'].sum()):,} site-days ({o['flag_outlier'].mean():.2%}) flagged; kept in all analyses by default.",
         "Flags mark days to check, not errors to delete."],
        ["Spatial similarity", f"Median r {bands.iloc[0]['Median r']:.2f} below 25 km vs {bands.iloc[-1]['Median r']:.2f} at "
         f"300–500 km; Spearman ρ(distance, r) = {rho:.2f}.", "Nearby monitors are strong candidates to estimate missing days; distant ones are not."],
        ["Preprocessing", f"Largest removal: '{exs.idxmax()}' ({int(exs.max()):,} rows, 2021–2024 files and pooled later steps).",
         "Most removed rows are alternative summary types, not lost measurements."],
    ], columns=["Topic", "Measured result", "Interpretation"])
    with ui.card("findings"):
        ui.text_table(FIND, "Topic")
    with ui.card("limits"):
        st.markdown("""
**Limitations**
- Values are daily means at fixed monitors. They describe ambient concentrations at those locations, not what any
  person breathed, and say nothing about health effects.
- Ten metros and 92 sites were selected by monitor count; results do not represent all US cities or rural areas.
- The dataset carries no information on emission sources or weather, so the dashboard cannot explain why a month was high.
- Correlations between sites use 2021–2023 only (the project's development years) and are fixed exports.
- The imputation experiment in the project notebook was run only in pilot mode at the time this dashboard was built,
  so no imputation results are shown here.
""")

# ---------------------------------------------------------------- 6 evaluation
EVAL = pd.DataFrame([
    ["Decision support", "Shows which metros are high or low (ranked bar, map), when levels rise (trend, heatmap), how "
     "reliable the record is (coverage, gaps, confidence intervals) and which neighbours could fill gaps "
     "(distance–correlation). Findings sit at the top of each analytical page and update with the filters."],
    ["Information design", "Overview first, detail on demand through tabs, hover, notes and downloads. Linear bar charts "
     "start at zero, log axes are labelled, and charts say when values lie outside the view. PM2.5 axes carry µg/m³."],
    ["Filters", "Metro, date, year, month, site and outlier filters drive the figures, charts, insights and downloads, and "
     "persist across pages. Fixed exports are marked where a filter does not apply. An empty selection shows a warning."],
    ["Navigation and readability", "Six pages in two labelled sections share one order: title, active filters, key figures "
     "or findings, charts, optional detail."],
    ["Performance", "Files are loaded and validated once, then cached. Histograms and box plots are computed before "
     "plotting instead of sending about 130,000 points to the browser. The 9,000-point scatter uses WebGL."],
    ["Accessibility", "The palette was checked for colour-vision deficiency, with at most three hues per chart backed by a "
     "second cue. Tables and downloads give the numbers without the charts. Not tested with screen readers."],
    ["Limitations", "Light theme only, not tuned for phones, some context tables are static, and no user testing."],
    ["Improvements with more data", "Weather and smoke data to help explain episodes, more metros and years, population "
     "data, and imputation results once the full (non-pilot) experiment has run."],
], columns=["Criterion", "Assessment"])
with t_eval:
    st.markdown("A self-evaluation by the team against the project brief. **No formal usability study with external users "
                "has been carried out.**")
    with ui.card("eval"):
        ui.text_table(EVAL, "Criterion")

# ---------------------------------------------------------------- rubric map
RUBRIC = pd.DataFrame([
    ["Dataset source, records and variables", "This page, Dataset"],
    ["Variable descriptions, data types, measurement levels", "This page, Data dictionary"],
    ["Missing values", "Data quality: Coverage overview, Missingness patterns"],
    ["Duplicates, invalid values, formats, observations", "This page, Preprocessing; Data quality: Preprocessing exclusions"],
    ["Outliers", "Data quality: Outliers and support; Distribution: histogram"],
    ["Descriptive statistics", "Distribution: Statistics; Overview: metro summary table"],
    ["Frequency analysis", "Distribution: Frequencies; Data quality: Outliers and support"],
    ["Histogram and box plots", "Distribution: Distribution; Spatial: distance bands"],
    ["Scatter plots and correlation", "Distribution: Relationships; Spatial relationships"],
    ["Trends and seasonality", "Trends: Over time, Seasonality, Confidence intervals"],
    ["At least six visualisations, five interactive", "21 interactive Plotly charts across the five dashboard pages"],
    ["At least two working filters", "Sidebar: metros, date range, years, months, sites, outliers, reset"],
    ["Written interpretation", "Findings on every dashboard page; this page, Findings"],
    ["Tool justification and visualisation rationale", "This page, Design rationale"],
    ["Findings, limitations and effectiveness evaluation", "This page, Findings and Evaluation"],
], columns=["Requirement", "Where to find it"])
with t_rubric, ui.card("rubric"):
    ui.text_table(RUBRIC, "Requirement")

# ---------------------------------------------------------------- 7 provenance + team
with t_prov:
    team = ui.team_info()
    members = [m for m in team.get("members", []) if m.get("name")]
    with ui.card("team"):
        st.markdown(f"**{team.get('course_code', 'CCS3133')} {team.get('course_name', 'Information Visualisation')}** · "
                    f"Team {team.get('team_name') or 'not set'}")
        if members:
            st.dataframe(pd.DataFrame(members).rename(columns={"name": "Name", "student_id": "Student ID"}),
                         hide_index=True)
        else:
            st.caption("Member names and student IDs have not been entered yet. Add them to `team_info.toml`.")
    with ui.card("bundle"):
        st.markdown("**Files behind this dashboard**", help="Copied, never moved, from the PM2.5 project by "
                                                            "scripts/prepare_dashboard_data.py, which verifies each checksum.")
        man = L.load_table("manifest")
        st.dataframe(man[["copied_as", "role", "rows", "columns", "date_range", "source", "sha256"]].rename(columns={
            "copied_as": "File", "role": "Role", "rows": "Rows", "columns": "Columns", "date_range": "Dates",
            "source": "Project source", "sha256": "SHA-256"}), hide_index=True, width="stretch",
            column_config={"Role": st.column_config.TextColumn(width=330), "Dates": st.column_config.TextColumn(width=180),
                           "Rows": st.column_config.NumberColumn(format="localized", width=75),
                           "Columns": st.column_config.NumberColumn(width=70)}, placeholder="–")
    with ui.card("rawsrc"):
        st.markdown("**Raw source files**", help="Download addresses and checksums recorded by the project.")
        st.dataframe(L.load_table("source_manifest")[["filename", "url", "sha256"]].rename(columns={
            "filename": "File", "url": "Address", "sha256": "SHA-256"}), hide_index=True, width="stretch", height="content",
            column_config={"Address": st.column_config.LinkColumn(width="large")})
    st.info("Imputation experiment outputs are excluded on purpose: they come from a pilot run (Philadelphia and Las "
            "Vegas only) and are not full results.", icon=":material/info:")
