"""Plotly figure builders. Every function returns a go.Figure with a title,
axis labels with units, a legend where more than one series is drawn, and
hover templates. None of them colour-code more than three series at once.

`style` is the shared chart theme; colours come only from src/config.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import config as C


def style(fig: go.Figure, title: str, x: str | None = None, y: str | None = None, height: int = C.H_MAIN,
          legend: bool = True) -> go.Figure:
    """Apply the shared chart theme."""
    fig.update_layout(
        template="plotly_white",
        title={"text": title, "x": 0, "xanchor": "left", "font": {"size": 16, "color": C.NAVY}},
        font={"family": C.FONT, "size": 13, "color": C.INK},
        paper_bgcolor=C.SURFACE, plot_bgcolor=C.SURFACE, height=height,
        margin={"l": 8, "r": 12, "t": 60, "b": 8},
        hoverlabel={"bgcolor": C.SURFACE, "bordercolor": C.AXIS, "font": {"size": 13, "family": C.FONT, "color": C.INK}},
        showlegend=legend, barcornerradius=3,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.01, "xanchor": "left", "x": 0, "title_text": "",
                "font": {"size": 12}},
        modebar={"bgcolor": "rgba(255,255,255,0.8)", "color": C.INK2, "activecolor": C.PRIMARY},
    )
    axis = {"gridcolor": C.GRID, "linecolor": C.AXIS, "zeroline": False, "automargin": True,
            "title_font": {"color": C.INK2, "size": 12}, "tickfont": {"size": 12}}
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    if x is not None:
        fig.update_xaxes(title_text=x)
    if y is not None:
        fig.update_yaxes(title_text=y)
    return fig


def empty_figure(title: str, message: str = "No data for the current filter selection") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper",
                       font={"size": 14, "color": C.INK2})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, title, legend=False, height=300)


# ---------------------------------------------------------------- overview
def site_map(site_sum: pd.DataFrame) -> go.Figure:
    """US map of monitoring sites: colour = mean PM2.5, size = coverage."""
    title = "Monitoring sites by mean PM2.5 and coverage"
    d = site_sum.dropna(subset=["mean_pm25"])
    if d.empty:
        return empty_figure(title)
    cov = d["coverage_pct"].clip(lower=50)
    size = 7 + (cov - 50) / 50 * 10
    fig = go.Figure(go.Scattergeo(
        lon=d["lon"], lat=d["lat"], mode="markers",
        marker={"size": size, "color": d["mean_pm25"], "colorscale": C.MAP_SCALE, "cmin": float(d["mean_pm25"].min()),
                "cmax": float(d["mean_pm25"].max()), "line": {"width": 1, "color": C.SURFACE}, "opacity": 0.92,
                "colorbar": {"title": {"text": f"Site mean {C.PM}", "side": "top", "font": {"size": 12}},
                             "orientation": "h", "thickness": 9, "len": 0.42, "x": 0, "xanchor": "left",
                             "y": 0, "yanchor": "top", "tickfont": {"size": 11}, "nticks": 5}},
        customdata=np.stack([d["site_id"], d["metro"], d["mean_pm25"], d["coverage_pct"], d["n_days"],
                             d["setting"]], axis=1),
        hovertemplate=("<b>%{customdata[1]}</b> · site %{customdata[0]}<br>"
                       "Mean PM2.5: %{customdata[2]:.2f} µg/m³<br>Coverage: %{customdata[3]:.1f}%<br>"
                       "Observed days: %{customdata[4]:,}<br>Setting: %{customdata[5]}<extra></extra>"),
        name="Monitoring site"))
    fig.update_geos(scope="usa", projection_type="albers usa", showland=True, landcolor=C.LAND,
                    subunitcolor="#ffffff", countrycolor="#ffffff", showlakes=False, bgcolor=C.SURFACE)
    style(fig, title, legend=False, height=C.H_TOP)
    fig.update_layout(margin={"l": 0, "r": 0, "b": 46})
    return fig


def metro_rank_bar(summary: pd.DataFrame) -> go.Figure:
    """Horizontal ranked bars of mean PM2.5 per metro, with median markers."""
    title = "Mean daily PM2.5 by metro"
    if summary.empty:
        return empty_figure(title)
    d = summary.sort_values("mean")
    fig = go.Figure()
    fig.add_bar(y=d["metro"], x=d["mean"], orientation="h", name="Mean", marker_color=C.PRIMARY,
                text=d["mean"].map(lambda v: f"{v:.2f}"), textposition="outside", cliponaxis=False,
                customdata=np.stack([d["median"], d["n_sites"], d["n_days"]], axis=1),
                hovertemplate=("<b>%{y}</b><br>Mean: %{x:.2f} µg/m³<br>Median: %{customdata[0]:.2f} µg/m³<br>"
                               "Sites: %{customdata[1]}<br>Observed site-days: %{customdata[2]:,}<extra></extra>"))
    fig.add_scatter(y=d["metro"], x=d["median"], mode="markers", name="Median",
                    marker={"symbol": "diamond", "size": 9, "color": C.ACCENT, "line": {"width": 1.5, "color": C.SURFACE}},
                    hovertemplate="<b>%{y}</b><br>Median: %{x:.2f} µg/m³<extra></extra>")
    style(fig, title, x=C.PM, height=C.H_TOP)
    # width caps the bars when only a few metros are selected
    fig.update_traces(width=min(0.66, 0.12 * len(d) + 0.1), selector={"type": "bar"})
    fig.update_xaxes(rangemode="tozero", range=[0, float(d["mean"].max()) * 1.15])
    fig.update_yaxes(showgrid=False, ticksuffix="  ")
    return fig


def availability_donut(n_obs: int, n_miss: int) -> go.Figure:
    title = "Observed vs missing site-days"
    if n_obs + n_miss == 0:
        return empty_figure(title)
    tot = n_obs + n_miss
    fig = go.Figure(go.Pie(labels=[f"Observed  {n_obs:,} ({n_obs / tot:.2%})", f"Missing  {n_miss:,} ({n_miss / tot:.2%})"],
                           values=[n_obs, n_miss], hole=0.7, sort=False, direction="clockwise",
                           domain={"x": [0, 0.42], "y": [0, 1]},
                           marker={"colors": [C.PRIMARY, C.ACCENT], "line": {"color": C.SURFACE, "width": 2}},
                           textinfo="none", hovertemplate="%{label}<extra></extra>"))
    style(fig, title, height=190)
    fig.update_layout(legend={"orientation": "v", "x": 0.5, "y": 0.5, "yanchor": "middle", "font": {"size": 13}})
    fig.add_annotation(text=f"<b>{n_obs / tot:.1%}</b><br>coverage", x=0.21, y=0.5, xanchor="center", yanchor="middle",
                       showarrow=False, font={"size": 15})
    return fig


# ---------------------------------------------------------------- trends
def _facet_cols(n: int) -> int:
    """Panels per row, so ten metros fit in two rows."""
    return {1: 1, 2: 2, 3: 3, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4}.get(n, 5)


def _facets(metros: list[str]) -> tuple[go.Figure, int, int]:
    ncols = _facet_cols(len(metros))
    nrows = int(np.ceil(len(metros) / ncols))
    fig = make_subplots(rows=nrows, cols=ncols, shared_xaxes=True, shared_yaxes=True, subplot_titles=metros,
                        vertical_spacing=0.13 if nrows > 1 else 0, horizontal_spacing=0.018, y_title=C.PM)
    return fig, nrows, ncols


def _tidy_short_dates(fig: go.Figure, dates: pd.Series, monthly: bool) -> None:
    """Selections with one to three time points: label those points and pad the
    axis, which Plotly would otherwise zoom down to fractions of a second."""
    pts = sorted(pd.to_datetime(dates).unique())
    if len(pts) <= 3:
        pad = pd.Timedelta(days=15 if monthly else 2)
        fig.update_xaxes(tickmode="array", tickvals=pts, ticktext=[f"{p:%b %Y}" if monthly else f"{p:%d %b %Y}" for p in pts],
                         range=[pts[0] - pad, pts[-1] + pad])


def _style_facets(fig: go.Figure, title: str, dates: pd.Series, lo: float, hi: float, nrows: int, legend: bool) -> None:
    """Identical y-range in every panel, year ticks for long periods."""
    style(fig, title, legend=legend, height=370 if nrows == 1 else 210 * nrows + 40)
    fig.update_layout(margin={"l": 62, "r": 8, "b": 24})
    fig.update_yaxes(range=[min(0.0, lo), hi], nticks=5)
    if (dates.max() - dates.min()).days > 500:
        fig.update_xaxes(dtick="M12", tickformat="%Y", ticklabelmode="period")
    else:
        fig.update_xaxes(nticks=4, tickformat="%b\n%Y")
    fig.update_xaxes(showgrid=False)
    fig.update_annotations(font={"size": 13, "color": C.INK})


def trend_compare(ts: pd.DataFrame, order: list[str], freq_label: str, highlight: list[str]) -> go.Figure:
    """All metros on one axis: up to three highlighted (hue + dash), the rest
    as grey context lines that still identify themselves on hover."""
    title = f"{freq_label} PM2.5 by metro"
    if ts.empty:
        return empty_figure(title)
    metros = [m for m in order if m in set(ts["metro"])]
    highlight = [m for m in highlight if m in metros][:3]
    hover = ("<b>%{fullData.name}</b><br>%{x|" + ("%b %Y" if freq_label == "Monthly" else "%d %b %Y") + "}<br>"
             "Panel mean: %{y:.2f} µg/m³<br>Contributing sites: %{customdata[0]}<extra></extra>")
    fig = go.Figure()
    for m in [m for m in metros if m not in highlight]:
        d = ts[ts["metro"] == m]
        fig.add_scatter(x=d["period"], y=d["panel_mean"], mode="lines" if len(d) > 1 else "markers", name=m,
                        showlegend=False, opacity=0.75,
                        line={"color": C.NEUTRAL, "width": 1.2}, customdata=d[["n_sites"]].to_numpy(),
                        hovertemplate=hover)
    for i, m in enumerate(highlight):
        d = ts[ts["metro"] == m]
        fig.add_scatter(x=d["period"], y=d["panel_mean"], mode="lines" if len(d) > 1 else "markers", name=m,
                        line={"color": C.SERIES[i], "dash": C.DASHES[i], "width": 2.4},
                        customdata=d[["n_sites"]].to_numpy(), hovertemplate=hover)
    style(fig, title, x="Date", y=C.PM, height=C.H_TOP)
    fig.update_layout(showlegend=bool(highlight))
    pk = ts.loc[ts["panel_mean"].idxmax()]
    fig.add_annotation(x=pk["period"], y=pk["panel_mean"], ax=34, ay=-4, xanchor="left", arrowcolor=C.INK2, arrowwidth=1,
                       arrowhead=0, text=f"Peak: {pk['metro']}, {pk['panel_mean']:.1f}", font={"size": 12, "color": C.INK})
    fig.update_yaxes(range=[min(0.0, float(ts["panel_mean"].min())), float(ts["panel_mean"].max()) * 1.06])
    fig.update_xaxes(showgrid=False)
    _tidy_short_dates(fig, ts["period"], freq_label == "Monthly")
    return fig


def trend_lines(ts: pd.DataFrame, order: list[str], freq_label: str) -> go.Figure:
    """Panel-mean series as small multiples in one colour with each panel's
    peak marked; three metros or fewer share one axis instead."""
    title = f"{freq_label} PM2.5 by metro, shared scale"
    if ts.empty:
        return empty_figure(title)
    metros = [m for m in order if m in set(ts["metro"])]
    if len(metros) <= 3:
        return trend_compare(ts, order, freq_label, metros)
    fig, nrows, ncols = _facets(metros)
    traces, rows, cols = [], [], []
    for i, m in enumerate(metros):
        d = ts[ts["metro"] == m]
        pk = d.loc[d["panel_mean"].idxmax()]
        traces += [
            go.Scatter(x=d["period"], y=d["panel_mean"], mode="lines" if len(d) > 1 else "markers", name=m,
                       showlegend=False,
                       line={"color": C.PRIMARY, "width": 1.6 if freq_label == "Monthly" else 1.1},
                       customdata=d[["n_sites"]].to_numpy(),
                       hovertemplate=("<b>%{fullData.name}</b><br>%{x|%d %b %Y}<br>Panel mean: %{y:.2f} µg/m³"
                                      "<br>Contributing sites: %{customdata[0]}<extra></extra>")),
            go.Scatter(x=[pk["period"]], y=[pk["panel_mean"]], mode="markers+text", showlegend=False, hoverinfo="skip",
                       marker={"size": 6, "color": C.ACCENT}, text=[f"{pk['panel_mean']:.1f}"],
                       textposition="top center", textfont={"size": 11, "color": C.INK})]
        rows += [i // ncols + 1] * 2
        cols += [i % ncols + 1] * 2
    fig.add_traces(traces, rows=rows, cols=cols)  # one call: much faster than one per trace
    _style_facets(fig, title, ts["period"], float(ts["panel_mean"].min()), float(ts["panel_mean"].max()) * 1.18, nrows,
                  legend=False)
    _tidy_short_dates(fig, ts["period"], freq_label == "Monthly")
    return fig


def panel_ci(am: pd.DataFrame, order: list[str]) -> go.Figure:
    """Monthly panel mean with its 95% confidence interval (area_month)."""
    title = "Monthly panel mean with 95% confidence interval"
    if am.empty:
        return empty_figure(title)
    metros = [m for m in order if m in set(am["metro"])]
    fig, nrows, ncols = _facets(metros)
    traces, rows, cols = [], [], []
    for i, m in enumerate(metros):
        d = am[am["metro"] == m].sort_values("month_start")
        traces += [
            go.Scatter(x=pd.concat([d["month_start"], d["month_start"][::-1]]),
                       y=pd.concat([d["ci_high"], d["ci_low"][::-1]]), fill="toself", mode="lines",
                       line={"width": 0}, fillcolor=C.PRIMARY_FILL, hoverinfo="skip",
                       name="95% confidence interval", legendgroup="ci", showlegend=i == 0),
            go.Scatter(x=d["month_start"], y=d["panel_mean"], mode="lines" if len(d) > 6 else "lines+markers",
                       name="Panel mean", legendgroup="mean", showlegend=i == 0,
                       line={"color": C.PRIMARY, "width": 1.8},
                       # a band needs two months; a single one gets an error bar
                       error_y=None if len(d) > 1 else {"type": "data", "symmetric": False, "color": C.PRIMARY,
                                                        "array": d["ci_high"] - d["panel_mean"],
                                                        "arrayminus": d["panel_mean"] - d["ci_low"]},
                       customdata=np.stack([d["ci_low"], d["ci_high"], d["n_sites"]], axis=1),
                       hovertemplate=(f"<b>{m}</b><br>%{{x|%b %Y}}<br>Panel mean: %{{y:.2f}} µg/m³<br>"
                                      "95% CI: %{customdata[0]:.2f} – %{customdata[1]:.2f}<br>"
                                      "Sites: %{customdata[2]}<extra></extra>"))]
        rows += [i // ncols + 1] * 2
        cols += [i % ncols + 1] * 2
    fig.add_traces(traces, rows=rows, cols=cols)
    _style_facets(fig, title, am["month_start"], float(am["ci_low"].min()), float(am["ci_high"].max()) * 1.05, nrows,
                  legend=True)
    _tidy_short_dates(fig, am["month_start"], True)
    fig.update_layout(legend={"y": 1.0 + 0.16 / nrows})
    return fig


def heatmap(mat: pd.DataFrame, title: str, x_label: str | None, y_label: str | None, z_label: str = C.UNIT,
            x_ticktext: list[str] | None = None, fmt: str = ".1f", colorscale=None, zmin=None, zmax=None,
            hover_z: str = "Mean PM2.5: %{z:.2f} µg/m³", height: int | None = None) -> go.Figure:
    """Matrix with the value printed in every cell."""
    if mat is None or mat.empty:
        return empty_figure(title)
    fig = go.Figure(go.Heatmap(
        z=mat.to_numpy(float), x=x_ticktext or [str(c) for c in mat.columns], y=[str(i) for i in mat.index],
        colorscale=colorscale or C.CELL_SCALE, zmin=zmin, zmax=zmax, xgap=2, ygap=2,
        texttemplate=f"%{{z:{fmt}}}", textfont={"size": 12},
        colorbar={"title": {"text": z_label, "font": {"size": 12}}, "thickness": 10, "outlinewidth": 0,
                  "tickfont": {"size": 11}},
        hovertemplate=f"<b>%{{y}}</b> · %{{x}}<br>{hover_z}<extra></extra>"))
    style(fig, title, x=x_label, y=y_label, legend=False, height=height or max(220, 34 * len(mat) + 80))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(showgrid=False, type="category")
    return fig


# ---------------------------------------------------------------- distributions
def histogram(values: pd.Series, flagged: pd.Series | None, log_y: bool, x_max: float | None, nbins: int = 120) -> go.Figure:
    """Histogram of daily PM2.5 with flagged outliers overlaid in a second
    colour (overlay, not stack, so heights stay correct on a log axis). Bins are
    counted here, so the browser receives ~240 bars instead of ~130,000 values."""
    title = "Distribution of daily PM2.5"
    if values.empty:
        return empty_figure(title)
    hi = float(values.max()) if x_max is None else x_max
    lo = min(0.0, float(values.min()))
    if hi <= lo:
        hi = lo + 1.0
    edges = np.linspace(lo, hi, nbins + 1)
    groups = [("Not flagged", values if flagged is None else values[~flagged], C.PRIMARY)]
    if flagged is not None and flagged.any():
        groups.append(("Flagged outlier", values[flagged], C.ACCENT))
    fig = go.Figure()
    for name, v, colour in groups:
        n, _ = np.histogram(v, bins=edges)
        fig.add_bar(x=(edges[:-1] + edges[1:]) / 2, y=n, width=edges[1] - edges[0], name=name, marker_color=colour,
                    marker_line_width=0, opacity=0.85, customdata=np.stack([edges[:-1], edges[1:]], axis=1),
                    hovertemplate=(f"{name}<br>%{{customdata[0]:.1f}}–%{{customdata[1]:.1f}} µg/m³<br>"
                                   "Site-days: %{y:,}<extra></extra>"))
    style(fig, title, x=C.PM, y="Site-days" + (" (log scale)" if log_y else ""), height=C.H_MAIN)
    fig.update_layout(barmode="overlay", bargap=0, barcornerradius=0)
    med = float(values.median())
    fig.add_vline(x=med, line={"color": C.INK, "width": 1.2, "dash": "dot"})
    fig.add_annotation(x=med, y=1, yref="paper", yanchor="top", xanchor="left", xshift=6, showarrow=False,
                       text=f"Median {med:.1f}", font={"size": 12}, bgcolor="rgba(255,255,255,0.85)")
    if log_y:
        fig.update_yaxes(type="log", dtick=1)
    fig.update_xaxes(range=[lo, hi], showgrid=False)
    return fig


def box_plot(bs: pd.DataFrame, by: str, x_label: str, order: list, focus: bool = False) -> go.Figure:
    """Pre-computed Tukey box plots. The maximum of each group is marked, or,
    with focus=True, left to the hover text so the boxes fill the axis."""
    title = f"Daily PM2.5 spread by {x_label.lower()}"
    if bs.empty:
        return empty_figure(title)
    d = bs.set_index(by).reindex([o for o in order if o in set(bs[by])]).reset_index()
    labels = [str(v) for v in d[by]]
    horizontal = by == "metro"  # metro names read better on the vertical axis
    pos, val = ("y", "x") if horizontal else ("x", "y")
    fig = go.Figure()
    fig.add_trace(go.Box(**{pos: labels}, orientation="h" if horizontal else "v", q1=d["q1"], median=d["median"],
                         q3=d["q3"], lowerfence=d["lower"], upperfence=d["upper"], mean=d["mean"],
                         name="Q1–Q3, median and 1.5 × IQR whiskers", marker_color=C.PRIMARY, fillcolor=C.PRIMARY_FILL,
                         line={"width": 1.5}, boxmean=True, hoverinfo="skip"))
    # one invisible point per box carries a single, complete tooltip
    fig.add_scatter(**{pos: labels, val: d["median"]}, mode="markers", showlegend=False, marker={"size": 26, "opacity": 0},
                    customdata=d[["q1", "median", "q3", "mean", "max", "n", "n_beyond"]].to_numpy(),
                    hovertemplate=(f"<b>%{{{pos}}}</b><br>Median: %{{customdata[1]:.2f}} µg/m³<br>"
                                   "Q1–Q3: %{customdata[0]:.2f} – %{customdata[2]:.2f}<br>Mean: %{customdata[3]:.2f}<br>"
                                   "Maximum: %{customdata[4]:.1f}<br>Site-days: %{customdata[5]:,.0f}<br>"
                                   "Beyond whiskers: %{customdata[6]:,.0f}<extra></extra>"))
    if not focus:
        fig.add_scatter(**{pos: labels, val: d["max"]}, mode="markers", name="Maximum", hoverinfo="skip",
                        marker={"symbol": "x-thin", "size": 9, "line": {"width": 2, "color": C.ACCENT}})
    style(fig, title, height=C.H_MAIN, **({"x": C.PM, "y": None} if horizontal else {"x": x_label, "y": C.PM}))
    val_axis, cat_axis = (fig.update_xaxes, fig.update_yaxes) if horizontal else (fig.update_yaxes, fig.update_xaxes)
    val_axis(range=box_zoom_range(bs)) if focus else val_axis(rangemode="tozero")
    cat_axis(showgrid=False, type="category")
    if horizontal:
        fig.update_yaxes(autorange="reversed", ticksuffix="  ")
    return fig


def box_zoom_range(bs: pd.DataFrame) -> list[float]:
    """Value range that shows boxes and whiskers but not the extreme maxima."""
    if bs.empty:
        return [0, 1]
    return [min(0.0, float(bs["lower"].min())), float(bs["upper"].max()) * 1.1]


def bar(df: pd.DataFrame, x: str, y: str, title: str, x_label: str | None, y_label: str, hover: str,
        color: str = C.PRIMARY, horizontal: bool = False, text_fmt: str | None = None,
        log: bool = False, height: int = C.H_HALF, customdata: list[str] | None = None) -> go.Figure:
    """Single-series bar chart (no legend needed)."""
    if df.empty:
        return empty_figure(title)
    kw = {"y": df[x], "x": df[y], "orientation": "h"} if horizontal else {"x": df[x], "y": df[y]}
    fig = go.Figure(go.Bar(**kw, marker_color=color, hovertemplate=hover + "<extra></extra>",
                           customdata=df[customdata].to_numpy() if customdata else None,
                           text=df[y].map(lambda v: format(v, text_fmt)) if text_fmt else None,
                           textposition="outside" if text_fmt else None, cliponaxis=False,
                           textfont={"size": 12}, constraintext="none", textangle=0))
    style(fig, title, x=y_label if horizontal else x_label, y=x_label if horizontal else y_label,
          legend=False, height=height)
    fig.update_layout(bargap=0.32 if len(df) > 2 else 0.55)
    val_axis, cat_axis = (fig.update_xaxes, fig.update_yaxes) if horizontal else (fig.update_yaxes, fig.update_xaxes)
    v = pd.to_numeric(df[y])
    vmax = float(v.max())
    # headroom so value labels outside the bars are not clipped
    if log:
        vmin = float(v[v > 0].min()) if (v > 0).any() else 1.0
        room = (0.9 if horizontal else 0.35) if text_fmt else 0.1
        val_axis(type="log", dtick=1, range=[np.log10(vmin) - 0.3, np.log10(max(vmax, 1.0)) + room])
    else:
        val_axis(range=[0, vmax * (1.15 if text_fmt else 1.05) if vmax > 0 else 1])
    cat_axis(type="category", showgrid=False)
    if horizontal:
        fig.update_yaxes(ticksuffix="  ")
    return fig


def site_scatter(site_sum: pd.DataFrame, x: str, x_label: str) -> go.Figure:
    """Site mean PM2.5 against a site attribute, by location setting
    (three settings: hue + marker symbol)."""
    title = f"Site mean PM2.5 vs {x_label.split(' (')[0].lower()}"
    d = site_sum.dropna(subset=["mean_pm25", x])
    if d.empty:
        return empty_figure(title)
    fig = go.Figure()
    for i, s in enumerate(sorted(d["setting"].unique())):
        g = d[d["setting"] == s]
        fig.add_scatter(x=g[x], y=g["mean_pm25"], mode="markers", name=s.replace(" And ", " and "),
                        marker={"color": C.SERIES[i % 3], "symbol": C.SYMBOLS[i % 3], "size": 10,
                                "line": {"width": 1.2, "color": C.SURFACE}},
                        customdata=np.stack([g["site_id"], g["metro"], g["coverage_pct"]], axis=1),
                        hovertemplate=("<b>%{customdata[1]}</b> · site %{customdata[0]}<br>"
                                       f"{x_label}: %{{x:,.1f}}<br>Mean PM2.5: %{{y:.2f}} µg/m³<br>"
                                       "Coverage: %{customdata[2]:.1f}%<extra></extra>"))
    style(fig, title, x=x_label, y=f"Site mean {C.PM}", height=C.H_MAIN)
    fig.update_yaxes(rangemode="tozero")
    return fig


# ---------------------------------------------------------------- data quality
def missing_heatmap(mat: pd.DataFrame, period: str, by_site: bool) -> go.Figure:
    """Share of missing days per row (site or metro) and week or month. Site
    rows are labelled once per metro; the site ID is in the hover text."""
    title = f"Share of missing days per {'site' if by_site else 'metro'} and {period}"
    if mat.empty:
        return empty_figure(title)
    rows = [str(r) for r in mat.index]
    fig = go.Figure(go.Heatmap(
        z=mat.to_numpy(float), x=list(mat.columns), y=rows, colorscale=C.MISSING_SCALE, zmin=0,
        zmax=1 if by_site else max(0.05, float(np.nanmax(mat.to_numpy(float)))), ygap=1 if by_site else 2,
        colorbar={"title": {"text": "Missing", "font": {"size": 12}}, "tickformat": ".0%", "thickness": 10,
                  "outlinewidth": 1, "outlinecolor": C.AXIS, "tickfont": {"size": 11}},
        hovertemplate=f"<b>%{{y}}</b><br>{period.capitalize()} starting %{{x|%d %b %Y}}<br>"
                      "Missing: %{z:.0%} of days<extra></extra>"))
    style(fig, title, x=f"{period.capitalize()} starting", legend=False,
          height=min(560, max(200, 22 * len(mat) + 90)) if by_site else max(200, 34 * len(mat) + 80))
    fig.update_xaxes(showgrid=False)
    if mat.shape[1] == 1:  # one period: a labelled category, not a date axis with sub-second ticks
        fig.data[0].x = [f"{pd.Timestamp(mat.columns[0]):%d %b %Y}"]
        fig.data[0].hovertemplate = fig.data[0].hovertemplate.replace("%{x|%d %b %Y}", "%{x}")
        fig.update_xaxes(type="category")
    fig.update_yaxes(type="category", range=[len(rows) - 0.5, -0.5], showgrid=False)
    if by_site:
        metros = [r.split(" · ")[0] for r in rows]
        spans = [(m, metros.index(m), metros.index(m) + metros.count(m)) for m in dict.fromkeys(metros)]
        fig.update_yaxes(tickmode="array", tickvals=[rows[(a + b - 1) // 2] for _, a, b in spans],
                         ticktext=[f"{m}  " for m, _, _ in spans])
        for _, a, _ in spans[1:]:
            fig.add_hline(y=a - 0.5, line={"color": C.INK2, "width": 0.8})
    else:
        fig.update_yaxes(ticksuffix="  ")
    return fig


# ---------------------------------------------------------------- spatial
def distance_scatter(pairs: pd.DataFrame, bins: pd.DataFrame) -> go.Figure:
    title = "Correlation of daily PM2.5 between sites vs distance"
    if pairs.empty:
        return empty_figure(title)
    fig = go.Figure()
    # fewer pairs get larger, more opaque points
    dense = len(pairs) > 2500
    fig.add_trace(go.Scattergl(
        x=pairs["distance_km"], y=pairs["correlation"], mode="markers", name="Site pair",
        marker={"size": 4 if dense else 6, "color": C.PRIMARY, "opacity": 0.2 if dense else 0.4},
        customdata=np.stack([pairs["site_a"], pairs["metro_a"], pairs["site_b"], pairs["metro_b"],
                             pairs["n_overlap"], pairs["pair_type"]], axis=1),
        hovertemplate=("<b>r = %{y:.2f}</b> at %{x:.0f} km<br>%{customdata[1]} (%{customdata[0]})<br>"
                       "%{customdata[3]} (%{customdata[2]})<br>%{customdata[5]} · %{customdata[4]:,} shared days"
                       "<extra></extra>")))
    if not bins.empty:
        # WebGL traces always draw above SVG traces, so the trend layers are
        # WebGL too; otherwise the dense point cloud would hide them.
        fig.add_trace(go.Scattergl(x=pd.concat([bins["mid_km"], bins["mid_km"][::-1]]),
                                   y=pd.concat([bins["q3"], bins["q1"][::-1]]), fill="toself", mode="lines",
                                   line={"width": 1, "color": C.ACCENT, "dash": "dot"},
                                   fillcolor=C.ACCENT_FILL, hoverinfo="skip", name="Middle 50% of pairs"))
        fig.add_trace(go.Scattergl(x=bins["mid_km"], y=bins["median"], mode="lines+markers", name="Median per 25 km",
                                   line={"color": C.ACCENT, "width": 3.5},
                                   marker={"symbol": "diamond", "size": 9, "line": {"width": 1.5, "color": C.SURFACE}},
                                   customdata=np.stack([bins["band"], bins["n_pairs"]], axis=1),
                                   hovertemplate=("<b>%{customdata[0]}</b><br>Median r: %{y:.2f}<br>"
                                                  "Pairs: %{customdata[1]:,}<extra></extra>")))
    style(fig, title, x="Distance between sites (km)", y="Pearson correlation (r)", height=415)
    fig.update_yaxes(range=[min(0.0, float(pairs["correlation"].min()) - 0.05), 1.02])
    fig.update_xaxes(range=[0, C.DIST_MAX_KM], showgrid=False)
    return fig


def band_box(pairs: pd.DataFrame, bands: list[str], labels_col: str = "band") -> go.Figure:
    title = "Correlation by distance band and pair type"
    if pairs.empty:
        return empty_figure(title)
    fig = go.Figure()
    types = ["Same metro", "Different metros", "Cohort–donor"]
    for i, t in enumerate(types):  # colour follows the pair type, whatever is selected
        g = pairs[pairs["pair_type"] == t]
        if len(g):
            fig.add_box(x=g[labels_col].astype(str), y=g["correlation"], name=t, marker_color=C.SERIES[i],
                        boxpoints=False, line={"width": 1.5})
    style(fig, title, x="Distance between sites", y="Pearson correlation (r)", height=C.H_MAIN)
    fig.update_layout(boxmode="group", showlegend=True)
    fig.update_xaxes(categoryorder="array", categoryarray=bands, showgrid=False)
    return fig
