# Available API Calls

eptr2 provides access to 274 API endpoints for Turkish electricity market data. This page lists the most commonly used calls organized by category.

!!! tip "Prefer typed wrappers?"
    Every endpoint listed below is also available as a typed top-level function
    in [`eptr2.calls`](convenience-wrappers.md) (e.g. `get_mcp`, `get_smp`,
    `get_rt_cons`). The wrappers give you auto-complete, parameter type hints,
    and bilingual docstrings while calling the exact same endpoints.

## Price Data

### Day-Ahead Market Prices

| Call Key | Alias | Description |
|----------|-------|-------------|
| `mcp` | `ptf` | Market Clearing Price (Piyasa Takas Fiyatı) |
| `smp` | `smf` | System Marginal Price (Sistem Marjinal Fiyatı) |
| `mcp-smp-imb` | - | Positive and negative imbalance prices |
| `wap` | - | Weighted Average Price (Ağırlıklı Ortalama Fiyat) |

```python
# Market Clearing Price
mcp = eptr.call("mcp", start_date="2024-07-29", end_date="2024-07-29")

# System Marginal Price  
smp = eptr.call("smp", start_date="2024-07-29", end_date="2024-07-29")

# Imbalance prices
imbalance = eptr.call("mcp-smp-imb", start_date="2024-07-29", end_date="2024-07-29")
```

### Intraday Market Prices

| Call Key | Description |
|----------|-------------|
| `wap` | Intraday market weighted average price |
| `idm-volume` | Intraday market volume |
| `idm-summary` | Intraday market summary |

## Average Prices and Reports

Averages as EPİAŞ publishes them (TL/MWh), from version 1.5.1:

| Call Key | Description |
|----------|-------------|
| `mcp-smp-avg-daily` | Simple and weighted average MCP and SMP per day |
| `mcp-smp-avg-range` | Simple average MCP and SMP of the whole date range, one row |
| `mcp-smp-avg-monthly` | Simple and weighted average MCP and SMP per month since January 2021 (no parameters) |
| `mcp-smp-avg-monthly-bands` | Averages of the day (06-17), peak (17-22) and night (22-06) hours per month, weighted by volume, since January 2021 (no parameters) |
| `mcp-avg-daily`, `-weekly`, `-monthly`, `-periods` | Simple average MCP; `periods`: use the quarterly rows only, see below |
| `smp-avg-daily`, `-weekly`, `-monthly`, `-periods` | The same for SMP, in a field EPİAŞ names `averageMcp` |
| `wap-avg-daily`, `-weekly`, `-monthly`, `-periods` | The same for the intraday weighted average price (AOF) |
| `aoptf` | Monthly weighted average MCP (AOPTF) and the YEKDEM unit cost as first published |
| `ren-unit-cost-v1`, `ren-unit-cost-mcp` | First versions and the MCP of `ren-unit-cost`; the MCP is available before the unit cost |
| `daily-report` | Hourly load plan, bilateral contracts, MCP, SMP, matched DAM quantity, KGÜP, YAL and YAT |
| `daily-prices`, `daily-prices-avg` | Prices of one day (`date`), and their averages by part of the day |
| `daily-prices-minmax`, `-monthly`, `-yearly` | Lowest and highest MCP and SMP of the day, its month or its year (`date`) |
| `market-volume-monthly` | Monthly bilateral contracts, UEVM, UEÇM and market shares since January 2021 (no parameters) |
| `eligible-meter-count`, `eligible-meter-count-growth` | Eligible consumer meters per month (no parameters) |

```python
daily = eptr.call("mcp-smp-avg-daily", start_date="2026-12-01", end_date="2026-12-31")
monthly = eptr.call("mcp-smp-avg-monthly")
```

!!! warning "Half-year and year rows of `mcp-avg-periods`, `smp-avg-periods` and `wap-avg-periods` are wrong"
    EPİAŞ repeats the value of the first quarter in them. For 2025 the `YEARLY` MCP is 2,387.37, the same as Q1, while
    the average of the year is 2,619.81 TL/MWh. Use the rows with `periodType` `QUARTERLY`, and compute longer averages
    from `mcp`, `smp` or `wap`.

