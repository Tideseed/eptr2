"""PTF and SMF have separate ceilings from 2027-01-01 (EPDK Decision 15201): PTF 7,500, SMF 6,000 TL/MWh.

With SMF at its ceiling and PTF higher, the prices do not show the system direction: a given direction is kept and the
default is an energy deficit. The 1.05 surcharge applies only with PTF at its ceiling
(DUY Art. 110/1); before 2027 either price at the common ceiling triggers it.
"""

import warnings

import pytest

from eptr2.util.costs import (
    calculate_diff_costs_by_contract,
    calculate_imbalance_costs,
    calculate_imbalance_prices,
    calculate_unit_imbalance_cost_by_contract,
    calculate_unit_imbalance_price_2026,
    calculate_unit_imbalance_price_by_contract,
    calculate_unit_price_and_costs_by_contract,
)

C27, D27 = "PH27010112", "2027-01-01T12:00:00+03:00"
C26, D26 = "PH26123112", "2026-12-31T12:00:00+03:00"

# PTF 7000, SMF 6000 (at its ceiling): no surcharge, PTF is below 7500
DEFICIT = {"pos_imb_price": 5820.0, "neg_imb_price": 7420.0}  # 6000 x 0.97, 7000 x 1.06
SURPLUS = {"pos_imb_price": 5640.0, "neg_imb_price": 7210.0}  # 6000 x 0.94, 7000 x 1.03
BALANCED = {"pos_imb_price": 5820.0, "neg_imb_price": 7210.0}


@pytest.fixture(autouse=True)
def _no_warnings():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        yield


@pytest.mark.parametrize(
    "direction, expected",
    [(None, DEFICIT), (-1, DEFICIT), ("Enerji Açığı", DEFICIT), (1, SURPLUS), ("Enerji Fazlası", SURPLUS), (0, BALANCED)],
)
def test_smp_at_its_ceiling_keeps_the_given_direction_and_defaults_to_deficit(direction, expected):
    assert calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=6000, system_direction=direction) == expected
    assert calculate_unit_imbalance_price_2026(mcp=7000, smp=6000, sd_sign=direction) == expected
    prices = [{"date": D27, "mcp": 7000, "smp": 6000, "system_direction": direction}]
    if direction is None:
        with pytest.warns(UserWarning, match="SMP ceiling as an energy deficit"):
            row = calculate_imbalance_prices(prices=prices, return_df=False)[0]
    else:
        row = calculate_imbalance_prices(prices=prices, return_df=False)[0]
    assert {k: row[k] for k in expected} == expected
    assert (row["ceil_price"], row["smp_ceil_price"]) == (7500.0, 6000.0)


def test_every_by_contract_helper_uses_both_ceilings():
    unit = calculate_unit_imbalance_cost_by_contract(C27, mcp=7000, smp=6000)
    assert unit == {"unit_pos_imb_cost": 1180.0, "unit_neg_imb_cost": 420.0}
    both = calculate_unit_price_and_costs_by_contract(C27, mcp=7000, smp=6000)
    assert {k: both[k] for k in DEFICIT} == DEFICIT
    diff = calculate_diff_costs_by_contract(
        forecast=100, actual=90, is_producer=True, contract=C27, mcp=7000, smp=6000, production_source="wind"
    )
    assert diff["imb_cost"] == 4200.0
    cost = calculate_imbalance_costs(
        actual=90, forecast=100, date=D27, category="wind", prices=[{"date": D27, "mcp": 7000, "smp": 6000, "system_direction": -1}],
        return_df=False,
    )[0]
    assert cost["imb_cost"] == 4200.0


def test_below_the_smp_ceiling_prices_still_decide():
    surplus = {"pos_imb_price": 5639.99, "neg_imb_price": 7210.0}  # 5999.99 x 0.94, 7000 x 1.03
    assert calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=5999.99) == surplus
    with pytest.warns(UserWarning, match="Inconsistent system_direction"):
        assert calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=5999.99, sd_sign=-1) == surplus


