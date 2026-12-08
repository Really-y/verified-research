# Qətər (QA)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| NPC (Milli Planlaşdırma Şurası, statistika; keçmiş PSA) | https://www.npc.qa/en/statistics/Pages/default.aspx | ÜDM, VPI, əhali, ticarət | 1 | işləyir (`/ar/` də). `allindicators.aspx`, `Calendar.aspx` rəqəm vermir. Köhnə `psa.gov.qa` bağlantı kəsildi. VPI 2026-dan baza 2024=100 |
| NPC xarici ticarət sistemi | https://www.npc.qa/en/statistics/Pages/ft/default.aspx | ixrac/idxal | 1 | qismən: səhifə açılır, data interaktivdir |
| Qatar Open Data API | https://www.data.gov.qa/api/explore/v2.1/catalog/datasets/consumer-price-index-cpi-by-expenditure-group-monthly/records?limit=3 | NPC datasetləri (VPI, əhali, ticarət) JSON | 1 | işləyir (JSON, rəqəmlər görünür). Axtarış: `/api/explore/v2.1/catalog/datasets?where=search(%22consumer%20price%22)&limit=3`. `order_by=-date` 400 verdi; mövcud sahə adlarını istifadə et. Bağlantı arabir kəsilir |
| QCB (mərkəzi bank) | https://www.qcb.gov.qa/en/ | pul siyasəti, bank statistikası | 1 | əlçatmaz (TLS sertifikat zənciri xətası; bütün yollar). Bypass etmə |
| Qətər Gömrüyü | https://www.customs.gov.qa/ | gömrük | 2 | əlçatmaz (TLS sertifikat xətası) |
| MOCI (Ticarət və Sənaye Nazirliyi) | https://www.moci.gov.qa/ | kommersiya qeydiyyatı, qiymət nəzarəti | 1 | işləyir (ərəbcə ana səhifə) |
| QFC (Qətər Maliyyə Mərkəzi) | https://www.qfc.qa/ | QFC şirkət reyestri | 1 | işləyir |
| Al Meezan (hüquq portalı) | https://www.almeezan.qa/ | qanunlar | 1 | qismən (JavaScript; `LawsByYear.aspx` də) |
| GTA (Vergi İdarəsi) | https://www.gta.gov.qa/ | vergi | 1 | işləyir. `dhareeba.qa` mətn vermir |
| QFMA (maliyyə bazarı) | https://www.qfma.org.qa/ | kapital bazarı | 1 | işləyir (ərəbcə) |
| QFCRA | https://www.qfcra.com/ | QFC tənzimləyicisi | 1 | işləyir |
| CRA (kommunikasiya) | https://www.cra.gov.qa/ | telekom | 1 | işləyir |
| Qatar Stock Exchange | https://www.qe.com.qa/ | qiymətlər, QE indeksi | 2 | işləyir. Açıqlamalar: `/disclosure-resources` (QE indeksi rəqəmi görünür); statistik hesabatlar `/statistical-reports` |
| QNA (dövlət agentliyi) | https://www.qna.org.qa/en | rəsmi xəbərlər, NPC VPI xəbərləri | 3 | işləyir. Məs. `/en/News-Area/News/2026-9/29/qatars-consumer-price-index-rises-in-july-2026` |
| Qatar Free Zones | https://www.qfz.gov.qa/ | azad zona | 2 | işləyir |
| Property Finder Qatar | https://www.propertyfinder.qa/ | daşınmaz əmlak | 6 | işləyir |
| Mzad Qatar | https://www.mzad.qa/ | elanlar | 6 | qismən (JavaScript) |
| Qatar Living | https://www.qatarliving.com/ | elanlar | 6 | əlçatmaz (403) |
| Bayt Qatar | https://qa.bayt.com/ | iş elanları | 6 | əlçatmaz (502) |
| Hukoomi, Maliyyə Nazirliyi | https://www.hukoomi.gov.qa/ , https://www.mof.gov.qa/ | hökumət portalı, büdcə | 1 | əlçatmaz (403; hər ikisi) |
