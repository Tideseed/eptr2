from eptr2.main import DEFAULT_COMPOSITE_BACKOFF, DEFAULT_COMPOSITE_RETRIES, DEFAULT_COMPOSITE_TIMEOUT
from eptr2 import EPTR2, TransparencyDiscontinuedError
from eptr2.composite.periodic_orgs import get_generation_org_and_uevcb_wrapper
import os
import logging


logger = logging.getLogger(__name__)


def get_all_important_ids(
    the_date: str, export_to_excel: bool = False, main_dir: str = "data", **kwargs
) -> list[int]:
    """Get all relevant ID lists for a given date/period.

    EPİAŞ removed the GÖP organization list (``dam-clearing-org-list``) on 2027-01-01, so the result has no
    ``dam_clearing_org_list`` unless the local archive holds it for the date.

    Args:
        the_date (str): The date for which to retrieve relevant UEVCB IDs in 'YYYY-MM-DD' format.
    Returns:
        list[int]: A list of relevant UEVCB IDs.
    """
    verbose = kwargs.get("verbose", False)
    eptr = kwargs.get("eptr", None)
    if eptr is None:
        eptr = EPTR2()

    d = {}

    max_lives = kwargs.get("max_lives", DEFAULT_COMPOSITE_RETRIES)
    retry_kwargs = {
        "retry_attempts": max_lives,
        "retry_backoff": kwargs.get("retry_backoff", DEFAULT_COMPOSITE_BACKOFF),
        "retry_backoff_max": kwargs.get("retry_backoff_max", DEFAULT_COMPOSITE_BACKOFF),
        "retry_jitter": kwargs.get("retry_jitter", 0.0),
    }

    if verbose:
        logger.info("Fetching all important IDs for date: %s", the_date)

    if verbose:
        logger.info("Fetching day ahead market participants organization list")
    try:
        d["dam_clearing_org_list"] = eptr.call(
            "dam-clearing-org-list",
            period=the_date,
            request_kwargs={"timeout": kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT)},
            **retry_kwargs,
        )
    except TransparencyDiscontinuedError as e:
        logger.warning("No dam_clearing_org_list in the result: %s", e)

    if verbose:
        logger.info("Fetching balancing responsible parties list")

    d["imb_org_list"] = eptr.call(
        "imb-org-list",
        start_date=the_date,
        end_date=the_date,
        request_kwargs={"timeout": kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT)},
        **retry_kwargs,
    )

    if verbose:
        logger.info("Fetching generation organization and UEVCB data")

    d["gen_org_uevcb"] = get_generation_org_and_uevcb_wrapper(
        period=the_date, eptr=eptr, **retry_kwargs
    )

    if verbose:
        logger.info("Fetching power plant list")

    d["pp_list"] = eptr.call(
        "pp-list", request_kwargs={"timeout": kwargs.get("timeout", DEFAULT_COMPOSITE_TIMEOUT)}, **retry_kwargs
    )

    if verbose:
        logger.info("Fetching UEVM power plant list")

    d["uevm_pp_list"] = eptr.call("uevm-pp-list", **retry_kwargs)

    if export_to_excel:
        import pandas as pd

        os.makedirs(main_dir, exist_ok=True)

        with pd.ExcelWriter(
            os.path.join(main_dir, f"all_important_ids_{the_date}.xlsx")
        ) as writer:
            for key, df in d.items():
                df.to_excel(writer, sheet_name=key, index=False)

    return d