!!! warning "Some of these return more, or less, than the dates you give"
    - `smp-avg-daily` returns only the months whose 1st day is inside the date range, and is empty otherwise.
    - `smp-avg-monthly` and `smp-avg-periods` return only the years whose 1 January is inside the date range. Any other
      range gives an empty result although there are data.
    - `mcp-avg-monthly` and `mcp-avg-periods` return every calendar year the range touches.
    - The weekly calls, `wap-avg-daily` and `wap-avg-monthly` return every month the range touches.
    - `mcp-avg-daily` returns exactly the dates you give.

    Filter by the `date` column. `eptr2 describe KEY` lists these traps under `quirks`. For monthly averages
    `mcp-smp-avg-monthly` is the simplest choice; for USD and EUR use
    [`get_mcp_monthly_averages`](composite-functions.md).

## Consumption Data

| Call Key | Alias | Description |
|----------|-------|-------------|
| `rt-cons` | - | Real-time electricity consumption |
| `uecm` | - | Settlement consumption (Uzlaştırmaya Esas Çekiş Miktarı) |
| `load-plan` | - | Demand forecast |
| `kgtp` | - | Daily consumption plan (Kesinleşmiş Günlük Tüketim Planı), from May 2025 |

```python
# Real-time consumption
consumption = eptr.call("rt-cons", start_date="2024-07-29", end_date="2024-07-29")

# Settlement consumption
uecm = eptr.call("uecm", start_date="2024-07-29", end_date="2024-07-29")

# Load forecast
forecast = eptr.call("load-plan", start_date="2024-07-29", end_date="2024-07-29")

# Consumption plan: market total, or one organization with org_id
plan = eptr.call("kgtp", start_date="2026-12-20", end_date="2026-12-20")
```

## Generation Data

### Aggregate Generation

| Call Key | Description |
|----------|-------------|
| `rt-gen` | Real-time generation by resource type |
| `uevm` | Settlement generation (Uzlaştırmaya Esas Veriş Miktarı) |

```python
# Real-time generation by fuel type
generation = eptr.call("rt-gen", start_date="2024-07-29", end_date="2024-07-29")

# Settlement generation
uevm = eptr.call("uevm", start_date="2024-07-29", end_date="2024-07-29")
```

### Plant-Level Data

| Call Key | Description |
|----------|-------------|
| `pp-list` | List of power plants |
| `rt-gen` | Real-time generation by plant |
| `kgup` | Daily production plan |
| `eak` | Available installed capacity |
| `hydro-installed-capacity` | Operating capacity of hydroelectric plants, per day |

```python
# Get list of power plants
plants = eptr.call("pp-list")

# Daily production plan
kgup = eptr.call("kgup", start_date="2024-07-29", end_date="2024-07-29")
```

## Market Operations

### Day-Ahead Market (GÖP)

| Call Key | Description |
|----------|-------------|
| `dam-volume` | Day-ahead market volume |
| `dam-clearing` | Matched quantities (whole market) |
| `dam-block-bid` | Block bid information |

### Intraday Market (GİP)

| Call Key | Description |
|----------|-------------|
| `idm-summary` | Intraday market summary |
| `idm-contract-list` | Contract information |
| `idm-order-history` | Order book history |

### Balancing Power Market (DGP)

| Call Key | Description |
|----------|-------------|
| `bpm-orders` | Balancing power market orders |
| `bpm-up` | Up regulation (Yük Alma) |
| `bpm-down` | Down regulation (Yük Atma) |

## Organization Data

| Call Key | Description |
|----------|-------------|
| `market-participants` | List of market participants |
| `gen-org` | Organizations with generation plans |
| `gen-uevcb` | Production units (UEVÇB) of an organization |

```python
# Get list of organizations
orgs = eptr.call("market-participants")
```

## Bilateral Contracts

