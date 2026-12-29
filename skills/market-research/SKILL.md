---
name: market-research
description: Use for any full market study of a product, sector or country market. Enforces a twelve-part coverage checklist so no part of the market is silently skipped. Used together with research, which holds the fact and citation rules.
---

# Tam bazar araşdırması

> **Əvvəlcə `deepsearch-harness:research`.** Standart yolda bu skill yalnız **sual və meyar siyahısıdır**: faktlar `research` qaydası ilə (`ev/*.json`, `[[id]]`) yazılır. Aşağıdakı `coverage.json`, `findings.json`, `brief.json`, token, subagent və skript tələbləri yalnız istifadəçi audit səviyyəsi istəyəndə (`research-method`) qüvvədədir.

Bazar araşdırması on iki bölmənin hamısını əhatə etməlidir. Araşdırmadan **əvvəl** `reports/<ad>.coverage.json` yarat, işlədikcə yenilə. Skript on iki açarın hamısını tələb edir.

| Açar | Suallar | Əsas mənbələr |
|---|---|---|
| `market_size` | Bazarın həcmi (dəyər və miqdar). İki üsulla: yuxarıdan-aşağı və aşağıdan-yuxarı | statistika, ticarət datası, şirkət hesabatları |
| `growth` | Son 3–5 ilin dinamikası, proqnoz və kimin proqnozu | statistika, beynəlxalq təşkilatlar |
| `segments` | Məhsul, qiymət, region, kanal üzrə seqmentlər və payları | sahə assosiasiyaları, statistika |
| `customers` | Kim alır, niyə, nə qədər, necə qərar verir | sorğular, rəylər, axtarış trendləri |
| `competitors` | Əsas oyunçular, payları, mövqeləri, əvəzedicilər | `competitor-watch` |
| `pricing` | Qiymət səviyyələri, marja, qiymət dinamikası | rəqib saytları, elan saytları, statistika |
| `channels` | Satış və paylama kanalları, onlayn payı, əsas vasitəçilər | şirkət saytları, e-ticarət statistikası |
| `regulation` | Lisenziya, sertifikat, standart, vergi, etiketləmə | rəsmi qanunvericilik, tənzimləyici |
| `trade` | İdxal, ixrac, əsas təchizatçı ölkələr, tariflər | UN Comtrade, gömrük, WTO |
| `entry_barriers` | Kapital, icazələr, miqyas, brend, paylama şəbəkəsinə giriş | yuxarıdakıların sintezi |
| `trends` | Texnologiya, istehlak vərdişləri, tənzimləmə dəyişiklikləri | sahə nəşrləri, elmi ədəbiyyat |
| `risks` | Valyuta, siyasi, təchizat, tələb, tənzimləmə riskləri | mərkəzi bank, IMF, sanksiya siyahıları |

## coverage.json formatı
```json
{"type": "market",
 "items": {
   "market_size": {"status": "found",
     "methods": [{"method": "top_down", "value": "212,5"}, {"method": "bottom_up", "value": "186"}],
     "reconciliation": "Yuxarıdan-aşağı rəsmi dövriyyədən, aşağıdan-yuxarı mağaza sayı × orta satışdan; 13% fərq qeyri-rəsmi satışdan gəlir, baza kimi aşağıdan-yuxarını götürürük"},
   "pricing": {"status": "partial", "searched": ["rəqib saytları: çoxu qiymət göstərmir", "elan saytları"], "languages": ["az", "ru", "en"]},
   "segments": {"status": "not_found", "searched": ["milli statistika: seqment bölgüsü yoxdur", "sahə assosiasiyası: hesabat pulludur"], "languages": ["az", "en"]}
 }}
```

## Bazar həcmi: ən azı iki üsul (skript məcbur edir)
`market_size` `found`-dursa, `methods`-də ən azı iki **fərqli** üsul olmalıdır; hər birinin `value`-su `findings.json`-da fakt və ya təxmin dəyəridir, `reconciliation` isə fərqi və hansına niyə etibar etdiyini izah edir. Üsullar:
- `official_statistic`: statistika qurumunun bazar rəqəmi (nadir hallarda birbaşa olur);
- `top_down`: daha geniş məcmu × pay (məs. pərakəndə dövriyyə × kateqoriyanın payı);
- `bottom_up`: alıcı sayı × tezlik × orta çek, və ya satış nöqtəsi sayı × orta dövriyyə;
- `apparent_consumption`: istehsal + idxal − ixrac (ticarət datası ilə);
- `per_capita_analogue`: oxşar ölkənin adambaşına istehlakı × əhali (gəlir fərqi ilə düzəldilmiş);
- `leader_share`: liderin gəliri ÷ bazar payı;
- `supply_side`: təchizatçıların cəmi satışı.
İkinci üsul mümkün deyilsə, `status: "partial"` yaz və `searched`-də səbəbi göstər. Bir rəqəmə "bazar həcmi" demə.

## Qaydalar
- `found`: bölmədə ən azı bir təsdiqlənmiş tapıntı var. `partial`: bəzi suallar cavabsızdır. `not_found`: mənbəli cavab yoxdur.
- `partial` və `not_found` üçün `searched`-də ən azı iki konkret axtarış yeri və nəticəsi yaz. "Axtardım, tapmadım" yetərli deyil. `searched`-də rəqəm yazma (rəqəm tapıntıdır).
- `languages`: həmin bölmə üçün axtardığın dillər, ən azı iki (yerli dil, ingilis, regionun ortaq dili: MDB üçün rus, ərəb ölkələri üçün ərəb, Latın Amerikası üçün ispan). İkinci dil mənasızdırsa, `languages_note`-da səbəbini yaz.
- Tapılmayan bölməni təxminlə doldurma. Hesabatın boşluqlar bölməsində yaz və onu doldurmaq üçün nə lazım olduğunu göstər (ödənişli hesabat, sorğu, müsahibə, yerli ekspert).
- Heç bir bölməni "uyğun deyil" deyə atma; uyğun deyilsə, `not_found` yaz və səbəbini `searched`-də izah et.
- Bölmələri subagentlərə paylaya bilərsən; yekunda `fact-checker` hər əsas rəqəmi yenidən yoxlayır.

Başqa növlərin (`business`, `company`, `academic`, `legal`, `technical`, `policy`, `due_diligence`, `target_markets`) məcburi bölmələri `research-types`-dadır. Qarışıq sualda `"type": ["market", "legal"]` yaz; skript hər iki siyahını tələb edir. Heç biri uyğun deyilsə (`"type": "other"`), `items` sənin alt suallarındır, ən azı üç.

Başqa bölmələr: çərçivələr üçün `business-analysis`, ölkə seçimi üçün `target-markets`, mənbə qiymətləndirməsi üçün `source-quality`.
