from eptr2.main import (
    DEFAULT_COMPOSITE_BACKOFF,
    DEFAULT_COMPOSITE_RETRIES,
    DEFAULT_COMPOSITE_TIMEOUT,
    DEFAULT_COMPOSITE_TIMEOUT_LONG,
)
import logging
from eptr2 import EPTR2
import pandas as pd
from eptr2.util.time import (
    get_utc3_now,
    iso_to_contract,
    check_date_for_settlement,
)


logger = logging.getLogger(__name__)


def get_hourly_production_data(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    rt_pp_id: str | int | None = None,
    uevm_pp_id: str | int | None = None,
    verbose: bool = False,
    include_contract_symbol: bool = True,
    skip_uevm: bool = False,
    skip_rt: bool = False,
    **kwargs,
):
    """
    This composite function gets production data (Gerçek Zamanlı Üretim, UEVM) and merges them.

    It is also possible to enter pp_id to get the production data for a specific production plan. Example ID values are given below.

    rt_pp_id=641, ## ATATÜRK HES
    uevm_pp_id=142, ## ATATÜRK HES
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    max_trials = kwargs.get("max_trials", DEFAULT_COMPOSITE_RETRIES)
    timeout = kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT)
    sleep_interval = kwargs.get("sleep_interval", DEFAULT_COMPOSITE_BACKOFF)
    retry_kwargs = {
        "retry_attempts": max_trials,
        "retry_backoff": sleep_interval,
        "retry_backoff_max": sleep_interval,
        "retry_jitter": 0.0,
    }

    ## A missing plant id means "no plant filter", not "skip this source":
    ## rt-gen and uevm both return system-wide totals without one. Only skip
    ## the other source when exactly one plant is requested, so plant-level and
    ## system-wide figures are never merged into the same frame. Explicit
    ## skip_rt / skip_uevm always win.
    if rt_pp_id is None and uevm_pp_id is not None:
        skip_rt = True
    if uevm_pp_id is None and rt_pp_id is not None:
        skip_uevm = True

    #### SANITY CHECKS ####
    if skip_rt and skip_uevm:
        raise ValueError("Both skip_rt and skip_uevm cannot be True.")

    #### REAL TIME GENERATION PHASE ####
    if skip_rt:
        rt_included = False
        rt_gen_df = pd.DataFrame()

    else:
        rt_included = True
        if verbose:
            logger.info("Loading real time production data...")

        rt_gen_df: pd.DataFrame = eptr.call(
            "rt-gen",
            start_date=start_date,
            end_date=end_date,
            pp_id=rt_pp_id,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )

        if rt_gen_df.empty:
            raise ValueError("No data (production) is available for this date range.")

        try:
            rt_gen_df.drop("hour", axis=1, inplace=True)
        except Exception as e:
            if verbose:
                logger.info("%s", e)

        rt_gen_df.columns = [
            x + "_rt" if x not in ["date"] else x for x in rt_gen_df.columns
        ]

    #### UEVM PHASE ####
    if skip_uevm:
        uevm_included = False
        uevm_df = pd.DataFrame()

    else:
        uevm_included = True
        if verbose:
            logger.info("Loading UEVM data...")

        uevm_df: pd.DataFrame = eptr.call(
            "uevm",
            start_date=start_date,
            end_date=end_date,
            pp_id=uevm_pp_id,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )

        try:
            uevm_df.drop("hour", axis=1, inplace=True)
        except Exception as e:
            within_settlement = check_date_for_settlement(x=end_date)
            if not within_settlement:
                logger.warning("The end date may not be within the settlement period.")
            if verbose:
                logger.info("%s", e)

        uevm_df.columns = [
            x + "_uevm" if x not in ["date"] else x for x in uevm_df.columns
        ]

    if uevm_included and rt_included:
        if verbose:
            logger.info("Merging data...")

        if uevm_df.empty:
            merged_df = rt_gen_df.copy()
        else:
            merged_df = rt_gen_df.merge(uevm_df, how="left", on=["date"])
    elif uevm_included:
        merged_df = uevm_df.copy()
    elif rt_included:
        merged_df = rt_gen_df.copy()

    if include_contract_symbol:
        try:
            merged_df["contract"] = merged_df["date"].apply(
                lambda x: iso_to_contract(x)
            )
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    merged_df = merged_df.rename(columns={"date": "dt"})

    return merged_df


def get_hourly_production_plan_data(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    org_id: str | None = None,
    uevcb_id: str | None = None,
    verbose: bool = False,
    include_contract_symbol: bool = True,
    skip_kgup: bool = False,
    skip_kgup_v1: bool = False,
    skip_kudup: bool = False,
    **kwargs,
):
    """
    This composite function gets KGUP v1, KGUP and KUDUP data and merges them.

    It is also possible to enter org_id to get the total production plan for a specific organization. If uevcb_id is also added with org_id, it will get the production plan for a specific uevcb. Example ID values are given below.

    org_id=195, ## ELEKTRİK ÜRETİM AŞ
    uevcb_id=733, ## ATATÜRK HES DB
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    max_trials = kwargs.get("max_trials", DEFAULT_COMPOSITE_RETRIES)
    timeout = kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT)
    retry_kwargs = {
        "retry_attempts": max_trials,
        "retry_backoff": kwargs.get("sleep_interval", DEFAULT_COMPOSITE_BACKOFF),
        "retry_backoff_max": kwargs.get("sleep_interval", DEFAULT_COMPOSITE_BACKOFF),
        "retry_jitter": 0.0,
    }

    if all([skip_kgup_v1, skip_kgup, skip_kudup]):
        raise ValueError(
            "At least one of skip_kgup, skip_kgupv1, or skip_kudup must be False."
        )

    if uevcb_id is not None and not skip_kudup:
        if org_id is None:
            raise ValueError(
                "org_id is required if uevcb_id is specified. Either provide org_id or set skip_kudup=True."
            )

    if not skip_kgup_v1:
        if verbose:
            logger.info("Loading KGUP v1...")

        kgup_v1_df: pd.DataFrame = eptr.call(
            "kgup-v1",
            start_date=start_date,
            end_date=end_date,
            org_id=org_id,
            uevcb_id=uevcb_id,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )

        if kgup_v1_df.empty:
            skip_kgup_v1 = True
            logger.info("No data (KGUP v1) is available for this date range.")
        else:
            kgup_v1_df.columns = [
                x + "_kgup_v1" if x not in ["date", "time"] else x
                for x in kgup_v1_df.columns
            ]

    if not skip_kgup:
        if verbose:
            logger.info("Loading KGUP...")

        kgup_df: pd.DataFrame = eptr.call(
            "kgup",
            start_date=start_date,
            end_date=end_date,
            org_id=org_id,
            uevcb_id=uevcb_id,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )
        if kgup_df.empty:
            skip_kgup = True
            logger.info("No data (KGUP) is available for this date range.")
        else:
            kgup_df.columns = [
                x + "_kgup" if x not in ["date", "time"] else x for x in kgup_df.columns
            ]

    if not skip_kudup:
        if verbose:
            logger.info("Loading KUDUP...")

        kudup_df: pd.DataFrame = eptr.call(
            "kudup",
            start_date=start_date,
            end_date=end_date,
            org_id=org_id,
            uevcb_id=uevcb_id,
            request_kwargs={"timeout": timeout},
            **retry_kwargs,
        )

        if kudup_df.empty:
            skip_kudup = True
            logger.info("No data (KUDUP) is available for this date range.")
        else:
            kudup_df.columns = [
                x + "_kudup" if x not in ["date", "time"] else x
                for x in kudup_df.columns
            ]

    #### MERGE PHASE ####
    if verbose:
        logger.info("Merging dataframes...")

    merged_df = None
    for _ in ["kgup_v1", "kgup", "kudup"]:
        if not eval(f"skip_{_}"):
            if merged_df is None:
                merged_df: pd.DataFrame = eval(f"{_}_df").copy()
            else:
                merged_df = merged_df.merge(
                    eval(f"{_}_df"), on=["date", "time"], how="outer"
                )

    ## Every source was skipped or returned nothing. Return a stable empty
    ## frame instead of raising AttributeError on None further down: no data
    ## for a period is an ordinary outcome, not a programming error.
    if merged_df is None or merged_df.empty:
        logger.warning(
            "No production plan data available for %s - %s.", start_date, end_date
        )
        columns = ["dt", "time"] + (["contract"] if include_contract_symbol else [])
        return pd.DataFrame(columns=columns)

    ### Column reordering and contract addition
    if include_contract_symbol:
        try:
            merged_df["contract"] = merged_df["date"].apply(
                lambda x: iso_to_contract(x)
            )
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    merged_df = merged_df.rename(columns={"date": "dt"})

    col_order = (
        ["dt", "time"] + ["contract"]
        if include_contract_symbol
        else [] + [x for x in merged_df.columns if x.startswith("toplam")]
    )

    merged_df = merged_df[
        col_order + [x for x in merged_df.columns if x not in col_order]
    ]

    return merged_df


