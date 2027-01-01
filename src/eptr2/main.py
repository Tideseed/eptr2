from typing import Any
import difflib
import hashlib
import logging
import warnings
from eptr2.mapping.publication import (
    DISCONTINUED_SINCE,
    TransparencyDiscontinuedError,
    discontinued_allowed,
    discontinued_notice,
    warn_publication_change,
)
import urllib3
import re
import os
import json
from urllib.parse import urljoin
import copy
import time
import random
import socket
from eptr2.mapping import (
    get_total_path,
    get_call_method,
    get_required_parameters,
    get_path_map,
    get_optional_parameters,
    alias_to_path,
    get_alias_map,
    get_derived_calls,
)
from warnings import warn
from eptr2.processing.preprocess import preprocess_parameter, process_special_calls
from eptr2.mapping.request import API, body_extras, param_label
from datetime import datetime, timedelta
import shlex
from urllib.parse import quote


logger = logging.getLogger(__name__)


class EPTR2:
    def __init__(
        self,
        username: str = None,
        password: str = None,
        recycle_tgt: bool = True,
        use_dotenv: bool = True,
        dotenv_path: str = ".env",
        **kwargs,
    ) -> None:
        ## kwargs are
        ### map_param_labels: bool
        ### secure: bool
        ### query_parameters: dict
        ### just_call_phrase: bool
        ### root_phrase: str
        self.ssl_verify = kwargs.get("ssl_verify", True)
        self.check_postprocess(postprocess=kwargs.get("postprocess", True))
        self.get_raw_response = kwargs.get("get_raw_response", False)
        ### When True, unknown call parameters raise instead of only warning.
        ### Recommended for unattended/agent use; kept False for compatibility.
        self.strict_params = kwargs.get("strict_params", False)
        ### Warnings for data leaving the Transparency Platform list on 2027-01-01.
        ### None follows eptr2.set_transparency_warnings / EPTR2_TRANSPARENCY_WARNINGS.
        self.transparency_warnings = kwargs.get("transparency_warnings", None)
        ### Send requests for data EPİAŞ no longer serves (eptr2.mapping.publication.DISCONTINUED);
        ### None follows eptr2.set_allow_discontinued / EPTR2_ALLOW_DISCONTINUED (off by default).
        self.allow_discontinued = kwargs.get("allow_discontinued", None)
        ### Experimental local SQLite archive of responses (eptr2.archive); None
        ### follows eptr2.set_archive / the EPTR2_ARCHIVE* environment variables (off by default).
        for _name in ("archive", "archive_path", "archive_overwrite", "archive_settle_days"):
            self.__dict__[_name] = kwargs.get(_name, None)
        ### Bounded execution policy (per-operation, not a total deadline).
        self.connect_timeout = kwargs.get("connect_timeout", DEFAULT_CONNECT_TIMEOUT)
        self.read_timeout = kwargs.get("read_timeout", DEFAULT_READ_TIMEOUT)

        ### Credentials and Login
        self.username = username
        self.password = password
        self.is_test = kwargs.get("is_test", False)  ## Currently not being used

        self.temp_new_login_method = kwargs.get("new_login_method", False)

        ### Credentials file path is being deprecated in favor of dotenv usage
        self.credentials_file_path = kwargs.get("credentials_file_path", None)

        ### Dotenv usage. Get EPTR_USERNAME and EPTR_PASSWORD from .env file if use_dotenv is True and environment file exists and credentials are recorded there.
        self.use_dotenv = use_dotenv
        if self.use_dotenv:
            env_check_d = self.check_dotenv(dotenv_path=dotenv_path)
        else:
            env_check_d = None

        self.upass_check(
            env_check_d=env_check_d, custom_root_phrase=kwargs.get("root_phrase", None)
        )

        ### Options to recycle tgt
        self.recycle_tgt = recycle_tgt
        self.tgt_dir_path = kwargs.get("tgt_path", ".")
        ### Separates cached tickets when several credential sets share a
        ### directory. The usual single-credential case needs no profile.
        self.tgt_profile = kwargs.get("tgt_profile", None)

        input_tgt_d = kwargs.get("tgt_d", None)
        self.import_tgt_info(input_tgt_d)

        self.check_renew_tgt(**kwargs)

        ## Path map keys and custom aliases
        self.path_map_keys = get_path_map(just_call_keys=True)
        self.custom_aliases = kwargs.get("custom_aliases", {})

    def upass_check(
        self, env_check_d: dict | None = None, custom_root_phrase: str | None = None
    ):
        if self.username is None or self.password is None:
            ### DEPRECATED: Credentials file path is being deprecated in favor of dotenv usage
            if self.credentials_file_path is not None:
                logger.warning(
                    "Credentials file path is being deprecated in favor of dotenv usage. Use use_dotenv parameter and environment file instead. In current iteration, dotenv overrides credentials file path."
                )
                with open(self.credentials_file_path, "r") as f:
                    credentials_d: dict = json.load(f)
                    self.username = credentials_d.get("EPTR_USERNAME", self.username)
                    self.password = credentials_d.get("EPTR_PASSWORD", self.password)

            self.username = os.environ.get("EPTR_USERNAME", self.username)
            self.password = os.environ.get("EPTR_PASSWORD", self.password)

        if self.username is None or self.password is None:
            if env_check_d is not None:
                if not all(env_check_d.values()):
                    logger.warning(
                        "Warning: EPTR_USERNAME and/or EPTR_PASSWORD not found in environment variables even after checking .env file."
                    )
            raise Exception(
                "Username and password must be provided for login. If you do not have the necessary credentials, you can get them from EPIAS Transparency Platform website."
            )

        if not custom_root_phrase:
            self.root_phrase = API["test_base_url" if self.is_test else "base_url"]

    ## Ref: https://stackoverflow.com/a/62303969/3608936
    def __getattr__(self, __name: str) -> Any:
        ## NOTE: this returns a callable for ANY missing attribute, so
        ## getattr(self, name, default) never yields the default. Read
        ## optional instance settings via self.__dict__.get(...) instead.
        def method(*args, **kwargs):
            key_raw = __name
            key = re.sub("_", "-", key_raw)
            key = alias_to_path(alias=key, custom_aliases=self.custom_aliases)
            if key not in self.path_map_keys:
                raise Exception(
                    "This call is not yet defined. Call 'get_available_calls' method to see the available calls."
                )
            else:
                warn("This method is deprecated. Use 'call' method instead.")
            # required_body_params = get_required_parameters(key)
            return getattr(self, "call")(key=key, **kwargs)

        return method

    def tgt_file_path(self) -> str:
        """Path of the ticket cache for this client's account/profile."""
        return os.path.join(self.tgt_dir_path, ".eptr2-tgt")

    def import_tgt_info(self, tgt_d=None):
        ## An explicitly supplied ticket always wins and is never overwritten by
        ## the cache. Otherwise the cache is consulted ONLY when recycling is on:
        ## recycle_tgt=False previously still read from disk, so a client could
        ## silently reuse another account's session.
        if tgt_d is None and self.recycle_tgt:
            tgt_d = self.read_tgt_cache()

        if tgt_d is None:
            self.tgt = None
            self.tgt_exp = 0
            self.tgt_exp_0 = 0
        else:
            self.tgt = tgt_d["tgt"]
            self.tgt_exp = tgt_d["tgt_exp"]
            self.tgt_exp_0 = tgt_d["tgt_exp_0"]

    def read_tgt_cache(self):
        """Read this account's cached ticket, or None on miss/mismatch/corruption."""
        path = self.tgt_file_path()
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r") as f:
                cached = json.load(f)
        except (json.JSONDecodeError, OSError):
            ## A malformed or unreadable cache is a miss, not a failure.
            logger.warning("Ignoring unreadable ticket cache at %s.", path)
            return None

        if not isinstance(cached, dict) or "tgt" not in cached:
            return None

        ## Tickets written before account scoping have no account id. They are
        ## ignored rather than trusted, since their owner cannot be verified.
        expected = tgt_account_id(
            self.username,
            self.__dict__.get("tgt_profile"),
            environment=self.__dict__.get("root_phrase"),
        )
        if cached.get("account_id") != expected:
            logger.info(
                "Ticket cache at %s belongs to a different account/profile; "
                "requesting a new ticket.",
                path,
            )
            return None
        return cached

    def note_request(self):
        """Ticket bookkeeping after a request: renew after 90 idle minutes, keep the cache current."""
        self.tgt_exp_0 = min(
            self.tgt_exp,
            datetime.now().timestamp() + 60 * 90,
        )
        if self.recycle_tgt:
            self.export_tgt_info()

    def check_renew_tgt(self, **kwargs):
        force_renew_tgt = kwargs.get("force_renew_tgt", False)
        if (
            self.tgt is None
            or self.tgt_exp_0 < datetime.now().timestamp()
            or force_renew_tgt
        ):
            self.get_tgt(**kwargs)

    def get_tgt(self, **kwargs):
        if self.username is None or self.password is None:
            raise Exception("Username and password must be provided for tgt renewal.")

        login_url = API["auth"]["test_url" if self.is_test else "url"]

        body_str = f"username={quote(self.username)}&password={quote(self.password)}"

        http = urllib3.PoolManager(
            cert_reqs="CERT_REQUIRED" if self.ssl_verify else "CERT_NONE"
        )

        res = http.request(
            method="POST",
            url=login_url,
            headers={
                "Content-Type": API["auth"]["content_type"],
                "Accept": API["auth"]["accept"],
            },
            body=body_str,
            **apply_default_timeout(
                kwargs.get("request_kwargs"),
                ## Login kept its own 10s bound before default timeouts existed;
                ## preserve it rather than relaxing the read side to 60s.
                connect_timeout=self.__dict__.get(
                    "connect_timeout", DEFAULT_LOGIN_TIMEOUT
                ),
                read_timeout=self.__dict__.get("read_timeout", DEFAULT_LOGIN_TIMEOUT)
                if "read_timeout" in self.__dict__
                else DEFAULT_LOGIN_TIMEOUT,
            ),
        )
        ## The login service's answer is never shown: an error of EPİAŞ's test login
        ## repeated the password in clear (2026-12-27)
        if res.status not in [200, 201]:
            hint = (
                "username or password not accepted"
                if res.status == 401
                else "the login service failed or refused the request"
            )
            raise Exception(
                f"Request failed with status code: {res.status}: EPİAŞ login: {hint} "
                "(the answer is not shown because it can contain the password)"
            )

        if isinstance(res.data, bytes):
            res_data = res.data.decode("utf-8", "replace")
        else:
            res_data = res.data

        if res_data.startswith("TGT-"):
            tgt = res_data
        else:
            raise Exception(
                "Login failed. TGT not found in response "
                "(the answer is not shown because it can contain the password)"
            )

        self.tgt = tgt
        tgt_start_time = datetime.now()

        ## Hard timeout
        self.tgt_exp = (tgt_start_time + timedelta(hours=1, minutes=45)).timestamp()

        ## Soft timeout
        self.tgt_exp_0 = min(
            self.tgt_exp,
            (tgt_start_time + timedelta(hours=1, minutes=45)).timestamp(),
        )

        if self.recycle_tgt:
            self.export_tgt_info()

    def export_tgt_info(self):
        """
        Exports TGT information to a dictionary. Contents are TGT itself, expiration timestamp (tgt_exp) and soft expiration (tgt_exp_0 i.e. expiration if not used) timestamp.
        """
        tgt_d = {
            "tgt": self.tgt,
            "tgt_exp": self.tgt_exp,
            "tgt_exp_0": self.tgt_exp_0,
            "tgt_exp_dt": datetime.fromtimestamp(self.tgt_exp).isoformat(),
            "tgt_exp_0_dt": datetime.fromtimestamp(self.tgt_exp_0).isoformat(),
        }

        if self.recycle_tgt:
            record = dict(tgt_d)
            record["account_id"] = tgt_account_id(
                self.username,
                self.__dict__.get("tgt_profile"),
                environment=self.__dict__.get("root_phrase"),
            )
            path = self.tgt_file_path()
            ## Write privately and replace atomically so a crash cannot leave a
            ## half-written ticket, and other users cannot read the session.
            tmp_path = f"{path}.{os.getpid()}.tmp"
            try:
                fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as f:
                    json.dump(record, f)
                os.replace(tmp_path, path)
            except OSError as exc:
                logger.warning("Could not write ticket cache to %s: %s", path, exc)
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        return tgt_d

    def check_dotenv(self, dotenv_path: str = ".env"):
        """Check for .env file and load environment variables from it."""

        all_check = load_eptr_credentials_from_dotenv(env_file_path=dotenv_path)
        return all_check

    def check_postprocess(self, postprocess: bool = True):
        self.postprocess = postprocess
        if self.postprocess:
            try:
                from eptr2.mapping.processing import get_postprocess_function  # noqa: F401
            except ImportError:
                logger.warning(
                    "pandas is not installed. Some functionalities may not work properly. Postprocessing is disabled. To disable postprocessing just set 'postprocess' parameter to False when calling EPTR2 class.",
                )
                self.postprocess = False

    def get_available_calls(self, include_aliases: bool = False):
        """
        Gets all the available calls of eptr2 package. As a reminder, number of calls at eptr2 package might be lower than the actual calls. If include_aliases is set to True, it also includes the aliases.
        """

        if include_aliases:
            return {
                "keys": self.path_map_keys,
                "default_aliases": get_alias_map(),
                "custom_aliases": self.custom_aliases,
            }

        return self.path_map_keys

    def get_number_of_calls(self):
        """
        List the number of calls in the package. It also lists the number of derived calls and API calls (excluding derived calls).
        """

        d = {
            "all_calls": self.path_map_keys,
            "derived_calls": get_derived_calls(),
        }
        d["n_total_calls"] = len(d["all_calls"])
        d["n_derived_calls"] = len(d["derived_calls"])
        d["n_api_calls"] = len(d["all_calls"]) - len(d["derived_calls"])

        return d

    def get_aliases(self, include_custom_aliases: bool = False):
        """
        Gets only the aliases. If include_custom_aliases is set to True, it also includes the user defined aliases (custom_aliases).
        """

        alias_d = get_alias_map()
        if include_custom_aliases:
            alias_d.update(self.custom_aliases)

        return alias_d

    def call(self, key: str, **kwargs):
        """
        Main call function for the API. This function is used to process parameters and make calls to EPIAS Transparency API.

        drop_duplicates=True drops rows that are identical in every column from the DataFrame (postprocessed results only), e.g. EPİAŞ's mcp-smp-imb returned every hour of 2026-11-01 twice. Default False: the data is returned as EPİAŞ sends it.
        """

        raw_key = key
        key = alias_to_path(alias=key, custom_aliases=self.custom_aliases)

        if key not in self.path_map_keys:
            if raw_key == key:
                raise Exception(
                    f"This call {raw_key} is not yet defined in calls or aliases. Call 'get_available_calls' method to see the available calls."
                )
            else:
                raise Exception(
                    f"This alias {raw_key} forwarded to key {key} is not yet defined in calls. Call 'get_available_calls' method to see the available calls."
                )

        call_path = get_total_path(key)
        call_method = get_call_method(key)
        required_body_params = get_required_parameters(key)
        call_body_raw = kwargs.pop("call_body", kwargs)

        ### There are some calls requiring special handling, they have a special function to process them
        call_body_raw = process_special_calls(key, call_body_raw)

        optional_body_params = get_optional_parameters(key)
        all_params = required_body_params + optional_body_params

        ## Unrecognized parameters used to be dropped silently, which could
        ## change the meaning of a request rather than fail it: a misspelled
        ## filter (e.g. `ppID` instead of `pp_id`) turned a filtered query into
        ## an unfiltered one that still returned a plausible-looking result.
        unknown_params = [
            k
            for k in call_body_raw
            if k not in all_params and k not in RESERVED_CALL_OPTIONS
        ]
        if unknown_params:
            ## Match case- and underscore-insensitively so the common
            ## camelCase/snake_case mix-ups (ppID -> pp_id) are suggested.
            def _norm(name):
                return name.replace("_", "").lower()

            normalized = {_norm(p): p for p in all_params}
            suggestions = {}
            for bad_key in unknown_params:
                exact = normalized.get(_norm(bad_key))
                if exact:
                    suggestions[bad_key] = [exact]
                    continue
                close = difflib.get_close_matches(
                    _norm(bad_key), list(normalized), n=2, cutoff=0.6
                )
                if close:
                    suggestions[bad_key] = [normalized[c] for c in close]
            hint = (
                " Did you mean: "
                + "; ".join(f"{k} -> {', '.join(v)}" for k, v in suggestions.items())
                + "."
                if suggestions
                else ""
            )
            detail = (
                f"Call '{key}' does not accept parameter(s) "
                f"{sorted(unknown_params)}. Accepted parameters: "
                f"{sorted(all_params)}.{hint}"
            )

            strict_params = kwargs.get(
                "strict_params", self.__dict__.get("strict_params", False)
            )
            if strict_params:
                raise ValueError(detail)

            warnings.warn(
                detail
                + " The request is sent WITHOUT them, so any filtering they were"
                + " meant to apply will not take effect. Pass strict_params=True"
                + " (per call or on EPTR2) to raise instead.",
                UserWarning,
                stacklevel=2,
            )

        ## Data EPİAŞ stopped serving on 2027-01-01. Such a request is stopped below,
        ## after the archive lookup (older archived responses stay valid).
        discontinued = (
            None if self.__dict__.get("is_test") else discontinued_notice(key, call_body_raw)
        )
        allow_discontinued = kwargs.get("allow_discontinued")
        if allow_discontinued is None:
            allow_discontinued = self.__dict__.get("allow_discontinued")
        blocked = discontinued is not None and not discontinued_allowed(allow_discontinued)

        ## Data leaving the mandatory Transparency Platform list on 2027-01-01
        ## (EPDK Decisions 14968 / 14967): warn once per key and process.
        if not blocked:
            warn_publication_change(
                key,
                call_body_raw,
                stacklevel=3,
                enabled=kwargs.get(
                    "transparency_warnings", self.__dict__.get("transparency_warnings")
                ),
            )

        ## Generated wrappers forward unset optional parameters as None; an
        ## optional None means "not given" (a None date would crash preprocessing)
        call_body = {
            k: preprocess_parameter(k, v)
            for k, v in call_body_raw.items()  ## If there is a call_body parameter in kwargsi, use it, else use kwargs
            if k in all_params and not (v is None and k not in required_body_params)
        }

        for body_key in required_body_params:
            if body_key not in call_body.keys():
                call_body[body_key] = preprocess_parameter(body_key, None)
            kwargs.pop(body_key, None)

        ## eptr2-named parameters, for the archive's settle window
        params_pre = dict(call_body)

        if call_body is not None:
            if not all([x in call_body.keys() for x in required_body_params]):
                raise Exception("Some required parameters are missing in call body.")

            if kwargs.get("map_param_labels", True):
                cb2 = {}
                for k, v in call_body.items():
                    ## Updated this part to handle multiple labels originating from a single label
                    label = param_label(key, k)
                    value = v
                    if isinstance(label, list):
                        for l in label:  # noqa: E741
                            cb2[l] = value
                    else:
                        cb2[label] = value
                call_body = copy.deepcopy(cb2)

        elif len(required_body_params) > 0:
            raise Exception("Required parameters are missing in call body.")

        ## Fields some calls add to the body as they are (eptr2.mapping.request.BODY_EXTRAS)
        call_body.update(body_extras(key))

        kwargs.setdefault(
            "connect_timeout",
            self.__dict__.get("connect_timeout", DEFAULT_CONNECT_TIMEOUT),
        )
        kwargs.setdefault(
            "read_timeout",
            self.__dict__.get("read_timeout", DEFAULT_READ_TIMEOUT),
        )

        ## Experimental local archive: look up before any network or login
        archive_ctx = self._archive_context(
            key, call_method, call_path, call_body, params_pre, kwargs, discontinued=discontinued
        )
        if kwargs.get("_archive_probe"):
            ## Used by eptr2.archive.fill_archive: the request's archive context
            ## (key, settle date, archived row), without fetching or logging in
            return archive_ctx
        if archive_ctx is not None and archive_ctx["hit"] is not None:
            return self._finish_response(
                json.loads(archive_ctx["hit"].decode("utf-8")), key, kwargs
            )

        if blocked and not kwargs.get("just_call_phrase"):
            raise TransparencyDiscontinuedError(
                discontinued + " The request was not sent; allow_discontinued=True (per call or on EPTR2) sends it anyway."
            )

        ## Validation above runs before login, so a bad request fails without one
        self.check_renew_tgt(**kwargs)

        res = transparency_call(
            call_path=call_path,
            call_method=call_method,
            call_body=call_body,
            root_phrase=self.root_phrase,
            ssl_verify=self.ssl_verify,
            is_test=self.is_test,
            tgt=self.tgt,
            **kwargs,
        )

        self.note_request()

        if kwargs.get("get_raw_response", self.get_raw_response):
            return res

        if archive_ctx is not None and discontinued is None:
            self._archive_store(archive_ctx, res)

        ## HTTP 204: EPİAŞ has nothing to return yet
        if getattr(res, "status", 200) == 204:
            if kwargs.get("postprocess", self.postprocess):
                import pandas as pd

                return pd.DataFrame()
            return {}

        return self._finish_response(json.loads(res.data.decode("utf-8")), key, kwargs)

    def _archive_context(
        self, key, call_method, call_path, call_body, params_pre, kwargs, discontinued=None
    ):
        """Archive settings and lookup result of one call, or None if the archive does not apply."""
        from eptr2 import archive as _archive
        from eptr2.mapping import settle

        settings = _archive.resolve_archive_settings(
            call={k: kwargs.get(k) for k in _archive.OPTION_NAMES},
            client={k: self.__dict__.get(k) for k in _archive.OPTION_NAMES},
        )
        if settings is None:
            return None
        if kwargs.get("get_raw_response", self.__dict__.get("get_raw_response", False)):
            return None
        if kwargs.get("just_call_phrase") or key in settle.NEVER_ARCHIVE:
            return None
        root = self.__dict__.get("root_phrase")
        if not isinstance(root, str):
            return None
        end_date = settle.request_end_date(params_pre)
        if end_date is None:
            return None
        try:
            body_json = json.dumps(
                _archive.canonical_body(call_body),
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                default=_json_default,
            )
        except (TypeError, ValueError):
            return None
        url = build_call_url(call_path, root, kwargs.get("query_parameters"))
        archive_key = _archive.request_key(key, call_method, url, body_json)
        settled = settle.settled_from(
            key,
            end_date,
            call_days=settings.call_settle_days,
            default_days=settings.settle_days,
        )
        ctx = {
            "settings": settings,
            "key": key,
            "method": call_method,
            "url": url,
            "body_json": body_json,
            "end_date": end_date,
            "archive_key": archive_key,
            "settled": settled,
            "hit": None,
            "discontinued": discontinued,
        }
        if settings.overwrite:
            return ctx
        row = _archive.lookup(settings, archive_key)
        if row is None:
            return ctx
        ## A row stored under a shorter window (e.g. archive_settle_days=0) is not
        ## served to a caller whose window it was fetched inside.
        if _archive.fetched_day_istanbul(row["fetched_at"]) < settled:
            return ctx
        ## Fetched after EPİAŞ stopped serving the data: the whole market's figures
        ## under an organization's request
        if discontinued is not None and _archive.fetched_day_istanbul(
            row["fetched_at"]
        ) >= datetime.fromisoformat(DISCONTINUED_SINCE).date():
            return ctx
        ctx["hit"] = row["response"]
        return ctx

    def _archive_store(self, ctx, res):
        """Store a fetched response if it is settled and has records."""
        from eptr2 import archive as _archive
        from eptr2.mapping import settle

        if settle.today_istanbul() < ctx["settled"]:
            return
        data = res.data
        n_items = _archive.storable_items(data)
        if n_items <= 0:
            return
        _archive.store(
            ctx["settings"],
            ctx["archive_key"],
            call_key=ctx["key"],
            method=ctx["method"],
            url=ctx["url"],
            body_json=ctx["body_json"],
            end_date=ctx["end_date"],
            data=data,
            n_items=n_items,
            http_status=int(getattr(res, "status", 200) or 200),
        )

    def _finish_response(self, res, key, kwargs):
        """Postprocess (and de-duplicate) a decoded response, fetched or archived."""
        if kwargs.get("postprocess", self.postprocess):
            from eptr2.mapping.processing import get_postprocess_function

            df = get_postprocess_function(key)(res, key=key)
            if kwargs.get("drop_duplicates", False) and hasattr(df, "drop_duplicates"):
                n_rows = len(df)
                df = df.drop_duplicates().reset_index(drop=True)
                if len(df) < n_rows:
                    logger.warning(
                        "%s: dropped %d duplicate row(s) returned by EPİAŞ.",
                        key,
                        n_rows - len(df),
                    )
            return df

        return res


