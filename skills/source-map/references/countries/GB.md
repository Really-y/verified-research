# Birləşmiş Krallıq (GB)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| ONS (milli statistika) | https://www.ons.gov.uk/ | ÜDM, inflyasiya, əmək bazarı, ticarət | 1 | işləyir. Buraxılış təqvimi: `/releasecalendar` |
| ONS zaman sırası JSON | https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23/data | istənilən seriya (CDID + dataset) | 1 | işləyir (JSON, aylıq/rüblük dəyərlər). Nümunə: ÜDM rüblük artım `/economy/grossdomesticproductgdp/timeseries/ihyq/qna/data`. CSV: `https://www.ons.gov.uk/generator?format=csv&uri=/economy/inflationandpriceindices/timeseries/d7g7/mm23` |
| ONS API (beta) | https://api.beta.ons.gov.uk/v1/datasets | dataset kataloqu, versiyalar | 1 | işləyir (JSON). Nümunə: `/v1/datasets/cpih01/editions/time-series/versions` |
| Bank of England | https://www.bankofengland.co.uk/ | Bank Rate, pul siyasəti, maliyyə sabitliyi | 1 | işləyir. Qərar səhifəsi: `/monetary-policy/the-interest-rate-bank-rate` |
| BoE Database (IADB) | https://www.bankofengland.co.uk/boeapps/database/ | faiz, pul kütləsi, kredit seriyaları | 1 | işləyir. CSV: `https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/2026&Dateto=now&SeriesCodes=IUDBEDR&CSVF=TN&UsingCodes=Y` (Bank Rate gündəlik, rəqəmlər görünür) |
| HMRC uktradeinfo | https://www.uktradeinfo.com/ | xarici ticarət statistikası | 1 | işləyir |
| uktradeinfo API (OData) | https://api.uktradeinfo.com/OTS?$top=3 | ixrac/idxal (məhsul, ölkə, ay) | 1 | işləyir (JSON). `$filter` ilə süz |
| Companies House | https://find-and-update.company-information.service.gov.uk/ | şirkət reyestri, hesabatlar, direktorlar | 1 | işləyir. Şirkət: `/company/<nömrə>` (məs. `/company/00445790` Tesco). Rəsmi API (`api.company-information.service.gov.uk`) açarsız 401 qaytarır |
| legislation.gov.uk | https://www.legislation.gov.uk/ | qanunlar (konsolidə) | 1 | işləyir. Qanun: `/ukpga/<il>/<nömrə>/contents`; maşın oxunan: `/ukpga/2006/46/section/1/data.xml` |
| The Gazette (rəsmi qəzet) | https://www.thegazette.co.uk/ | rəsmi elanlar, müflisləşmə | 1 | əlçatmaz (403). Açmağa cəhd etmə |
| HMRC | https://www.gov.uk/government/organisations/hm-revenue-customs | vergi, gömrük | 1 | işləyir. Vergi daxilolmaları: `/government/statistics/hmrc-tax-and-nics-receipts-for-the-uk` |
| FCA | https://www.fca.org.uk/ | maliyyə tənzimləyicisi, reyestr | 1 | işləyir |
| Ofcom | https://www.ofcom.org.uk/ | telekom/media | 1 | əlçatmaz (403). Əvəzinə `https://www.gov.uk/government/organisations/ofcom` (işləyir, yalnız ümumi məlumat) |
| Ofgem | https://www.ofgem.gov.uk/ | enerji tənzimləməsi, tarif limiti | 1 | işləyir |
| CMA | https://www.gov.uk/government/organisations/competition-and-markets-authority | rəqabət, bazar araşdırmaları | 1 | işləyir |
| London Stock Exchange | https://www.londonstockexchange.com/ | qiymətlər, FTSE | 2 | işləyir (ana səhifə). Şirkət: `/stock/<ticker>/<ad>/company-page` |
| LSE RNS (açıqlamalar) | https://www.londonstockexchange.com/news?tab=news-explorer | şirkət açıqlamaları | 2 | qismən: səhifə açılır, açıqlama siyahısı JavaScript ilə gəlir |
| Rightmove | https://www.rightmove.co.uk/ | daşınmaz əmlak elanları | 6 | işləyir (ana səhifə) |
| Gumtree | https://www.gumtree.com/ | elanlar | 6 | işləyir |
| Totaljobs | https://www.totaljobs.com/ | iş elanları | 6 | işləyir |
| Zoopla | https://www.zoopla.co.uk/ | daşınmaz əmlak | 6 | əlçatmaz (403) |
| Auto Trader | https://www.autotrader.co.uk/ | avtomobil elanları | 6 | əlçatmaz (403) |
| Reed, Indeed UK | https://www.reed.co.uk/ , https://www.indeed.co.uk/ | iş elanları | 6 | əlçatmaz (403; hər ikisi) |
| eBay UK | https://www.ebay.co.uk/ | e-ticarət qiymətləri | 6 | əlçatmaz (403) |
