"""Central constants: paths, data contracts, labels and the colour system.

All paths are relative to this dashboard folder, so the app runs from any
location and never touches the parent project at runtime.
"""
from __future__ import annotations

from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR / "data"
TEAM_FILE = APP_DIR / "team_info.toml"

DASHBOARD_TITLE = "Metropolitan PM2.5 Air Quality and Monitoring Completeness Dashboard, 2021–2024"
STUDY_START = "2021-01-01"
STUDY_END = "2024-12-31"
STUDY_YEARS = [2021, 2022, 2023, 2024]

PM = "PM2.5 (µg/m³)"
UNIT = "µg/m³"
SOURCE = ("Source: US EPA AirData, PM2.5 parameter 88101, 2021–2024. "
          "Daily means at fixed monitors, not personal exposure.")

# ---------------------------------------------------------------- data contract
FILES = {
    "sites": "sites.parquet",
    "site_daily": "site_daily.parquet",
    "area_month": "area_month.parquet",
    "missingness": "missingness.parquet",
    "neighbour_pairs": "neighbour_pairs.parquet",
    "exclusions": "exclusions.csv",
    "kpis": "kpis.json",
    "data_dictionary": "data_dictionary.csv",
    "duplicate_classes": "duplicate_classes.csv",
    "eda_descriptives": "eda_descriptives.csv",
    "eda_natural_gaps": "eda_natural_gaps.csv",
    "eda_simultaneous_gaps": "eda_simultaneous_gaps.csv",
    "eda_freq_method": "eda_freq_method.csv",
    "eda_freq_event": "eda_freq_event.csv",
    "eda_freq_series_kind": "eda_freq_series_kind.csv",
    "cohort_metros": "cohort_metros.csv",
    "raw_profile": "raw_profile.json",
    "source_manifest": "source_manifest.csv",
    "manifest": "MANIFEST.csv",
}

SCHEMAS: dict[str, list[str]] = {
    "sites": ["site_id", "cbsa_code", "metro_name", "lat", "lon", "elevation", "land_use", "setting",
              "n_days", "coverage_pct", "mean_pm25"],
    "site_daily": ["site_id", "date", "pm25", "obs_count", "flag_outlier", "is_observed"],
    "area_month": ["cbsa_code", "month", "panel_mean", "n_sites", "ci_low", "ci_high"],
    "missingness": ["site_id", "date", "available", "gap_len"],
    "neighbour_pairs": ["site_a", "site_b", "distance_km", "correlation", "n_overlap"],
    "exclusions": ["step", "reason", "rows_removed", "sites_removed"],
    "data_dictionary": ["name", "description", "dtype", "measurement_level", "role", "example"],
    "duplicate_classes": ["class", "pairs", "site_dates"],
    "eda_descriptives": ["metro", "n", "mean", "median", "sd", "q1", "q3", "min", "max", "level", "iqr"],
    "eda_natural_gaps": ["site_id", "start", "length", "cbsa_code"],
    "eda_simultaneous_gaps": ["cbsa_code", "metro", "missing_site_days", "share_simultaneous",
                              "max_sites_missing_same_day"],
    "eda_freq_method": ["method_code"],
    "eda_freq_event": ["event_type"],
    "eda_freq_series_kind": ["series_kind"],
    "cohort_metros": ["cbsa_code", "cbsa_title", "n_locations", "n_site_ids", "rank", "selected"],
    "source_manifest": ["filename", "url", "sha256"],
    "manifest": ["source", "copied_as", "sha256", "rows", "columns"],
}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# 25 km distance bands for the spatial page (pairs were exported up to 500 km)
DIST_BIN_KM = 25
DIST_MAX_KM = 500

# ---------------------------------------------------------------- design system
# The single source of colour for charts and CSS. The Streamlit widget theme in
# .streamlit/config.toml repeats the same primary, ink and page colours.
#
# SERIES was checked with a colour-vision validator (light surface, all pairs):
# only three hues are safe together, so charts never colour-code ten metros at
# once. Metros are encoded by position (bars, heatmap rows, facets) or shown as
# grey context lines; hue is used for at most three series, always with a second
# cue (dash style, marker symbol or direct label).
SERIES = ["#1b66b0", "#d97a2b", "#14a08f"]
PRIMARY, ACCENT, TEAL = SERIES
DASHES = ["solid", "dash", "dot"]
SYMBOLS = ["circle", "diamond", "square"]
NEUTRAL = "#b4bec8"      # missing data, context lines
NAVY = "#12263f"         # headings
INK = "#1d2b3a"          # body text
INK2 = "#5b6875"         # axis titles, notes
GRID = "#e8edf2"
AXIS = "#c3ccd5"
BORDER = "#dbe2e9"
SURFACE = "#ffffff"      # cards and chart background
LAND = "#eef2f5"         # map land
PRIMARY_FILL = "rgba(27,102,176,0.18)"
ACCENT_FILL = "rgba(217,122,43,0.22)"
# Single-hue sequential ramp (blue, light -> dark) for magnitude
SEQ = ["#dceaf7", "#b3d0ec", "#82b1de", "#4f8fca", "#1b66b0", "#144f8c", "#0c3763"]
# The map skips the palest step, which would fade into the land colour
MAP_SCALE = [[i / (len(SEQ) - 2), c] for i, c in enumerate(SEQ[1:])]
# Heatmaps that print a value in each cell use a lighter ramp, so the text keeps its contrast
CELL_SCALE = [[0, "#f0f6fb"], [0.2, "#d3e4f4"], [0.4, "#aecde9"], [0.6, "#7cadd8"], [0.8, PRIMARY], [1, SEQ[-1]]]
# Share missing: white = complete, then the sequential ramp
MISSING_SCALE = [[0, SURFACE], [0.001, SEQ[1]], [1, SEQ[-1]]]
# Diverging red <-> blue around a neutral midpoint (correlation matrices)
DIVERGING = [[0.0, "#b5473c"], [0.25, "#e6b3ad"], [0.5, "#f0f2f4"], [0.8, "#a3c5e5"], [0.9, PRIMARY], [1.0, SEQ[5]]]

FONT = '"Source Sans", "Source Sans Pro", "Segoe UI", Helvetica, Arial, sans-serif'

# Shared chart heights (px), so charts that sit side by side line up
H_TOP = 365   # first chart row: visible without scrolling on a 1366 × 768 laptop
H_MAIN = 400
H_HALF = 330


def short_metro(name: str) -> str:
    """Short display name of a CBSA title: the first principal city.

    'Minneapolis-St. Paul-Bloomington, MN-WI' -> 'Minneapolis';
    'Pittsburgh, PA' -> 'Pittsburgh'.
    """
    return str(name).split(",")[0].split("-")[0].strip()
