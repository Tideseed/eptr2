# epdbp (experimental)

`epdbp` reads EPİAŞ's Dâhilî Bilgi Platformu (DBP), where outage, maintenance and other inside-information notices
are published from 2027-01-01. It ships with eptr2 and logs in through eptr2's client. See the
[guide](../user-guide/dbp.md) for usage, filters and the test-environment notes.

```python
from epdbp import EPDBP

dbp = EPDBP(is_test=True)
dbp.messages("2026-12-01", "2026-12-31", event_types=[1])
```

## Class Reference

::: epdbp.client.EPDBP
    options:
      members:
        - __init__
        - messages
        - latest_messages
        - org_list
        - event_types
        - call
        - url
      show_root_heading: true
      show_source: true
      heading_level: 3

## Request Description

`epdbp.spec` holds the data the client builds its requests from: `API` (hosts, login, headers, date formats),
`PARAMS` (DBP field name, type, enum per parameter) and `CALLS` (path, method, paging, where the records are).
`python -m epdbp.schema` writes the same data as JSON (`epdbp/assets/epdbp_api_schema.json`) for clients in
other languages.
