"""Client for the Dâhilî Bilgi Platformu read service (experimental)."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime

import urllib3

from epdbp import postprocess
from epdbp.spec import API, CALLS, PARAMS, dig

logger = logging.getLogger(__name__)

## The test login gives a different ticket than production, so the test client keeps
## its own cache file instead of overwriting eptr2's .eptr2-tgt (until go-live).
TEST_TGT_FILE = ".epdbp-test-tgt"

## Start of eptr2's error message for an HTTP 401 answer
UNAUTHORIZED = "Request failed with status code: 401"


def auth_class(is_test: bool):
    """eptr2's client, with the ticket cached in TEST_TGT_FILE for the test environment."""
    from eptr2 import EPTR2

    if not is_test:
        return EPTR2

    class EPDBPTestAuth(EPTR2):
        def tgt_file_path(self) -> str:
            return os.path.join(self.tgt_dir_path, TEST_TGT_FILE)

    return EPDBPTestAuth


def format_param(name: str, value, end_of_day: bool = False):
    """Check one parameter value and format it as the DBP expects."""
    spec = PARAMS[name]
    if value is None and "default" in spec:
        value = spec["default"]
    if spec["type"] == "date":
        if value is None:
            raise ValueError(f"{name} is required (YYYY-MM-DD).")
        day = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
        return day.strftime("%Y-%m-%dT23:59:59+03:00" if end_of_day else "%Y-%m-%dT00:00:00+03:00")
    if "enum" in spec:
        if value is None or str(value) not in map(str, spec["enum"]):
            raise ValueError(f"{name} must be one of " + ", ".join(map(str, spec["enum"])) + ".")
        return int(value)
    if spec["type"] == "array":
        if not isinstance(value, (list, tuple)):
            raise ValueError(f"{name} must be a list of ids")
        if len(value) > spec["max_items"]:
            raise ValueError(f"{name} list cannot be longer than {spec['max_items']} items")
        return [int(v) for v in value] if spec["items"] == "integer" else [str(v) for v in value]
    return value


def build_body(key: str, params: dict) -> dict:
    """The JSON body of a call (without the paging field), from epdbp parameter names."""
    call = CALLS[key]
    allowed = call["required"] + call["optional"]
    unknown = sorted(set(params) - set(allowed))
    if unknown:
        raise ValueError(f"'{key}' does not accept {unknown}. Accepted parameters: {sorted(allowed)}.")
    body = {}
    for name in allowed:
        value = params.get(name)
        if value is None and name not in call["required"]:
            continue
        body[PARAMS[name]["label"]] = format_param(name, value, name in call.get("end_of_day", []))
    return body


