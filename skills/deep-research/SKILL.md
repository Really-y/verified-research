---
name: deep-research
description: Use when the user asks for deep, exhaustive or wide research ("deep research", "look at thousands of sources", "find everything", "dərin araşdırma", "minlərlə mənbə"), or when a normal run left many coverage sections partial. Orchestrates a script-driven harvest of thousands of sources into a local corpus, parallel specialist subagents per section, gap rounds and cross-source corroboration. Always used together with research-method.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/corpus_search.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify_report.py" *)
---

# Dərin araşdırma (orkestrator)

> **Əvvəlcə `research-method` və `research-types`.** Tapıntı formatı, sitat qaydası, əhatə siyahısı və yoxlama oradadır. Bu skill onların üstünə **genişlik** əlavə edir: minlərlə mənbəni skript tarayır, sən yalnız ən uyğun keçidləri oxuyursan.

Sən orkestratorsan: planı qurursan, skriptləri işə salırsan, bölmələri subagentlərə paylayırsan, boşluqları bağlayırsan. Səhifələri tək-tək özün oxuma.

## 1. Plan (`research-data/plan.json`)
`coverage.json`-dakı hər bölmə üçün 4–8 sorğu yaz. Sorğular:
- **ən azı 2–3 dildə**: ölkənin dili, regionun ümumi dili (MDB üçün rus, Körfəz üçün ərəb), ingilis;
- fərqli bucaqlardan: rəsmi termin, gündəlik ifadə, qurum adı + göstərici, HS kodu və ya qanun nömrəsi;
- elmi suallarda ingiliscə akademik terminlərlə (OpenAlex və PubMed üçün).

**`topic` məcburidir:** araşdırmanın əsas mövzusu (məhsul, sahə, texnologiya) bütün dillərdə. Toplayıcı bu sözlərdən heç birini ehtiva etməyən sənədi indeksə salmır (real sınaqda korpusun ~80%-i mövzudan kənar idi).

```json
{"country": "GE", "topic": ["bottled water", "mineral water", "минеральная вода", "მინერალური წყალი", "mineral su"],
 "sections": {
  "trade": {"queries": ["Georgia mineral water exports 2025", "экспорт минеральной воды Грузия 2025", "მინერალური წყლის ექსპორტი 2025"]},
  "regulation": {"queries": ["..."]}}}
```

Regional və ya qlobal sualda `"country"` əvəzinə `"countries": ["SA", "AE", "QA"]` yaz: rəsmi sayt axtarışı hər ölkənin mənbə xəritəsindən bərabər pay götürür.