@pytest.mark.parametrize(
    "mcp, smp, neg",
    [
        (7500, 5000, 7500 * 1.03 * 1.05),  # PTF at its ceiling
        (7500, 6000, 7500 * 1.06 * 1.05),  # both at their ceilings: deficit by default
        (5000, 6000, 6000 * 1.06),  # SMF at its ceiling: no surcharge
        (6000, 6000, 6000 * 1.06),  # equal at the SMF ceiling: deficit by default
        (7400, 5900, 7400 * 1.03),
        (4500, 4400, 4500 * 1.03),  # the 2026 ceiling has no meaning in 2027
    ],
)
def test_surcharge_only_when_mcp_is_at_its_ceiling(mcp, smp, neg):
    assert calculate_unit_imbalance_price_by_contract(C27, mcp=mcp, smp=smp)["neg_imb_price"] == pytest.approx(neg)


def test_prices_above_their_own_ceiling_are_rejected():
    with pytest.raises(ValueError, match="MCP 7500.01 is above ceiling price 7500"):
        calculate_unit_imbalance_price_by_contract(C27, mcp=7500.01, smp=100)
    with pytest.raises(ValueError, match="SMP 6000.01 is above ceiling price 6000"):
        calculate_unit_imbalance_price_by_contract(C27, mcp=100, smp=6000.01)


def test_2026_hours_are_unchanged():
    at_cap = calculate_unit_imbalance_price_by_contract(C26, mcp=4500, smp=4500)
    assert at_cap == {"pos_imb_price": 4365.0, "neg_imb_price": 5008.5}
    ## one ceiling for both prices: SMP at it is enough
    assert calculate_unit_imbalance_price_by_contract(C26, mcp=4000, smp=4500)["neg_imb_price"] == 5008.5
    with pytest.raises(ValueError, match="SMP 4600 is above ceiling price 4500"):
        calculate_unit_imbalance_price_by_contract(C26, mcp=4500, smp=4600)


def test_a_ceiling_of_none_means_the_ceiling_of_the_hour():
    for f in (calculate_unit_imbalance_price_by_contract, calculate_unit_price_and_costs_by_contract):
        d = f(C26, mcp=4500, smp=4000, ceil_price=None, floor_price=None)
        assert (d["pos_imb_price"], d["neg_imb_price"]) == (3760.0, 4866.75)
        with pytest.raises(ValueError, match="MCP 5000 is above ceiling price 4500"):
            f(C26, mcp=5000, smp=4000, ceil_price=None)


@pytest.mark.parametrize("mcp, smp, warned", [(6000, 6000, True), (7000, 6000, True), (3000, 3000, True), (7000, 5000, False)])
def test_warning_only_where_the_prices_do_not_show_the_direction(mcp, smp, warned):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        calculate_imbalance_prices(prices=[{"date": D27, "mcp": mcp, "smp": smp}], return_df=False)
    assert any("no system direction" in str(w.message) for w in caught) is warned


def test_explicit_ceilings():
    ## the 2027 MCP ceiling given explicitly (the workaround for eptr2 <= 1.4.4) keeps the SMP ceiling of the hour
    assert calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=6000, ceil_price=7500) == DEFICIT
    ## any other explicit ceiling counts for both prices, as before
    one_cap = calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=6000, ceil_price=8000)
    assert one_cap == {"pos_imb_price": 5640.0, "neg_imb_price": 7210.0}
    own = calculate_unit_imbalance_price_by_contract(C27, mcp=7000, smp=6500, smp_ceil_price=6500)
    assert own["neg_imb_price"] == 7420.0


def test_range_over_new_year_uses_each_hours_ceilings():
    rows = calculate_imbalance_prices(
        prices=[{"date": D26, "mcp": 4500, "smp": 4400}, {"date": D27, "mcp": 4500, "smp": 4400}], return_df=False
    )
    assert [(r["ceil_price"], r["smp_ceil_price"]) for r in rows] == [(4500.0, 4500.0), (7500.0, 6000.0)]
    assert [r["neg_imb_price"] for r in rows] == [4866.75, 4635.0]


def test_published_prices_above_the_known_ceiling_do_not_stop_the_range():
    row = calculate_imbalance_prices(
        prices=[{"date": D27, "mcp": 9000, "smp": 8000, "positiveImbalance": 7520, "negativeImbalance": 9733.5}],
        return_df=False,
    )[0]
    assert (row["pos_imb_price"], row["neg_imb_price"], row["imb_price_source"]) == (7520, 9733.5, "published")