class EPDBP:
    """Read notices from EPİAŞ's Dâhilî Bilgi Platformu (DBP).

    Logs in with the EPİAŞ Transparency Platform credentials (``EPTR_USERNAME`` and
    ``EPTR_PASSWORD``, from the environment or ``.env``), through eptr2's login.

    Experimental: until EPİAŞ opens the production service on 2027-01-01, use
    ``EPDBP(is_test=True)`` (the DBP test environment). ``root_phrase`` sets another
    host (host only, e.g. ``https://dahilibilgi.epias.com.tr``).

    >>> dbp = EPDBP(is_test=True)
    >>> dbp.messages("2026-12-01", "2026-12-31", event_types=[1])
    """

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        is_test: bool = False,
        root_phrase: str | None = None,
        use_dotenv: bool = True,
        dotenv_path: str = ".env",
        recycle_tgt: bool = True,
        postprocess: bool = True,
        connect_timeout: float = 10.0,
        read_timeout: float = 60.0,
        retry_attempts: int = 3,
        ssl_verify: bool = True,
        **eptr2_kwargs,
    ) -> None:
        self.is_test = is_test
        self.root_phrase = root_phrase or API["test_base_url" if is_test else "base_url"]
        self.postprocess = postprocess
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        ## Retries on timeouts only (the test host sometimes times out a TLS handshake)
        self.retry_attempts = retry_attempts
        self.ssl_verify = ssl_verify
        ## eptr2's client does the login and keeps the ticket (and its cache) up to date
        self.auth = auth_class(is_test)(
            username=username,
            password=password,
            use_dotenv=use_dotenv,
            dotenv_path=dotenv_path,
            recycle_tgt=recycle_tgt,
            is_test=is_test,
            ssl_verify=ssl_verify,
            transparency_warnings=False,
            **eptr2_kwargs,
        )

    ## Calls ---------------------------------------------------------------

    def messages(
        self,
        start_date,
        end_date,
        *,
        org_ids: list | None = None,
        event_status: int | None = None,
        event_types: list | None = None,
        unavailability_types: list | None = None,
        fuel_types: list | None = None,
        timeline: bool = True,
        **kwargs,
    ):
        """Notices whose period overlaps start_date..end_date (the whole last day), all pages joined.

        Filters: org_ids (Transparency Platform organization ids), event_status (1 active,
        2 completed, 3 cancelled), event_types (see event_types()), unavailability_types
        (1 planned, 2 unplanned), fuel_types.

        timeline=True (default) gives one row per notice period (periodStart, periodEnd,
        availableCapacity, unavailableCapacity from messageTimelineDtoList); timeline=False
        gives one row per notice with the list kept.
        """
        return self.call(
            "messages",
            start_date=start_date,
            end_date=end_date,
            org_ids=org_ids,
            event_status=event_status,
            event_types=event_types,
            unavailability_types=unavailability_types,
            fuel_types=fuel_types,
            timeline=timeline,
            **kwargs,
        )

    def latest_messages(self, market_type: int = 1, timeline: bool = True, **kwargs):
        """Notices on the DBP home page: market_type 1 electricity, 2 natural gas, 3 environmental.

        timeline as in messages().
        """
        return self.call("latest-messages", market_type=market_type, timeline=timeline, **kwargs)

    def org_list(self, **kwargs):
        """DBP organizations (id, EIC, status); the ids are the Transparency Platform's."""
        return self.call("org-list", **kwargs)

    def event_types(self, **kwargs):
        """Event types by market type (the values of event_types)."""
        return self.call("event-types", **kwargs)

    ## Generic call --------------------------------------------------------

    def call(
        self,
        key: str,
        *,
        postprocess: bool | None = None,
        get_raw_response: bool = False,
        timeline: bool = True,
        **params,
    ):
        """Call a DBP endpoint by key (see epdbp.spec.CALLS).

        Returns a DataFrame (a list of rows without pandas); notices get one row per period
        unless timeline=False (see messages()). postprocess=False returns the
        JSON response (a paged call's pages joined into the first one); get_raw_response=True
        returns the urllib3 response (a list of them for a paged call).
        """
        if key not in CALLS:
            raise ValueError(f"Unknown call '{key}'. Calls: {sorted(CALLS)}.")
        call = CALLS[key]
        body = build_body(key, params)
        responses = []
        if "paging" in call:
            data = self._paged(key, body, responses)
        else:
            res = self._request(key, body)
            responses.append(res)
            data = json.loads(res.data.decode("utf-8"))
        if get_raw_response:
            return responses if "paging" in call else responses[0]
        if self.postprocess if postprocess is None else postprocess:
            return postprocess_table(data, key, timeline=timeline)
        return data

    def url(self, key: str) -> str:
        """The request URL of a call."""
        return API["url"].format(base_url=self.root_phrase.rstrip("/"), path=CALLS[key]["path"])

    def _request(self, key: str, body: dict):
        from eptr2.main import transparency_call

        call = CALLS[key]
        self.auth.check_renew_tgt()
        try:
            try:
                res = self._send(transparency_call, call, body)
            except Exception as e:
                ## A ticket the DBP no longer accepts (for example after a redeploy of the test
                ## environment) is answered with 401: log in again once and repeat the request.
                if not str(e).startswith(UNAUTHORIZED):
                    raise
                logger.info("The DBP refused the ticket (401); logging in again.")
                self.auth.check_renew_tgt(force_renew_tgt=True)
                res = self._send(transparency_call, call, body)
        except (urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError) as e:
            raise ConnectionError(
                f"Could not reach the Dâhilî Bilgi Platformu at {self.root_phrase} ({e}). epdbp is "
                "experimental: EPİAŞ opens the production service on 2027-01-01 and its address is not "
                "confirmed. Use EPDBP(is_test=True) (the DBP test environment), or set root_phrase."
            ) from e
        self.auth.note_request()
        return res

    def _send(self, transparency_call, call: dict, body: dict):
        return transparency_call(
            call_path=call["path"],
            call_method=call["method"],
            call_body=body if call["method"] == "POST" else {},
            root_phrase=self.root_phrase.rstrip("/") + "/",
            tgt=self.auth.tgt,
            ssl_verify=self.ssl_verify,
            bare_get=True,
            connect_timeout=self.connect_timeout,
            read_timeout=self.read_timeout,
            retry_attempts=self.retry_attempts,
        )

    def _paged(self, key: str, body: dict, responses: list) -> dict:
        paging = CALLS[key]["paging"]
        size = paging["max_size"]
        first, recs, total, number = None, [], None, 1
        while True:
            res = self._request(key, dict(body, **{paging["field"]: {"number": number, "size": size}}))
            responses.append(res)
            data = json.loads(res.data.decode("utf-8"))
            first = data if first is None else first
            page_recs = postprocess.records(data, key)
            recs.extend(page_recs)
            total = dig(data, paging["total"])
            if not page_recs or total is None or len(recs) >= int(total) or number >= 10000:
                break
            number += 1
        if total is not None and len(recs) != int(total):
            logger.warning("%s: received %d of %s records.", key, len(recs), total)
        ## The pages' records joined into the first response
        holder = first if isinstance(first, dict) else {}
        path = CALLS[key]["records"]
        for k in path[:-1]:
            if not isinstance(holder.get(k), dict):
                holder[k] = {}
            holder = holder[k]
        holder[path[-1]] = recs
        page_info = dig(first, paging["total"][:-1])
        if isinstance(page_info, dict):
            page_info.update({"number": 1, "size": len(recs)})
        return first if isinstance(first, dict) else {}


def postprocess_table(data, key, timeline=True):
    return postprocess.to_table(data, key, timeline=timeline)