def wrapper_hourly_production_plan_and_realized(
    start_date: str,
    end_date: str,
    eptr: EPTR2 | None = None,
    org_id: str | None = None,
    uevcb_id: str | None = None,
    rt_pp_id: str | None = None,
    uevm_pp_id: str | None = None,
    verbose: bool = False,
    include_contract_symbol: bool = True,
    **kwargs,
):
    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    skip_flags = {
        name: kwargs.pop(name)
        for name in ("skip_rt", "skip_uevm")
        if name in kwargs
    }

    if verbose:
        logger.info("Loading production plan data...")

    plan_df = get_hourly_production_plan_data(
        start_date=start_date,
        end_date=end_date,
        eptr=eptr,
        org_id=org_id,
        uevcb_id=uevcb_id,
        verbose=verbose,
        include_contract_symbol=include_contract_symbol,
        **kwargs,
    )

    if verbose:
        logger.info("Loading production realizations data...")

    ## Forward caller-supplied skip flags instead of hard-coding one here:
    ## passing skip_uevm= alongside **kwargs raised "got multiple values for
    ## keyword argument 'skip_uevm'" whenever a caller supplied it. The
    ## id-based defaults live in get_hourly_production_data.
    realized_df = get_hourly_production_data(
        start_date=start_date,
        end_date=end_date,
        eptr=eptr,
        rt_pp_id=rt_pp_id,
        uevm_pp_id=uevm_pp_id,
        verbose=verbose,
        include_contract_symbol=include_contract_symbol,
        **skip_flags,
        **kwargs,
    )

    merged_df = plan_df.merge(
        realized_df,
        how="outer",
        on=["dt"] + (["contract"] if include_contract_symbol else []),
    )

    return merged_df


