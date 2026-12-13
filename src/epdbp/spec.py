"""The Dâhilî Bilgi Platformu read service (``iip-service``) as data.

The client (:class:`epdbp.EPDBP`) builds its requests from this module, and
:func:`epdbp.schema.build_schema` exports it, so clients in other languages can
send the same requests.

- :data:`API`: hosts, login, headers and request rules
- :data:`PARAMS`: every parameter with its DBP field name, type and allowed values
- :data:`CALLS`: every call with its path, method, parameters, where its records
  are in the response, paging and the dates sent as the end of the day

Experimental: checked on EPİAŞ's test environment. The production service opens
on 2027-01-01 and its address is not confirmed yet.
"""

from __future__ import annotations

## Dates are sent in the market time zone; end_date of a call in CALLS[...]["end_of_day"]
## as the last second of that day
DATE_FORMAT = "YYYY-MM-DDT00:00:00+03:00"
END_OF_DAY_FORMAT = "YYYY-MM-DDT23:59:59+03:00"

API = {
    "name": "Dâhilî Bilgi Platformu (DBP, inside information platform), read service",
    "status": (
        "experimental: checked on the test environment only; EPİAŞ opens the production service on "
        "2027-01-01. Use the test environment (epdbp: EPDBP(is_test=True)) until then"
    ),
    "base_url": "https://dahilibilgi.epias.com.tr",
    "base_url_note": (
        "unverified: the DBP technical document names iip.epias.com.tr and links its swagger.json under "
        "dahilibilgi.epias.com.tr; neither answered before go-live (epdbp: override the host with "
        "root_phrase; a service root other than iip-service/ needs an epdbp release)"
    ),
    "test_base_url": "https://dahilibilgi-prp.epias.com.tr",
    "url": "{base_url}/{path}",
    "docs": "https://dahilibilgi-prp.epias.com.tr/iip-service/technical/tr/index.html",
    "auth": {
        "url": "https://giris.epias.com.tr/cas/v1/tickets",
        "test_url": "https://giris-prp.epias.com.tr/cas/v1/tickets",
        "method": "POST",
        "content_type": "application/x-www-form-urlencoded",
        "accept": "text/plain",
        "form_fields": {"username": "registration e-mail", "password": "password"},
        "response": "the ticket granting ticket (TGT) as plain text",
        "note": (
            "the EPİAŞ Transparency Platform login. The test service accepts a ticket from test_url and "
            "rejects a production one; whether the production service accepts a ticket from url is "
            "unverified. Publishing notices (EKYS users) is not part of epdbp"
        ),
    },
    "post_headers": {"Content-Type": "application/json", "TGT": "<ticket granting ticket>"},
    "get_headers": {"TGT": "<ticket granting ticket>"},
    "get_body": (
        "send no body and no Content-Type: EPİAŞ's firewall answers a GET with Content-Type "
        "application/json with an HTML page (HTTP 200) instead of the data"
    ),
    "omitted_optional": "an optional parameter that is not given (or None) is not sent",
    "missing_required": "a required parameter that is not given is sent with its `default`",
    "success_status": [200, 201],
    "response": "a JSON object; a call's records are at its `records` path, e.g. body.content.items",
    "date_window": (
        "a notice is returned when its period [startTime, endTime] overlaps [startDate, endDate]"
    ),
    "parameter_types": {
        "date": f"a day, sent as {DATE_FORMAT} ({END_OF_DAY_FORMAT} when the call lists it in end_of_day)",
        "integer": "a JSON number",
        "array": "a JSON array of `items` (strings or integers); the DBP accepts ids as numbers or strings",
    },
}

