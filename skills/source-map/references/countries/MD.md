# Moldova (MD)

Yoxlanılıb: 2026-12-08, hər URL `fetch_text.py` ilə canlı açılıb (UA dəyişdirilmədən).

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Milli Statistika Bürosu (BNS) | https://statistica.gov.md/ro | ÜDM, qiymətlər, xarici ticarət, sahələr | 1 | işləyir |
| Statbank (PX-Web) | https://statbank.statistica.md/PxWeb/pxweb/ro/ | ətraflı cədvəllər | 1 | işləyir. API: `https://statbank.statistica.md/PxWeb/api/v1/ro/` (baza siyahısı JSON, işləyir) |
| Milli Bank (BNM) | https://www.bnm.md/ro | məzənnə, faiz, monetar statistika | 1 | işləyir |
| BNM məzənnə XML | https://www.bnm.md/en/official_exchange_rates?get_xml=1&date=01.12.2026 | gündəlik rəsmi məzənnə | 1 | işləyir (USD 18,4755, EUR 20,1512). Tarix `GG.AA.İİİİ` |
| Gömrük Xidməti | https://customs.gov.md/ro | gömrük | 1 | işləyir |
| Dövlət Xidmətləri Agentliyi (reyestr) | https://asp.gov.md/ro | hüquqi şəxslər reyestri | 1 | işləyir. Açıq data (reyestr çıxarışları): `https://asp.gov.md/ro/date-deschise`. IDNO.md əlçatmaz (403) |
| Hökumət açıq data portalı | https://date.gov.md/ | dövlət data dəstləri | 1 | işləyir |
| Legis.md (qanunvericilik bazası) | https://www.legis.md/ | konsolidə qanunlar | 1 | əlçatmaz (403) |
| Monitorul Oficial | https://monitorul.gov.md/ | rəsmi dərc | 1 | işləyir |
| Dövlət Vergi Xidməti | https://sfs.md/ | vergi | 1 | əlçatmaz (403) |
| Maliyyə Nazirliyi, İqtisadi İnkişaf Nazirliyi | https://www.mf.gov.md/ro , https://mded.gov.md/ | büdcə, iqtisadi siyasət | 1 | işləyir |
| ANRE (enerji tənzimləyicisi) | https://anre.md/ | tariflər | 1 | işləyir |
| CNPF (qeyri-bank maliyyə tənzimləyicisi) | https://www.cnpf.md/ | qiymətli kağızlar, sığorta | 1 | əlçatmaz (SSL: sertifikat zənciri) |
| Moldova fond birjası | https://www.moldse.md/ | kotirovkalar | 1 | əlçatmaz (connection reset) |
| Bizlaw, Mold-street | https://www.bizlaw.md/ , https://www.mold-street.com/ | biznes xəbərləri | 4 | işləyir |
| 999.md | https://999.md/ro/ | elanlar, qiymət | 6 | işləyir |
| Rabota.md | https://www.rabota.md/ro | vakansiyalar (ümumi say görünür) | 6 | işləyir |
| Makler.md, Joblist.md | https://makler.md/ , https://www.joblist.md/ | elanlar, vakansiyalar | 6 | Makler əlçatmaz (403); Joblist bağlanıb ("platforma mövcud deyil") |
