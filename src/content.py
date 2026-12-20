"""Documentation tables shared by more than one page.

Row counts are read from the exclusion log and duplicate classes, so the text
always matches the data bundle.
"""
from __future__ import annotations

import pandas as pd


def preprocessing_record(excl: pd.DataFrame, duplicates: pd.DataFrame, sites: pd.DataFrame, n_flagged: int) -> pd.DataFrame:
    """Every data issue investigated, how it was detected, treated and why."""
    dup = duplicates.set_index("class")
    step = excl.groupby("stage")["rows_removed"].sum()

    def rr(stage: str) -> str:
        return f"{int(step.get(stage, 0)):,} rows removed"

    return pd.DataFrame([
        ["Missing values", "Full site × date grid built for 2021–2024; a site-day is missing when no valid daily value exists.",
         "Kept as missing (not filled); gap runs measured.", "Filling natural gaps would invent data and bias completeness "
         "and later imputation tests."],
        ["Exact duplicates", "Same site, POC, date and summary.", f"Checked: {rr('1.6 exact duplicates')}.",
         "Guarantees one record per series and day."],
        ["Same-site duplicate series", f"Same site-date classified: revised copy ({int(dup.loc['revised copy', 'pairs']):,} pairs), "
         f"exact copy ({int(dup.loc['exact copy', 'pairs']):,}), independent co-located series "
         f"({int(dup.loc['independent co-located series', 'pairs']):,}).",
         f"One reference series kept per site ({rr('1.5 reference series')}).", "Prevents double counting co-located instruments."],
        ["Invalid PM2.5 values", "Non-finite values or values outside [-10, 2000] µg/m³.", f"{rr('1.6 invalid values')}.",
         "Small negative daily means within instrument tolerance are valid EPA data and are kept."],
        ["Coordinate validation", "Missing, zero or out-of-range latitude/longitude; sites outside the contiguous US.",
         f"Invalid: {rr('1.6 invalid coordinates')}; outside contiguous US: {rr('1.6 outside contiguous US')}.",
         "The map, distances and donor search need valid contiguous-US coordinates."],
        ["Date / category formats", "Date Local parsed as ISO dates; State, County and Site codes zero-padded (2/3/4 digits); "
         "Event Type literal 'None' preserved (read with keep_default_na=False).", "Standardised identifiers and dates.",
         "Consistent keys for joining sites, days and metro membership."],
        ["Non-hourly summaries", "Sample Duration other than '1 HOUR' (24-hour and block averages).",
         f"{rr('1.4 sample duration')} (all ingested years).", "Keeps one consistent daily summary type."],
        ["Insufficient daily support", "Observation Count < 18 hourly values.", f"{rr('1.7 daily support')}.",
         "A daily mean from fewer than 18 of 24 hours is not representative."],
        ["Exceptional-event records", "Event Type 'Excluded' duplicates an 'Included' reading.", f"{rr('1.4 event type')} (all ingested years).",
         "Keeps the event-included value once; events are not removed."],
        ["Measurement lineage (T640)", "Method codes 236/238 superseded by aligned 636/638 and corrected 736/738 series.",
         f"Original 236/238: {rr('1.5 T640 original methods')}; overlapping lower-priority rows: {rr('1.5 lineage overlap')}.",
         "Follows the EPA T640 correction advisory; one consistent series per site."],
        ["Co-located locations", "A site within 1 km of another, more representative site.",
         f"{rr('1.8 co-located duplicate location')}.", "Avoids counting one location twice."],
        ["Outliers", "Robust z > 5 within site-month, or the nearest site within 50 km reports < value/3 while value > 35 µg/m³.",
         f"Flagged, not removed ({n_flagged:,} site-days).", "High days can be real pollution "
         "episodes; removing them would bias high-concentration results."],
        ["Placeholder site elevation (dashboard)", "Elevation recorded as exactly 0 m in the EPA site register, including "
         "inland sites hundreds of metres above sea level.", f"Treated as not recorded in the dashboard "
         f"({int((sites['elevation'] == 0).sum())} sites); source files unchanged.",
         "A placeholder zero would distort the elevation scatter."],
        ["Out-of-scope donor sites", "Sites farther than 500 km from every cohort site.", f"{rr('1.9 outside donor radius')}.",
         "Only nearby sites are useful as spatial donors."],
    ], columns=["Issue investigated", "Detection method", "Treatment", "Reason for treatment"])
