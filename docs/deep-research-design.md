# Dizayn: minlərlə mənbəni tarayan dərin araşdırma (v0.7, təklif)

Status: **1-ci mərhələ yazılıb (v0.7), hədəflərə hələ çatılmayıb.** İlk real sınaqda (Körfəzdə fındıq): 3 649 sənəd tarandı, amma hesabatdakı 245 faktdan yalnız 9-u korpusdan gəldi, əsas rəqəmlərin 0%-i ikinci mənbə ilə təsdiqləndi (hədəf 50%), xərc 29 dollar oldu (hədəf 25). Müstəqil tənqid: `tests/RESULTS.md`.

## 1. Problem

v0.6 dəqiqdir (9 real hesabatda 348/348 fakt mənbədə təsdiqləndi), amma dərinliyi təsadüfidir. Son 9 sessiyanın ölçüləri:

| Hesabat | Veb axtarış | Oxunan səhifə | İstinad edilən domen | Əsas rəqəm 2-ci mənbə ilə |
|---|---|---|---|---|
| business | 84 | 238 | 17 | 1/5 |
| mixed (bazar + hüquq) | 48 | 240 | 10 | 3/28 |
| due diligence | 38 | 159 | 16 | 2/8 |
| academic | 22 | 82 | 15 | 0/3 |
| policy | 17 | 49 | 5 | 4/12 |
| technical | 15 | 54 | 4 | 4/12 |
| legal | 11 | 92 | 3 | 0/12 |
| company | 5 | 24 | 2 | 0/12 |
| target markets | 1 | 28 | 2 | 0/22 |

Səbəb: hər səhifəni model özü oxuyur. Bu baha başa gəlir: bir sessiyada 50–240 səhifə üçün 5–12 dollar. Neçə səhifəyə baxmaq lazım olduğuna da model özü qərar verir. 114 əsas rəqəmdən yalnız 14-ü (12%) müstəqil ikinci mənbə ilə təsdiqlənib.

## 2. Məqsəd

**Minlərlə mənbəni skript tarasın, yüzlərlə keçidi model oxusun, hesabatda onlarla mənbə göstərilsin.** Dəqiqlik qaydaları dəyişmir: hər rəqəm hərfi sitatla, hər sitat canlı mənbədə yoxlanılır.

Uğur meyarları (eyni 9 sual üzrə ölçülür):
- hər araşdırmada ən azı 1 000 unikal sənəd taranır, ən azı 50 domendən;
- əsas rəqəmlərin ən azı 50%-i müstəqil ikinci mənbə ilə təsdiqlənir (indi 12%);
- `partial` / `not_found` bölmələrin sayı ən azı yarıya enir;
- dəqiqlik düşmür: yoxlama yenə 100% keçir, müstəqil auditdə hesablama səhvi 0;
- model xərci bir araşdırma üçün 25 dollardan çox olmur.

## 3. Arxitektura

```
sual
 └─ 1. PLAN (model)        alt suallar, hər biri üçün 3 dildə 5–15 sorğu  ->  plan.json
 └─ 2. TOPLAMA (skript)    plan -> mənbə API-ləri -> URL siyahısı (minlərlə)       harvest.py
 └─ 3. ENDİRMƏ (skript)    paralel, domen başına limit, robots.txt, keş -> mətn   harvest.py
 └─ 4. İNDEKS (skript)     SQLite FTS5 korpusu: sənəd, keçid, dil, domen, tarix   corpus.db
 └─ 5. SIRALAMA (skript)   BM25 + rəqəm/vahid yaxınlığı + mənbə səviyyəsi           corpus_search.py
 └─ 6. OXUMA (model)       bölmə başına subagent, ən yaxşı 20–40 keçidi oxuyur
 └─ 7. BOŞLUQ DÖVRƏSİ      partial bölmələr üçün yeni sorğular -> 2-ci addıma qayıt (ən çoxu 3 dövrə)
 └─ 8. TƏSDİQ AXTARIŞI     hər əsas rəqəm üçün korpusda eyni rəqəmi başqa domendə axtar (skript)
 └─ 9. MÖVCUD AXIN         findings.json -> fact-checker -> critic -> verify_report.py
```

