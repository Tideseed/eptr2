"""Auto-generated convenience wrappers. See scripts/generate_call_wrappers.py."""
from __future__ import annotations

from eptr2.main import EPTR2

__all__ = [
    "get_aoptf",
    "get_bpm_orders",
    "get_bpm_orders_w_avg",
    "get_daily_prices",
    "get_daily_prices_avg",
    "get_daily_prices_minmax",
    "get_daily_prices_minmax_monthly",
    "get_daily_prices_minmax_yearly",
    "get_daily_report",
    "get_electricity_market_quantity",
    "get_eligible_meter_count",
    "get_eligible_meter_count_growth",
    "get_idm_contract_list",
    "get_idm_order_history",
    "get_idm_summary",
    "get_market_volume_monthly",
    "get_mcp_avg_daily",
    "get_mcp_avg_monthly",
    "get_mcp_avg_periods",
    "get_mcp_avg_weekly",
    "get_mcp_smp_avg_daily",
    "get_mcp_smp_avg_monthly",
    "get_mcp_smp_avg_monthly_bands",
    "get_mcp_smp_avg_range",
    "get_mcp_smp_imb",
    "get_ren_unit_cost_mcp",
    "get_ren_unit_cost_v1",
    "get_smp_avg_daily",
    "get_smp_avg_monthly",
    "get_smp_avg_periods",
    "get_smp_avg_weekly",
    "get_wap_avg_daily",
    "get_wap_avg_monthly",
    "get_wap_avg_periods",
    "get_wap_avg_weekly",
]

