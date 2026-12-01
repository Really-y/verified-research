---
name: global-regional-research
description: Use for research that spans the world or a region instead of one country - global market size and structure, regional markets (GCC, EU, EAEU, CIS, South Caucasus, Central Asia, ASEAN, MENA, Africa, Latin America), cross-country rankings, or "where in the world / region is the opportunity". Always used together with research-method.
---

# Qlobal və regional araşdırma

> **Əvvəlcə `research-method`.** Tapıntı formatı, sitat qaydası və yoxlama oradadır. O yüklənməyibsə, indi çağır.

Tək ölkə araşdırmasından fərqi: rəqəmlər **toplanır və müqayisə olunur**. Səhvlərin çoxu toplama zamanı yaranır.

## Əhatə siyahısı (`"type": "global_market"`, skript məcbur edir)
| Açar | Sual |
|---|---|
| `scope_definition` | Məhsulun dəqiq tərifi (HS/ISIC/NACE kodu), coğrafiya (üzv ölkələrin siyahısı), il. Regionun tərifi mənbədən-mənbəyə dəyişir (MENA, "Avropa"): hansı siyahını götürdüyünü yaz |
| `global_size` | Dünya üzrə həcm: dəyər və miqdar; iki üsulla (ticarət + istehsal balansı, və ya yuxarıdan-aşağı + ölkələrin cəmi) |
| `regional_breakdown` | Region və ya ölkələr üzrə bölgü; **cəm ümumi rəqəmə bərabərdirmi** (yoxla, fərqi izah et) |
| `growth` | 5 illik dinamika: nominal, real və miqdar ayrıca; proqnoz varsa kimin |
| `top_countries` | Ən böyük 5–10 istehsalçı, ixracatçı, idxalçı, payları ilə |
| `trade_flows` | Əsas axınlar (kimdən kimə), yenidən ixrac mərkəzləri (BƏƏ, Niderland, Sinqapur) ayrıca |
| `key_players` | Qlobal və regional əsas şirkətlər; konsentrasiya (ilk 5-in payı) |
| `pricing` | Dünya qiyməti və ya vahid dəyər (dəyər ÷ miqdar), regionlar üzrə fərq |
| `regulation_trade_policy` | Tariflər, ticarət sazişləri, qeyri-tarif tədbirləri, sanksiyalar |
| `trends_drivers` | Tələb və təklifi dəyişən amillər, mənbəsi ilə |
| `risks` | Valyuta, geosiyasi, təchizat, iqlim, tənzimləmə |
| `opportunity` | Hansı regionda və seqmentdə boşluq var: faktlardan çıxan nəticə, ayrıca "Təhlil" bölməsində |

Regional sualda (bir region, bir neçə ölkə) eyni siyahı işlədilir: `global_size` regionun ümumi həcmidir.

## Toplama və müqayisə qaydaları
1. **Bir mənbə, bir il, bir valyuta.** Ölkələri müqayisə edəndə hamısı üçün eyni beynəlxalq mənbəni götür (UN Comtrade, Dünya Bankı, Eurostat). Milli mənbələri dərinləşdirmə üçün işlət, müqayisə cədvəlinə qarışdırma.
2. **Güzgü data.** İxracatçının bildirdiyi ixrac ilə idxalçının bildirdiyi idxal fərqlənir (CIF/FOB, yenidən ixrac, gecikmə). Hansını götürdüyünü yaz; böyük fərqi ayrıca göstər.
3. **Yenidən ixrac.** Ticarət mərkəzlərinin idxalı son istehlak deyil. Xalis idxalı (idxal − yenidən ixrac) hesabla.
4. **Regional cəm.** Region rəqəmi üzvlərin cəmidirsə, çatışmayan ölkələri (data vermir) adbaad yaz. Regiondaxili ticarəti iki dəfə sayma.
5. **Valyuta.** Cari ABŞ dolları müqayisə üçün; real artım üçün sabit qiymət və ya miqdar. Adambaşına müqayisədə PPP ilə nominalı qarışdırma.
6. **Araşdırma şirkətlərinin "qlobal bazar X mlrd" rəqəmi** 4-cü səviyyədir və çox vaxt bir-birindən iki dəfə fərqlənir. Əsas rəqəm kimi işlətmə; işlədirsənsə, ən azı ikisini yanaşı göstər və tərif fərqini yaz.
7. **Dil.** Hər region üçün yerli dildə axtar: Körfəz üçün ərəb, MDB üçün rus, Latın Amerikası üçün ispan və portuqal. `deep-research` planında hər dil ayrıca sorğudur.

## Mənbələr
`${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/regions.md`: regionların üzv siyahısı, regional statistika qurumları və statusları. Hər ölkə üçün ölkə mənbə xəritəsi qaydası qüvvədədir (`research-method`, addım 2): müqayisə cədvəlindəki hər ölkənin `country` kodu tapıntıda yazılır.

## Təhlil
- Bazarın harada böyüdüyü: həcm × artım matrisi (böyük və böyüyən, böyük və durğun, kiçik və sürətli).
- Konsentrasiya: ilk 3 ölkənin və ilk 5 şirkətin payı; kiçik oyunçu üçün giriş real olan yerlər.
- İstifadəçinin mövqeyi varsa (məhsul, ölkə), onun üçün əlçatan pay: logistika, tarif, mövcud ticarət əlaqələri ilə. Ölkə seçimi üçün `target-markets`.

Böyük sualda `deep-research` ilə işlət: hər region və ya bölmə ayrıca subagentə gedir.
