[![PyPI - Version](https://img.shields.io/pypi/v/eptr2)](https://pypi.org/project/eptr2/)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/eptr2)](https://pypi.org/project/eptr2/)
[![PyPI - Python Version](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Ftideseed%2Feptr2%2Fmain%2Fpyproject.toml)](https://pypi.org/project/eptr2/)
[![PyPI - License](https://img.shields.io/pypi/l/eptr2)](https://github.com/Tideseed/eptr2/blob/main/LICENSE)
[![Documentation](https://img.shields.io/badge/docs-tideseed.github.io%2Feptr2-blue)](https://tideseed.github.io/eptr2/)
[![AI agents](https://img.shields.io/badge/AI%20agents-MCP%20%7C%20CLI%20%7C%20Skills-8A2BE2)](https://tideseed.github.io/eptr2/latest/ai-integration/mcp-server/)

# eptr2

> [!IMPORTANT]
> **For per-organization data and 2027 imbalance costs, use the 1.5.0 development version until 1.5.0 is released:**
>
> ```bash
> pip install -U "eptr2[allextras]>=1.5.0.dev2"
> ```
>
> **Per-organization data:** since 2027-01-01 EPİAŞ ignores `org_id` in `dam-clearing`, `idm-qty`, `bi-long` and `bi-short` and answers with the whole market's figures, also for past dates. 1.4.5 and earlier return them as if they were the organization's; 1.5.0.dev2 raises an error instead.
>
> **Imbalance costs:** the 5 % ceiling surcharge applies from 2027-01-01 only when PTF (MCP) is at its ceiling. 1.4.5 also applies it when SMF (SMP) is at 6,000 TL/MWh, so negative imbalance prices it calculates for those hours are 5 % too high when PTF is below 7,500. Earlier versions do not know the 2027 price ceilings at all. · 🇹🇷 [Türkçe](#türkçe)

`eptr2` (**EP**IAS **Tr**ansparency **2**.0) is a Python client for the [EPIAS Transparency Platform v2.0](https://seffaflik.epias.com.tr/home) API, covering **246 services** of the Turkish electricity and natural gas markets — prices (PTF/SMF), consumption, generation, production plans, market operations and imbalance costs.

eptr2 powers many energy professionals' infrastructure, including [Robokami P1](https://p1.robokami.com).

It is an unofficial package by [Robokami](https://robokami.com) / [Tideseed](https://tideseed.com), Apache License 2.0.

📖 **Full documentation: <https://tideseed.github.io/eptr2/>** · 🇹🇷 **[Türkçe bölüm aşağıda](#türkçe)**

---

## Getting Started

**1. Get credentials.** [Register with the EPIAS Transparency Platform](https://kayit.epias.com.tr/epias-transparency-platform-registration-form). Your username is the registration e-mail. The platform has an English version too.

**2. Install.**

```bash
pip install "eptr2[allextras]"
```

`[allextras]` adds pandas (DataFrame output) and MCP server support. For a thin client with almost no dependencies, `pip install eptr2` also works. Everything works with `uv pip install` as well.

**3. Store your credentials** in a `.env` file next to your script:

```
EPTR_USERNAME=your.email@example.com
EPTR_PASSWORD=yourpassword
```

**4. Make your first call.**

```python
from eptr2 import EPTR2

eptr = EPTR2(use_dotenv=True, recycle_tgt=True)

# Market Clearing Price (MCP / PTF) for a single day
df = eptr.call("mcp", start_date="2026-07-01", end_date="2026-07-01")
print(df)
```

`recycle_tgt=True` caches the authentication ticket, so repeated runs do not log in again.

You can also pass credentials directly — handy for notebooks:

```python
eptr = EPTR2(username="your.email@example.com", password="yourpassword")
```

**5. Or skip Python entirely** and use the command line:

```bash
eptr2 call mcp --start-date 2026-07-01 --end-date 2026-07-01 --format csv
```

## Usage

### One call pattern for all 246 services

Every service is reached with the same `call` method and an endpoint key:

```python
eptr.call("mcp",         start_date="2026-07-01", end_date="2026-07-01")  # PTF
eptr.call("smp",         start_date="2026-07-01", end_date="2026-07-01")  # SMF
eptr.call("rt-cons",     start_date="2026-07-01", end_date="2026-07-01")  # Real-time consumption
eptr.call("rt-gen",      start_date="2026-07-01", end_date="2026-07-01")  # Generation by source
eptr.call("mcp-smp-imb", start_date="2026-07-01", end_date="2026-07-01")  # Imbalance prices
```

Turkish aliases work too: `ptf` → `mcp`, `smf` → `smp`.

### Finding the right service

You do **not** need credentials to explore the API:

```bash
eptr2 list                     # all 246 keys grouped by category
eptr2 search dengesizlik       # keyword search, Turkish or English
eptr2 describe mcp             # parameters, method, path, description
```

```python
from eptr2.agentic import search_calls, describe_call

describe_call("uevm")          # required/optional parameters and meaning
```

### Typed convenience wrappers

If you prefer autocomplete and type hints over string keys:

```python
from eptr2.calls import get_mcp, get_smp, get_rt_gen

df = get_mcp(start_date="2026-07-01", end_date="2026-07-01", eptr=eptr)
```

### Composite functions

Ready-made combinations of several calls, cleaned and merged:

```python
from eptr2.composite import (
    get_hourly_price_and_cost_data,        # MCP + SMP + WAP + imbalance/KUPST costs
    get_hourly_consumption_and_forecast_data,
    get_dabi_idm_data,                     # day-ahead + bilateral + intraday volumes (whole market)
    get_bpm_range,                         # balancing market (YAL/YAT) with SMP
    get_kgup_bulk_range,                   # bulk production PLANS (by UEVCB id)
    get_rt_gen_bulk_range,                 # bulk REALIZED generation (by powerplant id)
)

df = get_hourly_price_and_cost_data(
    start_date="2026-07-01", end_date="2026-07-31", eptr=eptr
)
```

Note the argument order: dates first, the client as the `eptr` keyword.

### Imbalance and KÜPST cost calculations

The main functions resolve every regulation parameter (floor/ceiling, V, B, margins, KÜPST tolerance and multiplier by plant category) from each hour, and fetch MCP, SMP and system direction from EPİAŞ unless you pass prices:

```python
from eptr2.util.costs import calculate_imbalance_prices, calculate_imbalance_costs

## Hourly prices, unit costs and all parameters used. Published imbalance prices are
## used where available (imb_price_source); offline, pass prices=... to calculate them
prices = calculate_imbalance_prices("2026-10-01", "2026-10-07", eptr=eptr)

## Costs of actual vs forecast; category in any convention ("wind", "Rüzgar", "GES", "BESS", ...)
costs = calculate_imbalance_costs(data=df, category="Rüzgar", eptr=eptr)  # df: date, actual, forecast
```

The single-hour helpers are pure functions — no API call, no credentials. The regulation period (pre-2026 / 2026) and the price floor/ceiling are derived from the contract code:

```python
from eptr2.util.costs import calculate_unit_price_and_costs_by_contract

calculate_unit_price_and_costs_by_contract(
    contract="PH26070101",          # PHYYMMDDhh
    mcp=4000, smp=4000,
    system_direction="Enerji Açığı", # required when MCP == SMP
)
```

⚠️ When MCP equals SMP the system direction cannot be inferred from prices, and assuming a balanced system **understates the negative imbalance price**. Pass `system_direction` (or `sd_sign`) explicitly; the `systemStatus` field of `mcp-smp-imb` gives it.

### Options for unattended / production use

```python
eptr = EPTR2(
    use_dotenv=True,
    recycle_tgt=True,
    strict_params=True,     # raise on unknown parameters instead of warning
    connect_timeout=10.0,   # seconds (per operation, not a total deadline)
    read_timeout=60.0,
)
```

An experimental local SQLite archive is available with `EPTR2(archive=True)` or `EPTR2_ARCHIVE=1` (off by default): settled responses are kept as you fetch them and repeated requests are answered locally. To archive a whole range, use `fill_archive` or `eptr2 archive fill mcp --start-date 2025-01-01 --end-date 2026-11-30`. See the [Local Archive](https://tideseed.github.io/eptr2/latest/user-guide/local-archive/) guide.

**Data EPİAŞ stopped serving on 2027-01-01.** EPİAŞ removed 28 calls (`mms`, outages, dams and others) and ignores `org_id` in `dam-clearing`, `idm-qty`, `bi-long` and `bi-short`: it returns the whole market's figures instead, also for past dates. eptr2 1.5.0 stops these requests with `eptr2.TransparencyDiscontinuedError`; `allow_discontinued=True` (per call or client) or `EPTR2_ALLOW_DISCONTINUED=1` sends them anyway. Responses the local archive kept before that day are still returned. **Earlier eptr2 versions return the market totals without an error.**

**New services.** EPİAŞ also added services, available from eptr2 1.5.0: the daily consumption plan (`kgtp`), public and private bilateral quantities (`bi-public-private`), installed capacity (`installed-capacity`, `hydro-installed-capacity`), electricity storage (`storage-capacity`), water in dams for Türkiye (`dams-active-water`, `dams-water-energy`) and domestic gas consumption (`ng-domestic-consumption`).

**Dâhilî Bilgi Platformu (experimental).** Outage, maintenance and other inside-information notices moved to EPİAŞ's Dâhilî Bilgi Platformu on 2027-01-01. The `epdbp` package, installed with eptr2, reads them with the same credentials: `from epdbp import EPDBP; EPDBP().messages("2026-12-31", "2027-01-31")`, with filters for organization, event type, unavailability type, fuel and status. The service is live since 2026-12-31 and holds notices published from that day on. See the [Dâhilî Bilgi Platformu](https://tideseed.github.io/eptr2/latest/user-guide/dbp/) guide.

`strict_params` matters more than it looks: an unknown parameter is dropped from the request, so a misspelled filter (`ppID` instead of `pp_id`) silently turns a filtered query into an unfiltered one. By default eptr2 warns and names the correct parameter; `strict_params=True` makes it an error.

---

## Using eptr2 with AI Agents

`eptr2` ships provider-agnostic tooling — nothing is tied to one model vendor. There are three ways to use it, depending on what your agent is.

### 1. Chat assistants — connect the MCP server

Gives any [Model Context Protocol](https://modelcontextprotocol.io) client (VS Code agent mode, Claude Desktop/Code, Cursor, …) **20 tools**: prices, consumption, generation, market operations, credential-free discovery, pure imbalance/KÜPST calculators, and the experimental local archive.

```bash
pip install "eptr2[allextras]"
eptr2 mcp-config --client vscode     # or claude-desktop, claude-code, cursor, generic
```

Paste the printed snippet into your client's MCP configuration, fill in your credentials, and ask questions in plain language:

> "What was the market clearing price in Turkey yesterday, and how did it compare with SMP?"

### 2. Coding agents — let them write eptr2 code for you

Point the agent at **[AGENTS.md](AGENTS.md)**, the canonical agent guide (VS Code and Claude Code read it automatically inside this repo). Away from the repo, the agent can learn the whole API on its own, without credentials:

```bash
eptr2 schema --stdout        # machine-readable description of all 246 endpoints
eptr2 describe rt-gen        # exact parameters for one endpoint
eptr2 search üretim          # find endpoints by keyword
```

Install the 8 bundled skills (prices, consumption, generation, imbalance costs, market operations, API discovery, typed wrappers, clients in other languages) into any SKILL.md-compatible runtime:

```bash
eptr2 install-skills                 # into ./.agents/skills
eptr2 install-skills --dest user     # into ~/.agents/skills
eptr2 install-skills --client claude  # into ./.claude/skills
eptr2 install-skills --client claude --dest user  # into ~/.claude/skills
```

The skills and MCP server are also packaged together as a portable [Agent Plugin](https://agent-plugins.org): `eptr2 plugin-path`.

### 3. Shell-driven agents — use the CLI

Data goes to stdout (JSON or CSV), diagnostics to stderr, nonzero exit codes on failure, so output pipes cleanly:

```bash
eptr2 call mcp --start-date 2026-07-01 --end-date 2026-07-01 --format json | jq '.[0]'
```

📚 Details: [MCP server](https://tideseed.github.io/eptr2/latest/ai-integration/mcp-server/) · [MCP client setup](https://tideseed.github.io/eptr2/latest/ai-integration/mcp-clients/) · [agent skills](https://tideseed.github.io/eptr2/latest/ai-integration/agent-skills/) · [Agent Plugin](https://tideseed.github.io/eptr2/latest/ai-integration/agent-plugin/) · [CLI](https://tideseed.github.io/eptr2/latest/ai-integration/cli/)

### 4. Another language — let the agent build a client

Rust has one already: [`eptr2` on crates.io](https://crates.io/crates/eptr2) ([source](https://github.com/Tideseed/eptr2-rs)). For any other language, two files describe the whole API without Python: the schema (requests, responses, longest date ranges, known quirks) and a conformance file with the exact request of every call, to test the new client offline.

```bash
eptr2 schema --stdout        # the API as data
eptr2 conformance            # the checks
```

Steps and a minimal JavaScript client: [Build a client in another language](https://github.com/Tideseed/eptr2/blob/main/docs/ai-integration/other-languages.md).

---

## Going Further

| Topic | Documentation |
|-------|---------------|
| All 246 API calls, categories and parameters | [Available API Calls](https://tideseed.github.io/eptr2/latest/user-guide/api-calls/) |
| Typed `get_*` wrapper functions (`eptr2.calls`) | [Convenience Wrappers](https://tideseed.github.io/eptr2/latest/user-guide/convenience-wrappers/) |
| Aliases, bulk calls, DataFrames | [Basic Usage](https://tideseed.github.io/eptr2/latest/user-guide/basic-usage/) · [DataFrames](https://tideseed.github.io/eptr2/latest/user-guide/dataframes/) |
| Composite functions | [Composite Functions](https://tideseed.github.io/eptr2/latest/user-guide/composite-functions/) |
| Imbalance / KÜPST cost calculations | [Utilities API](https://tideseed.github.io/eptr2/latest/api/util/) |
| Turkish market abbreviations (PTF, SMF, KGÜP, …) | [Abbreviations](https://tideseed.github.io/eptr2/latest/reference/abbreviations/) |
| Release history | [Changelog](https://tideseed.github.io/eptr2/latest/reference/changelog/) |

### Development versions

```bash
pip install --pre "eptr2[allextras]"                                          # latest pre-release
pip install "eptr2[allextras] @ git+https://github.com/Tideseed/eptr2.git"    # straight from GitHub
```

Pin a released version with `eptr2==1.3.8` if you need to stay off dev builds.

---

## Türkçe

> [!IMPORTANT]
> **Organizasyon bazlı veriler ve 2027 dengesizlik maliyetleri için 1.5.0 yayımlanana kadar 1.5.0 geliştirme sürümünü kullanın:**
>
> ```bash
> pip install -U "eptr2[allextras]>=1.5.0.dev2"
> ```
>
> **Organizasyon bazlı veriler:** EPİAŞ 1 Ocak 2027'den beri `dam-clearing`, `idm-qty`, `bi-long` ve `bi-short` çağrılarında `org_id` değerini dikkate almıyor ve geçmiş tarihler dâhil tüm piyasanın değerlerini döndürüyor. 1.4.5 ve öncesi bu değerleri organizasyonunmuş gibi verir; 1.5.0.dev2 ise hata verir.
>
> **Dengesizlik maliyetleri:** %5'lik azami fiyat ilavesi 1 Ocak 2027'den itibaren yalnızca PTF azami fiyat limitindeyken uygulanır. 1.4.5 bunu SMF 6.000 TL/MWh iken de uygular; bu nedenle PTF 7.500'ün altındayken o saatler için hesapladığı negatif dengesizlik fiyatı %5 fazla çıkar. Daha eski sürümler 2027 azami fiyat limitlerini hiç bilmez.

`eptr2` (**EP**İAŞ **Tr**ansparency **2**.0), [EPİAŞ Şeffaflık Platformu 2.0](https://seffaflik.epias.com.tr/home) API'si üzerine geliştirilmiş bir Python paketidir. Türkiye elektrik ve doğal gaz piyasalarına ait **246 veri servisine** tek bir yapıyla erişim sağlar: PTF/SMF fiyatları, tüketim, üretim, üretim planları (KGÜP/KUDÜP), piyasa işlemleri (GÖP, GİP, DGP, İA) ve dengesizlik maliyetleri.

eptr2, [Robokami P1](https://p1.robokami.com) dahil pek çok enerji profesyonelinin altyapısına güç veriyor.

[Robokami](https://robokami.com) / [Tideseed](https://tideseed.com) tarafından geliştirilen resmi olmayan bir pakettir. Apache License 2.0 ile lisanslanmıştır; ticari kullanım dahil geniş ölçüde serbesttir.

### Kurulum ve ilk adımlar

**1. Kayıt.** [EPİAŞ Şeffaflık Platformu'na kayıt olun](https://kayit.epias.com.tr/epias-transparency-platform-registration-form). Kullanıcı adınız kayıt e-postanızdır.

**2. Kurulum.**

```bash
pip install "eptr2[allextras]"
```

`[allextras]` seçeneği pandas (DataFrame çıktısı) ve MCP sunucu desteğini de kurar. Sadece temel istemci için `pip install eptr2` yeterlidir.

**3. Kimlik bilgileri.** Betiğinizin yanına bir `.env` dosyası oluşturun:

```
EPTR_USERNAME=eposta@ornek.com
EPTR_PASSWORD=sifreniz
```

**4. İlk çağrı.**

```python
from eptr2 import EPTR2

eptr = EPTR2(use_dotenv=True, recycle_tgt=True)

# Piyasa Takas Fiyatı (PTF)
df = eptr.call("ptf", start_date="2026-07-01", end_date="2026-07-01")
print(df)
```

`recycle_tgt=True` giriş biletini (TGT) saklar; her çalıştırmada yeniden giriş yapılmaz.

### Kullanım

Tüm servisler aynı desenle çağrılır. Türkçe kısaltmalar takma ad olarak kullanılabilir (`ptf` → `mcp`, `smf` → `smp`):

```python
eptr.call("ptf",         start_date="2026-07-01", end_date="2026-07-01")  # Piyasa Takas Fiyatı
eptr.call("smf",         start_date="2026-07-01", end_date="2026-07-01")  # Sistem Marjinal Fiyatı
eptr.call("rt-cons",     start_date="2026-07-01", end_date="2026-07-01")  # Gerçek zamanlı tüketim
eptr.call("rt-gen",      start_date="2026-07-01", end_date="2026-07-01")  # Kaynak bazlı üretim
eptr.call("mcp-smp-imb", start_date="2026-07-01", end_date="2026-07-01")  # Dengesizlik fiyatları
```

Hangi servisin ne olduğunu **kimlik bilgisi gerekmeden** keşfedebilirsiniz:

```bash
eptr2 list                 # 246 servisin tamamı, kategorilere göre
eptr2 search dengesizlik   # Türkçe veya İngilizce anahtar kelime araması
eptr2 describe uevm        # parametreler, yöntem, açıklama
```

Birden fazla çağrıyı birleştiren hazır fonksiyonlar (composite) da mevcuttur:

```python
from eptr2.composite import get_hourly_price_and_cost_data

# PTF, SMF, AOF ve dengesizlik/KÜPST maliyetleri tek tabloda
df = get_hourly_price_and_cost_data(
    start_date="2026-07-01", end_date="2026-07-31", eptr=eptr
)
```

### Dengesizlik ve KÜPST maliyetleri

Ana fonksiyonlar her saat için tüm mevzuat parametrelerini (taban-tavan fiyat, V, B, marjlar, santral kategorisine göre KÜPST toleransı ve katsayısı) otomatik belirler; fiyat verilmezse PTF, SMF ve sistem yönünü EPİAŞ'tan çeker:

```python
from eptr2.util.costs import calculate_imbalance_prices, calculate_imbalance_costs

prices = calculate_imbalance_prices("2026-10-01", "2026-10-07", eptr=eptr)
costs = calculate_imbalance_costs(data=df, category="Rüzgar", eptr=eptr)  # df: date, actual, forecast
```

Tek saatlik yardımcı fonksiyonlar API çağrısı gerektirmeyen saf hesaplama fonksiyonlarıdır. Mevzuat dönemi (2026 öncesi / 2026) ve taban-tavan fiyatlar sözleşme kodundan otomatik belirlenir:

```python
from eptr2.util.costs import calculate_unit_price_and_costs_by_contract

calculate_unit_price_and_costs_by_contract(
    contract="PH26070101",           # PHYYAAGGss formatında saatlik sözleşme
    mcp=4000, smp=4000,
    system_direction="Enerji Açığı",  # PTF == SMF ise zorunlu
)
```

⚠️ **Önemli:** PTF ile SMF eşit olduğunda sistem yönü fiyatlardan anlaşılamaz. Bu durumda sistemin dengede olduğu varsayılırsa **negatif dengesizlik fiyatı olduğundan düşük hesaplanır**. `system_direction` değerini (`Enerji Açığı` / `Enerji Fazlası` / `Dengede`) mutlaka belirtin; bu bilgi `mcp-smp-imb` çağrısındaki `systemStatus` alanından alınabilir.

### Yapay zeka ajanlarıyla kullanım

`eptr2`, herhangi bir yapay zeka sağlayıcısına bağlı olmayan araçlar sunar:

- **MCP sunucusu** — VS Code, Claude, Cursor gibi istemcilere 20 araç kazandırır. Yapılandırma çıktısı için: `eptr2 mcp-config --client vscode`
- **Ajan becerileri (skills)** — fiyat analizi, tüketim, üretim, dengesizlik maliyetleri, piyasa işlemleri, API keşfi ve başka dillerde istemci yazımı için 8 hazır beceri: `eptr2 install-skills`
- **[AGENTS.md](AGENTS.md)** — kod yazan ajanlar için başvuru rehberi
- **Makine tarafından okunabilir şema** — 246 servisin tamamı parametreleriyle: `eptr2 schema --stdout`

Böylece bir yapay zeka asistanına doğrudan "geçen ayın PTF ortalamasını hesapla" ya da "rüzgar santralim için dengesizlik maliyetini çıkar" diyebilir, ajanın sizin için doğru çağrıları yazmasını sağlayabilirsiniz.

### Başka bir dilde istemci

Rust için hazır bir istemci var: [crates.io'da `eptr2`](https://crates.io/crates/eptr2). Diğer diller için `eptr2 schema --stdout` API'nin tamamını (istek, yanıt, en uzun tarih aralığı, bilinen tuzaklar), `eptr2 conformance` ise her çağrının tam isteğini verir; yazdığınız istemciyi giriş yapmadan sınayabilirsiniz. Adımlar: [Build a client in another language](https://github.com/Tideseed/eptr2/blob/main/docs/ai-integration/other-languages.md) (İngilizce).

### 2027 Şeffaflık listesi ve yerel arşiv

EPİAŞ 1 Ocak 2027'de 28 servisi kaldırdı (`mms`, kesintiler, barajlar ve diğerleri). `dam-clearing`, `idm-qty`, `bi-long` ve `bi-short` çağrılarında ise `org_id` artık dikkate alınmıyor: geçmiş tarihler dâhil tüm piyasanın değerleri dönüyor. eptr2 1.5.0 bu istekleri `eptr2.TransparencyDiscontinuedError` ile durdurur; `allow_discontinued=True` ya da `EPTR2_ALLOW_DISCONTINUED=1` ile yine de gönderilebilir. Yerel arşivde o günden önce saklanan yanıtlar kullanılmaya devam eder. **Önceki eptr2 sürümleri piyasa toplamını hata vermeden döndürür.**

EPİAŞ yeni servisler de ekledi; eptr2 1.5.0 ile kullanılabilir: günlük tüketim planı (`kgtp`), kamu ve özel ikili anlaşma miktarları (`bi-public-private`), kurulu güç (`installed-capacity`, `hydro-installed-capacity`), elektrik depolama (`storage-capacity`), Türkiye toplamı baraj suyu (`dams-active-water`, `dams-water-energy`) ve yurt içi doğal gaz tüketimi (`ng-domestic-consumption`).

Deneysel yerel arşiv (varsayılan olarak kapalı) çekilen ve kesinleşmiş yanıtları bir SQLite dosyasında saklar; bir tarih aralığını aylık ya da günlük isteklerle doldurmak için:

```bash
eptr2 archive fill kgup --start-date 2025-01-01 --end-date 2026-11-30 -p org_id=123
eptr2 archive info
```

Arıza, bakım ve diğer dâhilî bilgi bildirimleri 1 Ocak 2027'de Dâhilî Bilgi Platformu'na taşındı. eptr2 ile birlikte kurulan deneysel `epdbp` paketi bunları aynı kullanıcı bilgileriyle okur: `from epdbp import EPDBP; EPDBP().messages("2026-12-31", "2027-01-31")` (organizasyon, olay türü, kesinti türü, yakıt ve durum filtreleriyle). Servis 31 Aralık 2026'da açıldı ve o günden itibaren yayımlanan bildirimleri içerir.

### Dokümantasyon

Ayrıntılı ve güncel dokümantasyon: **<https://tideseed.github.io/eptr2/>**
