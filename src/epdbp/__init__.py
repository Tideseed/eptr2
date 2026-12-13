"""epdbp: EPİAŞ Dâhilî Bilgi Platformu (inside information platform) notices. Experimental.

Shipped with eptr2 and logs in with the same EPİAŞ Transparency Platform credentials.
Until EPİAŞ opens the production service on 2027-01-01, use ``EPDBP(is_test=True)``.
"""

from epdbp.client import EPDBP
from epdbp.spec import API, CALLS, PARAMS

__all__ = ["EPDBP", "API", "CALLS", "PARAMS"]