## 2. Toplama (model işləmir, 5–15 dəqiqə)
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py" --plan research-data/plan.json --max-docs 2500 --time 600 --wiki-langs en,ru
```
- Mənbələr: çox motorlu axtarış (`.env`-də `SEARXNG_URL` varsa: Yandex, Bing, DuckDuckGo, Naver), **rəsmi qurum saytlarında hədəfli axtarış** (ölkə mənbə xəritəsindəki domenlər üzrə `site:` sorğuları; xəritə nə qədər dolu olsa, ilkin mənbə o qədər çox olur), OpenAlex, PubMed, Vikipediya istinadları.
- Silinmiş və ya cavab verməyən səhifə (404, 410, 5xx) üçün Internet Archive nüsxəsi avtomatik axtarılır və `web.archive.org` URL-i ilə saxlanılır; hesabatda arxiv nüsxəsi olduğunu və tarixini yaz.
- `WebSearch` ilə tapdığın URL-ləri fayla yazıb əlavə et: `--urls research-data/urls.txt --section <bölmə>`.
- İstifadəçinin öz faylları (ödənişli hesabat, PDF): `--local-dir <qovluq> --section <bölmə>`.
- Skript `robots.txt`-ə əməl edir və bloklanan səhifəni keçmir. Sən də keçməyə çalışma.
- Elmi olmayan sualda `--sources searx,official,wikipedia` yaz ki, korpus elmi məqalələrlə dolmasın (`official`-ı çıxarma: rəsmi saytlardakı hədəfli axtarış odur).
- **Əvvəlcə ölkə mənbə xəritələrini yaz** (`research-method`, addım 2), sonra toplamanı işə sal: rəsmi sayt axtarışı xəritədəki domenləri oxuyur.

## 3. Bölmələri paralel payla
Hər bölmə (və ya 2–3 yaxın bölmə) üçün **bir mesajda** uyğun subagenti çağır (`research-types` cədvəli). Hər birinə ver: sual, ölkə, dövr, bölmənin sualları və bu təlimat:

> Korpusda axtar: `python3 "<plugin>/scripts/corpus_search.py" search "<sorğu>" --section <bölmə> -k 30` (fərqli dillərdə və ifadələrlə 5–10 dəfə). Ən yaxşı keçidlərin mənbəyini `fetch_text.py` ilə canlı aç və sitatı oradan götür. `api-abstract` nəticəsində sitatı nəşr səhifəsindən götür. Tapıntıları JSON kimi qaytar; tapılmayanı və hansı sorğuları sınadığını yaz.

Plugin yolunu (`${CLAUDE_PLUGIN_ROOT}`-un açılmış halını) subagentə tam yolla yaz.

## 4. Boşluq dövrəsi (ən çoxu 3 dövrə)
Subagentlər qayıdanda `coverage.json`-u yenilə. `partial` və `not_found` bölmələr üçün:
1. niyə tapılmadığını yaz (yanlış termin? başqa dil? data dərc olunmur?);
2. **yeni** sorğular yaz (subagentlərin tapdığı qurum adları, hesabat adları, terminlərlə) və `harvest.py --query "..." --section <bölmə>` ilə əlavə et;
3. həmin bölməni yenidən subagentə ver.
Dövrə yeni mənbə gətirmirsə, dayan: bölmə `not_found` qalır və harada axtardığın yazılır. Rəqəm uydurma.

## 5. Çarpaz təsdiq
Skript 1–2 səviyyəli əsas rəqəm üçün ikinci mənbə tələb etmir, amma dərin araşdırmanın məqsədi budur: **hər əsas rəqəm üçün təsdiq axtar**, tapılmayanlar keyfiyyət xülasəsində "tək mənbəyə söykənən" kimi görünür. Hər əsas rəqəm (`"key": true`) üçün:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/corpus_search.py" corroborate "<dəyər, mənbədəki yazılışla>" --exclude <əsas mənbənin domeni>
```
Xam API rəqəmi (`1399043.46`) başqa saytda belə yazılmır. `--context "<göstəricinin sözləri bir neçə dildə, ölkə adı>"` verəndə skript yuvarlaqlaşdırılmış və miqyası dəyişdirilmiş variantları da axtarır (`1 399`, `1.40`), yalnız rəqəmin yanında kontekst sözləri varsa. Bunlar **namizəddir**: real sınaqda (Körfəz fındıq korpusu, 8 nümunə) heç biri həqiqi təsdiq çıxmadı. Hər birini canlı aç və göstəricinin, ilin, vahidin eyni olduğunu yoxla. Ticarət datasında müstəqil təsdiq **güzgü datadır** (tərəfdaş ölkənin bildirdiyi rəqəm) və ya milli statistika. Dəyər ən azı 4 rəqəmli olmalıdır. Nəticədə `ifadə ... ilə eynidir` qeydi olan sayt surətdir, təsdiq deyil. Başqa domendə tapılırsa, onu canlı yoxla və `corroboration`-a əlavə et. Diqqət: eyni press-relizi təkrarlayan saytlar müstəqil təsdiq deyil; rəqəmi **özü ölçən** və ya fərqli üsulla alan mənbə axtar. Fərqli rəqəm tapılırsa, `discrepancy_note` yaz və hər ikisini göstər.

## 6. Yekun
`research-method`-un 10–13-cü addımları: `fact-checker`, hesabat, `critic`, cavablar, hesabatın tənqiddən sonra yenilənməsi, `verify_report.py`. Skript `quality.md`-yə korpus sətrini özü yazır (taranan sənəd, domen, sorğu sayı); hesabatın "Metod" bölməsində də bu rəqəmləri göstər: **tarandı / oxundu / istinad edildi**.

## Təxminlər
Təxminin `inputs` sahəsindəki hər rəqəm bir fakt tapıntısının dəyəri olmalıdır; öz fərziyyən `assumptions` siyahısına gedir və keyfiyyət xülasəsində insana göstərilir. Hədləri, sayğacları və ya cədvəl dəyərlərini "təxmin" kimi yazıb hesabata keçirmə: onlar ya mənbəli faktdır, ya da hesabatda olmamalıdır.

## Hədlər
- Kəmiyyət sübut deyil: 50 saytın təkrarladığı rəqəm bir mənbədir. Mənbə səviyyəsi qaydaları dəyişmir.
- Korpus keşdir. Hesabata düşən hər sitat canlı mənbədə yoxlanılır.
- Fiziki şəxslər haqqında şəxsi məlumat toplanmır (`research-types`).
