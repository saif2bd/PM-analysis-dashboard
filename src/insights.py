"""Data-derived written insights. Each function computes its numbers from the
filtered data and returns up to three (headline, supporting line) pairs;
nothing is hard-coded. Wording stays with what was measured and makes no causal
or health claims.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

Insight = tuple[str, str]


def _fmt(v: float, d: int = 1) -> str:
    return "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:,.{d}f}"


def overview(summary: pd.DataFrame, n_obs: int, n_miss: int, n_flag: int) -> list[Insight]:
    out: list[Insight] = []
    if len(summary) >= 2:
        hi, lo = summary.iloc[0], summary.iloc[-1]
        out.append((f"{hi['metro']} has the highest mean",
                    f"{_fmt(hi['mean'])} {C.UNIT}, {_fmt(hi['mean'] - lo['mean'])} above {lo['metro']}, the lowest."))
        diff = (summary["mean"] - summary["median"]).rename("diff")
        top = summary.loc[diff.idxmax()]
        if (diff > 0).all():
            out.append(("A few high days lift every average",
                        f"Means exceed medians in all selected metros, most in {top['metro']} (+{_fmt(diff.max())} {C.UNIT})."))
        else:
            out.append(("Means and medians are close",
                        f"The largest gap is {_fmt(diff.max())} {C.UNIT}, in {top['metro']}."))
    elif len(summary) == 1:
        r = summary.iloc[0]
        out.append((f"{r['metro']} averages {_fmt(r['mean'])} {C.UNIT}",
                    f"The median day is {_fmt(r['median'])} {C.UNIT}, from {int(r['n_sites'])} sites."))
    total = n_obs + n_miss
    if total:
        line = f"{n_miss:,} of {total:,} site-days have no valid value."
        if len(summary) >= 2 and "coverage_pct" in summary and summary["coverage_pct"].notna().any():
            w = summary.sort_values("coverage_pct").iloc[0]
            line = f"{w['metro']} is the least complete metro, at {_fmt(w['coverage_pct'])}%."
        out.append((f"The record is {n_obs / total:.1%} complete", line))
    return out


def trends(ts_month: pd.DataFrame, cal: pd.DataFrame) -> list[Insight]:
    out: list[Insight] = []
    if ts_month.empty:
        return out
    pk = ts_month.loc[ts_month["panel_mean"].idxmax()]
    value = f"{_fmt(pk['panel_mean'])} {C.UNIT} across {int(pk['n_sites'])} sites"
    if ts_month["period"].nunique() > 1:
        out.append((f"{pk['metro']} peaked in {pk['period']:%B %Y}", f"{value}, the highest monthly mean in the selection."))
    elif ts_month["metro"].nunique() > 1:
        out.append((f"{pk['metro']} has the highest mean", f"{value}, for the selected days of {pk['period']:%B %Y}."))
    if cal is not None and not cal.empty and cal.shape[1] >= 3:
        col_mean = cal.mean(axis=0)
        hi_m, lo_m = int(col_mean.idxmax()), int(col_mean.idxmin())
        out.append((f"{C.MONTH_NAMES[hi_m - 1]} is highest, {C.MONTH_NAMES[lo_m - 1]} lowest",
                    f"Calendar-month means average {_fmt(col_mean.max())} and {_fmt(col_mean.min())} {C.UNIT}."))
        rng = (cal.max(axis=1) - cal.min(axis=1)).sort_values(ascending=False)
        if len(rng) >= 2:
            out.append((f"{rng.index[0]} varies most across months",
                        f"{_fmt(rng.iloc[0])} {C.UNIT} between its highest and lowest month; {rng.index[-1]} varies "
                        f"least ({_fmt(rng.iloc[-1])})."))
    return out


def distribution(stats: pd.DataFrame, by: str) -> list[Insight]:
    out: list[Insight] = []
    s = stats[stats[by] != "All selected"]
    allr = stats[stats[by] == "All selected"]
    if allr.empty or not allr.iloc[0]["Count"]:
        return out
    a = allr.iloc[0]
    skew = a["Skewness"]
    head = "Most days are low, a few are very high" if skew > 1 else "Daily values are fairly evenly spread"
    out.append((head, f"Half of all site-days lie between {_fmt(a['Q1'])} and {_fmt(a['Q3'])} {C.UNIT} (skewness {_fmt(skew)})."))
    top = s.loc[s["Max"].idxmax()]
    out.append((f"The highest day reached {_fmt(top['Max'], 0)} {C.UNIT}",
                f"Recorded in {top[by]}; the overall median is {_fmt(a['Median'])} {C.UNIT}."))
    if len(s) >= 2:
        w = s.sort_values("IQR", ascending=False)
        out.append((f"{w.iloc[0][by]} has the widest typical range",
                    f"Inter-quartile range {_fmt(w.iloc[0]['IQR'])} {C.UNIT}; {w.iloc[-1][by]} is the narrowest "
                    f"({_fmt(w.iloc[-1]['IQR'])})."))
    return out


def quality(miss_by_metro: pd.DataFrame, runs: pd.DataFrame, excl: pd.DataFrame) -> list[Insight]:
    out: list[Insight] = []
    if not miss_by_metro.empty and miss_by_metro["missing_days"].sum() > 0:
        w = miss_by_metro.sort_values("missing_pct", ascending=False).iloc[0]
        out.append((f"{w['metro']} misses {_fmt(w['missing_pct'])}% of its site-days",
                    f"{int(w['missing_days']):,} site-days" + (", the highest share of the selected metros."
                                                               if len(miss_by_metro) > 1 else " without a valid value.")))
    if not runs.empty:
        long_share = runs.loc[runs["length"] > 30, "length"].sum() / runs["length"].sum()
        short = f"{(runs['length'] <= 7).mean():.0%} of gaps last a week or less."
        if long_share > 0:
            out.append((f"Long outages hold {long_share:.0%} of missing days", f"These are gaps over 30 days, yet {short}"))
        else:
            longest = int(runs["length"].max())
            out.append((f"No gap exceeds {longest} day{'s' if longest > 1 else ''}", short))
    if not excl.empty:
        top = excl.groupby("stage")["rows_removed"].sum().sort_values(ascending=False)
        out.append((f"One step accounts for {top.iloc[0] / top.sum():.0%} of removals",
                    f"“{top.index[0].split(' ', 1)[-1].capitalize()}” removed {int(top.iloc[0]):,} raw rows (all metros)."))
    return out


def spatial(pairs: pd.DataFrame, bands: pd.DataFrame, rho: float) -> list[Insight]:
    out: list[Insight] = []
    if pairs.empty or bands.empty:
        return out
    b = bands[bands["Pairs"] > 0]
    if len(b) >= 2:
        first, last = b.iloc[0], b.iloc[-1]
        head = ("Similarity falls with distance" if rho < -0.1 else "Similarity rises with distance" if rho > 0.1
                else "No clear change with distance")
        out.append((head, f"Median r is {_fmt(first['Median r'], 2)} at {first['Distance band']} and "
                          f"{_fmt(last['Median r'], 2)} at {last['Distance band']}."))
    near = pairs[pairs["distance_km"] < 50]
    if len(near):
        share = (near["correlation"] >= 0.8).mean()
        use = ", so a neighbour can often stand in for a missing day" if share >= 0.6 else ""
        out.append((f"{share:.0%} of near pairs agree closely", f"r ≥ 0.8 among {len(near):,} pairs under 50 km{use}."))
    low = pairs[pairs["correlation"] < 0.3]
    if len(low) / len(pairs) >= 0.01:
        out.append((f"{len(low) / len(pairs):.0%} of pairs are weakly related",
                    f"r < 0.3 for {len(low):,} pairs, at a median distance of {_fmt(low['distance_km'].median(), 0)} km."))
    return out