def get_aoptf(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Weighted Average MCP (AOPTF) and YEKDEM Unit Cost / AOPTF ve YEKDEM Birim Maliyeti

    Category: Elektrik Piyasası Raporları

    EN (Weighted Average MCP (AOPTF) and YEKDEM Unit Cost):
        Monthly weighted average MCP (AOPTF) and the YEKDEM unit cost as first published (TL/MWh); the cost is empty until it is published. At most 3 years per request.

    TR (AOPTF ve YEKDEM Birim Maliyeti):
        Aylık ağırlıklı ortalama PTF (AOPTF) ve ilk yayımlanan YEKDEM birim maliyeti (TL/MWh); maliyet yayımlanana kadar boştur. Tek istekte en çok 3 yıl.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("aoptf", start_date=start_date, end_date=end_date, **kwargs)


def get_bpm_orders(date: str, eptr: EPTR2 | None = None, **kwargs):
    """BPM Instructions / DGP Talimatları

    Category: Elektrik Piyasası Raporları

    EN (BPM Instructions):
        (No description)

    TR (DGP Talimatları):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/bpm-instructions
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bpm-orders", date=date, **kwargs)


def get_bpm_orders_w_avg(date: str, eptr: EPTR2 | None = None, **kwargs):
    """BPM Instructions (Weighted Average) / DGP Talimatları (Ağırlıklı Ortalama)

    Category: Elektrik Piyasası Raporları

    EN (BPM Instructions (Weighted Average)):
        (No description)

    TR (DGP Talimatları (Ağırlıklı Ortalama)):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/bpm-instructions-weighted-average
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("bpm-orders-w-avg", date=date, **kwargs)


def get_daily_prices(date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Prices / Günlük Fiyatlar

    Category: Elektrik Piyasası Raporları

    EN (Daily Prices):
        Hourly MCP, SMP and system direction of one day, with the MCP and SMP of one month earlier (TL/MWh).

    TR (Günlük Fiyatlar):
        Bir günün saatlik PTF, SMF ve sistem yönü ile bir ay önceki PTF ve SMF değerleri (TL/MWh).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-prices", date=date, **kwargs)


def get_daily_prices_avg(date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Prices: Averages / Günlük Fiyatlar Ortalama

    Category: Elektrik Piyasası Raporları

    EN (Daily Prices: Averages):
        Simple and weighted average MCP and SMP of one day for the whole day, day (06-17), peak (17-22) and night (22-06) hours (TL/MWh).

    TR (Günlük Fiyatlar Ortalama):
        Bir günün tüm gün, gündüz (06-17), puant (17-22) ve gece (22-06) PTF ve SMF ortalamaları, aritmetik ve ağırlıklı (TL/MWh).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-prices-avg", date=date, **kwargs)


def get_daily_prices_minmax(date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Prices: Minimum and Maximum / Günlük Fiyatlar En Düşük ve En Yüksek

    Category: Elektrik Piyasası Raporları

    EN (Daily Prices: Minimum and Maximum):
        Lowest and highest MCP and SMP of one day with their hours (TL/MWh).

    TR (Günlük Fiyatlar En Düşük ve En Yüksek):
        Bir günün en düşük ve en yüksek PTF ve SMF değerleri ile saatleri (TL/MWh).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-prices-minmax", date=date, **kwargs)


def get_daily_prices_minmax_monthly(date: str, eptr: EPTR2 | None = None, **kwargs):
    """Minimum and Maximum Prices of the Month / Aylık En Düşük ve En Yüksek Fiyatlar

    Category: Elektrik Piyasası Raporları

    EN (Minimum and Maximum Prices of the Month):
        Lowest and highest MCP and SMP of the month of the given day, with the day (DD/MM/YYYY) and the hours (TL/MWh).

    TR (Aylık En Düşük ve En Yüksek Fiyatlar):
        Verilen günün ayındaki en düşük ve en yüksek PTF ve SMF değerleri, günü (GG/AA/YYYY) ve saatleri (TL/MWh).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-prices-minmax-monthly", date=date, **kwargs)


def get_daily_prices_minmax_yearly(date: str, eptr: EPTR2 | None = None, **kwargs):
    """Minimum and Maximum Prices of the Year / Yıllık En Düşük ve En Yüksek Fiyatlar

    Category: Elektrik Piyasası Raporları

    EN (Minimum and Maximum Prices of the Year):
        Lowest and highest MCP and SMP of the year of the given day, with the day (DD/MM/YYYY) and the hours (TL/MWh).

    TR (Yıllık En Düşük ve En Yüksek Fiyatlar):
        Verilen günün yılındaki en düşük ve en yüksek PTF ve SMF değerleri, günü (GG/AA/YYYY) ve saatleri (TL/MWh).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-prices-minmax-yearly", date=date, **kwargs)


def get_daily_report(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Report / Günlük Rapor

    Category: Elektrik Piyasası Raporları

    EN (Daily Report):
        Hourly summary: load plan, bilateral contracts, MCP, SMP, KGÜP, matched DAM purchases and sales (sam, ssm), and YAL (up) and YAT (down) instructions (codes 0, 1, 2 and not delivered).

    TR (Günlük Rapor):
        Saatlik özet: yük tahmin planı, ikili anlaşma, PTF, SMF, KGÜP, GÖP eşleşen alış ve satış miktarı (sam, ssm), YAL ve YAT talimatları (kod 0, 1, 2 ve teslim edilmeyen).

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("daily-report", start_date=start_date, end_date=end_date, **kwargs)


def get_electricity_market_quantity(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Electricity Market Volume Physically / Elektrik Piyasa Hacimleri Fiziksel

    Category: Elektrik Piyasası Raporları

    EN (Electricity Market Volume Physically):
        (No description)

    TR (Elektrik Piyasa Hacimleri Fiziksel):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/electricity-market-volume-physically
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("electricity-market-quantity", start_date=start_date, end_date=end_date, **kwargs)


def get_eligible_meter_count(eptr: EPTR2 | None = None, **kwargs):
    """Eligible Consumer Meter Count / Serbest Tüketici Sayaç Adedi

    Category: Elektrik Piyasası Raporları

    EN (Eligible Consumer Meter Count):
        Monthly number of eligible consumer meters since January 2021, with the share of eligible consumers in withdrawal (%). No parameters.

    TR (Serbest Tüketici Sayaç Adedi):
        Ocak 2021'den itibaren aylık serbest tüketici sayaç adedi ve serbest tüketicilerin çekiş payı (%). Parametre almaz.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("eligible-meter-count", **kwargs)


def get_eligible_meter_count_growth(eptr: EPTR2 | None = None, **kwargs):
    """Eligible Consumer Meter Count and Growth / Serbest Tüketici Sayaç Adedi ve Artış Oranı

    Category: Elektrik Piyasası Raporları

    EN (Eligible Consumer Meter Count and Growth):
        Monthly meter count since December 2009 with its growth rate over the previous month (%). No parameters.

    TR (Serbest Tüketici Sayaç Adedi ve Artış Oranı):
        Aralık 2009'dan itibaren aylık sayaç adedi ve önceki aya göre artış oranı (%). Parametre almaz.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("eligible-meter-count-growth", **kwargs)


def get_idm_contract_list(se_date: str, eptr: EPTR2 | None = None, **kwargs):
    """IDM Contract List / GİP Kontrat Listesi

    Category: Elektrik Piyasası Raporları

    EN (IDM Contract List):
        (No description)

    TR (GİP Kontrat Listesi):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/idm-order-list
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("idm-contract-list", se_date=se_date, **kwargs)


def get_idm_order_history(se_date: str, idm_contract_id: str | int, eptr: EPTR2 | None = None, **kwargs):
    """IDM Order List / GİP Teklif Listesi

    Category: Elektrik Piyasası Raporları

    EN (IDM Order List):
        It is the data set that shows the list of bids/offer in the Intraday Market.

    TR (GİP Teklif Listesi):
        Gün İçi Piyasasına verilerin Tekliflerin listesini gösteren veri setidir

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/idm-order-list
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("idm-order-history", se_date=se_date, idm_contract_id=idm_contract_id, **kwargs)


def get_idm_summary(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """IDM Contract Summary / GİP Kontrat Özeti

    Category: Elektrik Piyasası Raporları

    EN (IDM Contract Summary):
        (No description)

    TR (GİP Kontrat Özeti):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/idm-contract-summary
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("idm-summary", start_date=start_date, end_date=end_date, **kwargs)


def get_market_volume_monthly(eptr: EPTR2 | None = None, **kwargs):
    """Monthly Market Volumes / Dönemlik Piyasa Hacimleri

    Category: Elektrik Piyasası Raporları

    EN (Monthly Market Volumes):
        Monthly bilateral contracts (total, public, private), UEVM and UEÇM (MWh), zero balance adjustment (TL) and the shares of the markets (%) since January 2021. No parameters.

    TR (Dönemlik Piyasa Hacimleri):
        Ocak 2021'den itibaren aylık ikili anlaşma (toplam, kamu, özel), UEVM ve UEÇM (MWh), sıfır bakiye düzeltme tutarı (TL) ve piyasaların payları (%). Parametre almaz.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("market-volume-monthly", **kwargs)


def get_mcp_avg_daily(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Average MCP (PTF) / Günlük Ortalama PTF

    Category: Elektrik Piyasası Raporları

    EN (Daily Average MCP (PTF)):
        Daily simple average of the MCP (PTF) (TL/MWh). At most 1 month per request.

    TR (Günlük Ortalama PTF):
        PTF günlük aritmetik ortalaması (TL/MWh). Tek istekte en çok 1 ay.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-avg-daily", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_avg_monthly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Monthly Average MCP (PTF) / Aylık Ortalama PTF

    Category: Elektrik Piyasası Raporları

    EN (Monthly Average MCP (PTF)):
        Monthly simple average of the MCP (PTF) (TL/MWh). At most 3 months per request. Returns every calendar year the range touches in full.

    TR (Aylık Ortalama PTF):
        PTF aylık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay. Aralığın değdiği takvim yıllarının tamamı döner.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-avg-monthly", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_avg_periods(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Quarterly, Half-Year and Yearly Average MCP (PTF) / Çeyrek, Yarıyıl ve Yıl Ortalama PTF

    Category: Elektrik Piyasası Raporları

    EN (Quarterly, Half-Year and Yearly Average MCP (PTF)):
        Quarterly, half-year and yearly simple averages of the MCP (PTF) (TL/MWh); periodType names the period. Use the quarterly rows only: EPİAŞ's half-year and year rows repeat the value of their first quarter. At most 3 years per request. Returns every calendar year the range touches in full.

    TR (Çeyrek, Yarıyıl ve Yıl Ortalama PTF):
        PTF çeyrek, yarıyıl ve yıl aritmetik ortalamaları (TL/MWh); periodType alanı dönemi belirtir. Yalnızca çeyrek satırlarını kullanın: EPİAŞ'ın yarıyıl ve yıl satırları ilk çeyreklerinin değerini tekrarlar. Tek istekte en çok 3 yıl. Aralığın değdiği takvim yıllarının tamamı döner.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-avg-periods", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_avg_weekly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Weekly Average MCP (PTF) / Haftalık Ortalama PTF

    Category: Elektrik Piyasası Raporları

    EN (Weekly Average MCP (PTF)):
        Weekly simple average of the MCP (PTF) (TL/MWh). At most 3 months per request. Returns the weeks of every month the range touches.

    TR (Haftalık Ortalama PTF):
        PTF haftalık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay. Aralığın değdiği ayların haftaları döner.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-avg-weekly", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_smp_avg_daily(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Averages of MCP and SMP / PTF ve SMF Günlük Ortalamaları

    Category: Elektrik Piyasası Raporları

    EN (Daily Averages of MCP and SMP):
        Average MCP and SMP per day (TL/MWh): weighted (ptfOrtalama, smfOrtalama) and simple (ptfAritmetikOrtalama, smfAritmetikOrtalama).

    TR (PTF ve SMF Günlük Ortalamaları):
        Gün bazında PTF ve SMF ortalamaları (TL/MWh): ağırlıklı (ptfOrtalama, smfOrtalama) ve aritmetik.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-smp-avg-daily", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_smp_avg_monthly(eptr: EPTR2 | None = None, **kwargs):
    """Monthly Averages of MCP and SMP / PTF ve SMF Aylık Ortalamaları

    Category: Elektrik Piyasası Raporları

    EN (Monthly Averages of MCP and SMP):
        Monthly average MCP and SMP since January 2021 (TL/MWh): weighted (ptfOrtalama, smfOrtalama) and simple (ortPtf, ortSmf). No parameters.

    TR (PTF ve SMF Aylık Ortalamaları):
        Ocak 2021'den bugüne aylık PTF ve SMF ortalamaları (TL/MWh): ağırlıklı (ptfOrtalama, smfOrtalama) ve aritmetik (ortPtf, ortSmf). Parametre almaz.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-smp-avg-monthly", **kwargs)


def get_mcp_smp_avg_monthly_bands(eptr: EPTR2 | None = None, **kwargs):
    """Monthly Day, Peak and Night Averages of MCP and SMP / PTF ve SMF Aylık 3 Zamanlı Ortalamaları

    Category: Elektrik Piyasası Raporları

    EN (Monthly Day, Peak and Night Averages of MCP and SMP):
        Monthly weighted average MCP and SMP of the day (gündüz, 06-17), peak (puant, 17-22) and night (gece, 22-06) hours since January 2021 (TL/MWh). No parameters.

    TR (PTF ve SMF Aylık 3 Zamanlı Ortalamaları):
        Ocak 2021'den bugüne aylık gündüz (06-17), puant (17-22) ve gece (22-06) ağırlıklı ortalama PTF ve SMF (TL/MWh). Parametre almaz.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-smp-avg-monthly-bands", **kwargs)


def get_mcp_smp_avg_range(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Average MCP and SMP of a Date Range / PTF ve SMF Aralık Ortalaması

    Category: Elektrik Piyasası Raporları

    EN (Average MCP and SMP of a Date Range):
        Simple average MCP and SMP of the whole date range (TL/MWh), one row. The field tarih is the time of the request.

    TR (PTF ve SMF Aralık Ortalaması):
        Verilen tarih aralığının tamamı için PTF ve SMF aritmetik ortalaması (TL/MWh), tek satır. tarih alanı isteğin zamanıdır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-smp-avg-range", start_date=start_date, end_date=end_date, **kwargs)


def get_mcp_smp_imb(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """MCP SMP and Imbalance Price Listing / PTF, SMF ve SDF Listeleme

    Category: Elektrik Piyasası Raporları

    EN (MCP SMP and Imbalance Price Listing):
        (No description)

    TR (PTF, SMF ve SDF Listeleme):
        (Açıklama Yok)

    Reference: https://seffaflik.epias.com.tr/electricity/electricity-market-reports/mcp-smp-and-imbalance-price-listing
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("mcp-smp-imb", start_date=start_date, end_date=end_date, **kwargs)


def get_ren_unit_cost_mcp(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """MCP Used for the YEKDEM Unit Cost / YEKDEM Birim Maliyeti PTF

    Category: YEKDEM

    EN (MCP Used for the YEKDEM Unit Cost):
        Monthly MCP published with the YEKDEM unit cost (TL/MWh): the ptf of ren-unit-cost, available before the unit cost is. It is not the AOPTF.

    TR (YEKDEM Birim Maliyeti PTF):
        YEKDEM birim maliyeti ile yayımlanan aylık PTF (TL/MWh); ren-unit-cost çağrısındaki ptf değeridir, birim maliyet yayımlanmadan önce de gelir. AOPTF değildir.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("ren-unit-cost-mcp", start_date=start_date, end_date=end_date, **kwargs)


def get_ren_unit_cost_v1(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """YEKDEM Unit Cost (First Version) / YEKDEM Birim Maliyeti (İlk Versiyon)

    Category: YEKDEM

    EN (YEKDEM Unit Cost (First Version)):
        YEKDEM unit cost of each month as first published (TL/MWh). Later versions are in ren-unit-cost.

    TR (YEKDEM Birim Maliyeti (İlk Versiyon)):
        Her ayın ilk yayımlanan YEKDEM birim maliyeti (TL/MWh). Sonraki versiyonlar ren-unit-cost çağrısındadır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("ren-unit-cost-v1", start_date=start_date, end_date=end_date, **kwargs)


def get_smp_avg_daily(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Average SMP (SMF) / Günlük Ortalama SMF

    Category: Elektrik Piyasası Raporları

    EN (Daily Average SMP (SMF)):
        Daily simple average of the SMP (SMF) (TL/MWh). At most 1 month per request. Returns only the months whose 1st day is inside the range, in full; any other range is empty. EPİAŞ names the SMP field averageMcp.

    TR (Günlük Ortalama SMF):
        SMF günlük aritmetik ortalaması (TL/MWh). Tek istekte en çok 1 ay. Yalnızca 1. günü aralıkta olan aylar (tamamı) döner; diğer aralıklarda sonuç boştur. SMF değeri averageMcp alanındadır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("smp-avg-daily", start_date=start_date, end_date=end_date, **kwargs)


def get_smp_avg_monthly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Monthly Average SMP (SMF) / Aylık Ortalama SMF

    Category: Elektrik Piyasası Raporları

    EN (Monthly Average SMP (SMF)):
        Monthly simple average of the SMP (SMF) (TL/MWh). At most 3 months per request. Returns only the years whose 1 January is inside the range; any other range is empty. EPİAŞ names the SMP field averageMcp.

    TR (Aylık Ortalama SMF):
        SMF aylık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay. Yalnızca 1 Ocak'ı aralıkta olan yıllar döner; diğer aralıklarda sonuç boştur. SMF değeri averageMcp alanındadır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("smp-avg-monthly", start_date=start_date, end_date=end_date, **kwargs)


def get_smp_avg_periods(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Quarterly, Half-Year and Yearly Average SMP (SMF) / Çeyrek, Yarıyıl ve Yıl Ortalama SMF

    Category: Elektrik Piyasası Raporları

    EN (Quarterly, Half-Year and Yearly Average SMP (SMF)):
        Quarterly, half-year and yearly simple averages of the SMP (SMF) (TL/MWh); periodType names the period. Use the quarterly rows only: EPİAŞ's half-year and year rows repeat the value of their first quarter. At most 3 years per request. Returns only the years whose 1 January is inside the range; any other range is empty. EPİAŞ names the SMP field averageMcp.

    TR (Çeyrek, Yarıyıl ve Yıl Ortalama SMF):
        SMF çeyrek, yarıyıl ve yıl aritmetik ortalamaları (TL/MWh); periodType alanı dönemi belirtir. Yalnızca çeyrek satırlarını kullanın: EPİAŞ'ın yarıyıl ve yıl satırları ilk çeyreklerinin değerini tekrarlar. Tek istekte en çok 3 yıl. Yalnızca 1 Ocak'ı aralıkta olan yıllar döner; diğer aralıklarda sonuç boştur. SMF değeri averageMcp alanındadır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("smp-avg-periods", start_date=start_date, end_date=end_date, **kwargs)


def get_smp_avg_weekly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Weekly Average SMP (SMF) / Haftalık Ortalama SMF

    Category: Elektrik Piyasası Raporları

    EN (Weekly Average SMP (SMF)):
        Weekly simple average of the SMP (SMF) (TL/MWh). At most 3 months per request. Returns the weeks of every month the range touches. EPİAŞ names the SMP field averageMcp.

    TR (Haftalık Ortalama SMF):
        SMF haftalık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay. Aralığın değdiği ayların haftaları döner. SMF değeri averageMcp alanındadır.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("smp-avg-weekly", start_date=start_date, end_date=end_date, **kwargs)


def get_wap_avg_daily(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Daily Average Intraday WAP (GİP AOF) / Günlük Ortalama GİP AOF

    Category: Elektrik Piyasası Raporları

    EN (Daily Average Intraday WAP (GİP AOF)):
        Daily simple average of the Intraday WAP (GİP AOF) (TL/MWh). At most 1 month per request. Returns every month the range touches in full.

    TR (Günlük Ortalama GİP AOF):
        GİP AOF günlük aritmetik ortalaması (TL/MWh). Tek istekte en çok 1 ay. Aralığın değdiği ayların tamamı döner.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("wap-avg-daily", start_date=start_date, end_date=end_date, **kwargs)


def get_wap_avg_monthly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Monthly Average Intraday WAP (GİP AOF) / Aylık Ortalama GİP AOF

    Category: Elektrik Piyasası Raporları

    EN (Monthly Average Intraday WAP (GİP AOF)):
        Monthly simple average of the Intraday WAP (GİP AOF) (TL/MWh). At most 3 months per request.

    TR (Aylık Ortalama GİP AOF):
        GİP AOF aylık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("wap-avg-monthly", start_date=start_date, end_date=end_date, **kwargs)


def get_wap_avg_periods(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Quarterly, Half-Year and Yearly Average Intraday WAP (GİP AOF) / Çeyrek, Yarıyıl ve Yıl Ortalama GİP AOF

    Category: Elektrik Piyasası Raporları

    EN (Quarterly, Half-Year and Yearly Average Intraday WAP (GİP AOF)):
        Quarterly, half-year and yearly simple averages of the Intraday WAP (GİP AOF) (TL/MWh); periodType names the period. Use the quarterly rows only: EPİAŞ's half-year and year rows repeat the value of their first quarter. At most 3 years per request.

    TR (Çeyrek, Yarıyıl ve Yıl Ortalama GİP AOF):
        GİP AOF çeyrek, yarıyıl ve yıl aritmetik ortalamaları (TL/MWh); periodType alanı dönemi belirtir. Yalnızca çeyrek satırlarını kullanın: EPİAŞ'ın yarıyıl ve yıl satırları ilk çeyreklerinin değerini tekrarlar. Tek istekte en çok 3 yıl.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("wap-avg-periods", start_date=start_date, end_date=end_date, **kwargs)


def get_wap_avg_weekly(start_date: str, end_date: str, eptr: EPTR2 | None = None, **kwargs):
    """Weekly Average Intraday WAP (GİP AOF) / Haftalık Ortalama GİP AOF

    Category: Elektrik Piyasası Raporları

    EN (Weekly Average Intraday WAP (GİP AOF)):
        Weekly simple average of the Intraday WAP (GİP AOF) (TL/MWh). At most 3 months per request. Returns the weeks of every month the range touches.

    TR (Haftalık Ortalama GİP AOF):
        GİP AOF haftalık aritmetik ortalaması (TL/MWh). Tek istekte en çok 3 ay. Aralığın değdiği ayların haftaları döner.

    Reference: https://seffaflik.epias.com.tr/reporting-service/technical/tr/index.html
    """
    if eptr is None:
        eptr = EPTR2()
    return eptr.call("wap-avg-weekly", start_date=start_date, end_date=end_date, **kwargs)

