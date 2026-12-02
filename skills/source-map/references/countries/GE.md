# Gürcüstan (GE)

Yoxlanılıb: 2026-12-02. Status real araşdırma sessiyalarındakı `fetch_text.py` nəticələrinə əsaslanır (uğurlu yükləmə faizi, mötərizədə yükləmə sayı); API-lər həmin gün canlı sınanıb.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Geostat (milli statistika) | https://www.geostat.ge/en | ÜDM, inflyasiya, ticarət, sahələr, müəssisələr | 1 | işləyir (89%, 395). Press-reliz və illik nəşrlər PDF-dir: `geostat.ge/media/<id>/<ad>.pdf` (məs. `External-Merchandise-Trade-2025.pdf`, `Inflation-Rate-in-Georgia,-October-2026.pdf`). Bölmə siyahısı: `/en/modules/categories/<id>/...`. Cədvəllər XLSX-dir (oxunur) |
| Geostat PC-Axis bazası | https://pc-axis.geostat.ge/PXWeb/pxweb/en/Database/ | sahə üzrə ətraflı cədvəllər (dövriyyə, məşğulluq, NACE) | 1 | işləyir (78%, 23). Cədvəl faylları `PXWeb/Resources/PX/Databases/Database/<bölmə>/<cədvəl>.px` |
| Milli Bank (NBG) | https://nbg.gov.ge/en | məzənnə, faiz, kredit, ödəniş balansı | 1 | işləyir (92%, 40). Rəsmi məzənnə JSON: `https://nbg.gov.ge/gw/api/ct/monetarypolicy/currencies/en/json/?currencies=USD&date=İİİİ-AA-GG` |
| Matsne (qanunvericilik) | https://matsne.gov.ge/en | qanunlar, qərarlar (konsolidə mətn) | 1 | işləyir (81%, 321). Sənəd: `/ka/document/view/<id>` (gürcü), `/en/document/view/<id>` (ingilis tərcüməsi hər sənəddə yoxdur və gecikə bilər; qüvvədə olan versiya üçün gürcü mətni) |
| NAPR (reyestr) | https://napr.gov.ge/en | şirkət və əmlak reyestri, rüsumlar | 1 | işləyir (80%, 42) |
| Investor.ge (AmCham jurnalı) | https://www.investor.ge | sahə icmalları, bazar şərhləri | 4 | işləyir (84%, 50) |
| Georgia Today, Commersant.ge | https://georgiatoday.ge , https://commersant.ge | iqtisadi xəbərlər | 4 | işləyir (94%, 110; 92%, 27) |
| BM.ge, 1TV.ge, GBC.ge | https://bm.ge , https://1tv.ge | iqtisadi xəbərlər | 4 | əlçatmaz (403; bm.ge 39 cəhdin hamısı). Açmağa cəhd etmə; eyni xəbəri Georgia Today, Commersant və ya ilkin mənbədən götür |
| Wolt, Glovo | https://wolt.com/en/geo , https://glovoapp.com | restoran/mağaza siyahısı, qiymət | 6 | qismən (48%, 126; 58%, 31): siyahı JavaScript ilə yüklənir, "0 uyğunluq" çoxdur. Sayı oradan hesablama; mümkünsə Geostat sahə cədvəlinə və ya şirkət açıqlamasına əsaslan |
