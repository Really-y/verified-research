# Regional, marketinq və texnologiya mənbələri

Status 2026-12-01 tarixində bu plugin-in serverindən yoxlanılıb (avtomatik sorğu). "403" brauzerdən açıla bilər, amma skript oxumur.

## Regionlar və üzvləri (ISO2)
| Region | Üzvlər | Regional statistika mənbəyi | Status |
|---|---|---|---|
| Aİ (EU-27) | AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE | Eurostat API `ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<kod>` | işləyir (JSON) |
| Körfəz (GCC) | SA AE QA KW OM BH | GCC-Stat `gccstat.org` | ana səhifə 404 verdi; milli qurumlardan və UN Comtrade-dən istifadə et |
| Aİİ (EAEU) | RU KZ BY AM KG | Avrasiya İqtisadi Komissiyası `eec.eaeunion.org/comission/department/dep_stat/` | işləyir (HTML) |
| MDB | AZ AM BY KZ KG MD RU TJ TM UZ | MDB Statkomitəsi `new.cisstat.org` | işləyir (HTML) |
| Cənubi Qafqaz | AZ GE AM | milli qurumlar; UNECE `w3.unece.org/PXWeb/en` | işləyir |
| Mərkəzi Asiya | KZ UZ KG TJ TM | ADB Key Indicators `kidb.adb.org` | işləyir |
| ASEAN | ID MY PH SG TH VN BN KH LA MM | ASEANstats `aseanstats.org` | 403 |
| Afrika | 54 ölkə | AfDB `dataportal.opendataforafrica.org` | 403 |
| Latın Amerikası | | CEPALSTAT `statistics.cepal.org/portal/cepalstat/` | işləyir |
| OECD | 38 ölkə | OECD SDMX API `sdmx.oecd.org/public/rest/` | işləyir |

## Qlobal bazar və ticarət
| Mənbə | URL | Nə üçün | Status |
|---|---|---|---|
| UN Comtrade | `comtradeapi.un.org/public/v1/preview/C/A/HS?...` | məhsul üzrə idxal/ixrac, bütün ölkələr | işləyir (JSON; bəzən 429) |
| Dünya Bankı API | `api.worldbank.org/v2/` (region kodları: `/region?format=json`) | ÜDM, əhali, gəlir; regional aqreqatlar | işləyir |
| IMF DataMapper | `imf.org/external/datamapper/api/v1/` | WEO proqnozları | 403 |
| FAOSTAT | `fao.org/faostat` | kənd təsərrüfatı istehsalı, balans | işləyir (HTML; data API qeydiyyat) |
| ITC Trade Map | `trademap.org` | ticarət, tariflər | işləyir (giriş tələb edir) |
| WTO Stats, WITS | `stats.wto.org`, `wits.worldbank.org` | tariflər, qeyri-tarif tədbirləri | işləyir |
| UNCTADstat | `unctadstat.unctad.org/datacentre/` | xidmət ticarəti, daşıma, rəqəmsal iqtisadiyyat | işləyir |
| ILOSTAT | `ilostat.ilo.org` | əmək bazarı | 403 |
| Our World in Data | `ourworldindata.org` | hazır sıralar (ilkin mənbəni izlə) | işləyir |

## Marketinq
| Mənbə | URL | Nə üçün | Status |
|---|---|---|---|
| DataReportal | `datareportal.com/reports` | ölkə üzrə internet, sosial media istifadəçiləri (ilkin mənbələrini göstərir) | işləyir |
| StatCounter | `gs.statcounter.com` | brauzer, əməliyyat sistemi, axtarış motoru və sosial media payları | işləyir |
| Google Trends | `trends.google.com` | nisbi axtarış marağı (mütləq həcm deyil) | səhifə açılır, data JavaScript ilə |
| Meta Ad Library | `facebook.com/ads/library` | rəqiblərin aktiv reklamları | 403 (yalnız brauzerdə) |
| Google Ads Transparency | `adstransparency.google.com` | rəqiblərin Google reklamları | 429 |
| Wikimedia pageviews API | `wikimedia.org/api/rest_v1/metrics/pageviews/` | mövzuya maraq (açıq sayğac) | 429 (User-Agent-də əlaqə tələb edir) |
| Similarweb | `similarweb.com` | sayt trafiki təxmini (4-cü səviyyə, model əsaslı) | səhifə açılır, data məhdud |
| Milli statistika: İKT sorğuları | ölkə xəritəsi | internet istifadəsi, onlayn alış | ölkədən asılı |

## Texnologiya
| Mənbə | URL | Nə üçün | Status |
|---|---|---|---|
| endoflife.date API | `endoflife.date/api/<məhsul>.json` | dəstək müddətləri (4-cü səviyyə; satıcı səhifəsi ilə təsdiqlə) | işləyir (JSON) |
| NVD API | `services.nvd.nist.gov/rest/json/cves/2.0` | zəifliklər, CVSS | işləyir (JSON) |
| OSV | `api.osv.dev/v1/` | açıq mənbə paketlərinin zəiflikləri | işləyir (JSON) |
| deps.dev | `api.deps.dev/v3/` | paket asılılıqları, lisenziya, versiyalar | işləyir (JSON) |
| GitHub API | `api.github.com/repos/<sahib>/<repo>` | buraxılış tezliyi, açıq məsələlər | 403 (açarsız limit) |
| Stack Overflow sorğusu | `survey.stackoverflow.co` | istifadə payları (özü seçilmiş nümunə) | işləyir |
| CNCF Landscape | `landscape.cncf.io` | bulud texnologiyalarının xəritəsi | işləyir |
| TechEmpower | `techempower.com/benchmarks` | veb çərçivə benchmark-ları (şərtləri yaz) | işləyir |
| DB-Engines | `db-engines.com/en/ranking` | populyarlıq reytinqi (metodu: axtarış və iş elanları) | sertifikat xətası |