### 3.1 Mənbə adapterləri (hamısı açarsız, bu konteynerdə sınanıb: 2026-11-29)

| Adapter | Nə verir | Sınaq |
|---|---|---|
| OpenAlex | elmi əsərlər, abstrakt API-dən (səhifə endirmədən) | işləyir, sorğuya 200 nəticə/səhifə |
| Crossref | DOI metadatası, nəşriyyat linkləri | işləyir |
| PubMed E-utilities | tibbi ədəbiyyat, abstraktlar | işləyir |
| Dünya Bankı, UN Comtrade, Eurostat | statistik sıralar (JSON) | Dünya Bankı işləyir; Comtrade bəzən 429 verir, təkrar cəhd v0.6-da var |
| Vikipediya API | ümumi kontekst, **yalnız istinadlarını izləmək üçün**; rəqəm mənbəyi kimi yox | işləyir |
| Rəsmi saytların `sitemap.xml`-i | `research-data/sources/<ISO2>.md`-dəki qurumların bütün səhifələri | qurumdan asılıdır |
| Agentin `WebSearch` nəticələri | ümumi veb (sorğu başına ~10 URL) | işləyir |
| Wayback Machine | silinmiş (404, 410) və ya cavab verməyən səhifənin arxiv nüsxəsi; 403 ilə rədd edən sayt üçün istifadə olunmur | API işləyir; real sınaqda nüsxə götürülməyib |
| İstinad izləmə | tapılan səhifələrdəki linklər, 1–2 addım dərinliyə qədər | skriptdə |
| GDELT (dünya xəbərləri), Common Crawl | çox böyük həcm | **bu konteynerdən əlçatmaz** (bağlantı kəsildi); başqa mühitdə yenidən sınamaq |

**Çox motorlu axtarış, açarsız (həyata keçirilib: `scripts/searx_search.py`, `docs/searxng.md`).** Yerli SearXNG vasitəsilə Yandex, Bing, DuckDuckGo, Naver və region motorları. Ölçü (2026-11-29): 4 sorğu (az/ru/en) 184 unikal URL və 131 domen verdi; motorlar demək olar ki üst-üstə düşmür, cəmi 2 URL ortaqdır. Google, Brave və Mojeek bulud IP-sindən bloklandı.

**Ödənişli veb axtarış API-si** (Brave, Tavily, Serper və s.) seçimlidir və `.env`-dəki açarla qoşulur. O olmadan ümumi vebdən URL axını agentin `WebSearch`-ü ilə məhdudlaşır: hər sorğuya təxminən 10 nəticə. Elmi, statistik və rəsmi mənbələrdə minlərlə sənəd isə açarsız da əldə edilir.

### 3.2 Endirmə qaydaları
- `robots.txt`-ə əməl edir. Bloklanan mənbəni keçməyə çalışmır: User-Agent və ya Referer dəyişdirmir, pullu divardan keçmir.
- Domen başına ən çoxu 1 sorğu/saniyə və 2 paralel bağlantı. Ümumi paralellik 16–32.
- Keş: eyni URL 24 saat ərzində yenidən endirilmir.
- Mətn yalnız iş qovluğunda saxlanılır (`research-data/corpus.db`) və paylaşılmır.

### 3.3 Korpus sxemi (SQLite, standart kitabxana)
- `docs(id, url, final_url, domain, tier, lang, title, fetched_at, status, kind[html|pdf|api], text_len)`
- `passages(doc_id, n, text)` + `passages_fts` (FTS5): 150–300 sözlük keçidlər.
- `numbers(doc_id, passage_n, raw, value_num, unit_hint)`: v0.6-dakı ədəd tanıyıcı ilə çıxarılır.
- `queries(id, section, lang, text, source, n_results, round)`: axtarış jurnalı.

