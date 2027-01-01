from eptr2.main import DEFAULT_COMPOSITE_BACKOFF, DEFAULT_COMPOSITE_RETRIES, DEFAULT_COMPOSITE_TIMEOUT
import logging
from eptr2 import EPTR2
from eptr2.util.costs import (
    calculate_unit_kupst_cost_by_contract,
)
from eptr2.util.time import iso_to_contract

import pandas as pd


logger = logging.getLogger(__name__)


def get_hourly_price_and_cost_data(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    include_wap: bool = True,
    add_kupst_cost: bool = True,
    verbose: bool = False,
    include_contract_symbol: bool = True,
    timeout: int = 10,
    add_unit_prefix_to_cost_colnames: bool = False,
    **kwargs,
):
    """
    This composite function gets price and imbalance (kupst included) cost data.
    Imbalance cost data consists of MCP (PTF), SMP (SMF), system direction (Enerji Açığı - up regulated, Energy Fazlası - down regulated, Dengede - Balanced), positive imbalance cost and negative imbalance cost.

    Resulting columns are:
    - date: Datetime in ISO format and +03:00 timezone
    - mcp: Market Clearing Price (MCP/PTF) in TL (Turkish Lira)
    - smp: System Marginal Price (SMP/SMF) in TL (Turkish Lira)
    - wap: Weighted Average Price (WAP) in TL (Turkish Lira)
    - system_direction: System direction (Enerji Açığı - up regulated, Energy Fazlası - down regulated, Dengede - Balanced)
    - sd_sign: System direction sign (1 for Enerji Fazlası, -1 for Enerji Açığı, 0 for Dengede)
    - pos_imb_price: Positive imbalance price in TL (Turkish Lira)
    - neg_imb_price: Negative imbalance price in TL (Turkish Lira) (negative value)
    - pos_imb_cost: Positive imbalance cost in TL (Turkish Lira) (ptf - pos_imb_price)
    - neg_imb_cost: Negative imbalance cost in TL (Turkish Lira) (neg_imb_price - ptf)
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    retry_kwargs = {
        "retry_attempts": kwargs.get("max_lives", DEFAULT_COMPOSITE_RETRIES),
        "retry_backoff": kwargs.get("retry_backoff", DEFAULT_COMPOSITE_BACKOFF),
        "retry_backoff_max": kwargs.get("retry_backoff_max", DEFAULT_COMPOSITE_BACKOFF),
        "retry_jitter": 0.0,
    }

    if verbose:
        logger.info("Getting MCP, SMP and imbalance price data...")

    ## One row per hour: EPİAŞ returned every hour of 2026-11-01 twice
    price_df = eptr.call(
        "mcp-smp-imb",
        start_date=start_date,
        end_date=end_date,
        request_kwargs={"timeout": timeout},
        drop_duplicates=True,
        **retry_kwargs,
    )

    price_df.drop(columns=["time"], inplace=True)

    price_df.rename(
        columns={
            "ptf": "mcp",
            "smf": "smp",
            "positiveImbalance": "pos_imb_price",
            "negativeImbalance": "neg_imb_price",
            "systemStatus": "system_direction",
        },
        inplace=True,
    )

    price_df["sd_sign"] = price_df["system_direction"].apply(
        lambda x: -1 if x == "Enerji Açığı" else 1 if x == "Enerji Fazlası" else 0
    )

    price_df["pos_imb_cost"] = price_df["mcp"] - price_df["pos_imb_price"]
    price_df["neg_imb_cost"] = price_df["neg_imb_price"] - price_df["mcp"]

    if include_wap:
        if verbose:
            logger.info("Getting WAP data...")

        wap_df = eptr.call(
            "wap",
            start_date=start_date,
            end_date=end_date,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )
        wap_df.drop(columns=["hour"], inplace=True)

        price_df = price_df.merge(wap_df, on="date", how="outer")

    if include_contract_symbol or add_kupst_cost:
        try:
            price_df["contract"] = price_df["date"].apply(lambda x: iso_to_contract(x))
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    if add_kupst_cost:
        if verbose:
            logger.info("Calculating unit KUPST cost...")

        added_params = {
            k: v
            for k, v in kwargs.items()
            if k
            in [
                "kupst_multiplier",
                "kupst_floor_price",
                "include_maintenance_penalty",
            ]
        }
        ## KUPST multipliers depend on the KUPST category (e.g. 'wind',
        ## 'plant_w_battery') from 2026-11-01. Default is 'other'.
        if kwargs.get("kupst_category") is not None:
            added_params["category"] = kwargs["kupst_category"]

        price_df["kupst_cost"] = price_df.apply(
            lambda x: calculate_unit_kupst_cost_by_contract(
                contract=x["contract"],
                mcp=x["mcp"],
                smp=x["smp"],
                **added_params,
            ),
            axis=1,
        )

        if not include_contract_symbol:
            price_df.drop(columns=["contract"], inplace=True)

    ### Column ordering
    columns_order = [
        "date",
        "contract",
        "pos_imb_vol",
        "neg_imb_vol",
        "pos_imb_mwh",
        "neg_imb_mwh",
        "mcp",
        "wap",
        "smp",
        "pos_imb_price",
        "neg_imb_price",
        "system_direction",
        "sd_sign",
        "pos_imb_cost",
        "neg_imb_cost",
        "kupst_cost",
    ]

    if add_unit_prefix_to_cost_colnames:
        cost_cols_mapping = {
            "pos_imb_cost": "unit_pos_imb_cost",
            "neg_imb_cost": "unit_neg_imb_cost",
            "kupst_cost": "unit_kupst_cost",
        }
        price_df.rename(columns=cost_cols_mapping, inplace=True)
        for old_col, new_col in cost_cols_mapping.items():
            if old_col in columns_order:
                columns_order.remove(old_col)
                columns_order.append(new_col)

    columns_order = [col for col in columns_order if col in price_df.columns]

    price_df = price_df[columns_order]

    return price_df


def get_hourly_imbalance_data(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    include_price_and_cost_data: bool = True,
    include_wap: bool = True,
    add_kupst_cost: bool = True,
    verbose: bool = False,
    include_contract_symbol=False,
    timeout: int = 10,
    **kwargs,
):
    """
    This composite function gets imbalance volume, imbalance quantity and imbalance cost data.
    Imbalance cost data consists of MCP (PTF), SMP (SMF), system direction (Enerji Açığı - up regulated, Energy Fazlası - down regulated, Dengede - Balanced), positive imbalance cost and negative imbalance cost.

    Resulting columns are:
    - date: Datetime in ISO format and +03:00 timezone
    - pos_imb_vol: Positive imbalance volume in TL (Turkish Lira)
    - neg_imb_vol: Negative imbalance volume in TL (Turkish Lira) (negative value)
    - pos_imb_mwh: Positive imbalance quantity in MWh
    - neg_imb_mwh: Negative imbalance quantity in MWh (negative value)
    - mcp: Market Clearing Price (MCP/PTF) in TL (Turkish Lira)
    - smp: System Marginal Price (SMP/SMF) in TL (Turkish Lira)
    - system_direction: System direction (Enerji Açığı - up regulated, Energy Fazlası - down regulated, Dengede - Balanced)
    - sd_sign: System direction sign (1 for Enerji Fazlası, -1 for Enerji Açığı, 0 for Dengede)
    - pos_imb_price: Positive imbalance price in TL (Turkish Lira)
    - neg_imb_price: Negative imbalance price in TL (Turkish Lira) (negative value)
    - pos_imb_cost: Positive imbalance cost in TL (Turkish Lira) (ptf - pos_imb_price)
    - neg_imb_cost: Negative imbalance cost in TL (Turkish Lira) (neg_imb_price - ptf)
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    retry_kwargs = {
        "retry_attempts": kwargs.get("max_lives", DEFAULT_COMPOSITE_RETRIES),
        "retry_backoff": kwargs.get("retry_backoff", DEFAULT_COMPOSITE_BACKOFF),
        "retry_backoff_max": kwargs.get("retry_backoff_max", DEFAULT_COMPOSITE_BACKOFF),
        "retry_jitter": 0.0,
    }

    imb_vol_df = eptr.call(
        "imb-vol",
        start_date=start_date,
        end_date=end_date,
        verbose=verbose,
        request_kwargs={"timeout": timeout},
        **retry_kwargs,
    )

    if imb_vol_df.empty:
        raise ValueError(
            "Imbalance data returns empty. Settlement data is published after the 15th of the next month (e.g. May data is published at June 15 earliest) or in the first following working day normally. It is also possible for the imbalance data to be released later than settlement. Check the date range."
        )

    imb_vol_df.drop(columns=["hour"], inplace=True)
    imb_vol_df.rename(
        columns={
            "positiveImbalance": "pos_imb_vol",
            "negativeImbalance": "neg_imb_vol",
        },
        inplace=True,
    )

    imb_vol_df["neg_imb_vol"] = -imb_vol_df["neg_imb_vol"]

    ## TEMP FIX for API quirk (i.e. it does not return data unless start date is the first day of the month)
    start_date_temp = pd.to_datetime(start_date).replace(day=1).strftime("%Y-%m-%d")

    imb_qty_df = eptr.call(
        "imb-qty",
        start_date=start_date_temp,
        end_date=end_date,
        verbose=verbose,
        request_kwargs={"timeout": timeout},
        **retry_kwargs,
    )

    imb_qty_df = imb_qty_df[imb_qty_df["date"] >= start_date]

    # imb_qty_df.drop(columns=["hour"], inplace=True)

    imb_qty_df.rename(
        columns={
            "positiveImbalance": "pos_imb_mwh",
            "negativeImbalance": "neg_imb_mwh",
        },
        inplace=True,
    )

    imb_qty_df["neg_imb_mwh"] = -imb_qty_df["neg_imb_mwh"]

    merged_df = imb_vol_df.merge(imb_qty_df, on="date", how="outer")

    if include_contract_symbol:
        try:
            merged_df["contract"] = merged_df["date"].apply(
                lambda x: iso_to_contract(x)
            )
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    if not include_price_and_cost_data:
        return merged_df

    price_df = get_hourly_price_and_cost_data(
        start_date=start_date,
        end_date=end_date,
        eptr=eptr,
        include_wap=include_wap,
        add_kupst_cost=add_kupst_cost,
        verbose=verbose,
        include_contract_symbol=False,
        timeout=timeout,
        **kwargs,
    )

    merged_df = merged_df.merge(price_df, on="date", how="outer")

    return merged_df