PARAMS: dict[str, dict] = {
    "start_date": {"label": "startDate", "type": "date"},
    "end_date": {"label": "endDate", "type": "date"},
    "org_ids": {
        "label": "organizationId",
        "type": "array",
        "items": "integer",
        "max_items": 1000,
        "note": "organization ids; the same numbers as the Transparency Platform's (org-list)",
    },
    "event_status": {
        "label": "eventStatus",
        "type": "integer",
        "enum": [1, 2, 3],
        "note": "1 active, 2 completed, 3 cancelled",
    },
    "event_types": {
        "label": "typeOfEvent",
        "type": "array",
        "items": "integer",
        "max_items": 1000,
        "note": (
            "1 electric production, 2 electric transmission, 3 electric consumption, 4 electric storage, "
            "5 electric distribution, 6 electric other, 7 gas production, 8 gas transmission, "
            "9 gas consumption, 10 gas storage, 11 gas other, 12 environmental other, 13 gas import/export "
            "(event-types lists them)"
        ),
    },
    "unavailability_types": {
        "label": "typeOfUnavailability",
        "type": "array",
        "items": "integer",
        "max_items": 1000,
        "note": "1 planned, 2 unplanned",
    },
    "fuel_types": {
        "label": "typeOfFuel",
        "type": "array",
        "items": "integer",
        "max_items": 1000,
        "note": "fuel type ids as in a notice's typeOfFuel (e.g. 1 natural gas, 6 wind)",
    },
    "market_type": {
        "label": "marketTypeId",
        "type": "integer",
        "enum": [1, 2, 3],
        "default": 1,
        "note": "1 electricity, 2 natural gas, 3 environmental (required by the DBP)",
    },
}

CALLS: dict[str, dict] = {
    "messages": {
        "path": "iip-service/v1/message/list",
        "method": "POST",
        "required": ["start_date", "end_date"],
        "optional": ["org_ids", "event_status", "event_types", "unavailability_types", "fuel_types"],
        "end_of_day": ["end_date"],
        "paging": {
            "field": "page",
            "value": {"number": "<page number, from 1>", "size": 100},
            "max_size": 100,
            "total": ["body", "content", "page", "total"],
            "note": "the page field is required; request pages 1, 2, ... until `total` records",
        },
        "records": ["body", "content", "items"],
        "timeline": {
            "field": "messageTimelineDtoList",
            "note": "capacities are per period in this list (availableCapacity, unavailableCapacity, startTime, "
            "endTime); the notice's own capacity fields are empty",
        },
        "title": {"tr": "Bildirim Listeleme", "en": "Notices"},
        "desc": {
            "tr": "Dönemi tarih aralığıyla kesişen bildirimler (arıza, bakım ve diğer dâhilî bilgiler), tüm sayfalar.",
            "en": "Notices (faults, maintenance and other inside information) whose period overlaps the date range, all pages.",
        },
    },
    "latest-messages": {
        "path": "iip-service/v1/message/info",
        "method": "POST",
        "required": ["market_type"],
        "optional": [],
        "records": ["body", "content"],
        "timeline": {
            "field": "messageTimelineDtoList",
            "note": "capacities are per period in this list (availableCapacity, unavailableCapacity, startTime, "
            "endTime); the notice's own capacity fields are empty",
        },
        "title": {"tr": "Anasayfa Bildirimleri", "en": "Latest Notices"},
        "desc": {
            "tr": "DBP anasayfasındaki bildirimler, piyasa türüne göre.",
            "en": "Notices on the DBP home page, by market type.",
        },
    },
    "org-list": {
        "path": "iip-service/v1/organization/list",
        "method": "GET",
        "required": [],
        "optional": [],
        "records": ["body", "content", "items"],
        "title": {"tr": "Organizasyon Listesi", "en": "Organization List"},
        "desc": {
            "tr": "DBP organizasyonları (id, EIC, durum); id'ler Şeffaflık Platformu'ndakilerle aynı.",
            "en": "DBP organizations (id, EIC, status); the ids are the Transparency Platform's.",
        },
    },
    "event-types": {
        "path": "iip-service/v1/user/type-of-events-by-markets",
        "method": "GET",
        "required": [],
        "optional": [],
        "records": ["body", "content"],
        "title": {"tr": "Olay Türleri", "en": "Event Types"},
        "desc": {
            "tr": "Piyasa türlerine göre olay türleri (event_types değerleri).",
            "en": "Event types by market type (the values of event_types).",
        },
    },
}


def dig(d, path: list[str]):
    """The value at a path of keys, or None."""
    for k in path:
        d = d.get(k) if isinstance(d, dict) else None
    return d