def tgt_account_id(
    username: str | None,
    profile: str | None = None,
    environment: str | None = None,
) -> str:
    """Stable, non-reversible identifier for a cached ticket's owner.

    Only the username is hashed; passwords never take part in cache identity.
    ``environment`` is the service root (production vs the -prp test platform,
    or a custom root): a ticket issued by one environment is not valid for
    another, so it must not be reused across them. ``profile`` separates
    several credential sets sharing a directory; the common single-credential
    case leaves it at the default.
    """
    raw = f"{profile or 'default'}:{environment or 'default'}:{username or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


## Default bounded execution policy. Without these, urllib3 waits indefinitely,
## so an unattended agent job could hang forever on a stalled connection.
## Override per call with request_kwargs={"timeout": ...} or per client with
## EPTR2(connect_timeout=..., read_timeout=...).
DEFAULT_CONNECT_TIMEOUT = 10.0
DEFAULT_READ_TIMEOUT = 60.0
## Composite helpers issue many requests in a loop, so they bound each request
## a little tighter than the client-wide read timeout. These budgets exist to
## ride out transient slowness rather than to fail fast: too tight and an
## ordinary slow response aborts a whole multi-call job.
DEFAULT_COMPOSITE_TIMEOUT = 15.0
## Some endpoints routinely return large payloads and need a longer budget
## than the ordinary per-request one (the intraday log is the clearest case).
DEFAULT_COMPOSITE_TIMEOUT_LONG = 30.0
DEFAULT_COMPOSITE_RETRIES = 4
DEFAULT_COMPOSITE_BACKOFF = 3.0


