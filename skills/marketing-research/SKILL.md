---
name: marketing-research
description: Use for marketing research - audience and segments, positioning, competitor messaging and advertising, channel choice, search demand and keywords, content and social benchmarks, ad cost benchmarks, pricing perception, or planning a campaign or go-to-market for a product in any country. Used together with research, which holds the fact and citation rules.
---

# Marketinq araşdırması

> **Əvvəlcə `deepsearch-harness:research`.** Standart yolda bu skill yalnız **sual və meyar siyahısıdır**: faktlar `research` qaydası ilə (`ev/*.json`, `[[id]]`) yazılır. Aşağıdakı `coverage.json`, `findings.json`, `brief.json`, token, subagent və skript tələbləri yalnız istifadəçi audit səviyyəsi istəyəndə (`research-method`) qüvvədədir.

Marketinq araşdırmasında rəqəmlərin çoxu **təxmini alətlərdən** gəlir (trafik, axtarış həcmi, reklam xərci). Qayda: alətin rəqəmini ölçülmüş fakt kimi yazma; mənbə səviyyəsini və ölçmə üsulunu göstər.

## Əhatə siyahısı (`"type": "marketing"`, skript məcbur edir)
| Açar | Sual | Mənbələr |
|---|---|---|
| `audience` | Kim alır: demoqrafiya, gəlir, yer, sayı. Seqmentlər və ölçüləri | milli statistika, sorğular |
| `needs_behavior` | Niyə alır, necə qərar verir, nə mane olur; alış yolu | rəylər, forumlar, sorğular (`researcher`, `Sahə: customer`) |
| `search_demand` | İnsanlar nə axtarır: açar sözlər, mövsümilik, dillər (yerli dil, rus, ingilis) | Google Trends (nisbi), Yandex Wordstat (MDB), axtarış təklifləri |
| `competitors_messaging` | Rəqiblər nə vəd edir: şüar, əsas mesaj, təklif, qiymət təqdimatı | rəqib saytları, reklam kitabxanaları (`researcher`, `Sahə: competitor`) |
| `competitors_channels` | Rəqiblər harada aktivdir: sosial şəbəkələr, izləyici sayı, paylaşım tezliyi, aktiv reklamlar | açıq profillər, Meta Ad Library, Google Ads Transparency |
| `channels` | Bu auditoriyaya hansı kanalla çatmaq olur: platformaların ölkədəki istifadəçi sayı, yaş bölgüsü | DataReportal (ilkin mənbəsini izlə), StatCounter, milli İKT sorğusu |
| `cost_benchmarks` | Reklam qiymətləri: CPM, CPC, təsir edənlərin (influencer) qiymətləri; ölkə və sahə üzrə | platforma sənədləri, agentlik hesabatları (4-cü səviyyə, tarixi ilə) |
| `positioning` | Boş mövqe haradadır: rəqiblərin tutmadığı vəd, seqment və ya qiymət nöqtəsi | yuxarıdakıların sintezi |
| `pricing_perception` | Qiymətə münasibət: rəylərdə "baha/ucuz", endirim vərdişi, ödəmə üsulları | rəylər, elan saytları |
| `regulation` | Reklam qaydaları: sahə məhdudiyyətləri (dərman, alkoqol, maliyyə), dil tələbi, məlumat qorunması | rəsmi qanunvericilik |
| `measurement` | Uğuru nə ilə ölçmək: əsas göstəricilər və sahə üzrə adi səviyyələr (dönüşüm, CAC) | sahə hesabatları (tarixi və nümunəsi ilə) |

## Qaydalar
1. **Nisbi ilə mütləqi qarışdırma.** Google Trends 0–100 indeksdir, axtarış sayı deyil. İki ölkənin indeksini birbaşa müqayisə etmə.
2. **Alət təxminləri** (Similarweb trafiki, açar söz həcmləri, reklam xərci təxminləri) 4-cü səviyyədir və əsas rəqəm ola bilməz; iki alət uyğun gəlirsə belə, ikisi də modeldir.
3. **"İstifadəçi sayı" reklam əhatəsidir.** DataReportal-ın sosial media rəqəmləri platformaların reklam alətindən gəlir: hesab sayıdır, unikal insan deyil. Belə də yaz.
4. **Rəqib reklamları** an şəklidir: baxış tarixini yaz. Reklam kitabxanaları avtomatik oxunmursa (403), "tapılmadı" yaz və istifadəçinin brauzerdə baxa biləcəyi linki ver; uydurma.
5. **Rəylər sübut yox, siqnaldır.** Sitat gətir, sayını yaz ("47 rəydən 12-si çatdırılmadan şikayət edir"), ümumiləşdirmə.
6. **Fiziki şəxslər:** fərdi istifadəçi profillərini toplama. Yalnız şirkət səhifələri və ümumiləşdirilmiş, adsız rəylər.
7. **Yerli platformalar.** Ölkəyə görə dəyiş: MDB-də Telegram, VK, Yandex; Çində WeChat, Douyin; Yaponiyada LINE; Koreyada Naver, Kakao.

## Təhlil (hesabatın "Təhlil" bölməsi)
- **Seqment × kanal × mesaj cədvəli:** hər seqmentə hansı kanalla, hansı vədlə.
- **Mövqe xəritəsi:** rəqiblər iki ox üzrə (məsələn, qiymət və ixtisaslaşma); boş sahə.
- **Büdcə ssenarisi (TƏXMİN):** əhatə = büdcə ÷ CPM × 1000; klik = büdcə ÷ CPC; müştəri = klik × dönüşüm. Üç ssenari, hər giriş mənbəli və ya açıq fərziyyə kimi. Hesablamanı kodla apar.
- **İlk 90 gün üçün sınaq planı:** hansı fərziyyə, hansı kanalda, hansı göstərici ilə yoxlanılır. Tövsiyələrin əminlik səviyyəsini yaz.

Mənbələr və statusları: `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/regions.md` (Marketinq bölməsi). Bazarın özü üçün `market-research`, rəqib izləmə üçün `competitor-watch`.
