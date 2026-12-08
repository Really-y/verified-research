# Almaniya (DE)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Destatis (milli statistika) | https://www.destatis.de/DE/Home/_inhalt.html | ÜDM, inflyasiya, əhali, sahələr | 1 | işləyir (ana səhifədə əsas göstəricilər rəqəmlə: inflyasiya, artım). Mövzu səhifələri: `/DE/Themen/Wirtschaft/Preise/Verbraucherpreisindex/_inhalt.html`; press-relizlər `/DE/Presse/Pressemitteilungen/_inhalt.html` |
| Destatis GENESIS-Online (verilənlər bazası) | https://genesis.destatis.de/datenbank/online/statistic/61111/table/61111-0002 | ətraflı cədvəllər (kod: 61111 = VPI və s.) | 1 | qismən: veb-interfeys JavaScript-dir. REST API `https://genesis.destatis.de/genesisWS/rest/2020/...`: kataloq metodları GET ilə işləyir (`/catalogue/qualitysigns?language=de` JSON qaytarır), amma data (`/data/tablefile`) 2026-dan yalnız POST + giriş tələb edir (sənəd: `genesis.destatis.de/datenbank/online/docs/GENESIS-Webservices_Einfuehrung.pdf`). Köhnə `www-genesis.destatis.de/genesisWS` GET-i artıq JS səhifəyə yönlənir |
| Deutsche Bundesbank | https://www.bundesbank.de/de/statistiken | faiz, kredit, ödəniş balansı, məzənnə | 1 | işləyir |
| Bundesbank SDMX API | https://api.statistiken.bundesbank.de/rest/data/BBEX3/D.USD.EUR.BB.AC.000?format=csv&lastNObservations=5 | məzənnə və bütün Bundesbank seriyaları CSV | 1 | işləyir (CSV, rəqəmlər görünür). Nümunə: Destatis VPI də buradadır: `/rest/data/BBDP1/M.DE.N.VPI.C.A00000.I20.A?format=csv&lastNObservations=3`. Ən rahat Almaniya data giriş nöqtəsi |
| Destatis xarici ticarət | https://www.destatis.de/DE/Themen/Wirtschaft/Aussenhandel/_inhalt.html | ixrac/idxal, tərəfdaş ölkələr | 1 | işləyir (ixrac/idxal həcmləri rəqəmlə). `.../Tabellen/rangfolge-handelspartner.html` yalnız nəşrə keçid verir, cədvəl yoxdur |
| Zoll (gömrük) | https://www.zoll.de/DE/Home/home_node.html | gömrük qaydaları, rüsumlar | 2 | işləyir |
| Handelsregister (Registerportal) | https://www.handelsregister.de/rp_web/welcome.xhtml | şirkət reyestri | 1 | qismən: səhifə açılır, axtarış formalıdır (JSF), avtomatik çıxarış alınmır |
| Unternehmensregister | https://www.unternehmensregister.de/de | şirkət açıqlamaları, maliyyə hesabatları | 1 | işləyir (ana səhifə); axtarış forması |
| Bundesanzeiger | https://www.bundesanzeiger.de/ | illik hesabatlar, rəsmi elanlar | 1 | işləyir (ana səhifə) |
| Gesetze im Internet | https://www.gesetze-im-internet.de/aktuell.html | federal qanunların konsolidə mətni | 1 | işləyir. Qanun: `/<qısaltma>/` (məs. `/hgb/`, HTML/PDF/XML) |
| Bundesgesetzblatt (rəsmi qəzet) | https://www.recht.bund.de/de/home/home_node.html | dərc olunmuş qanunlar | 1 | işləyir |
| Bundesfinanzministerium | https://www.bundesfinanzministerium.de/ | vergi siyasəti, büdcə | 1 | əlçatmaz (503, 3 cəhd) |
| BZSt (Federal Vergi İdarəsi) | https://www.bzst.de/DE/Home/home_node.html | vergi xidmətləri, ƏDV nömrəsi | 1 | işləyir |
| BaFin (maliyyə tənzimləyicisi) | https://www.bafin.de/DE/Startseite/startseite_node.html | bank/sığorta nəzarəti, lisenziyalar | 1 | işləyir |
| Bundesnetzagentur | https://www.bundesnetzagentur.de/DE/Home/home_node.html | enerji, telekom, poçt tənzimləməsi | 1 | işləyir (`/DE/Home/start.html` 404) |
| Bundeskartellamt | https://www.bundeskartellamt.de/DE/Home/home_node.html | rəqabət işləri | 1 | işləyir |
| Deutsche Börse | https://www.deutsche-boerse.com/dbg-de/ | birja qrupu | 2 | işləyir |
| Börse Frankfurt | https://www.boerse-frankfurt.de/ | qiymətlər, indekslər | 3 | qismən: qiymətlər JavaScript ilə yüklənir, "DAX" sözü belə tapılmadı; `/indizes/dax` 404 |
| Kleinanzeigen | https://www.kleinanzeigen.de/ | elanlar, qiymət | 6 | işləyir (ana səhifə) |
| StepStone | https://www.stepstone.de/ | iş elanları | 6 | işləyir |
| Bundesagentur für Arbeit Jobsuche | https://www.arbeitsagentur.de/jobsuche/ | iş elanları (dövlət) | 5 | işləyir (ana səhifə) |
| ImmobilienScout24 | https://www.immobilienscout24.de/ | daşınmaz əmlak elanları | 6 | əlçatmaz (401) |
| mobile.de | https://www.mobile.de/ | avtomobil elanları | 6 | əlçatmaz (403) |
| idealo | https://www.idealo.de/ | qiymət müqayisəsi | 6 | əlçatmaz (403) |