## Authentication was already bounded at 10s before default timeouts
## existed; keep that unless the client configures its own.
DEFAULT_LOGIN_TIMEOUT = 10.0


def _json_default(o):
    ## numpy / pandas values (e.g. an org id taken from a DataFrame is int64) -> plain Python values;
    ## tolist() keeps arrays and Series as lists and turns scalars into Python scalars
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")


def apply_default_timeout(
    request_kwargs: dict | None,
    connect_timeout: float | None = None,
    read_timeout: float | None = None,
) -> dict:
    """Return request kwargs with a bounded timeout, honouring an explicit one.

    Note that connect and read timeouts are per-operation limits, not a total
    wall-clock deadline for the request.
    """
    out = dict(request_kwargs or {})
    if "timeout" not in out:
        out["timeout"] = urllib3.Timeout(
            connect=DEFAULT_CONNECT_TIMEOUT if connect_timeout is None else connect_timeout,
            read=DEFAULT_READ_TIMEOUT if read_timeout is None else read_timeout,
        )
    return out


## Options accepted by EPTR2.call / transparency_call that are NOT endpoint
## parameters. Anything else that is not an endpoint parameter is very likely a
## caller mistake, so it is reported instead of being dropped in silence.
RESERVED_CALL_OPTIONS = frozenset(
    {
        "call_body",
        "connect_timeout",
        "credentials_file_path",
        "custom_aliases",
        "drop_duplicates",
        "force_renew_tgt",
        "get_raw_response",
        "is_test",
        "map_param_labels",
        "new_login_method",
        "postprocess",
        "query_parameters",
        "read_timeout",
        "request_kwargs",
        "retries",
        "retry_attempts",
        "retry_backoff",
        "retry_backoff_max",
        "retry_jitter",
        "retry_on_exceptions",
        "retry_on_status",
        "root_phrase",
        "bare_get",
        "secure",
        "just_call_phrase",
        "skip_tgt_update",
        "ssl_verify",
        "strict_params",
        "tgt",
        "tgt_d",
        "tgt_path",
        "tgt_profile",
        "transparency_warnings",
        "allow_discontinued",
        "archive",
        "archive_path",
        "archive_overwrite",
        "archive_settle_days",
        "_archive_probe",
    }
)