### 3.4 Sıralama
`bal = BM25(keçid, bölmə sorğuları) × səviyyə çəkisi (1-ci 1,0 … 6-cı 0,3) × (rəqəm və vahid sorğuya uyğundursa 1,5) × təzəlik`. Model hər bölmə üçün yalnız ən yaxşı 20–40 keçidi görür. Keçidin URL-i və hərfi mətni birlikdə verilir, ona görə sitat birbaşa mənbədən gəlir və yoxlamadan keçir.

### 3.5 Skript tərəfindən məcburi edilənlər (`verify_report.py`)
- `quality.md`-də yeni sətir: **tarandı / oxundu / istinad edildi** (məsələn, 2 340 / 310 / 41); unikal domen sayı, dillər, dövrə sayı.
- Hər bölmə üçün ən azı N sorğu (defolt 5) və ən azı 2 dil, əgər ölkə ingilisdilli deyilsə. `queries` cədvəlindən yoxlanılır.
- Əsas rəqəmin korpusda başqa domendə eyni dəyəri varsa, amma `corroboration` boşdursa: "TƏSDİQ İMKANI İSTİFADƏ EDİLMƏYİB".

## 4. Vaxt və xərc (təxmin; ölçülmüş əsaslarla)

Ölçülüb (bu konteyner, 2026-11-29): 16 paralel axınla 60 nəşriyyat səhifəsi 13,8 saniyədə endi, 55%-i uğurlu oldu. Bu, təxminən 4 URL/saniyədir. OpenAlex 200 nəticəlik səhifəni ~1,9 saniyəyə verir.

| Mərhələ | 1 000 sənəd | 5 000 sənəd |
|---|---|---|
| Toplama (API-lər) | ~1 dəq | ~3–5 dəq |
| Endirmə (domen limiti ilə) | ~5–8 dəq | ~25–40 dəq |
| İndeks və sıralama | < 1 dəq | ~2 dəq |
| Model oxuması (300 keçid, paralel subagentlər) | ~15–30 dəq | eyni (keçid sayı sabitdir) |
| **Model xərci** | **~8–20 dollar** | **~8–20 dollar** |

Model xərci sənəd sayı ilə artmır, oxunan keçid sayı ilə artır. Taranan sənədlərin sayını artırmaq yalnız vaxt aparır.

## 5. Risklər

- **Sənədlərin təxminən 45%-i endirilmir** (pullu divar, bot qoruması). Elmi işlərdə abstrakt API-dən gəlir, qalanlarında Wayback yoxlanılır. Hesabatda neçəsinin bloklandığı göstərilir.
- **Kəmiyyət keyfiyyəti əvəz etmir.** Səviyyə çəkisi və köçürmə aşkarlanması (v0.6) saxlanılır: eyni press-relizi təkrarlayan 50 sayt 50 təsdiq sayılmır.
- **Disk:** 5 000 sənəd təxminən 200–500 MB edir. Korpus iş qovluğunda saxlanılır və köhnələri silmək olar.
- **Etik və hüquqi:** `robots.txt`, sürət limiti, bloklanan mənbələr keçilmir, mətn paylaşılmır. Şəxsi məlumat sahələri (fiziki şəxslər) korpusdan axtarılmır.

## 6. Mərhələlər

1. **v0.7a:** `harvest.py` + `corpus.db` + `corpus_search.py`; açarsız adapterlər; `quality.md`-də tarandı/oxundu/istinad sayları. Sınaq: elmi və siyasət ssenariləri, çünki pulsuz API-lər orada ən güclüdür.
2. **v0.7b:** boşluq dövrəsi, avtomatik təsdiq axtarışı, bölmə başına paralel subagentlər. Sınaq: 9 ssenarinin hamısı, v0.6 ilə müqayisə (cədvəl 1).
3. **v0.7c (seçimli):** ödənişli veb axtarış API adapteri (açar `.env`-də).

## 7. Qərar lazımdır

1. Mərhələ 1-ə başlamaq olarmı?
2. Ödənişli veb axtarış API-si (v0.7c) indi planlansın, yoxsa sonra?
3. Bir araşdırma üçün vaxt həddi: 30 dəqiqə uyğundurmu, yoxsa daha uzun (5 000+ sənəd üçün ~1 saat)?
