# Türkiyə (TR)

Yoxlanılıb: 2026-12-02. Status real araşdırma sessiyalarındakı `fetch_text.py` nəticələrinə əsaslanır (uğurlu yükləmə faizi, mötərizədə yükləmə sayı).

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| TÜİK (statistika) | https://data.tuik.gov.tr | əhali, inflyasiya, sahələr | 1 | yoxlanılmayıb (sessiyalarda yalnız ana səhifə açılıb) |
| KAP (ictimai açıqlama platforması) | https://kap.org.tr | listinqdə olan şirkətlərin hesabatları, açıqlamaları | 1 | işləyir (71%, 39). Şirkət səhifəsi `/tr/sirket-bilgileri/genel/<id>-<ad>`; açıqlama PDF-i `/tr/api/BildirimPdf/<id>`, fayl `/tr/api/file/download/<id>` |
| Rəqabət Qurumu | https://www.rekabet.gov.tr | birləşmə qərarları, sahə araşdırmaları | 1 | işləyir (84%, 19): qərarlar PDF `/Dosya/<ad>.pdf` |
| Ticarət Nazirliyi | https://ticaret.gov.tr | xarici ticarət, tənzimləmə | 1 | çox vaxt əlçatmaz (4 cəhddən 3-ü 403) |
| Şirkət saytları (məs. koc.com.tr) | | investor hesabatları | 3 | böyük holdinqlərin saytları tez-tez 403 qaytarır (koc.com.tr: 7 cəhddən 5-i); eyni hesabatı KAP-dan götür |
