# Beynəlxalq və mövzu mənbələri

Status: `işləyir` / `qeydiyyat lazımdır` / `əlçatmaz` / `yoxlanılmayıb`. Format: data hansı şəkildə gəlir (HTML, PDF, API JSON/XML/CSV).

**Yoxlanılıb: 2026-11-26**, `curl` ilə, `deepsearch-harness/0.4` User-Agent-i ilə (yoxlama skriptinin göndərdiyi). Brauzer User-Agent-i ilə də sınanıb; "əlçatmaz" yazılan saytlar ikisində də 403 qaytarır. `robots.txt` hər birində oxunub; qadağan olunan yol istifadə edilmir.

**Vacib:** "əlçatmaz" o deməkdir ki, `verify_report.py` həmin domendəki səhifədən sitat yoxlaya bilmir. Rəqəmi oradan götürürsənsə, eyni rəqəmi işləyən API-dən və ya güzgü mənbədən (məsələn, IMF WEO rəqəmi Dünya Bankı API-dən) götür; yoxsa tapıntı yoxlamadan keçmir.

| Mövzu | Mənbə | URL (işləyən giriş nöqtəsi) | Səviyyə | Status |
|---|---|---|---|---|
| Makroiqtisadiyyat | Dünya Bankı API | https://api.worldbank.org/v2/country/AZ/indicator/NY.GDP.MKTP.CD?format=json | 2 | işləyir (API JSON). Veb sayt `data.worldbank.org` botlara 403 qaytarır, sitat üçün API URL-i işlət |
| Makroiqtisadiyyat | IMF Data, WEO, DataMapper API | https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/WEO/+/AZE.NGDP_RPCH.A?dimensionAtObservation=TIME_PERIOD&attributes=dsd&measures=all | 2 | işləyir (SDMX 3.0 API, api.imf.org, JSON; 2026-12-20 sınanıb). Köhnə imf.org saytı və DataMapper hələ də bloklayır |
| Makro, sosial | OECD Data Explorer, SDMX API | https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/DEU.M.N.CPI.PA._T.N.GY?startPeriod=2024-01&endPeriod=2024-01 , https://data-explorer.oecd.org | 2 | işləyir (API SDMX-JSON, `Accept: application/vnd.sdmx.data+json;version=1.0`; Data Explorer HTML; 2026-12-20 sınanıb: DE CPI illik artım 2024-01 = 2,887139). Köhnə `data.oecd.org` 403 qaytarır |
| Ümumi statistika | UNdata | https://data.un.org/Data.aspx , https://data.un.org/ws/rest/ | 2 | işləyir (HTML cədvəl; SDMX API) |
| Avropa | Eurostat API | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?geo=DE&na_item=B1GQ&unit=CP_MEUR&time=2023 | 1 | işləyir (API JSON-stat 2.0; sayt HTML; 2026-12-20 sınanıb: DE ÜDM 2023 B1GQ CP_MEUR = 4 254 930 mln avro). `geo` ISO2-dir, istisna: EL (Yunanıstan), UK |
| Pul-məzənnə, faiz, qiymət | ECB Data Portal API | https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A?format=jsondata&startPeriod=2024-01&endPeriod=2024-01 | 1 | işləyir (SDMX-JSON, `?format=jsondata`; 2026-12-20 sınanıb: USD/EUR orta aylıq 2024-01 = 1,09051; ölkə ölçülü nümunə ICP M.DE.N.000000.4.ANR = 3,1). `Accept`-də version parametri 406 verir; versiyasız mimetype işləyir |
| Mərkəzi banklar, kredit, borc | BIS Statistics API (SDMX v2) | https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.US?format=sdmx-json&startPeriod=2024-01&endPeriod=2024-01 | 2 | işləyir (SDMX-JSON; 2026-12-20 sınanıb: ABŞ siyasət faizi 2024-01 = 5,375). `format=jsondata` 406 verir, `format=sdmx-json` işləyir |
| Ticarət | UN Comtrade (public preview API) | https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=31&period=2023&partnerCode=0&cmdCode=080222&flowCode=X | 2 | işləyir (API JSON, açarsız; 500 sətir limiti; bir sorğuda yalnız 1 dövr: `period=2023,2024` 400 qaytarır, hər il üçün ayrı sorğu yaz, bir neçə `cmdCode` olar). Tam API üçün pulsuz qeydiyyat və açar lazımdır |
| Ticarət, tariflər | WITS | https://wits.worldbank.org | 2 | işləyir (HTML). API URL sxemi sınaqda 400/405 qaytardı; HTML səhifələrini işlət |
| Tariflər | WTO Tariff & Trade Data | https://ttd.wto.org/en | 2 | işləyir (HTML) |
| Əmək | ILOSTAT (rplumber API) | https://rplumber.ilo.org/data/indicator/?id=UNE_DEAP_SEX_AGE_RT_A&ref_area=AZE&format=.csv | 2 | işləyir (API CSV). Veb sayt `ilostat.ilo.org` Cloudflare yoxlaması ilə bağlıdır (403) |
| Kənd təsərrüfatı, ərzaq | FAOSTAT | https://bulks-faostat.fao.org/production/ | 2 | qismən: toplu ZIP/CSV yükləmə işləyir; veb interfeys JavaScript-dir, API (`faostatservices.fao.org`) 401 qaytarır, yəni qeydiyyat lazımdır. ZIP-dən götürülən rəqəmi skript yoxlaya bilmir |
| Səhiyyə | WHO GHO OData API | https://ghoapi.azureedge.net/api/WHOSIS_000001 | 2 | işləyir (API JSON; sayt HTML) |
| Enerji | IEA, US EIA | https://www.iea.org , https://www.eia.gov , https://api.eia.gov/v2/ | 2 | IEA: işləyir (HTML; datanın çoxu pulludur). EIA: sayt işləyir (HTML), API pulsuz qeydiyyat və açar istəyir |
| Telekom, rəqəmsal | ITU DataHub | https://datahub.itu.int | 2 | əlçatmaz (sayt və API avtomatik sorğulara 403/202 yoxlama). ITU göstəriciləri Dünya Bankı API-də də var (məsələn, `IT.NET.USER.ZS`) |
| Əhali | UN World Population Prospects | https://population.un.org/wpp | 2 | sayt işləyir (HTML, CSV yükləmə); Data Portal API data sorğusu 401 qaytarır, yəni token lazımdır |
| Elmi ədəbiyyat | OpenAlex API | https://api.openalex.org/works?search=... | 2 | işləyir (API JSON, açarsız) |
| Elmi ədəbiyyat (istinad zənciri) | OpenAlex snowballing (`scripts/snowball.py`) | https://api.openalex.org/works?filter=cites:W... , https://api.openalex.org/works?filter=openalex_id:W... | 2 | işləyir (API JSON, açarsız; 2026-12-20 sınanıb) |
| Elmi ədəbiyyat | Crossref API | https://api.crossref.org/works?query=... | 2 | işləyir (API JSON, açarsız) |
| Elmi ədəbiyyat | Crossref geri çağırma xəbərdarlıqları | https://api.crossref.org/works?filter=updates:<DOI> | 2 | işləyir (API JSON, açarsız; 2026-12-20 sınanıb) |
| Elmi ədəbiyyat (preprint, dataset) | DataCite API (arXiv, Zenodo DOI-ləri) | https://api.datacite.org/dois/<DOI> | 2 | işləyir (API JSON, açarsız; 2026-12-28 sınanıb) |
| Elmi ədəbiyyat (tam mətn) | Unpaywall API | https://api.unpaywall.org/v2/<DOI>?email=<email> | 2 | işləyir (API JSON, açarsız; 2026-12-20 sınanıb) |
| Tibb | PubMed, E-utilities | https://pubmed.ncbi.nlm.nih.gov , https://eutils.ncbi.nlm.nih.gov/entrez/eutils/ | 2 | işləyir (HTML; API JSON/XML) |
| Tibb, elm (tam mətn) | Europe PMC | https://europepmc.org/article/PMC/PMC<id> , https://www.ebi.ac.uk/europepmc/webservices/rest/PMC<id>/fullTextXML | 2 | işləyir; pmc.ncbi.nlm.nih.gov bəzən reCAPTCHA qaytarır (2026-12-15), PMC məqaləsini buradan istinad et |
| Preprintlər | arXiv API | https://export.arxiv.org/api/query?search_query=... | 4 | işləyir (HTML; API Atom XML) |
| Patentlər | WIPO Patentscope | https://patentscope.wipo.int/search/en/search.jsf | 1 | işləyir (HTML, nəticələr qismən JavaScript-lə yüklənir) |
| Patentlər | Espacenet, EPO OPS | https://worldwide.espacenet.com , https://ops.epo.org | 1 | əlçatmaz avtomatik sorğu ilə (403); OPS API pulsuz qeydiyyat istəyir |
| Şirkətlər (ABŞ) | SEC EDGAR | https://data.sec.gov/submissions/CIK0000320193.json , https://efts.sec.gov/LATEST/search-index?q=... | 1 | işləyir (API JSON). `www.sec.gov` səhifələri əlaqə məlumatı olmayan User-Agent-ə 403 qaytarır (SEC qaydası) |
| Şirkətlər (ABŞ) | SEC EDGAR XBRL companyconcept | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json | 1 | işləyir (API JSON; 2026-12-20 sınanıb: Apple FY2023 `RevenueFromContractWithCustomerExcludingAssessedTax` = 383 285 000 000 USD, 2023-Q2 = 94 836 000 000 USD). `api_data.py sec --cik 0000320193 --tag ... --unit USD --period 2023` ilə `data_query` (ölkə həmişə US; `period` maliyyə ili və ya `2023-Q2` rübdür, standart forma FY üçün 10-K, rüb üçün 10-Q). User-Agent əlaqə ilə göndərilir (`VERIFIED_RESEARCH_SEC_UA` mühiti) |
| Şirkətlər (qlobal) | GLEIF LEI reyestri | https://api.gleif.org/api/v1/lei-records/HWUPKR0MPOU8FGXBT394 | 2 | işləyir (API JSON; 2026-12-20 sınanıb: Apple Inc. LEI HWUPKR0MPOU8FGXBT394, jurisdiction US-CA, status ACTIVE, headquartersAddress.country US, initialRegistrationDate 2012-06-06T15:53:00Z). Yalnız `api_data.py gleif --lei <LEI> --field <sahə>` CLI şəxsiyyət yoxlamasıdır — `data_query` deyil (`verify_report.py` yalnız ədədi dəyər müqayisə edir) |
| Şirkətlər (BK) | Companies House | https://find-and-update.company-information.service.gov.uk/search/companies?q=... | 1 | işləyir (HTML); API pulsuz açar istəyir |
| Şirkətlər (qlobal) | OpenCorporates | https://opencorporates.com | 4 | qeydiyyat lazımdır: `robots.txt` `/search` və `/companies?q=` axtarışını qadağan edir, API açar istəyir (401). Avtomatik istifadə etmə |
| AB hüququ | EUR-Lex | https://eur-lex.europa.eu | 1 | əlçatmaz (2026-12-02: real sessiyalarda 21 cəhdin 21-i bot yoxlaması `202`, `TXT/HTML/` URL-ləri də). Sənədin mətni üçün Publications Office: `https://publications.europa.eu/resource/cellar/<id>/DOC_1` işləyir (axtarışda tap); `resource/celex/<CELEX>` yalnız metadata verir |
| Əqli mülkiyyət hüququ | WIPO Lex | https://www.wipo.int/en/web/wipolex | 2 | işləyir (HTML) |
| Sanksiyalar | BMT, AB, OFAC siyahıları | rəsmi saytlar | 1 | yoxlanılmayıb |
| Axtarış tələbi | Google Trends | https://trends.google.com | 4 | əlçatmaz avtomatik: `robots.txt` `/trends/explore?` yolunu qadağan edir, data JavaScript-lə gəlir. İnsan brauzerdə açıb CSV ixrac edə bilər |
| Reklamlar | Meta Ad Library | https://www.facebook.com/ads/library | 3 | əlçatmaz avtomatik (403, `robots.txt` bağlıdır). API üçün Meta tərtibatçı hesabı və təsdiq lazımdır |
| Sayt reytinqi | Tranco | https://tranco-list.eu/api/ranks/domain/example.com | 4 | işləyir (API JSON) |
| Sayt reytinqi | Cloudflare Radar | https://radar.cloudflare.com | 4 | qeydiyyat lazımdır: sayt 403, API pulsuz token istəyir |
