# Özbəkistan (UZ)

Yoxlanılıb: 2026-12-02. Status real araşdırma sessiyalarındakı `fetch_text.py` nəticələrinə əsaslanır (uğurlu yükləmə faizi, mötərizədə yükləmə sayı); API-lər həmin gün canlı sınanıb.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| Statistika agentliyi | https://stat.uz/uz/ | əhali, əmək haqqı, istehsal, ticarət | 1 | işləyir (72%, 43). Press-relizlər: `/uz/matbuot-markazi/qo-mita-yangiliklar/<id>-...` və PDF `stat.uz/img/news/press-reliz-....pdf` |
| SIAT (açıq data, SDMX) | https://api.siat.stat.uz | göstərici cədvəlləri | 1 | işləyir (100%, 8): `api.siat.stat.uz/media/uploads/sdmx/sdmx_data_<id>.pdf` |
| Mərkəzi Bank | https://cbu.uz/uz/ | məzənnə, faiz, kredit | 1 | işləyir (100%, 9). Məzənnə JSON: `https://cbu.uz/uz/arkhiv-kursov-valyut/json/USD/İİİİ-AA-GG/` |
| Lex.uz (qanunvericilik) | https://lex.uz | qanunlar, qərarlar | 1 | işləyir (77%, 79): `lex.uz/docs/<id>`, rus dili `lex.uz/ru/docs/<id>` |
| Gov.uz (nazirlik portalları) | https://gov.uz | tənzimləmə, texniki reqlament, vergi xəbərləri | 1 | işləyir (78%, 19): `gov.uz/<dil>/<qurum>/...` (məs. `soliq`, `vetgov`, `uzfoodsafety`) |
| Spot.uz | https://www.spot.uz | biznes xəbərləri | 4 | işləyir (90%, 11) |
