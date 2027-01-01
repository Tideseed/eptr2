# Build a Client in Another Language

You, or an AI agent working for you, can build an EPİAŞ Transparency Platform client in any language from two files. There is no need to read eptr2's Python code.

| File | What it gives |
|---|---|
| [`eptr2_api_schema.json`](https://raw.githubusercontent.com/Tideseed/eptr2/main/eptr2_api_schema.json) (`eptr2 schema --stdout`) | Every call: path, method, parameters, request fields, response fields, longest date range, known quirks; plus login, headers and rate limit |
| [`eptr2_conformance.json`](https://raw.githubusercontent.com/Tideseed/eptr2/main/src/eptr2/assets/eptr2_conformance.json) (`eptr2 conformance`) | The exact request eptr2 sends for sample parameters of every call, to test your client without login or network |

The [Rust crate](https://github.com/Tideseed/eptr2-rs) (`eptr2` on crates.io) is a complete client built this way. eptr2 is under the Apache License 2.0, so you may ship both files with your client; keep the license notice.

This page describes schema format 2.2 and later (`schema_format_version`), from eptr2 1.4.4.

## Reading the schema

The schema is over 500 KB, so load it in code and look at one entry at a time rather than reading it whole.

- `api`: base URLs, `auth` (login), `request` (headers and body rules), `date_range_rule`, `rate_limit`.
- `parameters`: each parameter's EPİAŞ field name (`label`), `type`, and `default`, `enum` or `max_items` where it has them.
- `aliases`: other names of a call, such as `ptf` for `mcp`.
- `endpoints.<key>`:
    - `call_path`, `call_method`, `required_params`, `optional_params`;
    - `request`: `fields` (parameter → field name in this call), `fixed_params`, `body_extras`;
    - `response`: `records` (where the list of records is), `record` (the fields of one record), `other` (keys next to the records, such as totals);
    - `date_range`: the two date parameters and the longest range of one request;
    - `quirks`: data that needs care;
    - `discontinued`: EPİAŞ no longer serves the call (`effect: removed`), or ignores the parameters in `when_params`
      and returns unfiltered data (`effect: ignored`). Do not send these requests; `notice` says why and what to use instead.
    - `publication_change`: the data is no longer on the list EPİAŞ must publish.

## Steps

1. **Log in.** POST `username` and `password` as a form to `api.auth.url`. The answer is the ticket (TGT) as plain text. Reuse it: eptr2 logs in again after 1 h 45 min.
2. **Find the call.** Resolve `aliases`, then look up `endpoints`.
3. **Check the call and its parameters.** Refuse a request with a `discontinued` entry when `when_params` is `null` or one of its parameters is given: with `org_id`, four calls return the whole market's figures without an error. Refuse a name that is not in `request.fields`. If you drop it silently, a misspelled filter becomes an unfiltered request. Refuse a missing required parameter that has no `default`.
4. **Build the body.** Put each value under its name in `request.fields`. If that is a list (`se_date`), send the value under each name. Send dates as `YYYY-MM-DDT00:00:00+03:00`. Send array items as strings. Then add `fixed_params` and `body_extras`. Leave out optional parameters that were not given.
5. **Send it** to `{base_url}/{call_path}` with the `TGT` and `Content-Type` headers.
6. **Take the records out.** `response.records` is the key of the list, usually `items`. An empty string means the body itself is the list. `null` means the body is one object: return it as it is. HTTP 204 means there is no data yet and has no body: return an empty result. Fields can be null or missing.
7. **Split long ranges** by `date_range.max`. Both days are included, so start the next request on the day after the last one's end date.
8. **Handle errors.** On 401 for a data call, log in again once and repeat the request. On 429, wait for the next minute. The 429 answer is not JSON.

!!! warning "Never show the login service's answer"
    An error answer of EPİAŞ's test login repeated the password in clear. Report the status code only, and keep the body out of messages and logs.

## Test your client

For each entry of `requests` in the conformance file, build the request for `key` with `params` and compare the method, URL and JSON body. For each entry of `responses`, take the records out of `response` and compare them with `records`. Compare parsed JSON, not text. The file also has the requests of discontinued calls, so refuse those when sending, not when building the request, as in the client below.

When all of them match, try a few live calls with your own credentials, for example `mcp`, `rt-gen` and `province-list` (its body is a list). Also check that `idm-qty` with `org_id` is refused.

## A minimal client

JavaScript, without dependencies:

```javascript
import { readFileSync } from "node:fs";

const schema = JSON.parse(readFileSync("eptr2_api_schema.json", "utf8"));
const { api, parameters, endpoints, aliases } = schema;

function format(name, value) {
  const { type } = parameters[name];
  if (type === "date") return `${value}T00:00:00+03:00`;
  if (type === "array") return value.map(String);
  return value;
}

export function build(name, params = {}) {
  const key = aliases[name] ?? name;
  const call = endpoints[key];
  if (!call) throw new Error(`unknown call '${name}'`);
  const { fields, fixed_params = {}, body_extras = {} } = call.request;
  for (const p of Object.keys(params)) if (!(p in fields)) throw new Error(`'${key}' does not accept '${p}'`);

  const body = { ...body_extras };
  for (const { field, value } of Object.values(fixed_params)) body[field] = value;
  for (const [p, field] of Object.entries(fields)) {
    let value = params[p];
    if (value == null) {
      if (!call.required_params.includes(p)) continue;
      value = parameters[p].default;
      if (value === undefined) throw new Error(`'${key}' needs '${p}'`);
    }
    for (const f of [field].flat()) body[f] = format(p, value);
  }
  return { key, method: call.call_method, url: `${api.base_url}/${call.call_path}`, body };
}

export function refusal(name, params = {}) {
  const gone = endpoints[aliases[name] ?? name]?.discontinued;
  if (!gone) return null;
  const applies = !gone.when_params || gone.when_params.some((p) => params[p] != null);
  return applies ? gone.notice : null;
}

export function records(key, response) {
  const where = endpoints[key].response.records;
  if (where === null) return null;
  return where === "" ? response : response[where];
}

export async function login(username, password) {
  const res = await fetch(api.auth.url, {
    method: "POST",
    headers: { Accept: "text/plain" },
    body: new URLSearchParams({ username, password }),
  });
  if (!res.ok) throw new Error(`login failed with status ${res.status}`);
  return res.text();
}

export async function call(tgt, name, params) {
  const { key, method, url, body } = build(name, params);
  const notice = refusal(name, params);
  if (notice) throw new Error(notice); // EPİAŞ would answer 404, or with unfiltered data
  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json", TGT: tgt },
    body: method === "GET" ? undefined : JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${key} failed with status ${res.status}`);
  if (res.status === 204) return []; // no data yet, no body
  const answer = await res.json();
  return records(key, answer) ?? answer; // a single object is returned as it is
}
```

It leaves out ticket reuse, range splitting and retries.

## Keep it up to date

Take both files again when eptr2 releases a new version, and rerun the checks. The schema carries `eptr2_version` and `schema_format_version`. New 2.x formats have only added keys so far, so ignore keys you do not know.

The Dâhilî Bilgi Platformu has its own schema, [`epdbp_api_schema.json`](https://raw.githubusercontent.com/Tideseed/eptr2/main/src/epdbp/assets/epdbp_api_schema.json); see [its guide](../user-guide/dbp.md).
