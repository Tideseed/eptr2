"""The data services of EPİAŞ's reporting service added in 1.5.1."""

import pytest

from eptr2.archive import fill_archive
from eptr2.mapping import settle
from eptr2.mapping.parameters import get_required_parameters
from eptr2.mapping.path import get_call_method, get_total_path
from eptr2.mapping.processing import get_postprocess_function
from eptr2.mapping.response import FIELD_DESCRIPTIONS, quirks, response_spec

AVERAGES = [f"{p}-avg-{g}" for p in ("mcp", "smp", "wap") for g in ("daily", "weekly", "monthly", "periods")]


@pytest.mark.parametrize(
    "key,method,path,params",
    [
        ("mcp-avg-periods", "POST", "mcp-average/data/default", ["start_date", "end_date"]),
        ("wap-avg-daily", "POST", "aof-average/data/daily", ["start_date", "end_date"]),
        ("mcp-smp-avg-monthly", "POST", "data/periodic-price-averages", []),
        ("eligible-meter-count-growth", "GET", "data/eligible-consumer-and-meter-increases", []),
        ("daily-prices-minmax", "POST", "data/daily-prices-min-max", ["date"]),
        ("aoptf", "POST", "market/data/avg-mcp-and-renewables-unit-cost", ["start_date", "end_date"]),
        ("ren-unit-cost-v1", "POST", "renewables/data/renewables-unit-cost", ["start_date", "end_date"]),
    ],
)
def test_request(key, method, path, params):
    assert (get_call_method(key), get_total_path(key)) == (method, "reporting-service/v1/" + path)
    assert get_required_parameters(key) == params


def test_existing_renewables_calls_keep_their_service():
    assert get_total_path("ren-unit-cost").startswith("electricity-service/v1/renewables/")


def test_dataframe_has_the_records_only():
    res = {"items": [{"date": "2026-12-01", "averageMcp": 1.0}], "statistics": [{"weightedAverage": 2.0}]}
    df = get_postprocess_function("mcp-avg-daily")(res, key="mcp-avg-daily")
    assert list(df.columns) == ["date", "averageMcp"]
    assert "statistics" in response_spec("mcp-avg-daily")["other"]


@pytest.mark.parametrize("key", [k for k in AVERAGES if k not in ("mcp-avg-daily", "wap-avg-monthly")])
def test_answers_beyond_the_requested_dates_are_not_archived(key):
    """They can hold unfinished periods after the end date, or be empty although there are data."""
    assert key in settle.NEVER_ARCHIVE
    with pytest.raises(ValueError, match="never archived"):
        fill_archive(key, "2026-01-01", "2026-01-31", eptr=None)


def test_smp_averages_say_when_they_are_empty():
    for key in ("smp-avg-monthly", "smp-avg-periods"):
        assert {"misleading_field_name", "empty_without_january_1"} <= {q["id"] for q in quirks(key)}


def test_daily_smp_average_says_when_it_is_empty():
    assert "empty_without_first_of_month" in {q["id"] for q in quirks("smp-avg-daily")}


@pytest.mark.parametrize("price", ["mcp", "smp", "wap"])
def test_wrong_half_year_and_year_rows_are_named(price):
    assert "wrong_half_year_and_year" in {q["id"] for q in quirks(f"{price}-avg-periods")}


def test_field_descriptions_reach_the_schema():
    for key, fields in FIELD_DESCRIPTIONS.items():
        got = response_spec(key)["record"]["fields"]
        assert {name: got[name]["desc"] for name in fields} == fields
