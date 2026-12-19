# epdbp

Client for EPİAŞ's **Dâhilî Bilgi Platformu** (DBP), where outage, maintenance and other inside-information
notices of the Turkish electricity and natural gas markets are published from 2027-01-01.

The `epdbp` package ships inside [eptr2](https://pypi.org/project/eptr2/). This distribution is its install
name: it has no code of its own and installs eptr2.

eptr2 powers many energy professionals' infrastructure, including [Robokami P1](https://p1.robokami.com).

```bash
pip install "epdbp[dataframe]"   # same as: pip install "eptr2[dataframe]"
pip install epdbp                # without pandas
```

```python
from epdbp import EPDBP

dbp = EPDBP(is_test=True)   # DBP test environment until 2027-01-01
dbp.messages("2026-12-01", "2026-12-31", event_types=[1], unavailability_types=[2])
```

epdbp is experimental. It logs in with the EPİAŞ Transparency Platform credentials (`EPTR_USERNAME` and
`EPTR_PASSWORD`). Guide: <https://tideseed.github.io/eptr2/latest/user-guide/dbp/>. Source and issues:
<https://github.com/Tideseed/eptr2>.

## Maintainers

This folder is not part of the eptr2 build. To publish the alias after an eptr2 release:

1. Set `version` and the two `eptr2>=` requirements in `pyproject.toml` to the eptr2 release (for example
   1.4.3). A development alias (for example 1.4.3.dev1 requiring `eptr2>=1.4.3.dev1`) installs only with
   `pip install --pre`; a final alias requiring `>=1.4.3` does not match `1.4.3.devN`, so publish it after
   the final eptr2 release.
2. Build and upload from this folder with the account that owns eptr2:

   ```bash
   uv build --out-dir dist
   uv publish dist/*
   ```

A new alias release is only needed when its requirement must move (for example a new minimum eptr2 version
for epdbp); otherwise `pip install -U epdbp` already picks up newer eptr2 releases.
