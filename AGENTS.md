# EPTR2 for AI Agents

This document is the canonical quick reference for AI agents and assistants working with the eptr2 library. It is provider-agnostic: everything here works with any agent runtime (MCP clients, shell-driven agents, SKILL.md-compatible assistants).

eptr2 is a Python client for Turkish electricity and natural gas market data from the EPIAS Transparency Platform v2.0, with 274 API endpoints.

## How to Learn This Library (Recommended Path)

If you are an AI agent encountering eptr2 for the first time, learn it in this order — each step needs no credentials:

1. **Read this file** (AGENTS.md) end to end: authentication, usage pattern, call keys, abbreviations.
2. **Load the machine-readable schema** for the full endpoint catalog with parameters:
   - installed package: `eptr2 schema --stdout`
   - from GitHub: <https://raw.githubusercontent.com/Tideseed/eptr2/main/eptr2_api_schema.json>
3. **Query interactively while coding**: `eptr2 search <keyword>` (English/Turkish) and `eptr2 describe <key>` (parameters, method, path), or in Python `from eptr2.agentic import search_calls, describe_call`.
4. **Install the bundled skills** (`eptr2 install-skills`) for task-specific guidance on prices, consumption, generation, imbalance costs and market operations — including worked examples and formulas.
5. **Learn the domain terms** from the abbreviations table at the bottom of this file; Turkish terms (PTF, SMF, KGÜP, UEVM) appear throughout the API.
6. **See working code**: `examples/` in the repo, the docs site (<https://tideseed.github.io/eptr2/>), and `tests/` (especially `tests/test_cli.py` and `tests/test_mcp_server.py` for the agent-facing surfaces).

For understanding the codebase itself (contributing rather than using): start at `src/eptr2/main.py` (`EPTR2.call`), then `src/eptr2/mapping/` (endpoint metadata — the single source of truth that discovery, schema and MCP tools are generated from), `src/eptr2/composite/` (multi-call helpers), and `src/eptr2/util/costs.py` (imbalance/KUPST math).

## Installation

```bash
# Recommended: all extras (pandas, MCP server support)
pip install "eptr2[allextras]"

# Basic installation (minimal dependencies)
pip install eptr2
```

## Authentication

Register at https://kayit.epias.com.tr/epias-transparency-platform-registration-form to get credentials.

1. **Environment variables** (recommended): set `EPTR_USERNAME` and `EPTR_PASSWORD` in a `.env` file, then `EPTR2(use_dotenv=True, recycle_tgt=True)`
2. **Direct credentials**: `EPTR2(username="email@example.com", password="password")`

## Basic Usage Pattern

```python
from eptr2 import EPTR2

eptr = EPTR2(use_dotenv=True, recycle_tgt=True)
result = eptr.call("mcp", start_date="2024-07-29", end_date="2024-07-29")
```

## Client Options Worth Knowing (for unattended use)

```python
eptr = EPTR2(
    use_dotenv=True,
    recycle_tgt=True,
    strict_params=True,     # raise on unknown parameters instead of warning
    connect_timeout=10.0,   # seconds; per-operation, not a total deadline
    read_timeout=60.0,
    tgt_profile="prod",     # separate cached tickets per credential set
    transparency_warnings=False,  # silence the 2027 Transparency list warnings
)
```

- **`strict_params`** (default `False`): unknown parameters are dropped from the
  request, which can silently widen a query — a misspelled `ppID` instead of
  `pp_id` turns a filtered request into an unfiltered one. By default this
  raises a warning naming the correct parameter; set `strict_params=True`
  (per client or per call) to make it an error instead. **Recommended for
  unattended agents.**
- **Timeouts** default to 10s connect / 60s read to bound connection and read waits; these are not a total job deadline.
  Override per call with `request_kwargs={"timeout": ...}`.
- **`tgt_profile`** separates cached authentication tickets when several
  credential sets share a working directory. Tickets are already scoped to the
  account, so the usual single-credential case needs no profile.

## Local Archive (experimental)

Off by default. `EPTR2(archive=True)`, `eptr.call(..., archive=True)`, `eptr2.set_archive(True)` or
`EPTR2_ARCHIVE=1` (also in `.env`) keep settled raw responses in a local SQLite archive as they are fetched
(`archive_path` / `EPTR2_ARCHIVE_PATH`, default `~/.local/share/eptr2/archive.sqlite`). Repeated requests are
answered without network or login. Rows do not expire.

- **What is kept:** only settled data. A request whose last date is inside the call's settle window is not kept:
  - 2 days by default;
  - 6 days for per-organization matchings;
  - 9 days for production plans;
  - for settlement-month data, the end of the month + 45 days.

  See `eptr2.mapping.settle`.
- **What is not kept:** empty, error and non-JSON responses, and requests without dates.
- **Keyed by the exact request:** request in a fixed rhythm (for example one day or one month at a time) to reuse it.
- **Refreshing:** `archive_overwrite=True` refetches and replaces a row; a failed or empty refetch keeps it.
- **Size:** a year of market-wide data is a few hundred MB at most, mostly the GİP trade log (`idm-log`). No size limit.
- **Filling:** `fill_archive(call_key, start_date, end_date, eptr=eptr, **params)` (or `eptr2 archive fill`) requests
  a range a calendar month (else a day) at a time, skips what is archived and what is not settled yet, records
  settled empty answers so later fills skip them, and can be stopped and rerun. Returns a summary per outcome.

```python
from eptr2.archive import fill_archive, archive_info
fill_archive("kgup", "2025-01-01", "2026-11-30", eptr=eptr, org_id=123)
archive_info()   # per call key: rows, first/last archived end date, empty_checked
```

Guide: `docs/user-guide/local-archive.md`.

## Dâhilî Bilgi Platformu: epdbp (experimental)

Outage, maintenance and other inside-information notices move to EPİAŞ's Dâhilî Bilgi Platformu (DBP) on
2027-01-01. The `epdbp` package ships with eptr2 (same install and version) and reads them with the same
credentials. It is a separate client, not `eptr.call` keys.

```python
from epdbp import EPDBP
dbp = EPDBP()               # production, live since 2026-12-31
dbp.messages("2026-12-31", "2027-01-31", event_types=[1], unavailability_types=[2])
dbp.latest_messages()       # market_type=1 electricity
dbp.org_list(); dbp.event_types()
```

- **Live since 2026-12-31:** the production service holds notices published from that day on; the older ones
  (`mms`) are no longer served. `is_test=True` reads EPİAŞ's test environment, which rejects a production ticket and may
  need its own account; it applies to the epdbp client only, and its ticket is cached in `.epdbp-test-tgt`, apart
  from eptr2's `.eptr2-tgt`. `root_phrase` sets another host.
- **`messages`** returns notices whose period overlaps `start_date`..`end_date` (the whole last day), all pages
  joined. Filters: `org_ids` (Transparency organization ids), `event_status` (1 active, 2 completed, 3 cancelled),
  `event_types` (see `event_types()`), `unavailability_types` (1 planned, 2 unplanned), `fuel_types`.
- Tables are plain (no lists or dicts in cells). Lookup fields become a value and an `...Id` column; units become
  `uevcbId`/`uevcbName`/`uevcbEic`. `timeline=True` (default) gives one row per notice period with
  `periodStart`, `periodEnd` and that period's `availableCapacity`/`unavailableCapacity` (the notice's own are
  empty); `timeline=False` gives one row per notice with `periodCount`.
