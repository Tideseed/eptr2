"""Auto-generated convenience wrappers. See scripts/generate_call_wrappers.py."""
from __future__ import annotations

from eptr2.main import EPTR2

__all__ = [
    "get_bi_euas",
    "get_bi_long",
    "get_bi_public_private",
    "get_bi_short",
]

def get_bi_euas(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Amount of Bilateral Contracts of EÜAŞ - Authorized Retailers / EÜAŞ - GTŞ İkili Anlaşmalar

    Category: İA

    EN (Amount of Bilateral Contracts of EÜAŞ - Authorized Retailers):
        It indicates the monthly totals of bilateral agreements realized between EÜAŞ and Authorized Retail Companies according to the regulated tariff.

    TR (EÜAŞ - GTŞ İkili Anlaşmalar):
        Düzenlemeye tabi tarife kapsamına göre EÜAŞ ile GTŞ’lerin arasında yapılan ikili anlaşmaların aylık toplamlarını göstermektedir.

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-markets/bilateral-contracts/amount-of-bilateral-contracts-of-euas-authorized-retailers

    Note:
        EPİAŞ removed 'bi-euas' from the Transparency Platform on 2027-01-01 (HTTP 404). Instead: bi-public-
        private (hourly, with EÜAŞ sales).
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bi-euas", start_date=start_date, end_date=end_date, **kwargs)


def get_bi_long(start_date: str, end_date: str, org_id: str | int | None = None, eptr: EPTR2 | None = None, **kwargs):
    """Bilateral Contracts Bid Quantity / İkili Anlaşma (İA) Alış Miktarı

    Category: İA

    EN (Bilateral Contracts Bid Quantity):
        It indicates the purchased power amount through bilateral power contracts.

    TR (İkili Anlaşma (İA) Alış Miktarı):
        İkili anlaşmalara ait alış miktarları verisidir

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-markets/bilateral-contracts/bilateral-contracts-bid-quantity

    Note:
        EPİAŞ no longer serves 'bi-long' with org_id (since 2027-01-01): it ignores org_id and returns the
        whole market's figures, also for past dates. Instead: without org_id it returns the market total.
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bi-long", start_date=start_date, end_date=end_date, org_id=org_id, **kwargs)


def get_bi_public_private(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Public and Private Bilateral Contract Quantities / Kamu-Özel İkili Anlaşma Miktarı Raporu

    Category: İA

    EN (Public and Private Bilateral Contract Quantities):
        Hourly bilateral contract quantities (MWh): total, private, EÜAŞ sales and other public.

    TR (Kamu-Özel İkili Anlaşma Miktarı Raporu):
        Saatlik ikili anlaşma miktarları (MWh): toplam, özel, EÜAŞ satış ve diğer kamu.

    Reference: https://seffaflik.epias.com.tr/electricity-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bi-public-private", start_date=start_date, end_date=end_date, **kwargs)


def get_bi_short(start_date: str, end_date: str, org_id: str | int | None = None, eptr: EPTR2 | None = None, **kwargs):
    """Bilateral Contracts Offer Quantity / İkili Anlaşma (İA) Satış Miktarı

    Category: İA

    EN (Bilateral Contracts Offer Quantity):
        It indicates the sold power amount through bilateral power contracts.

    TR (İkili Anlaşma (İA) Satış Miktarı):
        İkili anlaşmalara ait satış miktarları verisidir

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-markets/bilateral-contracts/bilateral-contracts-offer-quantity

    Note:
        EPİAŞ no longer serves 'bi-short' with org_id (since 2027-01-01): it ignores org_id and returns the
        whole market's figures, also for past dates. Instead: without org_id it returns the market total.
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bi-short", start_date=start_date, end_date=end_date, org_id=org_id, **kwargs)

