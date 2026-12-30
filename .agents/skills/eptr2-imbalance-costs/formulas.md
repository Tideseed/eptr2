# Select the maintained calculation

Use the installed implementation and contract date rather than copying numerical regulations into a skill. Check applicable primary rules when a task requires legally authoritative settlement results.

| Need | Utility |
|---|---|
| Hourly prices, unit costs and every resolved parameter over a range (fetched or given prices) | `calculate_imbalance_prices` |
| Imbalance + KÜPST costs of actual vs forecast rows, per-row category | `calculate_imbalance_costs` |
| Unit prices and opportunity costs | `calculate_unit_price_and_costs_by_contract` |
| Source-specific tolerance | `get_kupst_tolerance_by_contract` |
| Unit KÜPST rate | `calculate_unit_kupst_cost_by_contract` |
| Plant KÜPST total | `calculate_kupst_cost_by_contract` |

The price relationship is `unit_pos_imb_cost = mcp - pos_imb_price` and `unit_neg_imb_cost = neg_imb_price - mcp`. These unit amounts are not energy volumes. A total must use the appropriate signed imbalance volume and units.

For production, surplus is actual minus scheduled generation when positive; deficit is the magnitude when negative. Consumption has a different direction convention. DSG tolerance and aggregator treatment are separate from plant KÜPST tolerance; do not substitute one for the other.

From 2026-01-01 KÜPST tolerance and multiplier depend on the KÜPST category, which is not exactly the source: pass e.g. `wind`, `solar`, `plant_w_battery`, `other`, `other_renewable` (hydro, geothermal, biomass), `unlicensed_from_transmission`, `unlicensed_from_distribution` or `battery` as `source`/`category`, and from 2027-01-01 `consumption_art17` / `consumption_other` for consumption units (see `KUPST_CATEGORIES` and `get_kupst_params_by_contract`). Names in other conventions (`Rüzgar`, `GES`, `Depolamalı üretim tesisi`, `BESS`, `Dağıtıma bağlı lisanssız`, ...) are mapped by `normalize_kupst_category`; pass `strict=True` to reject unrecognized names instead of falling back to `other`. Distribution-connected unlicensed deviation is per participant, so aggregate before applying it.

`PHYYMMDDhh` encodes the delivery hour. Resolve tolerances for each contract and source. Without an explicit direction the functions infer it from the prices: SMP > MCP is an energy deficit (Enerji Açığı), MCP > SMP an energy surplus (Enerji Fazlası). Exception from 2027-01-01, when SMP has its own lower ceiling (PTF 7,500, SMF 6,000 TL/MWh): with SMP at its ceiling and MCP higher, a given direction is kept and the default is a deficit. MCP = SMP defaults to balanced (Dengede), which is usually but not always right — the system can be in deficit or surplus at equal prices — so use the observed `systemStatus`, or state a hypothetical direction explicitly. Inspect function signatures for supported overrides rather than forwarding guessed keyword names.
