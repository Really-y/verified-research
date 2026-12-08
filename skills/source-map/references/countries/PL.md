# Polşa (PL)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| GUS (milli statistika) | https://stat.gov.pl/ | ÜDM, inflyasiya, əmək, ticarət | 1 | işləyir. Mövzu: `/obszary-tematyczne/ceny-handel/wskazniki-cen/`, `/obszary-tematyczne/ceny-handel/handel/`; siqnal məlumatları `/sygnalne/komunikaty-i-obwieszczenia/` |
| GUS BDL API | https://bdl.stat.gov.pl/api/v1/data/by-variable/60270?unit-level=0&format=json | regional və milli göstəricilər (dəyişən ID üzrə) | 1 | işləyir (JSON, illik dəyərlər). Kataloq: `/api/v1/subjects?format=json`; veb: `https://bdl.stat.gov.pl/bdl/start` |
| GUS Dziedzinowa Baza Wiedzy | https://dbw.stat.gov.pl/ | sahə üzrə bilik bazası | 1 | qismən (JavaScript) |
| NBP (mərkəzi bank) | https://nbp.pl/ | pul siyasəti, faiz | 1 | əlçatmaz (bot bloku "Pardon Our Interruption"; `www.nbp.pl` də). Əvəzinə API |
| NBP API | https://api.nbp.pl/api/exchangerates/rates/a/usd/last/3/?format=json | rəsmi məzənnə (cədvəl A/B/C), qızıl qiyməti | 1 | işləyir (JSON). Qızıl: `/api/cenyzlota/last/3?format=json`. `static.nbp.pl/dane/stopy/stopy_procentowe.xml` açılır, amma dəyərlər atributdadır, mətn çıxarışında görünmür |
| KAS (Milli Vergi və Gömrük İdarəsi) | https://www.gov.pl/web/kas | vergi, gömrük | 1 | işləyir (ana səhifə). `/web/kas/statystyki` boş qaytardı; `podatki.gov.pl` Incapsula bloku |
| Maliyyə Nazirliyi | https://www.gov.pl/web/finanse | büdcə, vergi siyasəti | 1 | işləyir |
| KRS API (Milli Məhkəmə Reyestri) | https://api-krs.ms.gov.pl/api/krs/OdpisAktualny/0000019193?rejestr=P&format=json | şirkət çıxarışı: ad, NIP, REGON, kapital, idarə heyəti | 1 | işləyir (JSON). KRS nömrəsini dəyiş. Veb axtarış `wyszukiwarka-krs.ms.gov.pl` 403; `ekrs.ms.gov.pl` mətn vermir |
| CEIDG (fərdi sahibkarlar) | https://aplikacja.ceidg.gov.pl/ceidg/ceidg.public.ui/search.aspx | fərdi sahibkar reyestri | 1 | əlçatmaz (403). `biznes.gov.pl/pl/wyszukiwarka-firm/` açılır, axtarış formalıdır |
| ISAP (Sejm hüquq bazası) | https://isap.sejm.gov.pl/ | qanunlar, konsolidə mətnlər | 1 | işləyir |
| ELI API (Sejm) | https://eli.gov.pl/api/acts/DU/2024 | Dziennik Ustaw aktlarının siyahısı, statusu | 1 | işləyir (JSON: başlıq, status, PDF/HTML linki) |
| Dziennik Ustaw (rəsmi qəzet) | https://dziennikustaw.gov.pl/ | dərc olunmuş aktlar | 1 | işləyir |
| KNF (maliyyə nəzarəti) | https://www.knf.gov.pl/ | bank, sığorta, kapital bazarı | 1 | işləyir |
| URE (enerji) | https://www.ure.gov.pl/ | enerji tarifləri | 1 | işləyir |
| UOKiK (rəqabət, istehlakçı) | https://uokik.gov.pl/ | rəqabət qərarları | 1 | işləyir |
| UKE (telekom) | https://www.uke.gov.pl/ | telekom | 1 | əlçatmaz (Incapsula bloku) |
| GPW (Varşava birjası) | https://www.gpw.pl/ | qiymətlər, indekslər | 2 | işləyir. Şirkətlər: `/spolki`; şirkət açıqlamaları: `/komunikaty` |
| ESPI/EBI (PAP) | https://espiebi.pap.pl/ | cari hesabatlar | 2 | qismən: mətn çıxarılmadı |
| OLX.pl | https://www.olx.pl/ | elanlar | 6 | işləyir |
| Otodom | https://www.otodom.pl/ | daşınmaz əmlak | 6 | işləyir |
| Otomoto | https://www.otomoto.pl/ | avtomobil | 6 | işləyir |
| Ceneo | https://www.ceneo.pl/ | qiymət müqayisəsi | 6 | işləyir |
| Pracuj.pl, Just Join IT | https://www.pracuj.pl/ , https://justjoin.it/ | iş elanları | 6 | işləyir (hər ikisi) |
| Allegro | https://allegro.pl/ | e-ticarət | 6 | əlçatmaz (403) |
| Bankier.pl | https://www.bankier.pl/ | maliyyə xəbərləri, kurslar | 4 | əlçatmaz (403) |
