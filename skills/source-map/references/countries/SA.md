# Səudiyyə Ərəbistanı (SA)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| GASTAT (milli statistika) | https://www.stats.gov.sa/ar | ÜDM, VPI, əmək, ticarət | 1 | işləyir (`/en` də). Xəbər səhifələri `/en/w/<slug>` (məs. `consumer-price-index-october-2026`) mətn vermir; onların PDF/XLSX əlavələri oxunur (aşağı) |
| GASTAT press-reliz faylları | https://www.stats.gov.sa/documents/20117/2435267/CPI-Oct+2026-EN.pdf/c2c30be0-d6cf-76df-a421-e9628787ca0b?t=1794389377646 | VPI press-relizi (PDF) və cədvəllər (XLSX) | 1 | işləyir (rəqəmlər görünür). Cədvəl: `/documents/20117/2435267/CPI+Tables-Oct+2026-AR-EN+%281%29.xlsx/...`. Linki tapmaq üçün axtarış: `https://www.stats.gov.sa/en/search?q=consumer%20price%20index&sort=createDate-` (səhifə açılır) |
| GASTAT verilənlər bazası | https://database.stats.gov.sa/ | cədvəl qurucusu | 1 | qismən (yalnız başlıq, JavaScript) |
| SAMA (mərkəzi bank) | https://www.sama.gov.sa/ar-sa/Pages/default.aspx | pul siyasəti, məzənnə | 1 | işləyir (ana səhifə qısa) |
| SAMA aylıq statistika bülleteni | https://www.sama.gov.sa/en-US/Statistics/MonthlyStatistics/Monthly_Statistical_Bulletin__Oct2026.pdf | pul kütləsi, kredit, ödəniş balansı (PDF) | 1 | işləyir. Siyahı: `/en-US/Statistics/Pages/MonthlyStatistics.aspx`. Köhnə `/EconomicReports/Pages/...` yolları 404 |
| GASTAT xarici ticarət | https://www.stats.gov.sa/en/w/international-trade-in-goods-september-2026 | ixrac/idxal | 1 | qismən: səhifə mətn vermir; əlavə PDF/XLSX-i axtarışdan tap |
| Ticarət Nazirliyi (MC) | https://mc.gov.sa/ar/ | kommersiya reyestri, ticarət | 1 | əlçatmaz (TLS sertifikat xətası; `www.mc.gov.sa`, `cr.mc.gov.sa` də) |
| Wathq (rəsmi reyestr API portalı) | https://wathq.sa/ | kommersiya reyestri API (qeydiyyat tələb edir) | 1 | işləyir (portal); data açar tələb edir |
| BOE (qanunlar bazası) | https://laws.boe.gov.sa/BoeLaws/Laws/ | qanunlar (الأنظمة) | 1 | əlçatmaz (bağlantı kəsildi; `boe.gov.sa` də) |
| Umm al-Qura (rəsmi qəzet) | https://uqn.gov.sa/ | rəsmi qəzet | 1 | işləyir |
| ZATCA (vergi və gömrük) | https://zatca.gov.sa/ar/Pages/default.aspx | ƏDV, zəkat, gömrük | 1 | işləyir (`/en/` də) |
| Maliyyə Nazirliyi | https://www.mof.gov.sa/ | büdcə | 1 | işləyir |
| CMA (kapital bazarı) | https://cma.org.sa/ | tənzimləmə, lisenziyalar | 1 | işləyir (`/en/` də) |
| CST (telekom, keçmiş CITC) | https://www.cst.gov.sa/ar/ | telekom | 1 | işləyir (`citc.gov.sa` də) |
| SFDA (qida və dərman) | https://www.sfda.gov.sa/ar | qida, dərman tənzimləməsi | 1 | işləyir |
| MISA (investisiya) | https://www.misa.gov.sa/ | investisiya | 2 | işləyir |
| Saudi Exchange (Tadawul) | https://www.saudiexchange.sa/ | qiymətlər, emitent açıqlamaları | 2 | əlçatmaz (403; bütün yollar). Açıqlamalar üçün Argaam |
| Argaam | https://www.argaam.com/ar | birja xəbərləri, SAMA hesabatları xülasəsi | 4 | işləyir. Məs. `https://www.argaam.com/en/stats-report-assets-sama/3/63638` |
| SPA (dövlət agentliyi) | https://www.spa.gov.sa/en | rəsmi xəbərlər | 3 | qismən (JavaScript) |
| Haraj | https://www.haraj.com.sa/ | elanlar | 6 | işləyir (ana səhifə) |
| OpenSooq | https://sa.opensooq.com/ | elanlar | 6 | işləyir |
| Amazon.sa | https://www.amazon.sa/ | e-ticarət | 6 | işləyir (ana səhifə) |
| Aqar | https://sa.aqar.fm/ | daşınmaz əmlak | 6 | əlçatmaz (403) |
| Noon | https://www.noon.com/saudi-ar/ | e-ticarət | 6 | əlçatmaz (timeout) |
| Bayt | https://www.bayt.com/en/saudi-arabia/ | iş elanları | 6 | əlçatmaz (403) |
| Saudi Open Data | https://www.data.gov.sa/ | açıq data | 2 | əlçatmaz (bağlantı kəsildi) |