def transparency_call(
    call_path: dict,
    call_method: str,
    call_body: dict | None = None,
    is_test: bool = False,
    tgt: str = None,
    **kwargs,
):
    """
    Core function to perform the calls and return results. This function is used by the EPTR2 class to make calls to EPIAS Transparency API.
    """

    ## kwargs are
    ### secure: bool
    ### query_parameters: dict
    ### just_call_phrase: bool

    root_phrase = kwargs.get("root_phrase", API["test_base_url" if is_test else "base_url"])

    call_phrase = build_call_url(call_path, root_phrase, kwargs.get("query_parameters"))

    if kwargs.pop("just_call_phrase", False):
        return call_phrase

    if call_body is not None and call_body != {} and call_method == "GET":
        raise Exception("GET method does not allow body parameters.")

    ## bare_get: send a GET without a body or Content-Type (the Dâhilî Bilgi Platformu's
    ## firewall answers a GET with Content-Type application/json with an HTML page)
    bare_get = bool(kwargs.pop("bare_get", False)) and call_method == "GET"

    ssl_verify = kwargs.pop("ssl_verify", True)

    http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED" if ssl_verify else "CERT_NONE")

    header_d = {} if bare_get else {"Content-Type": API["request"]["headers"]["Content-Type"]}
    if tgt is not None:
        header_d["TGT"] = tgt

    full_url = urljoin(call_phrase, "")
    retry_attempts = max(1, int(kwargs.pop("retry_attempts", kwargs.pop("retries", 1))))
    retry_backoff = float(kwargs.pop("retry_backoff", 0.5))
    retry_backoff_max = float(kwargs.pop("retry_backoff_max", 5.0))
    retry_jitter = float(kwargs.pop("retry_jitter", 0.1))
    # By default retry only on timeout-like conditions
    retry_on_status = set(kwargs.pop("retry_on_status", {408, 504}))
    timeout_exceptions = (
        urllib3.exceptions.TimeoutError,
        urllib3.exceptions.ReadTimeoutError,
        urllib3.exceptions.ConnectTimeoutError,
        socket.timeout,
        TimeoutError,
    )
    retry_on_exceptions = tuple(kwargs.pop("retry_on_exceptions", timeout_exceptions))
    request_kwargs = apply_default_timeout(
        kwargs.get("request_kwargs"),
        connect_timeout=kwargs.pop("connect_timeout", None),
        read_timeout=kwargs.pop("read_timeout", None),
    )

    def _sleep_with_backoff(current_delay: float) -> float:
        jitter_factor = 1 + random.uniform(-retry_jitter, retry_jitter)
        sleep_time = max(0.0, min(current_delay * jitter_factor, retry_backoff_max))
        time.sleep(sleep_time)
        return min(current_delay * 2, retry_backoff_max)

    attempt = 1
    delay = retry_backoff
    while True:
        try:
            res = http.request(
                method=call_method,
                url=full_url,
                body=None if bare_get else json.dumps(call_body, default=_json_default),
                headers=header_d,
                **request_kwargs,
            )
        except retry_on_exceptions:
            if attempt >= retry_attempts:
                raise
            delay = _sleep_with_backoff(delay)
            attempt += 1
            continue

        if res.status in [200, 201, 204]:
            content_type = (res.headers or {}).get("Content-Type", "") if hasattr(res, "headers") else ""
            if isinstance(content_type, str) and content_type.startswith("text/html"):
                raise Exception(
                    f"EPİAŞ returned an HTML page instead of JSON (HTTP {res.status}) for {full_url}; "
                    "the request may have been blocked by EPİAŞ's firewall."
                )
            return res

        if res.status not in retry_on_status or attempt >= retry_attempts:
            raise Exception(
                "Request failed with status code: "
                + str(res.status)
                + "\n"
                + res.data.decode("utf-8")
            )

        delay = _sleep_with_backoff(delay)
        attempt += 1