def get_kgup_bulk_range(
    start_date: str,
    end_date: str,
    uevcb_ids: list,
    eptr: EPTR2 | None = None,
    verbose: bool = False,
    strict: bool = True,
    include_contract_symbol: bool = True,
    **kwargs,
) -> pd.DataFrame:
    """
    This function retrieves KGÜP bulk for multiple days between the specified start and end dates.

    start_date: str
        The start date in "YYYY-MM-DD" format.
    end_date: str
        The end date in "YYYY-MM-DD" format.
    uevcb_ids: list
        List of UEVCB IDs to fetch data for.
    verbose: bool
        If True, prints detailed information about the fetching process.
    strict: bool
        If True, raises an exception if data fetching fails after retries.
    include_contract_symbol: bool
        If True, adds a column with the contract symbol derived from the date.
    Returns:
    pd.DataFrame
        A DataFrame containing the KGÜP bulk data with columns for date, time, and YAL-YAT values.
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    if end_date < start_date:
        raise ValueError("end_date must be greater than or equal to start_date.")

    date_range = pd.date_range(start=start_date, end=end_date, freq="D").to_list()

    date_range = sorted([d.strftime("%Y-%m-%d") for d in date_range])

    main_df = pd.DataFrame()

    today = get_utc3_now().strftime("%Y-%m-%d")

    for i, date_str in enumerate(date_range):
        if date_str > today:
            logger.info("Skipping future dates: %s", date_str)
            break

        if verbose:
            logger.info(
                "Fetching data for %s (%s/%s)...", date_str, i + 1, len(date_range)
            )
        try:
            df = eptr.call(
                "dpp-bulk",
                date=date_str,
                uevcb_ids=uevcb_ids,
                ## Bulk payloads scale with the number of ids requested, so they get the
                ## longer budget rather than the ordinary per-request one.
                request_kwargs={
                    "timeout": kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT_LONG)
                },
            )
            if df.empty:
                logger.info("No data found for %s. Skipping...", date_str)
            else:
                df.drop(columns=["time"], inplace=True)
                df.rename(columns={"date": "dt"}, inplace=True)
                main_df = pd.concat([main_df, df])
        except Exception as e:
            logger.warning("Failed to fetch data for %s after retries: %s", date_str, e)
            if strict:
                raise
            continue

    main_df.reset_index(drop=True, inplace=True)

    if main_df.empty:
        logger.warning("No data was fetched for the given date range and UEVCB IDs.")
        return main_df

    if include_contract_symbol:
        try:
            main_df["contract"] = main_df["dt"].apply(lambda x: iso_to_contract(x))
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    return main_df


def get_dpp_bulk_range(
    start_date: str,
    end_date: str,
    pp_ids: list,
    eptr: EPTR2 | None = None,
    verbose: bool = False,
    strict: bool = True,
    include_contract_symbol: bool = True,
    **kwargs,
) -> pd.DataFrame:
    """
    Get bulk REALIZED (real-time) generation for multiple power plants over a date range.

    .. deprecated:: 1.4.4
        Use :func:`get_rt_gen_bulk_range` instead; it takes the same arguments and
        returns the same data. This name is kept so that existing code keeps working.

    Despite its name, this function does not return production plans (KGÜP/DPP): it
    calls ``rt-gen-bulk`` once per day. For production plans use
    :func:`get_kgup_bulk_range`, which calls ``dpp-bulk`` and takes UEVCB ids.

    start_date: str
        The start date in "YYYY-MM-DD" format.
    end_date: str
        The end date in "YYYY-MM-DD" format. Dates after today are skipped.
    pp_ids: list
        List of power plant IDs (not UEVCB ids) to fetch data for.
    verbose: bool
        If True, logs detailed information about the fetching process.
    strict: bool
        If True, raises an exception if fetching a day fails; otherwise that day is skipped.
    include_contract_symbol: bool
        If True, adds a column with the contract symbol derived from the date.
    Returns:
    pd.DataFrame
        A DataFrame containing the realized generation of the given plants, with the
        date in the ``dt`` column.
    """

    if eptr is None:
        eptr = EPTR2(dotenv_path=kwargs.get("dotenv_path", ".env"))

    if end_date < start_date:
        raise ValueError("end_date must be greater than or equal to start_date.")

    date_range = pd.date_range(start=start_date, end=end_date, freq="D").to_list()

    date_range = sorted([d.strftime("%Y-%m-%d") for d in date_range])

    main_df = pd.DataFrame()

    today = get_utc3_now().strftime("%Y-%m-%d")

    for i, date_str in enumerate(date_range):
        if date_str > today:
            logger.info("Skipping future dates: %s", date_str)
            break

        if verbose:
            logger.info(
                "Fetching data for %s (%s/%s)...", date_str, i + 1, len(date_range)
            )
        try:
            df = eptr.call(
                "rt-gen-bulk",
                date=date_str,
                pp_ids=pp_ids,
                ## Bulk payloads scale with the number of ids requested, so they get the
                ## longer budget rather than the ordinary per-request one.
                request_kwargs={
                    "timeout": kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT_LONG)
                },
            )
            if df.empty:
                logger.info("No data found for %s. Skipping...", date_str)
            else:
                df.drop(columns=["hour"], inplace=True)
                df.rename(columns={"date": "dt"}, inplace=True)
                main_df = pd.concat([main_df, df])
        except Exception as e:
            logger.warning("Failed to fetch data for %s after retries: %s", date_str, e)
            if strict:
                raise
            continue

    main_df.reset_index(drop=True, inplace=True)

    if main_df.empty:
        logger.warning(
            "No data was fetched for the given date range and Power plant IDs."
        )
        return main_df

    if include_contract_symbol:
        try:
            main_df["contract"] = main_df["dt"].apply(lambda x: iso_to_contract(x))
        except Exception as e:
            logger.warning("Contract information could not be added. Error: %s", e)

    return main_df


def get_rt_gen_bulk_range(
    start_date: str,
    end_date: str,
    pp_ids: list,
    eptr: EPTR2 | None = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Get bulk REALIZED (real-time) generation for multiple power plants over a date range.

    This is the correctly named entry point for the ``rt-gen-bulk`` endpoint.
    ``get_dpp_bulk_range`` is a legacy alias of this function: despite its name it
    has always returned real-time generation (realizations), not production plans.
    For production plans (KGÜP/DPP) use :func:`get_kgup_bulk_range`, which calls
    ``dpp-bulk`` and takes UEVCB ids.

    start_date: str
        The start date in "YYYY-MM-DD" format.
    end_date: str
        The end date in "YYYY-MM-DD" format.
    pp_ids: list
        List of powerplant IDs (not UEVCB ids) to fetch data for.

    Returns:
    pd.DataFrame
        A DataFrame containing realized generation for the given plants.
    """
    return get_dpp_bulk_range(
        start_date=start_date,
        end_date=end_date,
        pp_ids=pp_ids,
        eptr=eptr,
        **kwargs,
    )
