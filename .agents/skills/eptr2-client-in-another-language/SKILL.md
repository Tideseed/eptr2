---
name: eptr2-client-in-another-language
description: Build or check a client for the EPIAS Transparency Platform in a language other than Python (Rust, JavaScript, Go, R, Julia, Java, C#, ...) from eptr2's machine-readable schema and conformance file. Use when porting eptr2 or calling EPIAS directly without Python.
---

# Build an EPİAŞ client in another language

Work from two files that ship with eptr2; do not translate its Python code. No credentials are needed until the live check at the end.

```bash
eptr2 schema --stdout > eptr2_api_schema.json     # all calls: requests, responses, limits, quirks
eptr2 conformance > eptr2_conformance.json        # the exact request of every call, for tests
```

Without Python, download them:

- <https://raw.githubusercontent.com/Tideseed/eptr2/main/eptr2_api_schema.json>
- <https://raw.githubusercontent.com/Tideseed/eptr2/main/src/eptr2/assets/eptr2_conformance.json>

The schema is over 500 KB: load it in code and print single entries (`api`, `parameters`, `endpoints.mcp`) instead of reading it whole. This skill needs `schema_format_version` 2.2 or later.

If the user wants Rust, check the existing crate first: `eptr2` on crates.io, <https://github.com/Tideseed/eptr2-rs>.

## Rules

1. Login: POST the form fields `username` and `password` to `api.auth.url`; the answer is the ticket (TGT) as plain text. Reuse it for up to 1 h 45 min.
2. Never put the login service's answer in an error or log: it can repeat the password. Report the status code only.
3. Resolve `aliases`, then use `endpoints.<key>`.
4. Refuse parameters that are not in `request.fields`; dropping one silently widens the query. Refuse a missing required parameter unless `parameters.<name>.default` exists.
5. Body: each value under its name in `request.fields` (a list of names means send it under each), then `fixed_params` and `body_extras`. Dates as `YYYY-MM-DDT00:00:00+03:00`; array items as strings; optional parameters that were not given are left out.
6. Records: `response.records` is the key of the list; `""` means the body is the list; `null` means the body is a single object, to be returned as it is. HTTP 204 has no body: return an empty result. Fields may be null or missing.
7. Split ranges longer than `date_range.max`; both days are included, so continue on the day after the end date.
8. On 401 for a data call log in again once and repeat. On 429 (`api.rate_limit`) wait for the next minute; that answer is not JSON.
9. Refuse requests with a `discontinued` entry when `when_params` is null or one of its parameters is given, and show its `notice` (EPİAŞ ignores `org_id` in four calls and returns market totals; 28 calls are gone). Do this when sending, not when building: the conformance file has these requests too. Tell the caller about `quirks` and `publication_change`. In `idm-qty`, for example, the raw bid and ask names are swapped.

## Check

- Write a test over every entry of `requests` (method, URL and parsed JSON body) and `responses` (records). All must match before any live call.
- Then, with the user's own credentials and their agreement, try `mcp` and `rt-gen` for one day, and `province-list` (its body is a list).
- Report how many cases matched, and any call you could not check.

A short complete example and the details are in the guide: <https://github.com/Tideseed/eptr2/blob/main/docs/ai-integration/other-languages.md>.