- Read service only: publishing notices (EKYS users) is not part of epdbp. Python only: no CLI or MCP surface.
- Schema for other languages: `epdbp/assets/epdbp_api_schema.json` (`python -m epdbp.schema`).

Guide: `docs/user-guide/dbp.md`.

## Command-Line Interface

The `eptr2` CLI is designed for shell-driven agents: data goes to stdout, diagnostics to stderr, nonzero exit codes on error.

```bash
eptr2 list                          # All 274 call keys, grouped by category
eptr2 list --category GÖP           # One category
eptr2 categories                    # Categories with endpoint counts
eptr2 search imbalance              # Keyword search (English and Turkish)
eptr2 describe mcp                  # Parameters, method, path for one call
eptr2 call mcp --start-date 2024-07-29 --end-date 2024-07-29
eptr2 call mcp ... --format csv --output prices.csv
eptr2 call some-key -p org_id=123   # Extra parameters
eptr2 schema                        # (Re)generate the machine-readable API schema
eptr2 conformance                   # Request/response checks for clients in other languages
eptr2 install-skills                # Install bundled agent skills
eptr2 mcp-config --client vscode    # Print MCP client config snippet
eptr2 mcp-server                    # Run the MCP server (stdio)
eptr2 call mcp ... --archive        # Use the local archive (experimental)
eptr2 archive fill kgup --start-date 2025-01-01 --end-date 2026-11-30 -p org_id=123
eptr2 archive info                  # Archived rows and date ranges per call key
eptr2 archive clear --call-key KEY  # Delete rows (or --all)
```

