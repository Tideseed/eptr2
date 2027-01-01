---
name: eptr2-api-discovery
description: Find eptr2 electricity and natural-gas endpoints, aliases, parameters, and Python helpers without credentials. Use when choosing an API call or exploring available EPIAS data.
---

# Discover eptr2 APIs

Use the installed package's metadata before constructing a client. Discovery does not need credentials or an API request. Match the installed version rather than assuming GitHub main matches the user's environment.

```python
from eptr2.agentic import list_calls, search_calls, describe_call, load_bundled_schema

calls = list_calls()
price_calls = search_calls("price")
description = describe_call("ptf")  # resolves to mcp
schema = load_bundled_schema()     # works without pandas
print(description)
```

For a shell-driven runtime:

```bash
eptr2 search "market clearing"
eptr2 describe mcp --format json
eptr2 list --category GÖP --format json
eptr2 schema --stdout
```

A `publication_change` entry in `describe_call` (or the schema) means the data leaves the mandatory Transparency Platform list on 2027-01-01 (EPDK Decisions 14968 and 14967) and may stop being served; `eptr.call` then warns with `TransparencyListWarning` (once per call key; off with `transparency_warnings=False`, `eptr2.set_transparency_warnings(False)` or `EPTR2_TRANSPARENCY_WARNINGS=0`). Prefer the alternative it names.

Outage, maintenance and other inside-information notices (`mms`, `international-line-events`) moved to EPİAŞ's Dâhilî Bilgi Platformu (DBP) on 2027-01-01 and are no longer served as `eptr.call` keys. Read them with the experimental `epdbp` package that ships with eptr2 (a separate client, not `eptr.call` keys; Python only, no CLI or MCP tools): `from epdbp import EPDBP; EPDBP().messages(start_date, end_date, org_ids=[...], event_types=[...], unavailability_types=[...])`. The production service is live since 2026-12-31 and holds notices published from that day on; earlier ones are no longer served. A `discontinued` entry in `describe_call` marks the calls EPİAŞ stopped serving; eptr2 stops those requests (`allow_discontinued=True` sends them anyway). `is_test=True` reads the DBP test environment. `event_types()` lists the event type ids; `org_ids` are Transparency Platform organization ids. Capacities (MW) are per period: by default each row is one notice period (`periodStart`, `periodEnd`, `availableCapacity`, `unavailableCapacity`), so count notices by `messageId`; `timeline=False` gives one row per notice. See `docs/user-guide/dbp.md`.

For repeated requests over settled past dates, the experimental local archive (`EPTR2(archive=True)` or `EPTR2_ARCHIVE=1`, off by default) keeps settled responses in a local SQLite file as they are fetched and answers repeats without network or login; it keeps nothing inside a call's settle window (see `eptr2.mapping.settle`), so recent data is always fetched. Rows are keyed by the exact request, so request in a fixed rhythm (a day or a month at a time). `archive_overwrite=True` refreshes a row. To build an archive of a range, use `fill_archive(call_key, start_date, end_date, eptr=eptr, **params)` from `eptr2.archive` (CLI: `eptr2 archive fill KEY --start-date ... --end-date ... -p org_id=...`; MCP: `fill_eptr2_archive`): it requests a calendar month (else a day) at a time, skips what is archived or not settled yet, and can be rerun to continue. `eptr2 archive info` (MCP: `get_eptr2_archive_info`) shows what is archived, without credentials.

Inspect required and optional parameters, then choose the date range and IDs relevant to the user's question. An alias is not necessarily a wrapper name: inspect `eptr2.calls` before importing a guessed `get_*` function. Raw result types vary by endpoint; inspect the response instead of assuming every call returns a DataFrame.

When executing an authorized data query, reuse a client with `strict_params=True` and automatic `.env` loading. Use the user's existing environment and runtime tools; no particular model vendor, shell-tool name, or skill directory is required.

Read [endpoint-categories.md](endpoint-categories.md) for domain routing and ID lookups. If the console command is unavailable, use `python -m eptr2` or the bundled [discovery script](scripts/list_endpoints.py).
