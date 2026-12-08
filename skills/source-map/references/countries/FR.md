# Fransa (FR)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| INSEE (milli statistika) | https://www.insee.fr/fr/accueil | ÜDM, inflyasiya, məşğulluq, müəssisələr | 1 | işləyir. Press-reliz ("Informations rapides"): `/fr/statistiques/<id>` (məs. `/fr/statistiques/9131332`, oktyabr 2026 IPC, rəqəmlər görünür). Siyahı: `/fr/statistiques?debut=0&categorie=1`. IPC 2026-dan baza 2025 ilə dərc olunur |
| INSEE seriya səhifəsi | https://www.insee.fr/fr/statistiques/serie/001759970 | idbank üzrə zaman sırası | 1 | qismən: başlıq açılır, rəqəmlər çıxarılmadı; 001759970 dayandırılmış (baza 2015) seriyadır. CSV yükləmə linki (`/serie/telecharger/csv/...`) 500 verdi |
| INSEE BDM SDMX | https://bdm.insee.fr/series/sdmx/data/SERIES_BDM/001759970?lastNObservations=3 | SDMX XML | 1 | qismən: açılır, amma dəyərlər XML atributlarındadır, mətn çıxarışında rəqəm görünmür |
| Banque de France | https://www.banque-france.fr/fr | pul siyasəti, kredit | 1 | əlçatmaz (403) |
| Webstat (Banque de France) | https://webstat.banque-france.fr/fr/ | faiz, kredit, ödəniş balansı seriyaları | 1 | işləyir (portal və `/fr/catalogue/` açılır; seriya dəyərləri üçün ayrıca yoxla) |
| Le kiosque (DGDDI ticarət statistikası) | https://lekiosque.finances.gouv.fr/ | xarici ticarət | 1 | işləyir. Nəşrlər: `/site_fr/etudes/etudes.asp` |
| Douane (gömrük) | https://www.douane.gouv.fr/ | gömrük qaydaları | 2 | işləyir. `economie.gouv.fr/dgddi` 403 |
| Infogreffe (ticarət reyestri) | https://www.infogreffe.fr/ | RCS, şirkət sənədləri | 1 | işləyir (ana səhifə); çıxarışlar ödənişli |
| BODACC API (rəsmi elanlar) | https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/annonces-commerciales/records?limit=2 | şirkət qeydiyyatı, satış, müflisləşmə elanları | 1 | işləyir (JSON). `bodacc.fr` ana səhifəsi mətn vermir |
| Annuaire des entreprises | https://annuaire-entreprises.data.gouv.fr/ | SIREN üzrə şirkət kartı | 1 | əlçatmaz (Incapsula bloku). `recherche-entreprises.api.gouv.fr` bağlantı kəsildi; `data.inpi.fr`, `pappers.fr` 403; `sirene.fr` 502 |
| Légifrance | https://www.legifrance.gouv.fr/ | qanunlar, məcəllələr | 1 | əlçatmaz (403, kod səhifələri də). Açmağa cəhd etmə |
| Journal officiel | https://www.journal-officiel.gouv.fr/pages/accueil/ | rəsmi qəzet | 1 | işləyir (ana səhifə; kök URL sıxılmış/oxunmayan mətn qaytarır) |
| impots.gouv.fr (DGFiP) | https://www.impots.gouv.fr/accueil | vergi | 1 | işləyir |
| AMF (maliyyə bazarı tənzimləyicisi) | https://www.amf-france.org/fr | emitentlər, sanksiyalar | 1 | işləyir |
| info-financiere.gouv.fr | https://www.info-financiere.gouv.fr/ | tənzimlənən açıqlamaların rəsmi arxivi | 1 | işləyir (ana səhifə) |
| Arcep | https://www.arcep.fr/ | telekom | 1 | işləyir |
| CRE | https://www.cre.fr/ | enerji | 1 | işləyir |
| Autorité de la concurrence | https://www.autoritedelaconcurrence.fr/fr | rəqabət | 1 | işləyir |
| Euronext Paris | https://www.euronext.com/fr/markets/paris | birja | 2 | işləyir. Canlı indekslər: `https://live.euronext.com/fr` (CAC 40 rəqəmi görünür) |
| France Travail | https://www.francetravail.fr/accueil/ | iş elanları (dövlət) | 5 | qismən: ana səhifə qısa mətn verir |
| Welcome to the Jungle | https://www.welcometothejungle.com/fr | iş elanları | 6 | işləyir (ana səhifə) |
| Cdiscount | https://www.cdiscount.com/ | e-ticarət qiymətləri | 6 | işləyir (ana səhifə) |
| leboncoin | https://www.leboncoin.fr/ | elanlar | 6 | əlçatmaz (403) |
| SeLoger, PAP | https://www.seloger.com/ , https://www.pap.fr/ | daşınmaz əmlak | 6 | əlçatmaz (403; hər ikisi) |
| Indeed FR, APEC | https://www.indeed.fr/ , https://www.apec.fr/ | iş elanları | 6 | əlçatmaz (403; hər ikisi) |
| data.gouv.fr | https://www.data.gouv.fr/fr/ | açıq data portalı | 2 | əlçatmaz (bağlantı kəsildi, 3 cəhd) |
