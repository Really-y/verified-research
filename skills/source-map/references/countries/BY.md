# Belarus (BY)

Yoxlanılıb: 2026-12-08, hər URL `fetch_text.py` ilə canlı açılıb (UA dəyişdirilmədən). Belstat və Milli Bankın saytı vaxt aşımına düşür; Milli Bankın API-si isə işləyir.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Belstat (milli statistika) | https://www.belstat.gov.by/ | ÜDM, qiymətlər, sənaye, ticarət | 1 | əlçatmaz (timeout, 2 cəhd). `dataportal.belstat.gov.by` əlçatmaz (reset) |
| Milli Bank (НБРБ) | https://www.nbrb.by/ | monetar statistika | 1 | əlçatmaz (timeout) |
| НБРБ məzənnə API | https://api.nbrb.by/exrates/rates/431 | rəsmi məzənnə JSON (431 = USD) | 1 | işləyir (USD 3,0338). Tarix üzrə bütün valyutalar: `https://api.nbrb.by/exrates/rates?ondate=İİİİ-AA-GG&periodicity=0` (işləyir); refinans dərəcəsi: `https://api.nbrb.by/refinancingrate?ondate=İİİİ-AA-GG` (işləyir, 9,25%) |
| Gömrük komitəsi | https://www.customs.gov.by/ | gömrük, xarici ticarət xəbərləri | 1 | işləyir |
| ЕГР (şirkət reyestri) | https://egr.gov.by/ | hüquqi şəxslər reyestri | 1 | əlçatmaz (connection reset) |
| Pravo.by (milli hüquq portalı, rəsmi dərc) | https://pravo.by/ | qanunlar, fərmanlar | 1 | işləyir. Sənəd: `https://pravo.by/document/?guid=3871&p0=<kod>` (məs. `hk0200166` Vergi Məcəlləsi, ümumi hissə). Etalonline əlçatmaz (403) |
| Vergi Nazirliyi (МНС) | https://nalog.gov.by/ | vergi | 1 | işləyir |
| İqtisadiyyat Nazirliyi | https://economy.gov.by/ | iqtisadi siyasət | 1 | işləyir. Maliyyə Nazirliyi (`minfin.gov.by`) əlçatmaz (timeout) |
| БВФБ (valyuta-fond birjası) | https://www.bcse.by/ | birja ticarəti, emitentlər | 1 | işləyir. Əmtəə birjası БУТБ (`butb.by`) əlçatmaz (reset) |
| BelTA | https://belta.by/economics/ | rəsmi iqtisadi xəbərlər | 4 | işləyir |
| Onliner, Realt | https://www.onliner.by/ , https://realt.by/ | qiymət, daşınmaz əmlak elanları | 6 | işləyir |
| Rabota.by | https://rabota.by/ | vakansiyalar | 6 | işləyir |
| Kufar, Av.by | https://www.kufar.by/ , https://av.by/ | elanlar | 6 | əlçatmaz (403; 468) |
