# Changelog

All notable changes are published via GitHub Releases.

- Repository: [Tideseed/eptr2](https://github.com/Tideseed/eptr2)
- Auto-generated: 2027-01-01 17:02 UTC

## Releases

### [v1.5.0 - Data EPİAŞ Stopped Serving and Ten New Calls](https://github.com/Tideseed/eptr2/releases/tag/v1.5.0) - 2027-01-01

- Tag: `v1.5.0`

`pip install -U eptr2`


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

### [v1.4.5 - 2027 Price Ceilings](https://github.com/Tideseed/eptr2/releases/tag/v1.4.5) - 2026-12-30

- Tag: `v1.4.5`

`pip install -U eptr2`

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

### [v1.4.4 - Schema 2.2 for Clients in Other Languages and 2027 DSG Tolerance](https://github.com/Tideseed/eptr2/releases/tag/v1.4.4) - 2026-12-30

- Tag: `v1.4.4`

`pip install -U eptr2`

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

### [v1.4.3 - Dâhilî Bilgi Platformu Client (experimental) and Schema Request Spec](https://github.com/Tideseed/eptr2/releases/tag/v1.4.3) - 2026-12-19

- Tag: `v1.4.3`

`pip install -U eptr2`

`epdbp` is also installable under its own name: `pip install "epdbp[dataframe]"` (installs eptr2).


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

### [v1.4.2 - 2027 Transparency List Warnings and Local Archive (experimental)](https://github.com/Tideseed/eptr2/releases/tag/v1.4.2) - 2026-12-07

- Tag: `v1.4.2`

`pip install -U eptr2`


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

### [v1.4.2.dev0 - Transparency List 2027 Warnings and Experimental Local Archive (pre-release)](https://github.com/Tideseed/eptr2/releases/tag/v1.4.2.dev0) - 2026-11-28 (pre-release)

- Tag: `v1.4.2.dev0`

Development pre-release of 1.4.2 (`pip install --pre eptr2` or `pip install eptr2==1.4.2.dev0`).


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
  - **Order in `EPTR2.call`:** validation now runs before the login, so an invalid call key or parameter fails
    without authenticating.

### Dependencies
- uv.lock: authlib 1.9.10, dnspython 2.9.2, joserfc 1.8.0 (security fixes; development lock only).

### [v1.4.1 - KÜPST per EPDK Decisions, GİP Bid/Ask Fix, New Calls and GİP Statistics](https://github.com/Tideseed/eptr2/releases/tag/v1.4.1) - 2026-11-17

- Tag: `v1.4.1`

A corrective release for 1.4.0: KÜPST coefficients checked against the EPDK decisions, the GİP bid/ask label swap, EPİAŞ's duplicated imbalance rows, two new calls and an intraday statistics composite. There are breaking changes; see below. Details: [docs/reference/changelog.md](https://github.com/Tideseed/eptr2/blob/main/docs/reference/changelog.md).

### KÜPST checked against the EPDK decisions ([#8](https://github.com/Tideseed/eptr2/issues/8))

Every coefficient is now taken from the Resmî Gazete texts: Decision 14029 (RG 29/12/2025, No. 33122) for `26_01` and Decision 14907 (RG 19/10/2026, No. 33405) for `26_02`; V = 100 is Decision 14911.

- **January–October 2026 (`26_01`):** transmission-connected unlicensed plants n = 0.02 (was 0.05); plants with storage n = 0.10 (fell back to `other`, 0.05); the 0.08 maintenance multiplier now applies from 30 monthly fault entries for renewables and 25 for other sources (it could never apply before). **KÜPST results for these categories change.**
- **Hydro, geothermal, biomass:** new `other_renewable` category with the renewables threshold of 30 fault entries (was 25 via `other`).
- **Consumption from 2027-01-01:** new `27_01` row and categories `consumption_art17` (tolerance 0.75) and `consumption_other` (0.30), n = 0.01. `calculate_imbalance_costs` charges consumers from that date only; a consumer without a consumption category counts as `consumption_other`, and a consumption category makes the row a consumer. `regulation_period="current"` is now `27_01` (production values unchanged).
- `calculate_portfolio_costs` used the `other` multiplier for every plant, and `calculate_kupst_cost(source=…)` took only the tolerance from the source; both now follow the category for the multiplier too.
- Category names: `dammedHydro`, Hidro, Nehir and BES are `other_renewable`; "Depolama tesisi" is standalone storage.
- `calculate_kupst_cost(..., return_detail=True)`: `kupsm_tol` is the tolerance amount in MWh, not the ratio. `calculate_kupsm` works with negative (consumption) plans.
- The `forecast` argument is documented: KUDÜP approximates settlement (BUDÜP with YAL/YAT taken as 0, since they are not published per plant); KGÜP v1 answers "what if the day-ahead plan had not changed".

### GİP matching quantities: EPİAŞ's bid/ask swap ([#7](https://github.com/Tideseed/eptr2/issues/7))

EPİAŞ returns purchases (Alış) as `clearingQuantityAsk` and sales (Satış) as `clearingQuantityBid` on `idm-qty`. The DataFrame now corrects them: `clearingQuantityBid` = bought, `clearingQuantityAsk` = sold. `postprocess=False` returns the raw response. `get_dabi_idm_data` was already correct.

### Duplicated rows and request bodies

- EPİAŞ's `mcp-smp-imb` returns every hour of 2026-11-01 twice, which doubled that day in the price and cost functions. New `eptr.call(..., drop_duplicates=True)` (default `False`) drops rows identical in every column; the price functions and the MCP imbalance tool use it.
- Ids taken from a DataFrame (numpy `int64`) no longer fail with "not JSON serializable"; arrays and Series are sent as lists.

### New

- `get_idm_contract_stats`: market-wide GİP WAP, MAD (mean absolute deviation, TL/MWh) and TAD (total absolute deviation, TL) per hourly contract from the trade log. The log and the statistics are written to CSV and read back before fetching (on by default); a log that misses days of the period (e.g. a failed request) is never cached.
- New calls `meter-count` (Sayaç Adedi) and `multiple-factor-bulk` (Çarpan Değeri, a whole distribution company for up to three months), with wrappers `get_meter_count` and `get_multiple_factor_bulk`. 236 call keys.
- Composites reuse other composites and share one client instead of logging in per plant or period.

### Breaking changes

- `idm-qty`: `clearingQuantityBid` / `clearingQuantityAsk` swapped (see above).
- `idm_tad` renamed `idm_mad` in the organization activity functions; it is a per-MWh value. `day_trade_tad` keeps its name.
- `get_org_estimated_activity` writes its CSV files by default (`export_to_csv=True`); its price file is now `prices` instead of `mcp` and `wap`.
- `get_reference_imbalance_costs` returns the price composite's column names (`mcp`, `smp`, …) plus `ref_imb_cost`.
- KÜPST results change for the categories listed above.

### Deprecations

The deprecated cost list helpers (`calculate_imbalance_cost_list`, `calculate_diff_costs_list`, `calculate_kupst_cost_list`, the `*_pre_2026` and `temp_*` helpers, `calculate_imbalance_price_and_costs_2026`) will be removed in **1.5.0**; their warnings name the replacements.

### Other

- Checked against EPİAŞ's electricity technical documentation v1.16.4: block bids span at least 3 hours; `ren-total-cost` has a new `lumUretimYektob` column.
- CI runs on `main` and pull requests only, with locked `uv` installs; the offline suite takes about 5 s.

### [v1.4.0 - Stable Release: November 2026 Regulation, Main Cost Functions and Organization Activity](https://github.com/Tideseed/eptr2/releases/tag/v1.4.0) - 2026-10-30

- Tag: `v1.4.0`

This is the stable `1.4.0` release that completes the overhaul started in `1.3.3`. It brings the regulation update effective from November 1, 2026, single-call imbalance and KÜPST cost functions, and an organization activity composite. There are breaking changes; see below. Details: [docs/reference/changelog.md](https://github.com/Tideseed/eptr2/blob/main/docs/reference/changelog.md).

### Regulation update from 2026-11-01 (period `26_02`)

- `V` drops from 150 to 100 from the first delivery hour of 2026-11-01. The imbalance formula is unchanged.
- KÜPST tolerance and multiplier now depend on the KÜPST category:

  | Category | Tolerance | Multiplier |
  |---|---|---|
  | `wind` | 15% | 0.05 (0.08 maintenance, from 30 faults) |
  | `solar` | 8% | 0.05 (0.08 maintenance, from 30 faults) |
  | `plant_w_battery` (generation plant with battery) | 5% | 0.10 |
  | `other` | 5% | 0.05 (0.08 maintenance, from 25 faults) |
  | `unlicensed_from_transmission` | 20% | 0.02 |
  | `unlicensed_from_distribution` (per participant) | 25% | 0.01 |
  | `battery` (standalone) | 20% | 0.02 |

- `normalize_kupst_category` maps source names in any common convention to these categories: Turkish labels with or without Turkish characters (`Rüzgar` / `ruzgar`, `Müstakil depolama`), abbreviations (`RES`, `GES`, `HES`, `BESS`) and English names.
- All regulation values that change over time live in one dated table, `get_time_regulation_params_map()`. A future value-only change is one new row. Every `*_by_contract` function uses the row of the contract's delivery hour; explicit arguments still win.

### New main cost functions (`eptr2.util.costs`)

```python
from eptr2.util.costs import calculate_imbalance_prices, calculate_imbalance_costs

prices_df = calculate_imbalance_prices("2026-10-01", "2026-10-07", eptr=eptr)
costs_df = calculate_imbalance_costs(data=rows, category="Rüzgar", eptr=eptr)
```

- `calculate_imbalance_prices`: hourly imbalance prices, unit costs and every parameter used, resolved per hour, so a range spanning regulation changes is priced correctly. MCP, SMP and system direction are fetched from `mcp-smp-imb` unless `prices` is given. EPİAŞ's published imbalance prices are used where available (`imb_price_source`) and calculated only for hours without them (scenarios, offline use). Hours without SMP, such as the rest of the current day, are skipped with a warning. `include_calculated=True` adds the calculated prices for comparison.
- `calculate_imbalance_costs`: imbalance and KÜPST costs of actual vs forecast rows. Category and producer/consumer can be set per row, so a portfolio can mix plant types.
- Both work without pandas (lists of dicts) and return a DataFrame when pandas is installed.

### New composite: `get_org_estimated_activity`

A company's estimated hourly activity from its own GÖP, İA and GİP matchings (about a second per week):

- day-ahead (GÖP + İA) open / intraday close `dabi_idm_close`, intraday day trade `min(IDM buy, IDM sell)`, the day-ahead net position `dabi_net` and the total net position `dabi_idm_net` (to be consumed or generated);
- `include_pnl=True`: an estimated (fictitious) PnL of day-ahead open / intraday close trades, `dabi_idm_pnl`, from MCP and the published intraday WAP;
- `include_tad=True`: volatility metrics from the market-wide trade log, the TAD (total absolute deviation, quantity-weighted mean of |price − WAP|) of each contract and `day_trade_tad`. The log is much slower (roughly 30–70 s per week, depending on EPİAŞ);
- `export_to_csv=True` writes the raw data (positions, MCP, WAP, trade log, per-contract WAP/TAD) and the result as CSV, and `check_existing=True` reads files of the same period back, so the market-wide data is reused for other organizations;
- `verbose=True` reports each step with timings. `end_date` must be before today (Europe/Istanbul).

Also: `ren-capacity-old` and `ren-participant-year-list` calls, and `get_dabi_idm_data` documents its columns and signs and adds `net_sales` (positive = net seller).

### Breaking changes

- Regulation periods are `pre_2026`, `26_01` (2026-01-01 to 2026-10-31) and `26_02` (from 2026-11-01). `current` means the newest period.
- Cost functions called without a contract or period take their defaults from the newest parameter row instead of fixed values (V, B, margins, floor/ceiling, KÜPST multiplier, floor and tolerance, DSG tolerance). Such calls now use V=100; pass `V=150`, `regulation_period="26_01"` or a contract to reproduce earlier results.
- Removed `calculate_imb_cost_pre_2026`, `calculate_diff_cost_pre_2026` and `calculate_kupsm_list` (deprecated since 1.3.3).
- `capacity-demand` returns the capacity-auction columns of its real endpoint; `interim-mcp` takes `start_date` only; `eligible-consumer-count` drops filters the endpoint never applied.

### Fixes

- KÜPST tolerance and multiplier were taken from the regulation period's base table instead of the contract's date on several `*_by_contract` paths, and `include_maintenance_penalty` overrode an explicit multiplier.
- `*_by_contract` imbalance helpers used today's price ceiling instead of the contract date's (January–March 2026 hours at the 3400 cap missed the ceiling surcharge).
- Price map: the 3,000 TL/MWh cap starts 2024-07-01; the GİP caps are 3,760 (2023-02) and 3,142 (2023-03).
- Endpoint mapping fixes found by a review against EPİAŞ's technical documentation (`capacity-demand`, `eligible-consumer-quantity`, `ra-meters`, `ra-meter-volumes-*`, `page-update-date`); optional parameters left as `None` are no longer sent.
- `get_uevcb_ids` uses today's date in Istanbul instead of the host's local date.

### Security

- Patched minimum versions declared in `pyproject.toml`: `urllib3>=2.8.0` (runtime); in the `mcp` / `allextras` extras `fastmcp>=3.4.10`, `mcp>=1.30.0`, `pyjwt>=2.15.0`, `anyio>=4.14.2`, `opentelemetry-api>=1.45.1`; and `certifi>=2026.10.19` (compromised emSign intermediate CAs, GHSA-6q48-6c7w-9gw2) in the `mcp` / `allextras` / `docs` extras.

### Documentation and agents

- New cost utilities section in the API reference, organization activity in the user guide, and updated imbalance-costs and market-operations agent skills. The machine-readable schema covers the new functions.

### [v1.3.9 - Major Agentic Updates and Improvements (Penultimate Release)](https://github.com/Tideseed/eptr2/releases/tag/v1.3.9) - 2026-09-06

- Tag: `v1.3.9`

This release is the planned penultimate release before a very stable `1.4.0`. It is full of features and agentic capabilities

- Python minimum version requirement increased to `3.11` as support for `3.10` will be dropped soon.
- A new CLI 
  ```bash
  eptr2 list                          # all 232 call keys by category
  eptr2 search dengesizlik            # keyword search, Turkish or English
  eptr2 describe mcp                  # parameters, method, path, description
  eptr2 call mcp --start-date 2026-07-01 --end-date 2026-07-01 --format csv
  eptr2 schema --stdout               # machine-readable schema of every endpoint
  eptr2 install-skills                # bundled agent skills -> ./.agents/skills
  eptr2 mcp-config --client vscode    # ready-to-paste MCP client config
  ```
- Made agent documents provider agnostic (Claude -> Agents)
- New functions to help agents at `eptr2.agentic`
- Many function improvements, standardizations and fixes. A few peripheral new calls.
- Documentation updates
- Major update of tests

### [v1.3.8 - Convenience Wrappers, Bulk Generation Composite Function and Fixes](https://github.com/Tideseed/eptr2/releases/tag/v1.3.8) - 2026-05-24

- Tag: `v1.3.8`

## Convenience Wrappers

Arguably the biggest update of this version is the convenience wrappers. 

Until recently, the main call function was `eptr.call("call_name", **parameters)`. Now you can get equivalent functions (~230 calls) from eptr2.calls without the need for the call object itself (provided ,you are ok with the defaults).

```python
from eptr2.calls import (
    get_mcp,
    get_ptf,
    get_smp,
    get_smf,
    get_rt_cons,
    get_rt_gen,
    get_load_plan,
    get_dam_clearing,
    get_uevm,
    # ... 233 in total
)
```

See [(1)](https://tideseed.github.io/eptr2/1.3.8/api/calls/#top-level-exports) and [(2)](https://github.com/Tideseed/eptr2/tree/main/src/eptr2/calls) for more information.

## Bulk Real Time Generation Composite Function

Similar to `get_kgup_bulk_range` there is now a `get_dpp_bulk_range` function to get data for multiple power plant ids and for multiple days (recall, EPIAS bulk function only allows for multiple power plant ids).

See [here](https://github.com/Tideseed/eptr2/blob/4e471b7b5a874ebd994c7d0e603fe7716b6b0232/src/eptr2/composite/production.py#L437-L523) for the function an the example below.

```python
from eptr2.composite.production import get_dpp_bulk_range

df = get_dpp_bulk_range(
    start_date="2026-04-01",
    end_date="2026-04-03",
    pp_ids=[705, 706],  
    verbose=True,
)
```

## Other Updates

+ One time function (`get_next_contracts`) got a small fix
+ Documentation updates
+ Skills updates

### [v1.3.7 - New Ceiling Price, New Cost Functions, Bulk DPP/KGUP Composite Function](https://github.com/Tideseed/eptr2/releases/tag/v1.3.7) - 2026-04-03

- Tag: `v1.3.7`

This version is accelerated a bit ahead of schedule due to new day ahead and imbalance prices being increased to 4500 TL/MWh\*.

+ New price floor and ceiling prices [0,4500] are defined at `contract_to_floor_ceil_prices`. This part is important because contract/datetime sensitive cost functions use this function to determine ceiling prices (you can override).  
+ Two new cost functions are added: `calculate_unit_price_and_costs_by_datetime` and `calculate_diff_costs_by_datetime`. They are wrappers around `calculate_unit_price_and_costs_by_contract`, `calculate_diff_costs_by_contract`. `include_dynamic_floor_ceil` parameter is also set to `True` as default value.
+ A new composite function for bulk KGUP/DPP calls is added: `get_kgup_bulk_range`. You can now get bulk KGUP calls in a time range. You can see an example below.

```python
## You must have EPTR_USERNAME and EPTR_PASSWORD defined in your `.env` file
from eptr2.composite import get_kgup_bulk_range

df = get_kgup_bulk_range(
    start_date="2026-04-01",
    end_date="2026-04-03",
    uevcb_ids=[3204384, 3204385],  ## BOZCAADA RES, BOZCAADA RES2
    verbose=True,
)
```


_\* Official announcement on April 2, starting from April 4 but effective from April 3 (due to "day ahead" prices being determined on the previous day)_

### [v.1.3.6 - Under the Hood Changes and Ancillary Composite Function ](https://github.com/Tideseed/eptr2/releases/tag/v1.3.6) - 2026-03-11

- Tag: `v1.3.6`

This release is intended to bolster the repository's inner workings and to increase its capabilities and convenience of use.

+ Logger is used instead of print in many parts
+ Skills, Agents.md and other parts are refreshed
+ A new composite function (`get_ancillary_reserve_data`) to call all ancillary services data (PFK/SFK reserve amounts and prices) 
+ Metadata improvements and project links
+ Added a changelog.md

```python
from eptr2.composite import get_ancillary_reserve_data

df = get_ancillary_reserve_data(
    start_date="2026-01-01",
    end_date="2026-01-02",
    verbose=True,
)
```

### [v1.3.5 - Better Portfolio Costs and improved imbalance pricing](https://github.com/Tideseed/eptr2/releases/tag/v1.3.5) - 2026-02-03

- Tag: `v1.3.5`

This version is focused on easier portfolio cost calculations with a seriously improved portfolio cost calculation function. There is now reduced amount of information required (even fewer under some conditions), more calculations and comparisons such as "before portfolio" and "after portfolio" with advantages reported. The function is still in progress but this version is quite helpful.

See the [example file](https://github.com/Tideseed/eptr2/blob/main/examples/portfolio_costs_example.py) for a fully reproducible code snippet. 

There are several changes on the costs functions as well. Under current regulations it is not always possible to obtain correct positive and negative imbalance prices when MCP and SMP are equal. This is mainly due to system balance cannot be directly observed when MCP == SMP. So, in new functions system direction can be given as a parameter (-1 for negative imbalance, 0 for balanced and 1 for positive imbalance). If not provided the function will infer the system direction from MCP and SMP. Contradictory inputs (e.g. MCP > SMP but negative imbalance) will be overridden by the function with a warning. As a possible breaking change, ambiguous "pos" and "neg" labels are changed to "pos_imb_price" / "neg_imb_price" and "unit_pos_imb_cost" / "unit_neg_imb_cost" wherever applicable.

There are infrastructure changes as well. One significant change is now retries on timeout are at the core of the calls instead of composite functions. There are several other minor fixes and improvements as well.

### [v1.3.4 - Reorganization, Portfolio Costs Composite Function](https://github.com/Tideseed/eptr2/releases/tag/v1.3.4) - 2026-01-19

- Tag: `v1.3.4`

This version includes a set of connected composite functions around portfolio cost calculations.

+ Now with the aggregators, portfolio costs are increasingly important. `calculate_portfolio_costs` under `compose.plant_costs` handles this automatically with a given id dataframe (`id_df`) as input. Template of `id_df` can be gathered from `create_template_id_df`. Both functions have explicity export to excel functionalites.
+ You need a set of ids to get `calculate_portfolio_costs`. You can get all relevant ID lists from `get_all_important_ids` functions with excel export attribute.
+ A new cost function `calculate_diff_costs_by_contract` is added to make it easier to calculate costs.
+ There are some minor and major fixes. It is worth to mention that `calculate_unit_imbalance_price_2026` had a little bug when mcp==smp and neither of them were at the extremes.
+ Added a documentation page generated by AI. You can reach it from <https://tideseed.github.io/eptr2/>
+ Added more unit tests with new functions and functionalities

### [v1.3.3 - Cost Functions Update, Breaking Changes, Improvements and Fixes](https://github.com/Tideseed/eptr2/releases/tag/v.1.3.3) - 2026-01-09

- Tag: `v.1.3.3`

Starting from version 1.3.3 to 1.4.0 expect breaking changes as we are having an early spring cleaning on eptr2 for improved performance and compatibility with AI agents.

+ `recycle_tgt` is not `True` by default. We encourage you to use the .env approach.
+ Thanks to new recycling methodology, composite functions no longer need eptr2 object strictly as an input. 
+ Cost functions went under serious update. In order to make them compatible between distinct regulation periods (currently 2025 and 2026) automatically we added multiple wrapper functions both by indicating directly the regulation period and implied by contract. Deprecated a lot of old code to be removed by 1.4.0.  
+ Changed composite functions as well. There might be breaking changes here, too.  
+ Added tests for cost functions, composite functions.  
+ Some interim fixes and improvements.

### [v1.3.2 - Agent Skills, Cost Functions Update and New Time Function](https://github.com/Tideseed/eptr2/releases/tag/v1.3.2) - 2025-12-28

- Tag: `v1.3.2`

+ `eptr2` is following the latest AI trends and in this version we include [Agent Skills](https://code.claude.com/docs/en/skills). See [here](https://code.visualstudio.com/docs/copilot/customization/agent-skills) on how to enable them on VS Code. (Experimental)
+ Some cost function changes and name deprecations due to the finalization of relevant regulations. More information and better functions will come in the next version.
+ A new time function `contract_open_time` is added to the time functions.

### [v1.3.1 - Minor Release](https://github.com/Tideseed/eptr2/releases/tag/v1.3.1) - 2025-12-11

- Tag: `v1.3.1`

This is a minor release with some fixes.

+ Tutorials are out of the package now, because of emojis included in file names not agreeing with some systems (just to be safe).
+ Added new time function `date_str_to_contract` and added documentation to time functions.
+ TGT operations now come with timeout and improvements in TGT recycling
+ Some additional information in the README.md

### [v1.3.0 - AI Preview and ID Composite Function](https://github.com/Tideseed/eptr2/releases/tag/v1.3.0) - 2025-11-05

- Tag: `v1.3.0`

This is a major version update mainly because of the new AI capabilities of eptr2. 

+ MCP Server (fastMCP based) is added to be used with Claude Desktop, Cursor or other compatible AI.
+ Lots of documents (e.g. AGENTS.md), examples and explanations are added for LLMs and AI agents to correctly assume knowledge of the library.
+ A new composite function to get organization and UEVCB ids belonging to different periods. Also a lot of supplementary functions.

```python
## Make sure you have a .env file in the project folder with EPTR_USERNAME and EPTR_PASSWORD keys and respective values
from eptr2.composite import get_multiperiod_generation_org_and_uevcb_wrapper

res_df = get_multiperiod_generation_org_and_uevcb_wrapper(
    start_date="2025-06-01", end_date="2025-08-30", verbose=True
)
```

Alternatively 

```python
from eptr2.composite import get_multiperiod_generation_org_and_uevcb_wrapper
from eptr2 import EPTR2

eptr = EPTR2(username="EPTR_USERNAME", password="EPTR_PASSWORD")

res_df = get_multiperiod_generation_org_and_uevcb_wrapper(
    start_date="2025-06-01", end_date="2025-08-30", verbose=True, eptr=eptr
)
```

### [v1.2.4 - [CRITICAL] Authentication Method Changes](https://github.com/Tideseed/eptr2/releases/tag/v1.2.4) - 2025-10-31

- Tag: `v1.2.4`

This update is a CRITICAL update due to authentication method changes. Authentication (TGT calling) method is changed by EPIAS, so this version reflects the changes. It will be less likely to authorize (get TGT) with the previous versions.

### [v1.2.3 - Improved Authentication Method](https://github.com/Tideseed/eptr2/releases/tag/v1.2.3) - 2025-10-22

- Tag: `v1.2.3`

Improved EPTR2 object creation and and authentication with environment file (".env") (enabled by default) and TGT recycling (not enabled by default) for multi-use without carrying EPTR2 objects around.

[Details](https://github.com/Tideseed/eptr2?tab=readme-ov-file#alternative-using-env-file-for-credentials-and-tgt-recycling) of this new authentication method.

### [v1.2.2 - Bulk Calls](https://github.com/Tideseed/eptr2/releases/tag/v1.2.2) - 2025-10-13

- Tag: `v1.2.2`

Main development of this version is the addition of the new bulk calls from EPIAS Transparency Platform. Simply get UEVÇB ids from organization ids, get real-time generation and dpp (kgüp) in bulk.

```python
### DPP / KGÜP bulk
dpp_df = eptr.call("dpp-bulk", date="2025-08-31", uevcb_ids=[3208611, 723724, 335505, 106710, 4094])
### Real Time Generation bulk
rt_gen_df = eptr.call("rt-gen-bulk", date="2025-08-31", pp_ids=[11162, 17889, 605, 5005121, 20764])
### UEVCB list bulk
uevcb_df = eptr.call("uevcb-list-bulk", date="2025-08-31", org_ids=[166, 12297, 648, 19880, 162])
```

New time functions are added. Given a contract name (e.g. `contract = "PH25101321"`), you can now get `n` previous contracts with `get_previous_contracts(c=contract,n=5)`, next contracts with `get_next_contracts(c=contract,n=5)` and both with `get_contract_range_from_center(c=contract, n_before=2, n_after=2)`

Also there are some minor fixes and improvements including the `.gitignore` incident at the previous version.

### [v1.2.1 - Draft Imbalance Costs for 2026](https://github.com/Tideseed/eptr2/releases/tag/v1.2.1) - 2025-09-29

- Tag: `v1.2.1`

This version includes some minor improvements and example calculation function for proposed 2026 imbalance costs.

### [v1.2.0 - Plant Costs](https://github.com/Tideseed/eptr2/releases/tag/v1.2.0) - 2025-09-15

- Tag: `v1.2.0`

This is a loaded release

+ New composite function: **Plant Costs**. Until recently, in order to evaluate a plant's performance, you needed to get the KGÜP/KUDÜP from one source, real time generation or UEVM from another source and costs data (MCP/PTF, SMP/SMF) from another source. This is no longer the case with the new plant costs function. Details [here](https://github.com/Tideseed/eptr2/tree/v1.2.0?tab=readme-ov-file#plant-costs). (ps. You are limited to transparency data so some generation values of balancing or auxiliary market might not be provided)
+ Plant costs function tutorial. There is a new interface at the tutorials (eptr2demo). Still in beta phase though, expect changes.
+ Fixes, improvements and additons to time and cost functions.
+ Switch to uv as the package manager
+ Minor fixes and improvements

<img width="995" height="1200" alt="Screenshot 2025-09-15 at 16 57 02" src="https://github.com/user-attachments/assets/138cec95-d296-40a9-8fe9-4a0af4902802" />
<img width="994" height="1189" alt="Screenshot 2025-09-15 at 16 57 08" src="https://github.com/user-attachments/assets/87d3a59b-5d6b-4fb9-a1ac-30f42690b0f6" />
<img width="973" height="921" alt="Screenshot 2025-09-15 at 16 57 16" src="https://github.com/user-attachments/assets/0201aefb-0a98-44d1-b961-90d61f552e65" />
<img width="979" height="930" alt="Screenshot 2025-09-15 at 16 57 19" src="https://github.com/user-attachments/assets/b977556c-b327-41bb-b277-44c1fdf6ad3d" />

### [v1.1.4 - Price and Cost Composite Function Tutorial](https://github.com/Tideseed/eptr2/releases/tag/v1.1.4) - 2025-09-04

- Tag: `v1.1.4`

This release includes the demo of a new composite function to the demo: Price and Cost. You can get MCP (PTF), SMP (SMF), WAP (AOF) and other data (imbalance prices/costs, KUPST) with a single function. Here are the other updates.

+ You can run demo UI by simply writing `eptr2demo` to the CLI (terminal).
+ Fixed production plan tutorial bugs related to start-end time selections.
+ Added a new time function `contract_duration` which would return the total lifetime of a contract in seconds, minutes or hours.
+ Fixed a bug in settlement_date calculations.
+ Updated README.md

<img width="1010" height="999" alt="Screenshot 2025-09-04 at 11 05 54" src="https://github.com/user-attachments/assets/c13660c5-8fe9-4930-819a-ac7e0aa36346" />

### [v.1.1.3 - Production Plan Composite Function Tutorial](https://github.com/Tideseed/eptr2/releases/tag/v1.1.3) - 2025-08-27

- Tag: `v1.1.3`

Added production plan (KGÜP-KUDÜP) usage page to main tutorial.

<img width="999" height="802" alt="Screenshot 2025-08-27 at 22 55 53" src="https://github.com/user-attachments/assets/21eb825d-c7e3-4ec1-9e81-57a0fa8c2dbd" />


Also, you can get the example code dynamically on the same page.

<img width="951" height="545" alt="Screenshot 2025-08-27 at 22 56 01" src="https://github.com/user-attachments/assets/8407e116-057e-42e7-bfd8-82aaec0bbbc7" />

### [v1.1.2 - Composite Function Tutorials](https://github.com/Tideseed/eptr2/releases/tag/v1.1.2) - 2025-08-08

- Tag: `v1.1.2`

**Changelog**

+ Composite Functions tutorial (Streamlit): Organization Positions
+ Minor fixes and improvements

---

This version is the best of both worlds: eptr2's composite functions and streamlit tutorials. If you are registered to EPIAS Transparency Platform (currently free) you can use a functioning Streamlit app directly in your computer. Just run the following code after you update to version 1.1.2. With following versions, more composite functions will be added to this UI. You will also get a "cheat sheet" at the bottom to run the python code.

```python
from eptr2.tutorials import run_composite_app

run_composite_app(
    username="YOUR_TRANSPARENCY_USERNAME",
    password="YOUR_TRANSPARENCY_PASSWORD",
)
```

## UI Example

_p.s. The UI is Turkish but can easily be translated in browser._

<img width="1333" height="1180" alt="Screenshot 2025-08-08 at 11 19 27" src="https://github.com/user-attachments/assets/e244acbc-d6bd-4530-a5e8-d0231b7fe14c" />

### [v1.1.1 - Day Ahead with IDM Composite](https://github.com/Tideseed/eptr2/releases/tag/v1.1.1) - 2025-07-20

- Tag: `v1.1.1`

Now you will be able to gather the positions of an organization with a single composite command `get_dabi_idm_data`. If you just want to get the data for a period (month), then you can use the `get_dabi_idm_data_period` wrapper.

```python
from eptr2 import eptr_w_tgt_wrapper
from eptr2.composite import get_dabi_idm_data, get_dabi_idm_data_period

df = get_dabi_idm_data(
    eptr,
    start_date="2025-06-01",
    end_date="2025-06-30",
    org_id="195", ## EÜAŞ
    verbose=True,
)

df = get_dabi_idm_data_period(
    eptr,
    period="2025-06-01",
    org_id="195",
    verbose=True,
)

## To get organizations info with ids
org_df = eptr.call("dam-clearing-org-list", period="2025-06-01")
```

In addition there are some fixes and improvements especially in costs and time functions.

### [v1.1.0 - Credentials Management](https://github.com/Tideseed/eptr2/releases/tag/v1.1.0) - 2025-07-12

- Tag: `v1.1.0`

This version is about advanced credentials management. You can select a JSON file with fields `EPTR_USERNAME` and `EPTR_PASSWORD` and run the new wrapper function with the `creds_path` parameter (default value is `"creds/eptr_credentials.json"`). 

```python
from eptr2 import eptr_w_tgt_wrapper

eptr = eptr_w_tgt_wrapper()
```

If you want to generate the credentials file first you can use the following helper function.

```python
generate_eptr2_credentials_file(
    username = "YOUR_USERNAME",
    password = "YOUR_PASSWORD",
    cred_path = "creds/eptr_credentials.json",
    overwrite: bool = False,
)
```

In addition we have minor fixes, improvements and documentation updates.

### [v1.0.8 - BPM Composite and Dependency Update](https://github.com/Tideseed/eptr2/releases/tag/v1.0.8) - 2025-06-25

- Tag: `v1.0.8`

+ Now you can get BPM (Weighted Average) data in bulk from EPIAS Transparency Platform (see README for examples).
+ `urllib3` dependency is bumped up to 2.5.0 due to Github security warnings

### [v1.0.7 - Day Ahead and Bilateral Composite Function](https://github.com/Tideseed/eptr2/releases/tag/v1.0.7) - 2025-06-13

- Tag: `v1.0.7`

This version includes the introduction of day ahead and bilateral agreements composite function. With a single function get both DA and BI data and join them seamlessly. Check `get_day_ahead_and_bilateral_matches` and `get_day_ahead_detail_info` functions under `composite/dabi.py`.

Additionally some dependency updates due to critical vulnerability warnings. Probably nothing too alarming but still such effort is good practice.

### [v1.0.6 - IDM Log Composite](https://github.com/Tideseed/eptr2/releases/tag/v1.0.6) - 2025-05-26

- Tag: `v1.0.6`

In this version, a wrapper to overcome the limits of IDM log is introduced. 

IDM log can only be called for weekly periods, but occasionally we need to obtain longer periods (e.g. a month). `idm_log_longer` gets a start and an end date (`start_date`, `end_date`) and partitions the calls in weekly periods. 

If `contract_wise` is `True` the function act consciously and gets data from previous day of the start date as well.

As a wrapper to get the whole months, it is possible to use `idm_log_period` by just stating the month date as period (e.g. 2025-05-01). 

You can find the functions under the composite module.

```python
from eptr2.composite.idm_log import idm_log_longer, idm_log_period
```

Plus, minor revisions and fixes.

### [v1.0.5 - Time Functions](https://github.com/Tideseed/eptr2/releases/tag/v1.0.5) - 2025-04-12

- Tag: `v1.0.5`

+ New time functions such as floor/ceiling prices, checks for settlement, time to contract close etc.
+ Fixed some README instructions
+ Minor Improvements

### [v1.0.4 - MMS Composite and Improvements](https://github.com/Tideseed/eptr2/releases/tag/v1.0.4) - 2025-03-25

- Tag: `v1.0.4`

This version's major developments are

- Option to include hourly contract names to composite functions with `include_contract_symbol = True` (default: False) for better IDM analysis.
- New composite function that gets Market Message System data, flattens it and calculates energy and power losses per contract.

In addition,

- Tests are added for composite functions
- A temporary fix is added for Imbalance Quantity (Dengesizlik Miktarı) because it somehow does not return any value if start_date is not start of month.
- Minor fixes and improvements

### [v1.0.3 - Minor Updates](https://github.com/Tideseed/eptr2/releases/tag/v1.0.3) - 2025-02-25

- Tag: `v1.0.3`

+ Improved cost calculation function `calculate_diff_cost`: With a single function you can calculate imbalance costs, KÜPST with breakdowns and all other details.

```python
from eptr2.util.costs import calculate_diff_cost

res = calculate_diff_cost(
    actual=50, forecast=100, mcp=1000.0, smp=2500.0, prod_source="solar"
)

## print(res)
# {
#     "imbalances": {
#         "diff": -50,
#         "dsg_imbalance": -5.0,
#         "net_dsg_imbalance": -5.0,
#         "individual_imbalance": -45.0,
#         "imb_tol_value": 5.0,
#     },
#     "imb_side": "neg",
#     "costs": {
#         "ind_imbalance_cost": 70875.0,
#         "dsg_imb_cost": 7875.0,
#         "net_dsg_imb_cost": 7875.0,
#         "total_imb_cost": 78750.0,
#     },
#     "kupst": {
#         "kupst_tol_perc": 0.1,
#         "kupsm_tol": 10.0,
#         "kupsm": 40.0,
#         "unit_kupst_cost": 75.0,
#         "kupst_cost": 3000.0,
#     },
# }

```

+ Fixed a parameter regulating TGT update times
+ Added contract indicators to some composite functions

### [v1.0.2 - Production Composite and New Tutorial](https://github.com/Tideseed/eptr2/releases/tag/v1.0.2) - 2025-01-29

- Tag: `v1.0.2`

Breaking changes in some functions in `util.costs`. Added `_deprecated` suffix to deprecated functions, they will be removed from v1.1.0. 

New composite functions to gather production data

+ `get_hourly_production_data`
+ `get_hourly_production_plan_data`
+ `wrapper_hourly_production_plan_and_realized`

New streamlit tutorial to calculate imbalance and KÜPST costs 
<img width="1492" alt="Screenshot 2025-01-29 at 16 46 07" src="https://github.com/user-attachments/assets/de436263-d61e-4ac7-b074-1b898a7fb4cf" />

```python
from eptr2.tutorials import run_calc_app

run_calc_app(username="YOUR_USERNAME",password="YOUR_PASSWORD")
```

### [v1.0.1 - Price and Cost](https://github.com/Tideseed/eptr2/releases/tag/v1.0.1) - 2025-01-04

- Tag: `v1.0.1`

+ Two new composite functions: `get_price_and_costs`, `get_imbalance_data`
+ Minor fix in composite function `get_hourly_consumption_and_forecast_data`. End date was mistakenly filled with start date in demand forecast.

### [v1.0.0 - A New Era](https://github.com/Tideseed/eptr2/releases/tag/v1.0.0) - 2024-12-23

- Tag: `v1.0.0`

Finally, after more than a year, we have the v1.0.0. Though v1.0.0 is not an end, but a beginning. We had the complete call coverage at v0.7.3. With v1.0.0+, eptr2 will provide opportunities to actually use Transparency in your reports and dashboards. Therefore v1.0.0 is not an end but a beginning.

We have two major developments.

## Tutorial Interfaces

We used to refer people to [eptr2demo](https://eptr2demo.streamlit.app/) to figure out which calls to make and how to configure them. Now you can call it inside the package. 

```python
from eptr2.tutorials import run_demo_app
run_demo_app(username="YOUR_USERNAME",password="YOUR_PASSWORD")
```

_Tutorial interfaces are currently experimental and they may include breaking changes._

## Composite Functions

Each call in eptr2 gets a different data set. But sometimes we need several sets of data together to have the full picture of a time period. We bring in composite functions in this version. 

We start with an example. Consumption data is important for many analysts. There is real time consumption, settlement consumption (UECM) and load plan (forecasted consumption). Our first composite function `get_hourly_consumption_and_forecast_data` brings all three data sources together.

```python
from eptr2 import EPTR2
from eptr2.composite import get_hourly_consumption_and_forecast_data

eptr = EPTR2(username="YOUR_USERNAME",password="YOUR_PASSWORD")
df = get_hourly_consumption_and_forecast_data(eptr, start_date="2024-07-29", end_date="2024-07-29")
print(df)
```

If you have good ideas about composite functions, please write to us. 

_Composite functions are currently experimental and they may include breaking changes._

## Other changes

We are improving the `eptr2` experience continuously. Now, it is possible to register username and password from a file or through environment variables. A credentials json file shall look like this one.

```json
{
    "EPTR_USERNAME": "YOUR_TRANSPARENCY_USER_EMAIL",
    "EPTR_PASSWORD": "YOUR_TRANSPARENCY_PASSWORD"
}
```

Just add the extra parameter (`credentials_file_path`) and json file path to the `EPTR2` object.

Alternatively you can define environment variables "EPTR_USERNAME" and "EPTR_PASSWORD" and EPTR2 object will take care of those as credentials as well.

### [v0.7.3 - Penultimate Release](https://github.com/Tideseed/eptr2/releases/tag/v0.7.3) - 2024-12-19

- Tag: `v0.7.3`

This is the last release before v1.0.0 🎉

+ Almost complete command set (excluding some admin commands and commands not functioning since 2016). A total of 213 commands with help documents.
+ Default value of minimum 750 TL/MWh in KUPST calculations in line with the new legislation.
+ Minor fixes and improvements

### [v0.7.2 - VEP](https://github.com/Tideseed/eptr2/releases/tag/v0.7.2) - 2024-12-15

- Tag: `v0.7.2`

+ Added VEP / PFM Calls
+ Added `min_kupst` parameter for preparation for minimum unit KUPST price (default: 0 for now)
+ Added `kgup-v1` call to get KGÜP / FDPP first version

### [v0.7.1 - YEK-G](https://github.com/Tideseed/eptr2/releases/tag/v0.7.1) - 2024-11-28

- Tag: `v0.7.1`

+ Included YEK-G calls
+ Background changes
+ New method (`get_number_of_calls`) to get the number of calls.
+ A total of 186 original API calls, in addition some derived calls with specific parameter combinations.

### [v0.7.0 - Aliases](https://github.com/Tideseed/eptr2/releases/tag/v0.7.0) - 2024-11-20

- Tag: `v0.7.0`

+ There are now aliases that can point to calls. For instance, "ptf" also points to "mcp" call. More aliases to come in the future.
+ `custom_aliases` parameter is introduced (see Readme for detailed explanation) so that you can define your own aliases.
+ Some NG-VGP calls had either period and start-end date parameter set distinctions. Wrapper functions are built for the calls.

### [v0.6.2](https://github.com/Tideseed/eptr2/releases/tag/v0.6.2) - 2024-11-13

- Tag: `v0.6.2`

+ New natural gas calls. Natural gas calls are completely covered.
+ Totaling up to 175 calls.
+ Some minor fixes and improvements.

### [v0.6.1 - Natural Gas Calls Part 2](https://github.com/Tideseed/eptr2/releases/tag/v0.6.1) - 2024-10-29

- Tag: `v0.6.1`

+ Added 15 more natural gas calls. Some more to go.
+ Some simplifications for the path mapping (background improvements, insignificant at runs)

### [v0.6.0 - Natural Gas Calls](https://github.com/Tideseed/eptr2/releases/tag/v0.6.0) - 2024-10-06

- Tag: `v0.6.0`

This version adds new natural gas calls. You can see the list of calls beginning with "ng-" prefix with the command `EPTR2().get_available_calls()`.

### [v0.5.5 - Minor Fixes and New Calls (RA/GDDK)](https://github.com/Tideseed/eptr2/releases/tag/v0.5.5) - 2024-09-24

- Tag: `v0.5.5`

Updating to this version is recommended if you have long running (>8 hrs) transparency processes.

- Minor bug to prevent automatic TGT check is fixed
- A deprecation warning is converted to yield error
- 5 new calls for retrospective adjustment (GDDK) are added

### [v0.5.4 - Datetime bug fix for some versions](https://github.com/Tideseed/eptr2/releases/tag/v0.5.4) - 2024-09-01

- Tag: `v0.5.4`

datetime package of some Python versions had a problem with `fromisoformat` method when parsing TGT start time. With this fix start time defaults to `now` if any error occurs.

### [v0.5.3 - Mini Update](https://github.com/Tideseed/eptr2/releases/tag/v0.5.3) - 2024-08-27

- Tag: `v0.5.3`

With this version you will be able to skip the credentials (username and password) with the `skip_credentials=True` parameter when initializing `EPTR2` object. 

This update is due to the possibility that EPIAS would postpone authentication requirements for the Transparency Platform. Though remember EPIAS requires now and will require registration in the future. Therefore registration to the platform and using username/password is highly recommended.

### [v0.5.2 - Pre-live Update](https://github.com/Tideseed/eptr2/releases/tag/v0.5.2) - 2024-08-14

- Tag: `v0.5.2`

This update makes the necessary changes for the live Transparency Platform logins. 

+ You should go to <https://giris.epias.com.tr/> and register with an email and password.
+ You should add `username` and `password` to your `EPTR2` object initialization. (No need to add `is_test=False`, default value is False)
+ The object handles TGT generation and updates automatically with soft and hard expiration times.
+ Optional: If you want to use your TGT in further iterations, you can get use the method `export_tgt_info` and then add the dictionary to EPTR2 object as a parameter `tgt_d`.

### [v0.5.1](https://github.com/Tideseed/eptr2/releases/tag/v0.5.1) - 2024-07-31

- Tag: `v0.5.1`

+ A fix is applied to path formation that is preventing convenience function
+ Soft timeout for TGT is applied (1.5 hours - EPIAS soft limit is 2 hr)
+ Periodic check for TGT timeout is added to calls

ps. These changes are for the test server. No changes on the live server until August 19.

### [v0.5.0 - Credentials Update](https://github.com/Tideseed/eptr2/releases/tag/v0.5.0) - 2024-07-31

- Tag: `v0.5.0`

On [July 30](https://seffaflik.epias.com.tr/announcements/announcements), EPIAS announced that they will start to use credentials on API calls soon. This version makes `eptr2` compatible for the new methodology.

- New parameters `username`, `password` and `is_test` are accepted in the initialization of `EPTR2` object. `is_test` parameter default value is `False`, others are `None` (ps. username and password will be required in the following versions).
- `TGT` is generated automatically in the object. You can renew TGT using `check_renew_tgt` method. Even though technical documents indicate an 8 hour duration, expiration is set to 6 hours. 

Note that these changes are currently only applicable to test server. You need to register from [here](https://giris-prp.epias.com.tr/).

According to the announcement, changes will be taken to live on August 19, 2024.

### [v0.4.2 - Minor Changes](https://github.com/Tideseed/eptr2/releases/tag/v0.4.2) - 2024-06-06

- Tag: `v0.4.2`

- Fixes and improvements
- Added services

### [v0.4.1 - Minor Update](https://github.com/Tideseed/eptr2/releases/tag/v0.4.1) - 2024-04-17

- Tag: `v0.4.1`

This is an interim release to fix minor points.

+ `pandas` is no longer required in time related utility functions (`util.time`) 
+ `root_phrase` can be set in `EPTR2` object

### [v0.4.0 - Reduced Dependencies](https://github.com/Tideseed/eptr2/releases/tag/v0.4.0) - 2024-04-16

- Tag: `v0.4.0`

This release can be considered a major release in terms of dependency simplification and making it lighter for the use of other applications.

+ `requests` library is replaced with `urllib3` library
+ `pandas` is now optional. If you do not provide `postprocess=True`, when initiating your `EPTR2` object you will directly get the response dictionary
+ `get_raw_response` is a new parameter (default: false) if you want the raw `urllib3` response.

### [v0.3.0 - 100 services](https://github.com/Tideseed/eptr2/releases/tag/v0.3.0) - 2024-04-01

- Tag: `v0.3.0`

+ 100 services covered!
+ "Ancillary services" (Yan Hizmetler) calls are added to convenience calls
+ "Number of licenses per participant type" call is added to convenience calls
+ Python version requirement is reduced to 3.9.6
+ Steps taken to reduce dependencies
+ More calls are added to help information

### [v0.2.3 - Minor Update](https://github.com/Tideseed/eptr2/releases/tag/v0.2.3) - 2024-03-21

- Tag: `v0.2.3`

- Minor fixes to some functions
- Cost calculation functions update (still in beta)

### [v0.2.2](https://github.com/Tideseed/eptr2/releases/tag/v0.2.2) - 2024-02-23

- Tag: `v0.2.2`

- Fixed a problem with supply-demand call
- Changed parameters for bpm-orders and bpm-orders-w-avg from `date_time`to `date`. A deprecation warning is issued. Support will be removed from v0.3.0.
- Some internal fixes

### [v0.2.1](https://github.com/Tideseed/eptr2/releases/tag/v0.2.1) - 2024-02-16

- Tag: `v0.2.1`

- New calls (mostly from electricity reporting)
- Security update: `ssl_verify` is now True as default
- A new date format `se_date` is introduced. Some services require start date and end date as the same date. Therefore start/end date is introduced as a single date to regulate both start date and end date.
- A few internal changes for better parameter processing

### [v0.2.0](https://github.com/Tideseed/eptr2/releases/tag/v0.2.0) - 2024-01-31

- Tag: `v0.2.0`

- Dam related calls
- Minor enhancements

### [v0.1.9](https://github.com/Tideseed/eptr2/releases/tag/v0.1.9) - 2024-01-10

- Tag: `v0.1.9`

- Bug-fix on UEVM power plant id mapping
- Basic imbalance and KÜPST calculations (to be improved)

### [v0.1.8](https://github.com/Tideseed/eptr2/releases/tag/v0.1.8) - 2023-12-20

- Tag: `v0.1.8`

Skipped a few interim versions. Here is v0.1.8.

+ Help part now covers all current calls (check https://eptr2demo.streamlit.app/)
+ A few new calls (now 87 calls are covered)

### [v0.1.5](https://github.com/Tideseed/eptr2/releases/tag/v0.1.5) - 2023-12-12

- Tag: `v0.1.5`

+ More services (Transmission Part 2, Market Message System (Piyasa Mesaj Sistemi))

### [v0.1.4](https://github.com/Tideseed/eptr2/releases/tag/v0.1.4) - 2023-12-11

- Tag: `v0.1.4`

+ More services are added from generation, consumption, transmission and renewables (YEKDEM) categories. 
+ Total number of services are 70

### [v0.1.3](https://github.com/Tideseed/eptr2/releases/tag/v0.1.3) - 2023-12-08

- Tag: `v0.1.3`

- Calls and convenience calls are updated for smoother data ingestion
- New convenience calls are added. Currently covering 41 (out of 186) API calls. New calls cover Day Ahead (GÖP), Intraday (GİP), Balancing (DGP, Dengesizlik), Bilateral contracts (İkili Anlaşmalar), and some listings.

