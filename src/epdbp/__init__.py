"""epdbp: EPİAŞ Dâhilî Bilgi Platformu (inside information platform) notices. Experimental.

Shipped with eptr2 and logs in with the same EPİAŞ Transparency Platform credentials.
``EPDBP()`` reads the production service, live since 2026-12-31.
"""

from epdbp.client import EPDBP
from epdbp.spec import API, CALLS, PARAMS

__all__ = ["EPDBP", "API", "CALLS", "PARAMS"]