## Keys read from .env: credentials, then eptr2 switches (environment wins for those)
_DOTENV_KEYS = (
    "EPTR_USERNAME",
    "EPTR_PASSWORD",
    "EPTR2_TRANSPARENCY_WARNINGS",
    "EPTR2_ALLOW_DISCONTINUED",
    "EPTR2_ARCHIVE",
    "EPTR2_ARCHIVE_PATH",
    "EPTR2_ARCHIVE_OVERWRITE",
    "EPTR2_ARCHIVE_SETTLE_DAYS",
)


def build_call_url(call_path: str, root_phrase: str, query_parameters: dict | None = None) -> str:
    """The request URL: root, path and query parameters (not body parameters)."""
    call_phrase = urljoin(root_phrase, call_path)
    q_params = query_parameters or {}
    if len(q_params.keys()) > 0:
        call_phrase += "?" + "&".join([str(k) + "=" + str(v) for k, v in q_params.items()])
    return call_phrase


def load_eptr_credentials_from_dotenv(env_file_path: str = ".env") -> None:
    """
    Load (only) EPTR credentials and the eptr2 switches (EPTR2_TRANSPARENCY_WARNINGS, EPTR2_ALLOW_DISCONTINUED, EPTR2_ARCHIVE*) from a .env file and set them as environment variables.
    """

    check_d = {"EPTR_USERNAME": False, "EPTR_PASSWORD": False}
    ### If the .env file does not exist, return False and print a warning
    if not os.path.exists(env_file_path):
        logger.warning("Dotenv file not found at %s.", env_file_path)
        return check_d

    ## Read the .env file line by line
    with open(env_file_path) as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key not in _DOTENV_KEYS:
                continue
            value = shlex.split(value, posix=True)[0] if value else ""
            ## Only set EPTR_USERNAME and EPTR_PASSWORD
            if key in ["EPTR_USERNAME", "EPTR_PASSWORD"]:
                os.environ[key] = value
                check_d[key] = True
            ## and the eptr2 switches (EPTR2_TRANSPARENCY_WARNINGS, EPTR2_ALLOW_DISCONTINUED, EPTR2_ARCHIVE*);
            ## a variable already set in the environment wins
            else:
                os.environ.setdefault(key, value)

    return check_d


