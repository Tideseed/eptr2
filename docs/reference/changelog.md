# Changelog

All notable changes to eptr2 are documented here.

## Version 1.5.1 (unreleased)

### Added
- 28 calls for the data services of EPİAŞ's reporting service that eptr2 did not have yet (274 in total):
    - averages: `mcp-avg-*`, `smp-avg-*` and `wap-avg-*` (each `daily`, `weekly`, `monthly`, `periods`:
      quarters; EPİAŞ's half-year and year rows are wrong), `mcp-smp-avg-daily` (simple and weighted), `mcp-smp-avg-range`, `mcp-smp-avg-monthly` and
      `mcp-smp-avg-monthly-bands` (weighted, for day, peak and night hours);
    - reports: `daily-report`, `daily-prices`, `daily-prices-avg`, `daily-prices-minmax` (also `-monthly`, `-yearly`),
      `market-volume-monthly`, `eligible-meter-count`, `eligible-meter-count-growth`;
    - YEKDEM: `aoptf` (monthly weighted average MCP with the unit cost), `ren-unit-cost-v1`, `ren-unit-cost-mcp`.
- Known traps of these calls are in their `quirks` (`eptr2 describe KEY`). The important ones: the half-year
  and year rows of `*-avg-periods` repeat the first quarter; `smp-avg-daily` is empty unless the 1st of a month is in the
  date range, `smp-avg-monthly` and `smp-avg-periods` unless 1 January is; several calls return whole months or
  years; the SMP averages are in a field named `averageMcp`.
- `get_mcp_monthly_averages` (composite): EPİAŞ's monthly simple and weighted average MCP (PTF) in TL, USD and EUR per
  MWh, one row per month. The weight is the matched quantity of the day-ahead market (GÖP). These figures come with the
  raw `mcp` response; the DataFrame of `mcp` is unchanged.

## Version 1.5.0 (2027-01-01)

**Per-organization data: do not use earlier versions.** Since 2027-01-01 EPİAŞ ignores `org_id` in `dam-clearing`,
`idm-qty`, `bi-long` and `bi-short` and answers with the whole market's figures, also for past dates. eptr2 1.4.5 and
earlier return them as if they were the organization's.

### Breaking
- Requests EPİAŞ stopped serving on 2027-01-01 raise `TransparencyDiscontinuedError` before login: the four calls above
  with `org_id`, and 28 removed calls (HTTP 404; list in AGENTS.md). `get_dabi_idm_data` with `org_id` and
  `get_org_estimated_activity` are affected. `allow_discontinued=True` per call or client,
  `eptr2.set_allow_discontinued(True)` or `EPTR2_ALLOW_DISCONTINUED=1` sends them anyway.
- The local archive still returns responses fetched before 2027-01-01 for these requests, ignores ones fetched later and
  does not store forced ones. `fill_archive` stops at the first missing one.

### Added
- Ten calls for services EPİAŞ added on 2027-01-01 (246 in total): `kgtp` (daily consumption plan, KGTP, from May 2025),
  `bi-public-private` (replaces `bi-euas`), `installed-capacity`, `hydro-installed-capacity` and its plant list
  `hydro-installed-capacity-pp-list`, `storage-capacity` and `storage-org-list` (electricity storage),
  `dams-active-water`, `dams-water-energy` (Türkiye totals) and `ng-domestic-consumption`, which had no data yet on
  that day.
- `describe_call`, the CLI, the MCP server and the schema show a `discontinued` entry for the calls that stopped.

### Fixed
- From 2027-01-01 the ceiling surcharge (x1.05 on the negative imbalance price) applies only when PTF is at its ceiling
  of 7,500, as in the amended DUY Art. 110/1 (RG 31/12/2026 No. 33477, 5th repeated issue). 1.4.5 also applied it with
  SMF at 6,000, so calculated negative imbalance prices were 5 % too high in those hours when PTF was below 7,500: a
  deficit hour with PTF 5,000 and SMF 6,000 has 6,360, not 6,678. Published prices, positive imbalance prices and hours
  up to 2026-12-31 (one ceiling, either price triggers it) are not affected.

### Changed
- An answer without content (HTTP 204) gives an empty DataFrame, or `{}` with `postprocess=False`, instead of an error.
- The deprecated cost helpers announced for removal in 1.5.0 (`calculate_imbalance_cost_list`,
  `calculate_diff_costs_list`, `calculate_kupst_cost_list`, the `*_pre_2026` and `temp_*` helpers,
  `calculate_imbalance_price_and_costs_2026`) stay until 1.6.0, so that updating to this version does not break code.
- `get_all_important_ids` leaves out `dam_clearing_org_list` with a logged warning, because EPİAŞ removed that list.
- EPİAŞ no longer returns the figures of consumers who do not use their eligible consumer right in
  `eligible-consumer-count` and `eligible-consumer-quantity`.
- The guide for clients in other languages, its example client and the agent skill refuse discontinued requests and handle
  empty answers (HTTP 204).
- Documentation examples with call keys and functions that do not exist are corrected.
- `epdbp`: EPİAŞ opened the Dâhilî Bilgi Platformu on 2026-12-31. `EPDBP()` works on the production service with the
  usual login (it already did in 1.4.3 to 1.4.5); the documentation, the epdbp schema and the connection error no longer
  point to the test environment. The platform holds notices published from 2026-12-31 on.
  EPİAŞ no longer serves earlier ones (`mms`).

## Version 1.4.5 (2026-12-30)

**Update before calculating imbalance prices or costs for 2027.** Earlier versions know only the 4,500 TL/MWh ceiling:
they stop with an error for higher prices and add the ceiling surcharge at exactly 4,500.

**Pass the contract or date for 2026 hours.** Functions called without one (or with `include_dynamic_floor_ceil=False`)
use the newest ceilings, so the 2027 ones apply as soon as this version is installed: PTF = SMF = 4,500 then gets no
ceiling surcharge. With the contract or date, hours up to 2026-12-31 are unchanged.

### Changed
- Price ceilings from 2027-01-01 (EPDK Decision 15201): PTF 7,500, SMF 6,000 and GİP 7,725 TL/MWh, floors 0. PTF and
  SMF have different ceilings for the first time: `contract_to_floor_ceil_prices` returns the SMF ceiling as `smp_max`
  (equal to `max` before 2027), the imbalance functions take `smp_ceil_price`, and `calculate_imbalance_prices` has
  the new column `smp_ceil_price`. An explicit `ceil_price` other than the hour's PTF ceiling counts for both prices,
  as before.
- System direction: when SMF is at its ceiling and PTF is higher (e.g. PTF 7,000, SMF 6,000), the prices do not show
  the direction. A given direction is kept, no longer corrected to a surplus, and without one an energy deficit
  (Enerji Açığı) is assumed. `calculate_imbalance_prices` and `calculate_imbalance_costs` warn about such hours.
- The ceiling surcharge (x1.05 on the negative imbalance price) applies when either PTF or SMF is at its own ceiling:
  a deficit hour with PTF 5,000 and SMF 6,000 has a negative imbalance price of 6,678. `calculate_imbalance_prices` and `calculate_imbalance_costs` use
  published imbalance prices where available; the unit price functions and plant costs with
  `use_latest_regulation=True` always calculate.

### Fixed
- The warning for hours without a system direction says how they are priced: balanced, at the SMF ceiling as a deficit,
  at the floor as a surplus.
- `calculate_imbalance_prices` and `calculate_imbalance_costs` no longer stop at an hour with published imbalance prices
  when a price is above the ceilings eptr2 knows.
- Plant costs with `use_latest_regulation=True` use the ceilings of each hour's date instead of the first day's, so a
  range over a ceiling change works. Hours without a published direction get the default direction, not balanced.

## Version 1.4.4 (2026-12-30)

### Changed
- The balancing group (DSG) imbalance tolerance is 4.9 % from 2027-01-01 (EPDK Decision 15046, RG 05/12/2026
  No. 33451), 5 % in 2026. It affects `calculate_imbalance_amount` and the parameter table (`get_regulation_params`).
  Imbalance and KÜPST costs do not use this tolerance and are unchanged. `calculate_imbalance_amount` defaults to the
  newest rules, so it uses 4.9 % as soon as this version is installed: pass `regulation_period="26_02"` for 2026.
- Login errors no longer show the login service's answer, which can contain the password. They give the HTTP status
  and a short reason.

### Added
- The machine-readable schema (format 2.2) also describes what comes back and what EPİAŞ allows. Per endpoint:
  `response` (where the records are, their fields and types), `date_range` (longest range of one request) and
  `quirks` (known traps); under `api`: `date_range_rule` and `rate_limit`. `describe_call` shows `date_range` and
  `quirks` too.
- For building a client in another language: a conformance file with the exact request eptr2 sends for sample
  parameters of every call (`eptr2 conformance`, `eptr2/assets/eptr2_conformance.json`), so a port can be checked
  without login or network; the guide `docs/ai-integration/other-languages.md`; and the agent skill
  `eptr2-client-in-another-language`.
- `llms.txt` on the documentation site.

### Deprecated
- `get_dpp_bulk_range`: despite its name it returns realized generation, not production plans. Use
  `get_rt_gen_bulk_range` (same arguments and data), or `get_kgup_bulk_range` for plans. The function works as before
  and gives no warning; its docstring is corrected.

### Documentation
- `calculate_imbalance_amount`: the docstring lists the tolerance of each regulation period.
- Imbalance costs: how the system direction is inferred from the prices, and why to pass the published `systemStatus`
  when PTF and SMF are equal.

## Version 1.4.3 (2026-12-19)

### Added
- The machine-readable schema (format 2.1) describes how to send each request, so clients in other languages can be
  generated from it:
  - `api`: base URLs, the TGT login, headers, the date format sent and request conventions;
  - `parameters`: each eptr2 parameter's EPİAŞ field name, type, default, allowed values and list limit;
  - per endpoint, `request`: the field names in that call, parameters it always sends (`fixed_params`) and fields
    added as they are (`body_extras`).
- `epdbp` (experimental), a second package in the eptr2 distribution for EPİAŞ's Dâhilî Bilgi Platformu, where
  outage and other inside-information notices move on 2027-01-01. `EPDBP(is_test=True)` logs in with the
  Transparency Platform credentials (through eptr2's login; the test ticket is cached in `.epdbp-test-tgt`, apart
  from `.eptr2-tgt`) and reads `messages` (notices whose period overlaps the
  date range, all pages joined; filters `org_ids`, `event_status`, `event_types`, `unavailability_types`,
  `fuel_types`), `latest_messages`, `org_list` and `event_types` as plain tables. Capacities are per period:
  `timeline=True` (default) gives one row per notice and period (`periodStart`, `periodEnd`,
  `availableCapacity`, `unavailableCapacity`); `timeline=False` one row per notice with `periodCount`. A ticket
  the DBP refuses (HTTP 401, for example after EPİAŞ redeploys the test environment) is renewed once and the
  request repeated. Checked on EPİAŞ's test environment only; the
  production service opens on 2027-01-01 at an unconfirmed address (`root_phrase` sets it). Its own schema:
  `epdbp/assets/epdbp_api_schema.json`. The 2027 notices of `mms` and `international-line-events` point to it.
  Guide: `docs/user-guide/dbp.md`.

### Changed
- Requests are built from the new `eptr2.mapping.request` metadata (field names, defaults, allowed values, the `uevm`
  spelling, the `bpm-orders-w-avg` paging, the natural gas VGP transaction period), the same data the schema exports.
  Every call sends the same body as before, except that the `region_id` default is sent as the number `1` instead of
  `"1"` (EPİAŞ treats them alike). An invalid value now names the allowed ones (`price_type must be one of MCP,
  SMP.`).
- Base URLs, the login URL and the request headers also come from that metadata (`eptr2.mapping.request.API`).
- A response with HTTP 200 and an HTML page (e.g. a firewall block page) raises a clear error instead of a JSON
  decoding error.

## Version 1.4.2 (2026-12-07)

### Added
- Warnings for data leaving the mandatory Transparency Platform list on
  2027-01-01. EPDK Decision 14968 (15/10/2026, RG 20/10/2026 No. 33406)
  replaces the list of Decision 10711, and Decision 14967 moves outage and
  maintenance notices to the Dâhilî Bilgi Platformu. `eptr.call` warns once per
  call key and process with the new `eptr2.TransparencyListWarning` (a
  `FutureWarning`); `describe_call`, the schema and the `get_*` wrapper
  docstrings carry the notice. eptr2 keeps the calls while EPİAŞ serves them.
  - Per organization (the Transparency Regulation Art. 6/4 bars publishing data
    that identifies a participant): `dam-clearing`, `idm-qty`, `bi-long`,
    `bi-short` with `org_id`, and `dam-clearing-org-list`. This affects
    `get_dabi_idm_data` and `get_org_estimated_activity`.
  - Moving to the Dâhilî Bilgi Platformu: `mms`, `international-line-events`.
  - Not on the list: `planned-outages`, `unplanned-outages`,
    `long-term-demand-forecast`, `monthly-index`, `consumption-breakdown`,
    `consumer-breakdown`, `percentage-consumption-info`, `dams-daily-level`,
    `dams-daily-volume`, `dams-level-minmax`, `dams-volume-minmax`,
    `dams-info`.
  - Only at a coarser level: `dams-active-fullness`, `dams-active-volume`,
    `dams-water-energy-provision` (the list keeps Türkiye totals; these calls
    return one row per dam); `ren-rt-gen` with `pp_id` (by source and
    organization stays).
- Switches for these warnings: `transparency_warnings=False` per call or per
  client, `eptr2.set_transparency_warnings(False)` per process, or the
  environment variable `EPTR2_TRANSPARENCY_WARNINGS=0`, which is also read from
  the `.env` file (a variable already set in the environment wins).
  Composites such as `get_dabi_idm_data` warn only through the calls they make
  (only with `org_id`, once per call key).

### Added (experimental)
- Local SQLite archive, off by default. Turn it on with `archive=True` (per call or per client),
  `eptr2.set_archive(True)` or `EPTR2_ARCHIVE=1`, which is also read from `.env`.
  - **Settings:** `archive_path`, `archive_overwrite` and `archive_settle_days`, with matching `EPTR2_ARCHIVE_*`
    variables.
  - **Location:** `~/.local/share/eptr2/archive.sqlite` by default.
  - **What is kept:** raw responses, kept as they are fetched and without expiry. Reads from the archive run
    through the normal postprocessing and need no network or login.
  - **Kept only:** settled, non-empty JSON responses of dated requests. Per-call settle windows are in
    `eptr2.mapping.settle`: 2 days by default, up to the end of the month + 45 days for settlement data.
  - **Overwrite:** replaces a row only after a successful refetch.
  - **Helpers:** `eptr2.archive.archive_info` and `clear_archive`.
  - **Filling:** `eptr2.archive.fill_archive(call_key, start_date, end_date, eptr=..., **params)` requests a range a
    calendar month (else a day) at a time, so runs and ordinary calls reuse the same rows. It skips archived
    requests without network and requests inside the settle window without fetching, records settled empty
    answers so later fills skip them (`recheck_empty=True` asks again), switches to days if EPİAŞ rejects a month,
    stops after `max_errors` consecutive failures, `max_requests` requests or Ctrl-C, and returns a summary.
  - **CLI:** `eptr2 archive fill | info | clear` (`info` and `clear` need no credentials) and `eptr2 call ... --archive
    [--archive-path PATH] [--archive-overwrite]`.
  - **MCP:** `get_eptr2_archive_info` (no credentials) and `fill_eptr2_archive` (20 requests per tool call; call again
    to continue). The server now has 20 tools.
  - **Order in `EPTR2.call`:** validation now runs before the login, so an invalid call key or parameter fails
    without authenticating.

### Development
- `uv.lock`: authlib 1.9.10, dnspython 2.9.2, joserfc 1.8.0 (security advisories; the development lock only,
  installed packages are unaffected).

## Version 1.4.1 (2026-11-17)

KÜPST checked against the EPDK decisions, EPİAŞ's GİP bid/ask label swap and
duplicated imbalance rows, two new calls and a GİP statistics composite.

### Breaking changes
- `idm-qty` (`get_idm_qty`) ([#7](https://github.com/Tideseed/eptr2/issues/7)):
  EPİAŞ returns GİP purchases (Alış) as `clearingQuantityAsk` and sales (Satış)
  as `clearingQuantityBid`. The DataFrame now corrects them:
  `clearingQuantityBid` = bought, `clearingQuantityAsk` = sold. Code that
  swapped the columns itself must drop that swap. `postprocess=False` still
  returns the raw response; `get_dabi_idm_data` (`idm_long` / `idm_short`) was
  already correct.
- `idm_tad` is renamed `idm_mad` in `get_org_estimated_activity`,
  `calculate_org_activity` and `calculate_idm_contract_stats`: it is the
  per-MWh mean absolute deviation of trade prices from WAP (TL/MWh).
  `day_trade_tad = day_trade × idm_mad` keeps its name (the total, TL).
  `calculate_org_activity` warns when it gets only the old `idm_tad`.
- `get_org_estimated_activity` writes its CSV files by default
  (`export_to_csv=True`) and its price file is `prices` (from
  `get_hourly_price_and_cost_data`) instead of `mcp` and `wap`; files from
  1.4.0 are fetched again.
- `get_reference_imbalance_costs` is built on `get_hourly_price_and_cost_data`
  and returns its column names (`mcp`, `smp`, `pos_imb_price`, …) plus
  `ref_imb_cost`.
- KÜPST results change for the categories corrected below.

### Added
- `get_idm_contract_stats(start_date, end_date, eptr=...)`: market-wide GİP
  statistics per hourly contract from the trade log: `idm_wap`, `idm_mad`
  (TL/MWh), `idm_tad` (TL, `idm_mad × idm_volume_mwh`), trade count and
  volume. The log and the statistics are written to CSV and read back before
  fetching (`export_to_csv=True`, `check_existing=True`); logs or files that
  miss days of the period (e.g. a failed request) are neither written nor
  read, and a log passed in as `idm_log_df` is not written.
  `get_org_estimated_activity(include_tad=True)` uses it.
  `calculate_idm_contract_stats` now lives in `eptr2.composite.idm_log`
  (still importable from `org_activity`).
- New calls `meter-count` (Sayaç Adedi: the whole monthly meter count series)
  and `multiple-factor-bulk` (Çarpan Değeri for one distribution company, all
  profile groups and meter reading types, up to three months from `period`;
  `distribution_id` from `mf-distribution`), with wrappers `get_meter_count`
  and `get_multiple_factor_bulk`. 236 call keys. Of the other endpoints in
  EPİAŞ's technical documentation, AUF (`maximum-settlement-price`, last data
  2023-09) and five YEKDEM endpoints have had no data for years, and the rest
  serve the platform's home page and charts, so they are not added.
- `eptr.call(..., drop_duplicates=True)` (default `False`) drops rows that are
  identical in every column, with a warning. EPİAŞ's `mcp-smp-imb` returns
  every hour of 2026-11-01 twice, which doubled that day in the price and cost
  functions; `get_hourly_price_and_cost_data`, `calculate_imbalance_prices`
  and the MCP imbalance price tool use it, and `calculate_imbalance_prices`
  keeps one row per hour of any input (raising `ValueError` for conflicting
  rows of an hour).
- KÜPST categories `other_renewable` (hydro, geothermal, biomass, …: tolerance
  and multiplier of other sources, maintenance multiplier from 30 fault
  entries like wind and solar) and, from 2027-01-01 (Decision 14907,
  Provisional Article 1), `consumption_art17` (tolerance 0.75) and
  `consumption_other` (0.30), n = 0.01, in a new `27_01` regulation row.
  `regulation_period="current"` is now `27_01` (production values unchanged).
  `kupst_applies` tells whether KÜPST applies to a unit.

### Fixed
- KÜPST coefficients of `26_01` (2026-01-01 to 2026-10-31) per EPDK Decision
  14029 ([#8](https://github.com/Tideseed/eptr2/issues/8)):
  transmission-connected unlicensed plants n = 0.02 (was 0.05), plants with
  storage n = 0.10 (fell back to `other`, 0.05), and the 0.08 maintenance
  multiplier applies from 30 monthly fault entries for renewables and 25 for
  other sources (it could never apply before). The `26_02` row cites
  Decisions 14907 and 14911.
- `calculate_imbalance_costs`: consumers pay KÜPST from 2027-01-01 (a consumer
  without a consumption category is `consumption_other`), and a consumption
  category makes the row a consumer.
- `calculate_kupst_cost(source=…)` took the tolerance from the source but the
  multiplier and floor from `other`; `calculate_portfolio_costs` used the
  `other` multiplier for every plant. Both follow the category now.
- `calculate_kupst_cost(..., return_detail=True)`: `kupsm_tol` is the tolerance
  amount in MWh, not the ratio; consumption sources before 2027 return zero
  instead of raising. `calculate_kupsm` works with negative (consumption)
  plans.
- `calculate_unit_kupst_cost_2026(source=…)` raised for sources outside its
  draft-regulation shortcut.
- `normalize_kupst_category`: `dammedHydro`, Hidro, Nehir and BES map to
  `other_renewable`; "Depolama tesisi" is standalone storage (`battery`), not
  a plant with storage.
- Request bodies accept numpy / pandas values: an id taken from a DataFrame
  (`int64`) raised "not JSON serializable", and arrays and Series are sent as
  lists.
- `calculate_portfolio_costs` reads its cached export without logging in.
- Composites reuse other composites and share one client:
  `calculate_portfolio_costs` and the generation organization wrappers no
  longer log in for each plant, period or step.
- Checked against EPİAŞ's electricity technical documentation v1.16.4:
  `dam-block-bid` / `dam-block-offer` help says blocks span at least 3 hours
  (was 4); `ren-total-cost` has a new `lumUretimYektob` column, which passes
  through.

### Documentation
- `calculate_imbalance_costs` documents the choice of `forecast` (KUDÜP
  approximates settlement, with plant-level YAL/YAT unavailable and taken as 0;
  KGÜP v1 is a what-if with the day-ahead plan unchanged), the storage cases
  of Article 3(3), and the decision rules it does not model (net UEVM − UEÇM
  deviation, generation-only for unlicensed plants, per-participant
  aggregation, the Art. 5 exclusion). Docstring examples show the real
  outputs (with the 750 TL/MWh floor).
- The `idm-qty` trap is documented in AGENTS.md, the help text and the
  market-operations, convenience-wrappers and API-discovery skills.

### Deprecated
- The cost list helpers (`calculate_imbalance_cost_list`,
  `calculate_diff_costs_list`, `calculate_kupst_cost_list`, the `*_pre_2026`
  and `temp_*` helpers, `calculate_imbalance_price_and_costs_2026`) will be
  removed in 1.5.0; their warnings name the replacements.

### Development
- CI runs on `main` and pull requests only, with locked `uv` installs and a
  cache; a rate limiter test no longer sleeps 30 s (offline suite about 5 s).

## Version 1.4.0 (2026-10-30)

Endpoint mappings were reviewed against EPİAŞ's technical documentation
(electricity, natural gas, reporting) and every call key was exercised against
the live API.

### Security
- Minimum versions raised to patched releases: `urllib3>=2.8.0` (runtime
  dependency; chunked-response memory and HTTPS-proxy TLS advisories) and
  `fastmcp>=3.4.10` in the `mcp` / `allextras` extras (component authorization
  advisory). The lock file also moves `mcp` 1.30.0, `PyJWT` 2.15.1, `anyio`
  4.14.2 and `opentelemetry-api` 1.45.2 to their patched versions, staying on
  the same major versions.
- The patched versions are also minimums in `pyproject.toml` (not only in the
  lock file), in the `mcp` / `allextras` extras: `mcp>=1.30.0`,
  `pyjwt>=2.15.0`, `anyio>=4.14.2`, `opentelemetry-api>=1.45.1`.
- `certifi>=2026.10.19` in the `mcp` / `allextras` / `docs` extras and the docs
  dependency group: earlier bundles trust emSign roots whose intermediate CA
  keys were compromised (GHSA-6q48-6c7w-9gw2, critical). certifi reaches eptr2 only through the MCP
  stack (httpx); eptr2's own API calls use the system trust store.

### Fixed
- `calculate_kupst_cost_by_contract`, `calculate_diff_costs_by_contract`
  and `calculate_unit_price_and_costs_by_contract` took KÜPST tolerance or
  multiplier from the regulation period's base table instead of the contract's
  date; `include_maintenance_penalty` overrode a multiplier passed in.
- `gather_and_calculate_plant_costs` applied today's tolerance to every hour
  and the `other` multiplier to every plant type.
- `get_dabi_idm_data` / `get_day_ahead_and_bilateral_matches`: documented columns and signs (nets are long minus short =
  net purchases), the per-organization GİP bid/ask swap (`clearingQuantityAsk` = bought, `clearingQuantityBid` = sold), and
  a new `net_sales` column (positive = net seller). `get_dabi_idm_data_period` and the GİP fetch now pass `**kwargs`
  (retry and timeout options were dropped). Offline regression test with a stubbed client.
- `capacity-demand` and `intl-capacity-demand-direction-list` called the
  line-capacities endpoints ([#6](https://github.com/Tideseed/eptr2/issues/6));
  they now return capacity-auction requests (`auctionCode`,
  `requestedCapacity`, `allocatedCapacity`, `clearencePrice`, …).
- `eligible-consumer-quantity` requires `start_date`/`end_date` (it always
  returned HTTP 400).
- `ra-meters` with `ra_spg_name` (and `get_ra_meters`) raised `TypeError`; the
  filter now maps to `subscriberProfileGroupName`.
- `ra-meter-volumes-period` / `-version`: optional parameters were registered
  under a misspelled key and dropped; the profile-group filter is
  `subscriber_pg`.
- Optional parameters passed as `None` are no longer sent (a `None` date
  crashed the generated wrappers).
- `page-update-date` raised under the default `postprocess=True`.
- Help entries for `idm-order-history` and `ng-physical-realization`.
- `calculate_unit_imbalance_price_by_contract` and
  `calculate_unit_imbalance_cost_by_contract` used the price ceiling in force
  TODAY, not on the contract's date: January–March 2026 hours at the 3400 TL/MWh
  cap missed the 1.05 ceiling surcharge (483 of 15,635 published hours
  2025-01..2026-10 differed from `mcp-smp-imb`; 0 after the fix). They now
  resolve floor and ceiling from the contract like the other `*_by_contract`
  helpers; explicit `floor_price` / `ceil_price` still win.
- `get_time_min_max_price_map`: the 3,000 TL/MWh cap (GİP 3,090) starts on
  **2024-07-01**, not 2024-06-01. In June 2024 PTF and SMF topped out at exactly
  2,700 and GİP trades at exactly 2,781 (= 2,700 × 1.03); the first 3,000 / 3,090
  prices are on 2024-07-01. June 2024 contracts now resolve to the 2,700 cap
  (`contract_to_floor_ceil_prices`, the `*_by_contract` imbalance helpers).
- `get_time_min_max_price_map`: the GİP (IDM) ceiling is **3,760** TL/MWh from
  2023-02-01 (was 3,759.5) and **3,142** from 2023-03-01 (was 3,141.5). EPİAŞ
  rounds 1.03 × the PTF cap up to the lira: February 2023 PH contracts traded at
  most 3,760.00 (121 trades at exactly that price, none above) and March 2023 at
  most 3,142.00 (142 trades, none above).
- `get_uevcb_ids` (and the `periodic_orgs` wrappers that call it) capped the
  current month at the process's local date instead of today's date in
  Istanbul: on a host behind Turkey (e.g. Europe/Berlin, UTC) the last day
  queried was yesterday between Istanbul midnight and local midnight. It now
  uses Istanbul wall-clock time.

### Added
- Main cost functions in `eptr2.util.costs`, working with or without pandas:
  - `calculate_imbalance_prices(start_date, end_date, ...)`: hourly imbalance
    prices, unit costs and every parameter used (regulation period,
    floor/ceiling, V, B, margins, KÜPST tolerance, multiplier and floor),
    resolved per hour. MCP, SMP and system direction are fetched from
    `mcp-smp-imb` unless `prices` is given. EPİAŞ's published imbalance
    prices are used where available (`imb_price_source`); they are calculated
    only for hours without them (scenarios, offline use). Hours without SMP,
    such as the rest of the current day, are skipped with a warning.
    `include_calculated=True` adds the calculated prices for comparison.
  - `calculate_imbalance_costs(data, category=..., ...)`: imbalance and KÜPST
    costs of actual vs forecast rows, using `calculate_imbalance_prices`; the
    category (any naming convention) and producer/consumer can be set per row.
- Regulation values that change over time come from one dated table
  (`get_time_regulation_params_map`) and are applied by every `*_by_contract`
  helper; explicit arguments still win. From the first delivery hour of
  2026-11-01: `V` is 100 (was 150), and KÜPST tolerance and multiplier depend
  on the KÜPST category: wind 15% / 0.05, solar 8% / 0.05, generation with
  storage (`plant_w_battery`) 5% / 0.10, other 5% / 0.05, transmission-connected
  unlicensed 20% / 0.02, distribution-connected unlicensed (per participant)
  25% / 0.01, standalone storage (`battery`) 20% / 0.02. The 0.08 maintenance multiplier
  applies to wind and solar from 30, other sources from 25 monthly fault
  entries (`is_kupst_maintenance_penalty_applicable`). `source`/`category`
  accepts these categories; `normalize_kupst_category` maps other naming
  conventions (Turkish labels, RES/GES/HES, BESS, ...) to them, and
  `unlicensed` maps to `unlicensed_from_transmission`.
- `get_org_estimated_activity` composite: a company's estimated hourly activity
  over a date range. Splits day-ahead (GÖP + İA) open / intraday close (`dabi_idm_close`), intraday day trade
  (`min(idm_long, idm_short)`), the day-ahead (GÖP + İA) net position
  `dabi_net` and the total net position `dabi_idm_net` (to be consumed or
  generated), from the organization's GÖP, İA and GİP matchings only.
  `include_pnl=True` adds a fictitious PnL of day-ahead open / intraday close
  trades (`dabi_idm_pnl`) from MCP and the published intraday WAP.
  `include_tad=True` adds volatility metrics, not PnL: the TAD (total absolute
  deviation, quantity-weighted mean |price − WAP|) of each contract from the
  market-wide trade log (`idm_log_longer`) and `day_trade_tad = day_trade × TAD`.
  The log is much slower.
  `verbose=True` logs each step with timings. `export_to_csv=True` writes the
  raw data (positions, MCP, WAP, trade log, per-contract WAP/TAD) and the
  result to `export_dir` as CSV; `check_existing=True` reads files of the same
  period instead of fetching them. `end_date` must be before today
  (Europe/Istanbul). Helpers
  `calculate_idm_contract_stats` and `calculate_org_activity` are pure.
- `idm_log_longer(verbose=True)` logs the trade count and duration of each
  request.
- `ren-capacity-old` — YEKDEM installed capacity up to the YEKDEM deadline.
- `ren-participant-year-list` — years available for `ren-participant-list`.

### Breaking
- Regulation periods: contracts from 2026-11-01 are period `26_02`
  (`get_regulation_period_by_contract`), `26_01` covers 2026-01-01 to
  2026-10-31, and `current` means the newest period. Each period label pins
  its own parameter row (`get_regulation_params`).
- Contract-free 2026 functions take their defaults from the newest parameter
  row instead of literals: `V`, `B`, margins and floor/ceiling in
  `calculate_unit_imbalance_price_2026` / `_cost_2026`, KÜPST multiplier and
  floor, KÜPST tolerance and the 5% DSG tolerance. Calls without a contract or
  period now use V=100 (the 2026-11-01 values); pass `V=150`,
  `regulation_period="26_01"` or a contract to reproduce earlier results.
  Pre-2026 functions keep their fixed values.
- Removed `calculate_imb_cost_pre_2026`, `calculate_diff_cost_pre_2026` and
  `calculate_kupsm_list`, deprecated since 1.3.3 for removal in 1.4.0.
  (`calculate_kupst_cost_list` stays while the deprecated
  `calculate_diff_costs_list` uses it.)
- `capacity-demand` returns different columns (the real endpoint's).
- `interim-mcp` / `get_interim_mcp` take `start_date` only; the endpoint
  ignored `end_date` and returned the start day.
- `eligible-consumer-count` drops `district_name`, `pg_name`, `province_id`;
  the endpoint never applied them.

## Version 1.3.8 (Development)

### Added
- **`eptr2.calls` package** — typed convenience wrappers for every endpoint
  (`get_mcp`, `get_smp`, `get_rt_cons`, …). 231 endpoints + 2 aliases =
  233 top-level functions.
- Bilingual (EN/TR) docstrings on each wrapper, sourced from
  `eptr2.mapping.help.get_help_d`, including category and the EPIAS reference
  URL.
- Type hints on every parameter (`str`, `str | int`, `list`, `bool`).
- Optional `eptr` argument with lazy `EPTR2()` construction when omitted.
- `scripts/generate_call_wrappers.py` regenerator for the wrapper package.
- Parametrised test suite `tests/test_call_wrappers.py` (655 cases) covering
  wrapper existence, parameter forwarding, required-arg enforcement, alias
  routing, and `__all__` coverage.
- New documentation pages: *Convenience Wrappers* (user guide) and
  *Convenience Wrappers* (API reference).

### Changed
- The legacy `src/eptr2/calls/market.py` is superseded by the generated
  per-category modules (`dam.py`, `bpm.py`, `consumption.py`, `generation.py`,
  `idm.py`, …).

## Version 1.3.4 (Development)

### Added
- MkDocs documentation with Material theme
- GitHub Pages deployment workflow

### Changed
- Documentation improvements

## Version 1.3.3

### Important
- Breaking changes due to regulatory changes by EPDK
- Overhaul planned for version 1.4.0

### Changed
- Updated API mappings for regulatory compliance

## Version 1.3.0

### Added
- MCP (Model Context Protocol) server for AI agent integration
- Claude Desktop integration support
- Agent skills for specialized domain queries

### Changed
- eptr2 now evolves to be an AI-oriented tool

## Version 1.2.4

### Critical
- Authentication method changes require update to 1.2.4+

### Added
- MCP server module (`eptr2.mcp`)
- `eptr2-mcp-server` command-line entry point

### Fixed
- Authentication handling improvements

## Version 1.2.3

### Added
- `.env` file support for credentials
- TGT (Ticket Granting Ticket) recycling
- `use_dotenv` parameter
- `recycle_tgt` parameter
- `.eptr2-tgt` file for TGT storage

### Changed
- Improved credential management

## Version 1.2.0

### Added
- Composite functions module
- `get_hourly_consumption_and_forecast_data`
- `get_hourly_price_and_cost_data`

### Changed
- Enhanced DataFrame postprocessing

## Version 1.1.0

### Added
- New login method with automatic TGT management
- `eptr_w_tgt_wrapper` function
- `generate_eptr2_credentials_file` utility

### Deprecated
- Direct credentials file path (use `.env` instead)

## Version 1.0.2

### Added
- Calculator tutorial app (`run_calc_app`)
- Imbalance cost calculation helpers

## Version 1.0.0

### Added
- Initial stable release
- 213+ API endpoints
- Pandas DataFrame integration
- Streamlit demo app
- Live tutorial feature

### Core Features
- EPTR2 class for API access
- Automatic authentication
- Response postprocessing
- Call discovery methods

## Migration Guides

### Migrating from 1.2.x to 1.3.x

1. Update authentication:
   ```python
   # Old
   eptr = EPTR2(username="...", password="...")
   
   # New (recommended)
   eptr = EPTR2(use_dotenv=True, recycle_tgt=True)
   ```

2. Create `.env` file:
   ```env
   EPTR_USERNAME=your.email@example.com
   EPTR_PASSWORD=yourpassword
   ```

### Migrating from 1.1.x to 1.2.x

1. Replace credentials file with `.env`:
   ```python
   # Old
   eptr = EPTR2(credentials_file_path="creds/eptr_credentials.json")
   
   # New
   eptr = EPTR2(use_dotenv=True)
   ```

## See Also

- [GitHub Releases](https://github.com/Tideseed/eptr2/releases)
- [PyPI Package](https://pypi.org/project/eptr2/)
