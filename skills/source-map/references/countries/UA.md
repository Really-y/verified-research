# Ukrayna (UA)

Yoxlanılıb: 2026-12-08, hər URL `fetch_text.py` ilə canlı açılıb (UA dəyişdirilmədən). Ukrstat köhnə domeni bağlıdır, yeni sayt `stat.gov.ua`-dır.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Держстат (milli statistika) | https://stat.gov.ua/uk | ÜDM, qiymətlər, sənaye, ticarət, əmək haqqı | 1 | işləyir. Yeniliklər: `https://stat.gov.ua/uk/news` (yenilənmiş data dəstləri tarixlə), data dəstləri: `https://stat.gov.ua/uk/datasets`. Köhnə `ukrstat.gov.ua` əlçatmaz (reset) |
| НБУ (Milli Bank) | https://bank.gov.ua/ua/statistic | monetar, ödəniş balansı, kredit statistikası | 1 | işləyir. Məzənnə səhifəsi `https://bank.gov.ua/ua/markets/exchangerates` |
| НБУ məzənnə API | https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode=USD&date=20261201&json | rəsmi məzənnə JSON | 1 | işləyir (01.12.2026 USD 45,0744). Dövr üzrə: `https://bank.gov.ua/NBU_Exchange/exchange_site?start=İİİİAAGG&end=İİİİAAGG&valcode=usd&sort=exchangedate&order=desc&json` (işləyir) |
| Gömrük xidməti | https://customs.gov.ua/ | gömrük, idxal/ixrac | 1 | əlçatmaz (403). Xarici ticarəti Держстат-dan götür |
| Vahid dövlət reyestri (ЄДР) | https://usr.minjust.gov.ua/ | şirkət reyestri | 1 | qismən (JS portal, mətn yoxdur) |
| data.gov.ua (açıq data, CKAN API) | https://data.gov.ua/api/3/action/package_search?q=ЄДР&rows=2 | ЄДР və digər dövlət dəstləri | 1 | işləyir (JSON). Ana səhifə `https://data.gov.ua/` də işləyir |
| Opendatabot | https://opendatabot.ua/ | şirkət, FOP, məhkəmə datası | 3 | işləyir. YouControl əlçatmaz (403) |
| Verxovna Rada qanun bazası | https://zakon.rada.gov.ua/laws/show/2755-17 | qanunların rəsmi konsolidə mətni | 1 | əlçatmaz (405, bot qoruması; `data.rada.gov.ua/laws/...` də 405). Açıq data portalı `https://data.rada.gov.ua/open` işləyir |
| LIGA:ZAKON | https://ligazakon.net/ | qanunvericilik, şərhlər | 2 | işləyir |
| Голос України (rəsmi qəzet) | https://golos.com.ua/ | qanunların rəsmi dərci | 1 | işləyir |
| Vergi xidməti (ДПС), Maliyyə Nazirliyi | https://tax.gov.ua/ , https://mof.gov.ua/uk | vergi, büdcə | 1 | əlçatmaz (403) |
| НКРЕКП (enerji tənzimləyicisi) | https://www.nerc.gov.ua/ | tariflər, lisenziyalar | 1 | işləyir |
| НКЦПФР (qiymətli kağızlar komissiyası) | https://www.nssmc.gov.ua/ | bazar tənzimlənməsi | 1 | işləyir |
| Prozorro API | https://public.api.openprocurement.org/api/2.5/tenders?offset=2026-12-01T00:00:00 | dövlət satınalmaları (tender ID, tarix) | 1 | işləyir (JSON; `offset` olmadan 2015-dən başlayır). Sayt `prozorro.gov.ua` qismən (JS) |
| ПФТС (birja) | https://pfts.ua/ | kotirovkalar, ticarət nəticələri | 1 | işləyir |
| SMIDA / НКЦПФР açıqlama bazası | https://smida.gov.ua/ , https://stockmarket.gov.ua/ | emitent hesabatları | 1 | işləyir |
| Minfin.com.ua (index) | https://index.minfin.com.ua/ | makro göstərici icmalları, inflyasiya, ÜDM | 3 | işləyir. `https://minfin.com.ua/ua/` (valyuta, bank) də işləyir |
| Forbes.ua | https://forbes.ua/ | biznes xəbərləri | 4 | işləyir. Економічна правда (`epravda.com.ua`) əlçatmaz (403) |
| OLX, Prom, AUTO.RIA | https://www.olx.ua/uk/ , https://prom.ua/ , https://auto.ria.com/uk/ | elanlar, qiymət | 6 | işləyir |
| DOU (İT vakansiyaları) | https://jobs.dou.ua/ | vakansiya, maaş | 6 | işləyir |
| Rozetka, Work.ua, Robota.ua | https://rozetka.com.ua/ , https://www.work.ua/ , https://robota.ua/ | e-ticarət, vakansiya | 6 | Rozetka və Work.ua əlçatmaz (403); Robota.ua qismən (JS, mətn yoxdur) |