def set_eptr_credentials_to_env(cred_path: str = "creds/eptr_credentials.json"):
    """Set EPTR credentials to environment variables from a JSON file."""

    logger.warning(
        "DEPRECATED in favor of dotenv usage. Use use_dotenv parameter and environment file instead."
    )

    if not os.path.exists(cred_path):
        raise FileNotFoundError(
            f"Credentials file not found at {cred_path}. Please provide a valid path or put your eptr_credentials.json file there."
        )

    try:
        with open(cred_path, "r") as f:
            cred_d: dict = json.load(f)

        os.environ["EPTR_USERNAME"] = cred_d["EPTR_USERNAME"]
        os.environ["EPTR_PASSWORD"] = cred_d["EPTR_PASSWORD"]
        if "tgt_d" in cred_d.keys():
            os.environ["tgt_d"] = json.dumps(cred_d["tgt_d"])
    except Exception as e:
        raise ValueError(
            f"Error while reading the credentials file from path {cred_path}. Please check the file format and content. Error: {e}"
        ) from e


def eptr_w_tgt_wrapper(
    cred_path: str = "creds/eptr_credentials.json", **kwargs
) -> EPTR2:
    """This function is a wrapper for the EPTR2 class to handle TGT (Ticket Granting Ticket) management and credentials loading. This way TGT is automatically renewed when it expires, and credentials are loaded from a file or environment variables."""

    logger.warning(
        "This function is being deprecated. Please use EPTR2 class directly with recycle_tgt=True parameter. Soon enough, recycle_tgt parameter will be set to True by default in EPTR2 class."
    )

    ### Initially you can define EPTR_USERNAME and EPTR_PASSWORD in the keyword arguments (strictly optional) and even tgt_d optional parameter. It is not a conventional use of this function.
    username = kwargs.get("EPTR_USERNAME", None)
    password = kwargs.get("EPTR_PASSWORD", None)
    tgt_d = None

    ### If username and password are not defined in the keyword arguments, try to get them from the environment variables.
    if username is not None:
        os.environ["EPTR_USERNAME"] = username
    else:
        username = os.getenv("EPTR_USERNAME", None)
    if password is not None:
        os.environ["EPTR_PASSWORD"] = password
    else:
        password = os.getenv("EPTR_PASSWORD", None)

    ### Check for EPTR_USERNAME and EPTR_PASSWORD in the environment variables. If they are not set, try to get them from the credentials file.
    if any([k is None for k in [username, password]]):
        set_eptr_credentials_to_env(cred_path)
        username = os.getenv("EPTR_USERNAME", None)
        password = os.getenv("EPTR_PASSWORD", None)
        tgt_d = os.getenv("tgt_d", None)
        if tgt_d is not None:
            tgt_d = json.loads(tgt_d)
    else:
        tgt_d = kwargs.get("tgt_d", None)
        if tgt_d is not None:
            os.environ["tgt_d"] = json.dumps(tgt_d)

        if tgt_d is None:
            tgt_d = os.getenv("tgt_d", None)
            if tgt_d is not None:
                tgt_d = json.loads(tgt_d)

    ### Check for EPTR_USERNAME and EPTR_PASSWORD in the environment variables. If they are not set, raise an error. (Sanity check)

    if any([k is None for k in [username, password]]):
        raise ValueError(
            "EPTR_USERNAME and/or EPTR_PASSWORD is not set in the environment variables. They are also not acquired from the credentials file."
        )

    eptr = EPTR2(
        username=username,
        password=password,
        tgt_d=tgt_d,
    )

    if kwargs.get("skip_tgt_update", False):
        return eptr

    ### Export the tgt information and check with the existing one. If they are different, update the environment variables and the credentials file.
    tgt_d2 = eptr.export_tgt_info()

    if tgt_d != tgt_d2:
        os.environ["tgt_d"] = json.dumps(tgt_d2)

        if all([x in os.environ.keys() for x in ["EPTR_USERNAME", "EPTR_PASSWORD"]]):
            with open(cred_path, "w") as f:
                json.dump(
                    {
                        "EPTR_USERNAME": os.getenv("EPTR_USERNAME", None),
                        "EPTR_PASSWORD": os.getenv("EPTR_PASSWORD", None),
                        "tgt_d": tgt_d2,
                    },
                    f,
                )
        else:
            logger.warning(
                "EPTR_USERNAME and/or EPTR_PASSWORD are not set in the environment variables. Credentials file is not updated."
            )

    return eptr


def generate_eptr2_credentials_file(
    username: str = "YOUR_USERNAME",
    password: str = "YOUR_PASSWORD",
    cred_path: str = "creds/eptr_credentials.json",
    overwrite: bool = False,
):
    """Generate a credentials file for EPTR2 class. It creates a JSON file with EPTR_USERNAME and EPTR_PASSWORD."""

    logger.warning(
        "DEPRECATED in favor of dotenv usage. Use use_dotenv parameter and environment file instead."
    )

    if not overwrite and os.path.exists(cred_path):
        logger.info(
            f"Credentials file already exists at {cred_path}. Use overwrite=True to overwrite."
        )
        return

    if not os.path.exists(os.path.dirname(cred_path)):
        os.makedirs(os.path.dirname(cred_path))

    cred_d = {
        "EPTR_USERNAME": username,
        "EPTR_PASSWORD": password,
    }

    with open(cred_path, "w") as f:
        json.dump(cred_d, f)

    logger.info("Credentials file created at %s.", cred_path)