Discovery, `archive info` / `archive clear` and MCP server startup need no credentials; authenticated data calls and `archive fill` do.

## Agent Skills

eptr2 bundles 8 agent skills in the open Agent Skills format (a directory with a `SKILL.md` file). Any SKILL.md-compatible runtime can consume them. They ship inside the pip package and install with:

```bash
eptr2 install-skills                 # into ./.agents/skills (project)
eptr2 install-skills --dest user     # into ~/.agents/skills
eptr2 install-skills --client claude  # into ./.claude/skills
eptr2 install-skills --client claude --dest user  # into ~/.claude/skills
eptr2 install-skills --dest PATH     # anywhere your runtime looks for skills
```

| Skill | Triggers On |
|-------|------------|
| **eptr2-price-analysis** | Electricity prices, MCP, PTF, SMP, WAP |
| **eptr2-consumption-data** | Consumption, demand forecast, UECM, load plan |
| **eptr2-generation-tracking** | Generation, UEVM, power plants, renewables |
| **eptr2-imbalance-costs** | Imbalance, KUPST, deviation costs, penalties |
| **eptr2-market-operations** | DAM, IDM, GÖP, GİP, bilateral contracts |
| **eptr2-api-discovery** | Available endpoints, API search, discovery |
| **eptr2-convenience-wrappers** | get_* functions, typed wrappers, eptr2.calls |
| **eptr2-client-in-another-language** | Porting, building a client in Rust, JavaScript, Go, R, ... |

## Agent Plugin

