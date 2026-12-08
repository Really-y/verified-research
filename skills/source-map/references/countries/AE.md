# Birləşmiş Ərəb Əmirlikləri (AE)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| FCSC (federal statistika) | https://fcsc.gov.ae/ar-ae | federal ÜDM, inflyasiya, əhali, ticarət | 1 | əlçatmaz (403; `/en-us`, `/about-us/`, `uaestat.fcsc.gov.ae` də). İstisna: `fcsc.gov.ae/wp-content/uploads/...pdf` faylları açılır (məs. `/wp-content/uploads/2026/07/Strategic-Intelligence-Report.pdf`) |
| SCAD (Əbu-Dabi statistika) | https://www.scad.gov.ae/ar/ | Əbu-Dabi ÜDM, VPI, əhali | 1 | işləyir. XLSX nəşrləri oxunur: `/documents/20122/<qovluq>/<ad>.xlsx/<uuid>` (məs. `Consumer_Price_Index-Monthly_October_-2026_AR.xlsx`, rəqəmlər görünür). İndikator səhifələri (`/ar/lead-indicators-economy?...`) mətn vermir |
| Dubay Statistika Mərkəzi | https://www.dsc.gov.ae/en-us | Dubay statistikası | 1 | əlçatmaz ("Request Rejected"; `dubaistatistics.ae` 502) |
| Bayanat (milli açıq data) | https://bayanat.ae/ | federal açıq data kataloqu | 2 | işləyir (ana səhifə) |
| CBUAE (mərkəzi bank) | https://www.centralbank.ae/ar/ | pul siyasəti, bank statistikası | 1 | işləyir. Statistika: `/en/research-and-statistics/`; EIBOR: `/en/forex-eibor/eibor-rates/` |
| CBUAE məzənnə | https://www.centralbank.ae/en/forex-eibor/exchange-rates/ | gündəlik məzənnə | 1 | qismən: səhifə açılır, məzənnə cədvəli mətnə düşmür |
| Dubay Gömrüyü | https://www.dubaicustoms.gov.ae/ | gömrük xidmətləri | 2 | işləyir (ana səhifə; ticarət statistikası tapılmadı) |
| İqtisadiyyat və Turizm Nazirliyi (MoET) | https://www.moet.gov.ae/ar/ | şirkət, ticarət siyasəti | 1 | işləyir. Açıq data: `/en/moec-opendata`. Köhnə `moec.gov.ae` də açılır; `economy.ae` sertifikat xətası |
| Milli İqtisadi Reyestr (NER) | https://ner.economy.ae/ | federal şirkət/lisenziya reyestri | 1 | qismən (JavaScript). `nbr.gov.ae` 502 |
| Dubay Torpaq Departamenti | https://dubailand.gov.ae/en/ | əmlak əməliyyatları | 1 | işləyir (ana səhifə) |
| UAE Legislation | https://www.uaelegislation.gov.ae/ar | federal qanunlar | 1 | əlçatmaz (403; `/en` də; `elaws.moj.gov.ae` bağlantı kəsildi) |
| FTA (Federal Vergi İdarəsi) | https://www.tax.gov.ae/ar | ƏDV, korporativ vergi | 1 | işləyir (`tax.gov.ae/en` də) |
| Maliyyə Nazirliyi | https://mof.gov.ae/en/open-data/open-data-publication-plan/open-data-publication-plan-2026/ | büdcə, açıq data planı | 1 | işləyir. `www.mof.gov.ae` kökü mətn vermir |
| SCA (qiymətli kağızlar) | https://www.sca.gov.ae/ar/home.aspx | kapital bazarı tənzimləməsi | 1 | işləyir |
| TDRA (telekom) | https://www.tdra.gov.ae/ | telekom, rəqəmsal hökumət | 1 | işləyir (ərəbcə; bəzi simvollar pozulur) |
| ADX (Əbu-Dabi birjası) | https://www.adx.ae/ | qiymətlər | 2 | işləyir. `/English/Pages/default.aspx` də |
| DFM (Dubay birjası) | https://www.dfm.ae/ | qiymətlər, indekslər | 2 | işləyir. Açıqlamalar: `/the-exchange/news-disclosures/disclosures` (səhifə açılır, siyahı JavaScript ola bilər) |
| Dubai Chamber | https://www.dubaichamber.com/ | biznes icmalları | 3 | işləyir |
| WAM (dövlət agentliyi) | https://www.wam.ae/ar | rəsmi xəbərlər | 3 | işləyir (`/en` mətn vermir) |
| Khaleej Times Business | https://www.khaleejtimes.com/business | iqtisadi xəbərlər | 4 | işləyir |
| Property Finder | https://www.propertyfinder.ae/ | daşınmaz əmlak | 6 | işləyir |
| Amazon.ae | https://www.amazon.ae/ | e-ticarət | 6 | işləyir (ana səhifə) |
| Dubizzle | https://www.dubizzle.com/ | elanlar | 6 | əlçatmaz (bot bloku) |
| Bayut | https://www.bayut.com/ | daşınmaz əmlak | 6 | əlçatmaz (401) |
| Noon | https://www.noon.com/uae-en/ | e-ticarət | 6 | əlçatmaz (timeout) |
| Bayt, Naukrigulf | https://www.bayt.com/en/uae/ , https://www.naukrigulf.com/ | iş elanları | 6 | əlçatmaz (403; timeout) |
