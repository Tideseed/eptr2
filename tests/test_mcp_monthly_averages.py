"""Monthly simple and weighted average MCP from the `statistic` part of the mcp response (no credentials needed)."""

import pytest

from eptr2.composite import get_mcp_monthly_averages

OCT = {
    "priceAvg": 2925.47,
    "priceUsdAvg": 59.31,
    "priceEurAvg": 52.87,
    "ptfWeightedAvg": 3020.25,
    "ptfUsdWeightedAvg": 61.24,
    "ptfEurWeightedAvg": 54.59,
}


class Client:
    def __init__(self, answers):
        self.answers = answers
        self.requests = []

    def call(self, key, start_date, end_date, **kwargs):
        assert key == "mcp"
        assert kwargs["postprocess"] is False  # the DataFrame has no statistic
        self.requests.append((start_date, end_date))
        return self.answers.get(start_date[:7])


def _items(month, n):
    return [{"date": f"{month}-01T{h:02d}:00:00+03:00", "price": 1.0} for h in range(n)]


def test_one_request_per_month_and_columns():
    client = Client({m: {"items": _items(m, 24), "statistic": OCT} for m in ("2026-12", "2027-01")})
    df = get_mcp_monthly_averages("2026-12-01", "2027-01-31", eptr=client)
    assert client.requests == [("2026-12-01", "2026-12-31"), ("2027-01-01", "2027-01-31")]
    assert list(df["period"]) == ["2026-12-01", "2027-01-01"]
    row = df.iloc[0]
    assert (row["mcp"], row["mcp_usd"], row["mcp_eur"]) == (2925.47, 59.31, 52.87)
    assert (row["mcp_weighted"], row["mcp_weighted_usd"], row["mcp_weighted_eur"]) == (3020.25, 61.24, 54.59)


def test_partial_months_request_only_the_range():
    client = Client({})
    get_mcp_monthly_averages("2026-10-15", "2026-11-03", eptr=client)
    assert client.requests == [("2026-10-15", "2026-10-31"), ("2026-11-01", "2026-11-03")]


@pytest.mark.parametrize("empty", [None, {}, {"items": []}, {"items": [], "statistic": None}])
def test_months_without_prices_have_no_row(empty):
    client = Client({"2026-10": {"items": _items("2026-10", 24), "statistic": OCT}, "2026-11": empty})
    df = get_mcp_monthly_averages("2026-10-01", "2026-11-30", eptr=client)
    assert list(df["period"]) == ["2026-10-01"]


def test_no_prices_at_all_keeps_the_columns():
    df = get_mcp_monthly_averages("2026-10-01", "2026-10-31", eptr=Client({}))
    assert df.empty and {"period", "hours", "mcp", "mcp_weighted"} <= set(df.columns)


def test_hours_count_each_hour_once_and_skip_missing_prices():
    items = _items("2026-10", 24) + _items("2026-10", 1) + [{"date": "2026-10-02T00:00:00+03:00", "price": None}]
    df = get_mcp_monthly_averages("2026-10-01", "2026-10-02", eptr=Client({"2026-10": {"items": items, "statistic": OCT}}))
    assert df.iloc[0]["hours"] == 24


def test_timestamps_with_a_time_zone_count_as_dates():
    client = Client({})
    get_mcp_monthly_averages("2026-10-15T00:00:00+03:00", "2026-11-02", eptr=client)
    assert client.requests == [("2026-10-15", "2026-10-31"), ("2026-11-01", "2026-11-02")]


def test_end_before_start():
    with pytest.raises(ValueError):
        get_mcp_monthly_averages("2026-11-01", "2026-10-01", eptr=Client({}))


def test_missing_statistic_gives_nulls():
    client = Client({"2026-10": {"items": _items("2026-10", 24), "statistic": None}})
    df = get_mcp_monthly_averages("2026-10-01", "2026-10-31", eptr=client)
    assert df.iloc[0]["hours"] == 24
    assert df[["mcp", "mcp_weighted", "mcp_weighted_eur"]].isna().all(axis=None)


def test_with_a_real_client(monkeypatch):
    """The arguments pass EPTR2.call's own checks (strict_params) and the raw answer comes back."""
    from tests.test_mcp_smp_imb_duplicates import _client

    eptr = _client(monkeypatch, [])
    import json
    from types import SimpleNamespace

    import eptr2.main as main

    body = json.dumps({"items": _items("2026-10", 24), "page": None, "statistic": OCT}).encode()
    monkeypatch.setattr(main, "transparency_call", lambda *a, **kw: SimpleNamespace(data=body, status=200))
    df = get_mcp_monthly_averages("2026-10-01", "2026-10-31", eptr=eptr)
    assert (df.iloc[0]["mcp"], df.iloc[0]["mcp_weighted"]) == (2925.47, 3020.25)
