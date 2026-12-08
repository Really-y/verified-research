# Rusiya (RU)

Yoxlanılıb: 2026-12-08, hər URL `fetch_text.py` ilə canlı açılıb (UA dəyişdirilmədən). Bir çox `.gov.ru` saytı Rusiya kök sertifikatı (Минцифры) işlədir və ya xarici IP-ləri kəsir: "əlçatmaz (SSL)" və "əlçatmaz (reset)" sətirlərinə təkrar cəhd etmə.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Rosstat (milli statistika) | https://rosstat.gov.ru/ | ÜDM, qiymətlər, sahələr, əhali | 1 | əlçatmaz (SSL: Rusiya kök sertifikatı; http versiyası 503). `/statistics/price`, `/storage/mediabank/` də eyni |
| EMISS / Fedstat | https://www.fedstat.ru/ | rəsmi göstəricilər bazası | 1 | əlçatmaz (403) |
| Mərkəzi Bank (Банк России) | https://www.cbr.ru/ | açar faiz, inflyasiya, statistika | 1 | işləyir: ana səhifədə açar faiz (14,00%) və inflyasiya görünür. Statistika bölməsi `https://www.cbr.ru/statistics/`, açar faiz tarixçəsi `https://www.cbr.ru/hd_base/KeyRate/` (işləyir) |
| Mərkəzi Bank məzənnə XML | https://www.cbr.ru/scripts/XML_daily.asp?date_req=01/12/2026 | gündəlik rəsmi məzənnə (bütün valyutalar) | 1 | işləyir (USD 82,3692 görünür). Dövr üzrə: `https://www.cbr.ru/scripts/XML_dynamic.asp?date_req1=GG/AA/İİİİ&date_req2=GG/AA/İİİİ&VAL_NM_RQ=R01235` (R01235 = USD; işləyir, teqlər silinir, yalnız rəqəmlər qalır) |
| Gömrük xidməti (ФТС) | https://customs.gov.ru/statistic | xarici ticarət statistikası | 1 | əlçatmaz (connection reset). `stat.customs.gov.ru` da əlçatmaz (sertifikat vaxtı keçib) |
| ФНС: ЕГРЮЛ və ГИР БО | https://egrul.nalog.ru/ , https://bo.nalog.ru/ | şirkət reyestri, maliyyə hesabatları | 1 | əlçatmaz (connection reset) |
| ФНС açıq data | https://www.nalog.gov.ru/opendata/ | vergi orqanının açıq data dəstləri | 1 | işləyir. ФНС saytı `https://www.nalog.gov.ru/rn77/` də işləyir |
| List-Org (reyestr aqreqatoru) | https://www.list-org.com/ | şirkət kartları (ИНН/ОГРН üzrə) | 3 | işləyir. Rusprofile (`rusprofile.ru`) əlçatmaz (403) |
| Rəsmi dərc portalı | http://publication.pravo.gov.ru/ | qanun və fərmanların rəsmi dərci | 1 | işləyir. Siyahı: `http://publication.pravo.gov.ru/documents/block/president` (fərmanlar, tarixlə). `pravo.gov.ru` 503, `actual.pravo.gov.ru` qismən (JS) |
| КонсультантПлюс | https://www.consultant.ru/document/cons_doc_LAW_28165/ | konsolidə qanun mətni (nümunə: Vergi Məcəlləsi, II hissə) | 2 | işləyir: `consultant.ru/document/cons_doc_LAW_<id>/` |
| Гарант | https://www.garant.ru/ | qanunvericilik, şərhlər | 2 | işləyir |
| Maliyyə Nazirliyi | https://minfin.gov.ru/ru/ | büdcə icrası, statistika, açıq data | 1 | işləyir: `https://minfin.gov.ru/ru/statistics/`, `https://www.minfin.gov.ru/ru/opendata/` |
| ФАС (antiinhisar) | https://fas.gov.ru/ | rəqabət qərarları | 1 | əlçatmaz (connection reset) |
| İqtisadi İnkişaf Nazirliyi | https://economy.gov.ru/ | proqnozlar, monitorinq | 1 | əlçatmaz (connection reset) |
| Moskva Birjası (MOEX) və ISS API | https://www.moex.com/ , https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/SBER.json | kotirovkalar, indekslər | 1 | əlçatmaz (SSL: Rusiya kök sertifikatı) |
| Açıqlama sistemləri | https://www.e-disclosure.ru/ , https://disclosure.1prime.ru/ | emitent açıqlamaları | 1 | e-disclosure əlçatmaz (403); 1prime açıqlama lenti işləyir |
| Interfax, Коммерсантъ | https://www.interfax.ru/business/ , https://www.kommersant.ru/rubric/3 | iqtisadi xəbərlər | 4 | işləyir. RBC (`rbc.ru/economics/`) qismən: boş mətn |
| Smart-lab | https://smart-lab.ru/ | investor forumu, emitent xəbərləri | 5 | işləyir |
| hh.ru | https://hh.ru/ | vakansiya sayı, maaş tələbi | 6 | işləyir (ana səhifə). API `api.hh.ru/vacancies` əlçatmaz (403) |
| Ozon, Drom | https://www.ozon.ru/ , https://www.drom.ru/ | qiymət, avtomobil elanları | 6 | işləyir |
| Avito, Wildberries, Auto.ru, Cian, SuperJob | https://www.avito.ru/ , https://www.wildberries.ru/ , https://auto.ru/ , https://www.cian.ru/ , https://www.superjob.ru/ | elanlar, qiymət | 6 | Avito əlçatmaz (429), Wildberries əlçatmaz (498), Auto.ru qismən (bot captcha), Cian və SuperJob qismən (captcha / boş mətn) |