| Call Key | Description |
|----------|-------------|
| `bi-long` | Bilateral purchases (whole market) |
| `bi-short` | Bilateral sales (whole market) |
| `bi-public-private` | Total, private, EÜAŞ sales and other public |

## Ancillary Services

| Call Key | Description |
|----------|-------------|
| `anc-pf-qty` | Primary frequency capacity |
| `anc-sf-qty` | Secondary frequency capacity |
| `anc-pfk` | Primary frequency capacity price |
| `anc-sfk` | Secondary frequency capacity price |

## Installed Capacity, Storage and Dams

| Call Key | Description |
|----------|-------------|
| `installed-capacity` | Monthly installed capacity by source |
| `storage-capacity` | Monthly electricity storage power and capacity by technology |
| `storage-org-list` | Organizations with electricity storage |
| `dams-active-water` | Latest active occupancy and water amount, Türkiye total (no parameters) |
| `dams-water-energy` | Latest energy equivalent of the water, Türkiye total (no parameters) |
| `ng-domestic-consumption` | Domestic natural gas consumption (Sm³) |

On 2027-01-01 `ng-domestic-consumption` had no data yet; it returns an empty DataFrame.

## Calls EPİAŞ Stopped Serving { #calls-epias-stopped-serving }

On 2027-01-01 EPİAŞ removed 28 calls and began to ignore `org_id` in `dam-clearing`, `idm-qty`, `bi-long` and `bi-short`: it answers with the whole market's figures, also for past dates. From version 1.5.0 eptr2 stops these requests before login:

```python
import eptr2

try:
    df = eptr.call("idm-qty", start_date="2026-12-01", end_date="2026-12-01", org_id=123)
except eptr2.TransparencyDiscontinuedError as e:
    print(e)   # what stopped, and the alternative if there is one
```

Without `org_id` the four calls work as before. To send a stopped request anyway, the narrowest setting given wins:

| Where | Setting |
|---|---|
| one call | `eptr.call(..., allow_discontinued=True)` |
| one client | `EPTR2(..., allow_discontinued=True)` |
| the process | `eptr2.set_allow_discontinued(True)` |
| environment or `.env` | `EPTR2_ALLOW_DISCONTINUED=1` |

`eptr2 describe KEY` shows a `discontinued` entry for the calls concerned. The removed ones are listed in [AGENTS.md](https://github.com/Tideseed/eptr2/blob/main/AGENTS.md).

!!! warning "Versions before 1.5.0"
    eptr2 1.4.5 and earlier return the market totals as if they were the organization's, without an error.

## Discovering All Calls

### List All Available Calls

```python
all_calls = eptr.get_available_calls()
print(f"Total: {len(all_calls)} calls")

for call in sorted(all_calls):
    print(f"  - {call}")
```

### Search for Calls

```python
# Find all price-related calls
price_calls = [c for c in eptr.get_available_calls() if 'price' in c.lower()]

# Find all generation calls
gen_calls = [c for c in eptr.get_available_calls() if 'gen' in c.lower()]
```

### Get Call Documentation

```python
from eptr2.mapping.help import get_help_d

# Get help for a specific call
help_info = get_help_d("mcp")
print(f"Category: {help_info['category']}")
print(f"Title: {help_info['title']['en']}")
print(f"Description: {help_info['desc']['en']}")
```

## Call Parameters

Most calls require at minimum:

- `start_date` - Start date in YYYY-MM-DD format
- `end_date` - End date in YYYY-MM-DD format

Some calls require additional parameters:

```python
# Organization-specific calls
df = eptr.call("kgup",
               start_date="2024-07-29", 
               end_date="2024-07-29",
               org_id=123)

# Power plant-specific calls  
df = eptr.call("rt-gen",
               start_date="2024-07-29",
               end_date="2024-07-29", 
               pp_id=456)

# UEVCB (production unit) calls
df = eptr.call("kudup",
               start_date="2024-07-29",
               end_date="2024-07-29",
               uevcb_id=789)
```

## Next Steps

- [Composite Functions](composite-functions.md) - Pre-built analysis functions
- [API Reference](../api/eptr2.md) - Complete API documentation