def get_reference_imbalance_costs(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    **kwargs,
):
    """
    Get reference imbalance cost for a given period. Reference imbalance cost means the average of positive imbalance and negative imbalance costs. Imbalance costs are calculated as the difference from PTF/MCP, always positive values.

    Returns the get_hourly_price_and_cost_data columns (without WAP and KUPST) plus ref_imb_cost.
    """

    ## The client's default read timeout, as before this function used the price composite
    kwargs.setdefault("timeout", 60)
    df = get_hourly_price_and_cost_data(
        start_date=start_date,
        end_date=end_date,
        eptr=eptr,
        include_wap=False,
        add_kupst_cost=False,
        **kwargs,
    )

    df["ref_imb_cost"] = round((df["neg_imb_cost"] + df["pos_imb_cost"]) / 2, 4)

    return df


def get_mcp_monthly_averages(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    verbose: bool = False,
    timeout: int = 60,
    **kwargs,
):
    """
    Monthly simple and weighted averages of MCP (PTF) in TL, USD and EUR, as EPİAŞ calculates them (the `statistic` part of the `mcp` response, which the DataFrame of `mcp` leaves out). One request per month.

    The weight is the matched quantity of the day-ahead market (GÖP) in the hour. It is not an average weighted by consumption, generation or intraday volume, and not the average of `ren-unit-cost`.

    Only days between start_date and end_date (both inclusive) count: for whole months give the first and the last day of a month. Months without published prices have no row.

    Resulting columns are:
    - period: First day of the month (YYYY-MM-01)
    - start_date: First day of the month that was requested
    - end_date: Last day of the month that was requested
    - hours: Number of hours with a price (fewer than the days requested x 24 means that prices are missing, e.g. for days to come)
    - mcp, mcp_usd, mcp_eur: Simple average of the hours in TL/MWh, USD/MWh and EUR/MWh
    - mcp_weighted, mcp_weighted_usd, mcp_weighted_eur: Average weighted by the matched quantity
    """

    ## dates only: the time and the time zone of a timestamp are dropped
    start, end = (pd.Timestamp(pd.Timestamp(d).date()) for d in (start_date, end_date))
    if end < start:
        raise ValueError("end_date must not be before start_date.")

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    retry_kwargs = {
        "retry_attempts": kwargs.get("max_lives", DEFAULT_COMPOSITE_RETRIES),
        "retry_backoff": kwargs.get("retry_backoff", DEFAULT_COMPOSITE_BACKOFF),
        "retry_backoff_max": kwargs.get("retry_backoff_max", DEFAULT_COMPOSITE_BACKOFF),
        "retry_jitter": 0.0,
    }

    fields = {
        "mcp": "priceAvg",
        "mcp_usd": "priceUsdAvg",
        "mcp_eur": "priceEurAvg",
        "mcp_weighted": "ptfWeightedAvg",
        "mcp_weighted_usd": "ptfUsdWeightedAvg",
        "mcp_weighted_eur": "ptfEurWeightedAvg",
    }

    rows = []
    for month in pd.period_range(start, end, freq="M"):
        first = max(month.start_time, start).strftime("%Y-%m-%d")
        last = min(month.end_time, end).strftime("%Y-%m-%d")
        if verbose:
            logger.info("Getting MCP averages of %s...", month)

        res = eptr.call(
            "mcp",
            start_date=first,
            end_date=last,
            postprocess=False,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )

        items = (res or {}).get("items") or []
        if not items:
            continue
        statistic = res.get("statistic") or {}
        rows.append(
            {
                "period": month.strftime("%Y-%m-01"),
                "start_date": first,
                "end_date": last,
                "hours": len({x["date"] for x in items if x.get("price") is not None}),
                **{col: statistic.get(field) for col, field in fields.items()},
            }
        )

    return pd.DataFrame(
        rows, columns=["period", "start_date", "end_date", "hours", *fields]
    )
