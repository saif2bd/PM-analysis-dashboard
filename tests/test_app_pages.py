"""Headless smoke tests: every page renders without exceptions, with default
and with restrictive / empty filters (Streamlit AppTest)."""
import pytest
from streamlit.testing.v1 import AppTest

from src import config as C
from src import filters as F

PAGES = ["app_pages/1_Overview.py", "app_pages/2_Trends_and_Seasonality.py", "app_pages/3_Distribution_and_Comparison.py",
         "app_pages/4_Data_Quality_and_Missingness.py", "app_pages/5_Spatial_Relationships.py",
         "app_pages/6_Dataset_Methods_and_Evaluation.py"]
APP = str(C.APP_DIR / "app.py")


def run(page: str | None = None, **state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    if page:
        at.switch_page(page)
        at.run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page):
    at = run(page)
    assert not at.exception, [e.message for e in at.exception]
    assert at.title, "page has no title"


def test_overview_has_kpis_and_title():
    at = run()
    assert not at.exception
    assert at.title[0].value == C.DASHBOARD_TITLE
    labels = [m.label for m in at.metric]
    for want in ["Monitoring sites", "Observed site-days", "Coverage", "Mean PM2.5",
                 "Median PM2.5", "Flagged outliers"]:
        assert want in labels
    assert any(c.value == "in 10 metros" for c in at.caption)


def test_metro_filter_changes_kpis():
    at = run(f_metros=["Boston"])
    assert not at.exception
    sites = next(m for m in at.metric if m.label == "Monitoring sites")
    assert sites.value == "8"


@pytest.mark.parametrize("page", PAGES)
def test_empty_selection_warns_without_error(page):
    at = run(page, f_metros=[])
    assert not at.exception, [e.message for e in at.exception]
    if "6_" not in page:
        assert at.warning, "expected an empty-selection warning"


@pytest.mark.parametrize("page", PAGES[:5])
def test_restrictive_filters(page):
    from datetime import date
    at = run(page, f_metros=["Las Vegas", "Phoenix"], f_dates=(date(2023, 6, 1), date(2023, 8, 31)),
             f_months=[7], f_outliers=False)
    assert not at.exception, [e.message for e in at.exception]


def test_reset_button_restores_defaults():
    at = run(f_metros=["Boston"])
    at.button[0].click().run()
    assert set(at.session_state["f_metros"]) == set(at.session_state["all_metros"])
    assert at.session_state["f_mode"] == F.ALL_MODE


def sites_kpi(at):
    return next(m for m in at.metric if m.label == "Monitoring sites").value


def test_sidebar_metro_modes():
    """All metros shows no chips; choosing starts short and is remembered."""
    at = run()
    assert "f_metros" not in [m.key for m in at.sidebar.multiselect]
    at.sidebar.segmented_control(key="f_mode").set_value(F.PICK_MODE).run()
    assert len(at.session_state["active_filters"].metros) == F.N_START
    at.sidebar.multiselect(key="f_metros").set_value(["Boston"]).run()
    assert sites_kpi(at) == "8"
    at.sidebar.segmented_control(key="f_mode").set_value(F.ALL_MODE).run()
    assert sites_kpi(at) == "92"
    at.sidebar.segmented_control(key="f_mode").set_value(F.PICK_MODE).run()
    assert at.session_state["active_filters"].metros == ["Boston"]


def test_filters_persist_across_pages():
    at = run("app_pages/2_Trends_and_Seasonality.py", f_metros=["Boston", "Phoenix"])
    for page in PAGES[2:5] + PAGES[:1]:
        at.switch_page(page)
        at.run()
        assert not at.exception, [e.message for e in at.exception]
        assert at.session_state["active_filters"].metros == ["Boston", "Phoenix"]


@pytest.mark.parametrize("page", PAGES[:5])
def test_single_day_single_site(page):
    """Near-empty selections: one site, one day."""
    from datetime import date
    at = run(page, f_metros=["Boston"], f_dates=(date(2023, 6, 7), date(2023, 6, 7)), f_sites=["250250042"])
    assert not at.exception, [e.message for e in at.exception]

