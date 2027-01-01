# Dâhilî Bilgi Platformu: epdbp (experimental)

From 2027-01-01 outage, maintenance and other inside-information notices are published on EPİAŞ's
**Dâhilî Bilgi Platformu** (DBP, EPDK Decision 14967) instead of the Transparency Platform's market message
system (`mms`). The `epdbp` package reads them. It ships with eptr2 (same install, same version) and logs in
with the same EPİAŞ Transparency Platform credentials (`EPTR_USERNAME` and `EPTR_PASSWORD`).

epdbp covers the DBP's read service (`iip-service`). The part for market participants who publish notices
needs an EKYS user and is not part of epdbp.

!!! note "Live since 2026-12-31"
    `EPDBP()` reads the production service (`dahilibilgi.epias.com.tr`) with your usual login. It holds notices
    published from 2026-12-31 on; EPİAŞ no longer serves the earlier ones (`mms`). epdbp is still experimental: names
    and columns may change.

    `EPDBP(is_test=True)` reads EPİAŞ's test environment (`dahilibilgi-prp.epias.com.tr`) instead:

    - Its login goes to EPİAŞ's test login service; the DBP test service does not accept a production ticket.
      The test ticket is cached in `.epdbp-test-tgt` (next to eptr2's `.eptr2-tgt`), so the two clients do
      not replace each other's ticket.
    - EPİAŞ has a separate registration form for its test environment, so production credentials may not log
      in there (they did for the account epdbp was checked with).
    - `is_test` applies to the epdbp client only; your eptr2 client stays on production.

```python
from epdbp import EPDBP

dbp = EPDBP()

notices = dbp.messages("2026-12-31", "2027-01-31")
outages = dbp.messages(
    "2026-12-31",
    "2027-01-31",
    org_ids=[396],               # Transparency Platform organization ids
    event_types=[1],             # electric production
    unavailability_types=[2],    # unplanned
    event_status=1,              # active
)
by_notice = dbp.messages("2026-12-31", "2027-01-31", timeline=False)  # one row per notice
latest = dbp.latest_messages()   # market_type=1 electricity (2 natural gas, 3 environmental)
orgs = dbp.org_list()
types = dbp.event_types()
```

| Method | Call key | What it returns |
|--------|----------|-----------------|
| `messages(start_date, end_date, ...)` | `messages` | Notices whose period overlaps the date range, all pages joined |
| `latest_messages(market_type=1)` | `latest-messages` | Notices on the DBP home page, by market type |
| `org_list()` | `org-list` | DBP organizations (id, EIC, status); the ids are the Transparency Platform's |
| `event_types()` | `event-types` | Event types by market type, the values of `event_types` |

`dbp.call(key, **params)` calls any of them by key.

## How the calls behave

- **Date range:** a notice is returned when its period (`startTime` to `endTime`) overlaps the range. epdbp
  sends `end_date` as the end of that day (`23:59:59`), so the last day is included.
- **Pages:** the DBP returns at most 100 notices per page. `messages` requests every page and returns one table.
- **Table:** every cell holds a plain value (no lists or dicts). Lookup fields such as `eventStatus` or
  `typeOfEvent` become two columns, the value (`ACTIVE`) and the id (`eventStatusId`). The affected units
  (`uevcbList`) become `uevcbId`, `uevcbName` and `uevcbEic`, joined with ", " when a notice names several.
  Without pandas the result is a list of rows.
- **Timeline (capacities):** the DBP keeps a notice's capacities per period in its timeline; the notice's own
  `availableCapacity` and `unavailableCapacity` are empty. With `timeline=True` (the default) `messages` and
  `latest_messages` return one row per notice and period, with `periodStart`, `periodEnd`,
  `availableCapacity` and `unavailableCapacity` (MW) of that period, so a notice with two periods gives two
  rows with the same `messageId`. `timeline=False` returns one row per notice with `periodCount`; its period
  columns are filled only when the notice has exactly one period.
- **Other results:** `postprocess=False` returns the JSON response (a paged call's pages joined into the first
  one); `get_raw_response=True` returns the HTTP response (a list of them for `messages`).
- **Parameters** are checked before the request: an unknown parameter or a value outside the allowed ones
  raises `ValueError`.
- **Host:** `EPDBP(root_phrase="https://...")` (host only) points the client at another DBP host, in case
  EPİAŞ moves the service. A client that cannot reach the DBP raises a `ConnectionError` saying so.
- **Retries:** requests that time out are tried 3 times (`retry_attempts`). When the DBP refuses the cached
  ticket (HTTP 401, for example after EPİAŞ redeploys its test environment), epdbp logs in again once and
  repeats the request.

## Filters of `messages`

| Parameter | Values |
|-----------|--------|
| `org_ids` | list of organization ids |
| `event_status` | 1 active, 2 completed, 3 cancelled |
| `event_types` | list: 1-6 electric production, transmission, consumption, storage, distribution, other; 7-11 gas production, transmission, consumption, storage, other; 12 environmental other; 13 gas import/export |
| `unavailability_types` | list: 1 planned, 2 unplanned |
| `fuel_types` | list of fuel type ids as in a notice's `typeOfFuelId` (e.g. 1 natural gas, 6 wind) |

## For clients in other languages

`epdbp/assets/epdbp_api_schema.json` (in the installed package; `python -m epdbp.schema` regenerates it)
describes the hosts, the login, the headers, every parameter and, per call, its path, method, field names,
where its records are (`records`), `paging`, `end_of_day` and, for notices, the `timeline` field that holds
the capacities per period. One rule is easy to miss: send a DBP GET
**without** a body or `Content-Type`; EPİAŞ's firewall answers one with `Content-Type: application/json` with
an HTML page (HTTP 200).

EPİAŞ's technical document: <https://dahilibilgi-prp.epias.com.tr/iip-service/technical/tr/index.html>