The skills and MCP server also ship together as a portable [Agent Plugin](https://agent-plugins.org) (plugin.json + mcp.json + skills/). Compatible clients can consume it directly from the installed package:

```bash
eptr2 plugin-path                                  # print the plugin root
eptr2 install-plugin --dest ~/.your-agent/plugins/eptr2
```

## Machine-Readable API Schema

`eptr2_api_schema.json` (repo root; also shipped in the package under `eptr2/assets/`) describes all 274 endpoints — categories, bilingual titles/descriptions, HTTP method, path, required and optional parameters — plus composite functions and cost utilities. It is generated from the library's own metadata with `eptr2 schema`, and checked for freshness against the code in tests.

From format 2.1 the schema also says how to send each request, for clients in other languages: `api` (base URLs, TGT
login, headers, date format sent), `parameters` (EPİAŞ field name, type, default, enum per eptr2 parameter) and, per
endpoint, `request` (field names in that call, `fixed_params`, `body_extras`). eptr2 builds its requests from the same
data (`eptr2.mapping.request`); a test checks every call's body against it.

From format 2.2 each endpoint also has `response` (where the records are, their fields and types), `date_range`
(longest range of one request) and `quirks` (known traps); `api` has `date_range_rule` and `rate_limit`. The schema is
over 500 KB: load it in code and look at single entries. `describe_call` shows `date_range` and `quirks` too.

## Building a Client in Another Language

The schema and `src/eptr2/assets/eptr2_conformance.json` (`eptr2 conformance`) are enough; do not translate the Python
code. The conformance file holds the exact request eptr2 sends for sample parameters of every call, so a port can be
checked without login or network. Steps, rules and a minimal JavaScript client:
`docs/ai-integration/other-languages.md`. Complete example: the Rust crate `eptr2`, <https://github.com/Tideseed/eptr2-rs>.

```python
from eptr2.agentic import build_schema, list_calls, search_calls, describe_call
```

## Most Common API Calls

### Prices
- `mcp` or `ptf`: Market Clearing Price (day-ahead market price)
- `smp` or `smf`: System Marginal Price
- `mcp-smp-imb`: Imbalance prices (positive and negative)

### Consumption & Generation
- `rt-cons`: Real-time electricity consumption
- `rt-gen`: Real-time generation by resource type
- `load-plan`: Demand forecast (load plan)

### Market Data
- `kgup`: Daily production plan
- `kgtp`: Daily consumption plan
- `uevm`: Settlement-based actual generation (Uzlaştırmaya Esas Veriş Miktarı)
- `pp-list`: Power plant list (for plant-level calls)

## Composite Functions

These combine multiple API calls for convenience:

```python
from eptr2.composite import (
    get_hourly_consumption_and_forecast_data,
    get_hourly_price_and_cost_data,
    get_mcp_monthly_averages,    # Monthly simple and GÖP-volume-weighted average MCP (PTF), TL/USD/EUR
    get_dabi_idm_data,     # DAM + bilateral + intraday volumes, whole market (org_id: stopped since 2027-01-01)
    get_bpm_range,         # Balancing market (YAL/YAT + SMP)
    get_kgup_bulk_range,   # Bulk per-plant production PLANS (KGÜP, by UEVCB id)
    get_rt_gen_bulk_range, # Bulk per-plant REALIZED generation (by powerplant id)
    get_org_estimated_activity,  # Stopped since 2027-01-01 (needs org_id data), except for archived requests
    get_idm_contract_stats,      # Market-wide GİP WAP, MAD (TL/MWh) and TAD (TL) per contract; cached in CSV files by default
)

df = get_hourly_consumption_and_forecast_data(
    start_date="2024-07-29",
    end_date="2024-07-29",
    eptr=eptr,
)
```

**Trap: EPİAŞ swaps bid/ask in GİP matching quantities (`idm-qty`).** The raw response has `clearingQuantityAsk` =
BOUGHT (Alış) and `clearingQuantityBid` = SOLD (Satış). From 1.4.1 the eptr2 DataFrame corrects them
(`clearingQuantityBid` = bought, `clearingQuantityAsk` = sold); `postprocess=False` and eptr2 1.4.0 or earlier keep
EPİAŞ's labels. `get_dabi_idm_data` maps them to `idm_long` (purchases) and `idm_short` (sales) in every version; its nets
are long minus short (net purchases) and `net_sales` has the opposite sign. Code written for earlier versions that
swapped the columns itself (`clearingQuantityAsk` → buy) double-swaps silently on 1.4.1: switch it to `postprocess=False`
(raw labels in every version) or `get_dabi_idm_data`, or pin `eptr2<1.4.1`, and do not mix tables stored before and after.

Note: composite functions take `start_date`/`end_date` first and the client as the `eptr` keyword argument.

## New Services Since 2027-01-01

| Call | Data |
|---|---|
| `kgtp` | Hourly consumption plan (KGTP, MWh), market total or by `org_id` / `uevcb_id`; data from May 2025, null for hours not published yet |
| `bi-public-private` | Hourly bilateral quantities: total, private, EÜAŞ sales, other public (replaces `bi-euas`) |
| `installed-capacity` | Monthly installed capacity by source |
| `hydro-installed-capacity`, `hydro-installed-capacity-pp-list` | Daily operating capacity per hydroelectric plant, and the plants for its filters |
| `storage-capacity`, `storage-org-list` | Monthly electricity storage power and capacity by technology, and the organizations |
| `dams-active-water`, `dams-water-energy` | Latest active water and its energy equivalent, Türkiye total; no parameters |
| `ng-domestic-consumption` | Domestic natural gas consumption (Sm³) |

On 2027-01-01 `ng-domestic-consumption` had no data yet: it returns an empty DataFrame.

## Averages and Reports (from 1.5.1)

EPİAŞ's own averages (TL/MWh) and report tables, from its reporting service:

| Call | Data |
|---|---|
| `mcp-smp-avg-daily`, `mcp-smp-avg-range` | Average MCP and SMP per day (simple and weighted); simple average of the whole range |
| `mcp-smp-avg-monthly`, `mcp-smp-avg-monthly-bands` | Per month since 2021: simple and weighted; weighted for day, peak and night hours. No parameters |
| `mcp-avg-*`, `smp-avg-*`, `wap-avg-*` | Simple averages; `*` is `daily`, `weekly`, `monthly` or `periods` (quarterly rows only, see traps) |
| `aoptf`, `ren-unit-cost-v1`, `ren-unit-cost-mcp` | Monthly weighted average MCP with the YEKDEM unit cost; first versions and MCP of `ren-unit-cost` |
| `daily-report` | Hourly load plan, bilateral, MCP, SMP, matched DAM quantity, KGÜP, YAL/YAT |
| `daily-prices`, `daily-prices-avg`, `daily-prices-minmax` (`-monthly`, `-yearly`) | One day (`date`): prices, averages, lowest and highest |
| `market-volume-monthly`, `eligible-meter-count`, `eligible-meter-count-growth` | Monthly volumes and eligible consumer meters. No parameters |

**Traps:** in `*-avg-periods` the `HALF_YEAR` and `YEARLY` rows are wrong (EPİAŞ repeats the first quarter: 2025 MCP
2387.37 instead of 2619.81), so use the `QUARTERLY` rows only. `smp-avg-daily` returns only months whose 1st day is in the
date range, `smp-avg-monthly` and `smp-avg-periods` only years whose 1 January is in it; otherwise the result is empty
although there are data. `mcp-avg-monthly` / `-periods` return whole years, the weekly calls, `wap-avg-daily` and
`wap-avg-monthly` whole months: filter by `date`. The SMP averages are in a field named `averageMcp`.
See `quirks` in `describe_call`.

## Data EPİAŞ Stopped Serving on 2027-01-01

EPDK Decisions 14968 and 14967 (RG 20/10/2026 No. 33406) changed the list of data EPİAŞ publishes, and on 2027-01-01
EPİAŞ changed the service (checked live against every call). eptr2 stops these requests before login with
`eptr2.TransparencyDiscontinuedError`; `describe_call` and the schema carry a `discontinued` entry for them.

- **`org_id` is ignored** in `dam-clearing`, `idm-qty`, `bi-long` and `bi-short`: EPİAŞ answers with the whole market's
  figures, also for past dates. Without `org_id` these calls work. `get_dabi_idm_data` with `org_id` and
  `get_org_estimated_activity` depend on them and are stopped too. **eptr2 1.4.5 and earlier do not stop them and return
  market totals as if they were the organization's.**
- **Removed (HTTP 404), 28 calls:** `mms`, `mms-message-type-list`, `international-line-events` (new notices: `epdbp`),
  `dam-clearing-org-list`, `bi-euas`, `planned-outages`, `unplanned-outages`, `long-term-demand-forecast`,
  `monthly-index`, `main-tariff-group-list`, `consumption-breakdown`, `consumer-breakdown`, `profile-group-list`,
  `percentage-consumption-info`, `eligible-consumer-count-detail`, `elig-profile-groups`, `distribution-region-list`,
  `get-distribution-companies`, and every dam call (`basin-list`, `dam-list`, `dams-*`).
- **Archived data stays usable:** responses the local archive kept before 2027-01-01 are still returned.

Send such a request anyway (the narrowest setting given wins; forced responses are not archived):

- per call: `eptr.call(..., allow_discontinued=True)`; per client: `EPTR2(..., allow_discontinued=True)`
- per process: `eptr2.set_allow_discontinued(True)`; by environment: `EPTR2_ALLOW_DISCONTINUED=1` (also in `.env`)

One served call still warns with `eptr2.TransparencyListWarning` (a `FutureWarning`, once per process, with a
`publication_change` entry): `ren-rt-gen` with `pp_id`, which is not on the list at plant level (use `rt-gen`).

Turn the warnings off (the narrowest setting given wins):

- per call: `eptr.call(..., transparency_warnings=False)`
- per client: `EPTR2(..., transparency_warnings=False)`
- per process: `eptr2.set_transparency_warnings(False)` (`None` goes back to the environment)
- by environment: `EPTR2_TRANSPARENCY_WARNINGS=0` (or `false`, `no`, `off`), also read from the `.env` file of
  `EPTR2(use_dotenv=True)`; a variable already set in the environment wins over the file
- or `warnings.filterwarnings("ignore", category=eptr2.TransparencyListWarning)`

## Date Format

Always use ISO format: `YYYY-MM-DD` (e.g., "2024-07-29"). The market timezone is Europe/Istanbul.

## Return Format

- By default returns pandas DataFrame (if pandas installed)
- Can return raw JSON with `postprocess=False`

## Discovery

```python
# In Python
from eptr2.agentic import list_calls, search_calls, describe_call
describe_call("mcp")          # parameters, method, path, descriptions
search_calls("imbalance")     # keyword search in EN/TR

# Or via the client
eptr.get_available_calls()    # list all callable keys
eptr.get_aliases()            # e.g. ptf -> mcp
```

The `get_help_d` function provides raw bilingual metadata for each endpoint (`"tr"` and `"en"` keys):

```python
from eptr2.mapping.help import get_help_d
help_info = get_help_d("mcp")   # category, title, desc, url
```

## Common Parameters

Most calls accept:
- `start_date`: Start date (YYYY-MM-DD)
- `end_date`: End date (YYYY-MM-DD)
- Some require specific IDs:
  - `org_id`: Organization ID
  - `pp_id`: Power plant ID
  - `uevcb_id`: Production unit ID

Use `eptr2 describe <key>` (or `describe_call`) to see exactly which parameters a call needs.

## MCP Server

For agents using the Model Context Protocol:

```bash
eptr2-mcp-server        # or: eptr2 mcp-server, or: python -m eptr2.mcp.server
```

Print a ready-to-paste client configuration:

```bash
eptr2 mcp-config --client vscode         # .vscode/mcp.json shape
eptr2 mcp-config --client claude-desktop
eptr2 mcp-config --client cursor
eptr2 mcp-config                          # generic mcpServers shape
```

### Available MCP Tools (20)

Discovery (no credentials needed):
1. `get_available_eptr2_calls` - List all endpoints
2. `describe_eptr2_call` - Parameters and metadata for one call key
3. `search_eptr2_calls` - Keyword search over endpoints

Data (credentials required):
4. `get_market_clearing_price` - Day-ahead market prices (MCP/PTF)
5. `get_system_marginal_price` - System marginal prices (SMP/SMF)
6. `get_real_time_consumption` - Real-time consumption
7. `get_real_time_generation` - Generation by resource type
8. `get_demand_forecast` - Demand forecasts (load plan)
9. `get_imbalance_price` - Imbalance pricing
10. `call_eptr2_api` - Generic call to any endpoint
11. `get_hourly_consumption_and_forecast` - Composite consumption data
12. `get_price_and_cost_data` - Composite pricing data
13. `get_market_operations_summary` - DAM + bilateral + intraday volumes
14. `get_balancing_market_data` - Balancing market (YAL/YAT + SMP)
15. `get_bulk_production_plans` - Bulk per-plant production plans (KGÜP, by UEVCB id)
16. `get_bulk_actual_generation` - Bulk per-plant realized generation (by powerplant id)

Calculations (pure, no credentials needed):
17. `calculate_imbalance_prices_and_costs` - Unit imbalance prices/costs per hour
    (pass `system_direction` when MCP == SMP; it cannot be inferred from equal prices)
18. `calculate_kupst_deviation_cost` - Production plan deviation (KUPST) cost

Local archive (experimental):
19. `get_eptr2_archive_info` - Archived rows and date ranges per call key (no credentials)
20. `fill_eptr2_archive` - Fill the archive over a date range, 20 requests per tool call (credentials required;
    call again to continue)

Plus resources `eptr2://schema` and `eptr2://help/{call_key}`.

## Error Handling

```python
try:
    result = eptr.call("mcp", start_date="2024-07-29", end_date="2024-07-29")
except Exception as e:
    print(f"Error: {e}")
```

## Key Features

- 274 API endpoints for Turkish electricity and natural gas markets
- Automatic TGT (Ticket Granting Ticket) management
- Credential management via .env files
- Composite functions for common data analysis
- Imbalance/KUPST cost utilities (`eptr2.util.costs`); start with `calculate_imbalance_prices` and `calculate_imbalance_costs`, which resolve every regulation parameter per hour
- Pandas DataFrame integration
- CLI, MCP server, agent skills and machine-readable schema for AI agents

## Resources

- Main README: `/README.md`
- Documentation: https://tideseed.github.io/eptr2/
- Package: https://pypi.org/project/eptr2/
- EPIAS Platform: https://seffaflik.epias.com.tr/

## Common Abbreviations

Since eptr2 is about the Turkish electricity market, many terms are abbreviated in Turkish:

- MCP: Market Clearing Price (Piyasa Takas Fiyatı, PTF)
- SMP: System Marginal Price (Sistem Marjinal Fiyatı, SMF)
- KGÜP: Daily Production Plan (Kesinleşmiş Günlük Üretim Planı)
- UEÇM: Settlement Actual Demand (Uzlaştırmaya Esas Çekiş Miktarı)
- UEVM: Settlement Actual Generation (Uzlaştırmaya Esas Veriş Miktarı)
- KGTP: Daily Consumption Plan (Kesinleşmiş Günlük Tüketim Planı)
- KÜPST: Deviation Cost from Production Plan (Kesinleşmiş Üretim Planından Sapma Tutarı)
- KUDÜP: Settlement Production Plan (Kesinleşmiş Uzlaştırma Dönemi Üretim Planı)
- AOF: Weighted Average Price (Ağırlıklı Ortalama Fiyat)
- GİP: Intraday Market (Gün İçi Piyasası)
- GÖP: Day-Ahead Market (Gün Öncesi Piyasası)
- DGP: Balancing Power Market (Dengeleme Güç Piyasası)
- İA: Bilateral Agreements (İkili Anlaşmalar)
- YAL: Up regulation (Yük Alma)
- YAT: Down regulation (Yük Atma)
