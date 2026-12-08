# Azərbaycan (AZ)

Yoxlanılıb: 2026-11-26, `verified-research/0.4` User-Agent-i ilə; `robots.txt` hər birində oxunub (heç biri istifadə olunan yolları qadağan etmir).

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Dövlət Statistika Komitəsi | https://www.stat.gov.az | əhali, gəlir, ticarət, sektorlar | 1 | işləyir (2026-11-26, PDF və HTML): aylıq press-relizlər PDF-dir, `/news/source/DT_PRESS_AA_İİİİ.pdf` və `PRESS_İİİİ_AA_dt.pdf`; `verify_report.py` PDF-i birbaşa yükləyib mətnini çıxarır (sınanıb: `DT_PRESS_12_2023.pdf`). Bölmələr üzrə illik cədvəllər: `/source/<bölmə>/` (məsələn `/source/trade/`) |
| Mərkəzi Bank | https://www.cbar.az | kredit, depozit, ödəniş, məzənnə | 1 | işləyir (HTML; rəsmi məzənnə XML: `https://www.cbar.az/currencies/GG.AA.İİİİ.xml`) |
| Dövlət Gömrük Komitəsi | https://customs.gov.az | idxal, ixrac | 1 | işləyir (HTML): `https://customs.gov.az/az/faydali/gomruk-statistikasi/xarici-ticaretin-veziyyeti-haqqinda`; dövri PDF: `https://customs.gov.az/uploads/foreign/<İL>/<İL>_<AY>.pdf` (məs. `2026/2026_9.pdf`, yanvar-sentyabr). **Diqqət:** DSK (stat.gov.az) xarici ticarət dövriyyəsini gömrük datası üzərinə əlavə qiymətləndirmələrlə dərc edir, rəqəmlər fərqlənir (2026 yanvar-sentyabr: DSK 38 898,5 mln $, Gömrük 37 210,28 mln $). Hər ikisi rəsmidir: hər ikisini mənbəsi və fərqin səbəbi (`discrepancy_type: method`) ilə göstər |
| İqtisadiyyat Nazirliyi | https://economy.gov.az/az | siyasət, sektor proqramları | 1 | işləyir (HTML) |
| KOBİA | https://smb.gov.az/az | kiçik və orta biznes | 1 | işləyir (HTML) |
| AZPROMO | https://azpromo.az/az/ | ixrac, investisiya | 1 | işləyir (HTML) |
| Qanunvericilik bazası | https://e-qanun.az | qanunlar, qərarlar | 1 | qismən: sayt JavaScript tətbiqidir, sənəd səhifəsində (`/framework/<id>`) qanunun mətni statik HTML-də yoxdur, yəni `verify_report.py` sitatı tapa bilmir. Qanun mətnini sitat kimi istifadə etmək üçün rəsmi nəşrin PDF-ini və ya Milli Məclisin saytındakı mətni axtar |
| Vergi orqanı | https://www.taxes.gov.az/az | vergi, kommersiya reyestri | 1 | işləyir (HTML) |
| tap.az | https://tap.az | qiymət, təklif həcmi | 6 | əlçatmaz (2026-12-02: real sessiyalarda 6 cəhdin hamısı 403) |
| boss.az | https://boss.az | iş elanları, maaşlar | 6 | işləyir (HTML) |
| lalafo.az | https://lalafo.az | qiymət, təklif həcmi | 6 | əlçatmaz (2026-12-02: real sessiyalarda 6 cəhdin hamısı 403) |
| Xəbər agentlikləri | https://www.trend.az , https://en.apa.az | iqtisadi xəbərlər, rəsmi açıqlamaların təkrarı | 4 | işləyir (2026-12-02: 100%, 28; 95%, 21). `report.az`, `azertag.az`, `caliber.az` 403 qaytarır (34 cəhdin hamısı): açmağa cəhd etmə |
| Mərkəzi Bank nəşrləri | https://uploads.cbar.az | statistik bülleten, maliyyə sabitliyi hesabatı (PDF) | 1 | işləyir (88%, 42) |
| XİN | https://mfa.gov.az | xarici siyasət | 1 | SSL sertifikatı yoxlanmır (3 cəhd): sitat üçün başqa mənbə |
