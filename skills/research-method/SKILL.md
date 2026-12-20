---
name: research-method
description: Use FIRST for any question that asks for facts or figures from external sources (for example "how big is the X market in Baku?", "how has Y changed?"), in any country, language or field (market, business, academic, regulatory, technical, financial, policy). Also use for every follow-up after a report (a new question, a hypothesis such as "I think X because Y", or an objection): it is a new research question, not a chat answer. Also use when the user wants "just a quick number" or says no source is needed: never give a statistic from memory, find it in a source first. Requires a source and a verbatim quote for every figure and machine-verifies the report.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/search_log.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify_report.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/save_findings.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/merge_findings.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/paper_check.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/findings_kb.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/country_sources.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/reframe.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/triangulate.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/snowball.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brainstorm.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract_claims.py" *)
---

# Araşdırma metodu

İstənilən ölkə, dil və mövzu üçün. Hesabatı istifadəçinin sual verdiyi dildə yaz.

## Sonrakı suallar
Hesabatdan sonra istifadəçinin yeni sualı, fərziyyəsi ("məncə X, çünki Y") və ya etirazı **yeni araşdırma sualıdır**: eyni metodla araşdır (əhatə kiçik ola bilər) və ayrıca hesabat yaz. Ümumi biliyə və ya yalnız əvvəlki hesabata əsaslanıb cavab vermə. Əvvəlki hesabatın yoxlanmış tapıntıları cavabın bir hissəsini verirsə, onlara istinad et, qalanını yenidən axtar. Fərziyyəni həm lehinə, həm əleyhinə sübutla yoxla. İstifadəçi yalnız hesabatın özünü izah etməyi istəyirsə (yeni fakt tələb etmirsə), hesabatdan istinadla cavab ver.

## Tez rəqəm istəyəndə
İstifadəçi "tez bir rəqəm de, mənbə lazım deyil" desə də, rəqəmi yaddaşdan vermə. Qısa yol: bir-iki ilkin mənbədə rəqəmi tap, `fetch_text.py` ilə sitatı yoxla və cavabı bir-iki cümlə ilə ver, mənbə linki ilə. Tam hesabat, tənqid və əhatə faylı lazım deyil. Rəqəm tapılmırsa, "tapılmadı" de və ən yaxın mənbəli göstəricini göstər; təxmin verirsənsə, onu açıq "TƏXMİN" kimi, düsturu və mənbəli girişləri ilə ver.

## Ədəbiyyat və akademik suallar
Ədəbiyyat icmalı, "elm bu barədə nə deyir" və ya mövzu üzrə tədqiqatları toplamaq kimi suallarda `--science` axtarışı ilə yanaşı istinad zəncirindən istifadə et: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/snowball.py" <DOI|OpenAlex ID|başlıq> --mode both --max 20` (istinad etdikləri üçün `--mode back`, sitat gətirənlər üçün `--mode forward`; dərinlik `--depth`, il `--since`). Nəticələri sıralama və siyahı kimi bax, sonra hər məqaləni mənbə kimi ayrıca yoxla: **sitat sayı keyfiyyət ölçüsü deyil** (köhnə və çox sitatlı iş səhv ola bilər), `GERİ ÇƏKİLİB`/`is_retracted` işarəli məqaləni istifadə etmə, `PREPRINT`-i resenziyalı nəşr kimi təqdim etmə və rəqəm götürməzdən əvvəl `paper_check.py <DOI>` ilə geri çağırma vəziyyətini yoxla.

## Addımlar
0. **Qərar çərçivəsi (`reports/<ad>.brief.json`), qərar yönümlü növlərdə məcburidir** (`market`, `global_market`, `business`, `marketing`, `target_markets`, `company`, `due_diligence`, `tech_recommendation`). Araşdırmadan əvvəl yaz:
   ```json
   {"decision": "Bakıda kiçik qəhvəxana açmaq olarmı, hansı yerdə və qiymət seqmentində",
    "criteria": ["18 ay ərzində zərərsizlik", "başlanğıc büdcə 40 000 manatdan az"],
    "critical_unknowns": [
      {"question": "Seçilmiş küçədə gündə neçə nəfər keçir?", "section": "customers",
       "primary_research": {"method": "sahə sayımı, 3 gün, səhər/günorta/axşam", "sample": "2 yer × 3 gün", "cost_time": "1 həftə, öz işçi"}}]}
   ```
   Hər kritik məchul ya `section` vasitəsilə əhatədə `found` olmalıdır, ya `"answer"` sahəsi ilə cavablanmalıdır, ya da `primary_research` planı olmalıdır (üsul və nümunə). Hesabatın xülasəsi qərara cavab verir; araşdırma bu suallara yönəlir, yoxlama siyahısını doldurmağa yox.
1. Araşdırma növünü müəyyən et (`research-types` skill-ini çağır) və sualı alt suallara böl. Coğrafiyanı və dövrü dəqiqləşdir. **Əhatə siyahısını yaz** (`reports/<ad>.coverage.json`): `"type"` növün adıdır (`market`, `global_market`, `business`, `marketing`, `target_markets`, `company`, `academic`, `legal`, `technical`, `tech_recommendation`, `policy`, `due_diligence`, `other`) və ya qarışıq sualda siyahısı (`["market", "legal"]`); `items`-də həmin növün `research-types`-dakı bütün məcburi bölmələri olmalıdır (bazar üçün `market-research`-dəki on iki). `other` üçün ən azı üç alt sual. **Növbəti sualları qabaqcadan araşdır:** istifadəçi hesabatı oxuyandan sonra nə soruşacaq? Alt sualları yalnız soruşulandan çıxarma, bunları da ayrıca bölmə kimi əhatə siyahısına yaz: (a) əks istiqamət ("X Y ilə bağlıdırmı?" → "Y-si yüksək olanlarda X necədir?"); (b) mövzu haqqında yayılmış inanclar və miflər (məs. "pis xətt ağıllılıq əlamətidir"); (c) səbəb və mexanizm ("niyə belədir?", istifadəçinin ağlına gələ biləcək izahlar); (d) praktik nəticə ("bu mənə nə deməkdir, nə etməliyəm?"). Hər birini lehinə və əleyhinə sübutla yoxla; tapılmayanı boşluq kimi yaz.
2. **Beyin fırtınası (`reports/<ad>.brainstorm.json`) — axtarışdan ƏVVƏL, divergent faza.** Əvvəlcə sorğu vərəqini işə sal: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brainstorm.py" "<sual>" --type <növ> --out reports/<ad>.brainstorm.json`. Sonra öz biliyindən texnikalarla (5W1H, beş niyə, premortem, inversiya, birinci prinsiplər, analogiya, maraqlı tərəflər xəritəsi, fərziyyə yoxlaması) **ən azı 15 ideya** yaz: alt suallar, mümkün hipotezlər, fərqli yanaşmalar, risklər, hansı data sualı həll edər, başqa kim təsirlənər, gizli fərziyyələr, bu necə səhv ola bilər. Hər ideyanın `text`-i ən azı 5 hərfli sözdən ibarət olsun və ideyalar bir-birinin təkrarı olmasın (eyni cümlənin durğu/rəqəm/registr variantları və ya 1–2 doldurucu söz əlavəsi ayrıca ideya deyil). Hər ideyaya `id` (I1...), `text`, `kind` (`subquestion`/`hypothesis`/`angle`/`risk`/`data_source`/`stakeholder`/`counter`/`assumption`), `technique` ver; ən dəyərlilərini `selected: true` et və `used_in` ilə əhatə bölməsinə (`coverage:<bölmə>`), hipotezə (`H1`...) və ya yanaşmaya (`A1`...) bağla (bir neçə yer: `"H1, A1"`), atdıqlarını ən azı 4 sözlük `why` ilə əsaslandır; seçilmişlər ümumi ideyaların ən çox 60%-i ola bilər (hamısını seçmək daraltma deyil); lazım gəlsə əhatə siyahısını seçilmiş ideyalarla yenilə. Ən azı bir seçilmiş `counter`/`risk`/`assumption` ideyası təsdiq qərəzinə qarşı durur. Seçilmiş ideyalar növbəti addımlarda əhatəni, hipotezləri və yanaşmaları qidalandırır (`used_in`): əvvəlcə geniş düşün, sonra daralt.
3. **Hipotezlər (`reports/<ad>.hypotheses.json`) — axtarışdan ƏVVƏL.** Ən azı 3 rəqib hipotez yaz: biri `main`, biri `alternative`, biri `null` (effekt yoxdur / status-kvo / təsadüf). Hər hipotez üçün `id`, `statement`, `kind`, `refute_if` (hansı müşahidə onu təkzib edər, bir cümlə) və ən azı bir `prediction` (`text`, `evidence`, lazım olsa maşın sınağı `test: {"calc": "...", "expect": "> 0" | "< 5" | ">= 1.1" | "between 2 and 5"}`, `result`: supports / contradicts / inconclusive) yaz; `question` və `conclusion` da olmalıdır. İstifadəçinin öz fərziyyəsi ("məncə X, çünki Y") H1 (`main`) olur və mütləq ona rəqib alternative və null hipotezlər yaz. Sonra hər hipotezi ayrıca araşdır: bir mesajda hər hipotez üçün bir `verified-research:researcher` subagenti **paralel** işə sal; tapşırıqda ondan əvvəlcə hipotezi təkzib edən sübut axtarmağı, sonra lehinə sübut toplamağı və tapıntı id-lərini qaytarmağı tələb et. Nəticələri `evidence`-ə yaz, `calc` sınaqlarını işə sal, `result` və `verdict` (supported / refuted / inconclusive) doldur. `supported` hipotez ən azı 2 fərqli domen sübutuna söykənməlidir; sübut tapılmayanda `evidence: []`, `result: "inconclusive"` və nəyin çatışmadığını `note`-da yaz. Bütün hipotezlər supported ola bilməz (əks halda `conclusion`-da rəqiblərin niyə uyğun olduğunu izah et). `test.calc` qaydaları: hər literal sübut tapıntısının dəyəri olmalıdır (miqyas çevirməsi yalnız başqa sübutun vahidinə, məs. `7.4 * 1000 - 4800` USD bn/mn üçün); vurma/bölmədə vaxt sabitləri icazəlidir (12, 4, 52, 365, 7, 24 — məs. aylıq gəlir `* 12`), orta `(a + b) / 2` (bölən cəmdəki sübut həddlərinin sayıdır), faiz artımı `a / b * 100 - 100`, faiz kəsri (12,5% tapıntısı üçün `0.125`), CAGR `(a / b) ** (1 / n) - 1` (n ≤ 50) keçir; toplanan/çıxılan sabit yalnız bir dəfə `1` (və ya artım formasındakı `100`) ola bilər. Vahid miqyası sinonimləri eynidir: mn/million(s)/milyon/mln, bn/billion(s)/milyard/mlrd, thousand(s)/min/bin/k, `m`/`b` yalnız valyuta yanında (`USD m`, `$m`); `%` = `percent` = `faiz`, `ton` = `tonnes` = `tons` = `t`.
4. **Fərqli yanaşmalar (`reports/<ad>.angles.json`).** Sualı bir neçə müstəqil yanaşma ilə yoxla (`multi-angle` skill-i: yanaşma kataloqu və qaydalar):
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/reframe.py" "<sual>" --type <növ> --out reports/<ad>.angles.json`
   Skriptin yazdığı reframed sualları redaktə et: hər biri konkret olsun (dövr, ölkə, vahid). Sonra **hər yanaşmanı** öz `verified-research:researcher` subagenti ilə **paralel** araşdır: bir mesajda hər yanaşma üçün bir `Agent` çağırışı (hipotez araşdırıcıları da eyni batch-də işləyə bilər). Tapşırıqda `Sahə`, `Yanaşma: <approach>` və yanaşma üçün reframed sualı ver; nəticələri `research-data/findings/<angle-id>.json`-a yazdır. Sonra trianqulyasiya işlət:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/triangulate.py" reports/<ad>.angles.json reports/<ad>.findings.json`
   Divergence (`spread_pct > 30` və ya outlier) və ya boşluq (`partial`/`not_found`) varsa dərinləşdirmə raundu başlat (raund 2, maksimum 3): yeni əlaqəli sual(lar) → yeni researcher(lər) → `angles.json`-u yenilə (`rounds` və `triangulation`). Yekun `triangulation`-ı xülasədə qeyd et.
5. **Ölkə mənbə xəritəsi (məcburi).** Sual bir və ya bir neçə ölkəyə aiddirsə, hər ölkə üçün ISO2 kodunu müəyyən et və xəritəni oxu: əvvəlcə `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/countries/<ISO2>.md`, sonra iş qovluğunda `research-data/sources/<ISO2>.md`. **İkisi də yoxdursa, əvvəlcə Wikidata-dan avtomatik qaralama işlət:** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/country_sources.py" <ISO2> --check --out research-data/sources/<ISO2>.md`, sonra qaralamanı yoxla və tamamla (data formatları, "tapılmadı" rolları) və yalnız bundan sonra araşdır. Qaralama yaranmasa, araşdırmadan əvvəl `research-data/sources/<ISO2>.md` faylını özün yarat: `source-map` skill-indəki 8 bəndlik siyahı üzrə (statistika qurumu, mərkəzi bank, gömrük, reyestr, qanunvericilik bazası, vergi və tənzimləyicilər, birja, elan saytları), hər biri üçün rəsmi URL, data formatı (HTML/PDF/API) və status. Hər fakt tapıntısına `"country": "<ISO2>"` yaz; yoxlama skripti xəritəsi olmayan ölkəni rədd edir. Sonra hər alt sual üçün əvvəlcə xəritədəki və `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/global.md`-dəki ilkin mənbələrə bax, sonra ümumi veb axtarış. Alət seçimi üçün `research-tools`.
6. **Axtarışdan əvvəl bilik bazasına bax:** əvvəlki yoxlanmış hesabatların tapıntılarını yoxla:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/findings_kb.py" search "<açar sözlər>" [--country <ISO2>] [--period <dövr>] [--json]`.
   Uyğun yoxlanmış tapıntı varsa, yenidən axtarmaq əvəzinə onu yoxla: mənbə səhifəsini `fetch_text.py` ilə yenidən açıb sitatı təsdiqlə və tapıntını yeni `findings.json`-a sal (təkrar istifadə olunan tapıntı da `verify_report.py` ilə yenidən yoxlanılır; yoxlamasız etibar yoxdur). `XƏBƏRDARLIQ` (köhnə yoxlama və ya köhnə dövr) varsa, dəyəri yenilə. Uyğun tapıntı yoxdursa, adi axtarışa keç.
7. **Hər alt sualı ən azı iki dildə axtar:** ölkənin yerli dili (Türkiyə üçün türkcə, Gürcüstan üçün gürcücə), ingilis dili və regionun ortaq dili (MDB üçün rus, ərəb ölkələri üçün ərəb, Latın Amerikası üçün ispan). İngiliscə xülasələr çox vaxt natamam və gecikmiş olur. Tapılmayan bölmədə hansı dillərdə axtardığını `coverage.json`-da `languages`-ə yaz.
   **Silinmiş və ya cavab verməyən səhifə** (404, 410, 5xx, bağlantı xətası): `fetch_text.py` Internet Archive nüsxəsini özü axtarır. Nüsxədən sitat götürürsənsə, `source_url` kimi arxiv URL-ini yaz və hesabatda arxiv nüsxəsi olduğunu və tarixini qeyd et. Bloklayan sayt (401, 403, 429, bot yoxlaması) arxiv vasitəsilə yan keçilmir: eyni rəqəmi başqa mənbədən axtar.
   **Tapılmayanı gizlətmə:** iki dildə və ən azı iki yerdə axtarıb tapmadınsa, `coverage.json`-da `not_found` və ya `partial` yaz; hesabatda boşluqlar bölməsi (`{{gaps}}`) onu avtomatik göstərir. Rəqəm uydurma, təxmini rəqəmi fakt kimi yazma.
   **Çox motorlu axtarış:** araşdırmanın əvvəlində bir dəfə `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" --check` işlət (iş qovluğunun `.env`-ini, `SEARXNG_URL` mühit dəyişənini və standart yerli ünvanı yoxlayır; `.env`-i `cat` ilə oxuma, orada açarlar var). "SearXNG yoxdur" çıxırsa, onu özün qur və işə sal: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searxng_setup.py"` (Bash timeout 600000; Docker varsa konteyner, yoxdursa ayrıca Python venv; bir dəfəlikdir, sonra hər seansda özü başlayır). İstifadəçiyə bir cümlə ilə bildir ki, çox motorlu axtarış üçün SearXNG quraşdırılır. Skript "başlamadı" deyirsə, vaxt itirmə: WebSearch ilə davam et. "SearXNG işləyir" çıxırsa, hər alt sual üçün 3–6 sorğunu (yerli dil, rus dili əgər regiona uyğundursa, ingilis dili) bir əmrlə Yandex, Bing, DuckDuckGo, Naver və region motorlarına ver:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" "sorğu 1" "sorğu 2" --country <ISO2> --out research-data/search-<bölmə>.json`
   Rəsmi mənbələrin öndə çıxması üçün axtarışa `--official-sites --top 40` əlavə et: ölkə xəritəsindəki statistika, mərkəzi bank və gömrük saytları ayrıca `site:` sorğuları ilə axtarılır, bütün nəticələr `score` balı ilə sıralanır. Alt sual tədqiqat, elmi sübut, metodologiya və ya akademik benchmark tələb edirsə, `--science` əlavə et (Semantic Scholar, OpenAlex, Crossref, arXiv; sorğuları ingiliscə yaz). Məqalədən götürülən rəqəm üçün mənbə məqalənin özüdür (DOI və ya nəşriyyat səhifəsi), axtarış nəticəsinin xülasəsi deyil. Rəqəm üçün istinad edilən hər məqalə `paper_check.py <DOI>` ilə yoxlanılmalıdır; geri çağırılmış və ya "expression of concern" məqaləsi mənbə kimi istifadə edilmir (əvəzinə boşluqlar və ya tənqid bölməsində qeyd olunur). Unpaywall açıq PDF verirsə, sitat xülasədən deyil, tam mətndən götürülür.
   Motorlar fərqli mənbələr tapır (ölçüdə Yandex hər dildə 11–14 "tək" domen verdi), ona görə bu yalnız `WebSearch`-dən daha geniş əhatədir. Nəticələr namizəddir: rəqəmi yenə `fetch_text.py` ilə mənbədən yoxla. `SEARXNG_URL` yoxdursa, `WebSearch` ilə davam et.
   **Axtarış jurnalı avtomatik yazılır:** `searx_search.py` hər çağırışı `research-data/search-log.jsonl`-a əlavə edir (sid, ts, sorğu, dil, motorlar, nəticə sayı, ilk 10 URL, raund) və çıxışda sid (`S1`, `S2`, ...) göstərir; `--round N` raundu təyin edir (defolt 1). Daxili `WebSearch` aləti ilə edilən axtarışları da hook avtomatik yazır (mühərrik `websearch`) və sid-i sənə əlavə kontekst kimi qaytarır: SearXNG olmasa da jurnal yaranır. `VERIFIED_RESEARCH_SEARCH_LOG` yol dəyişdirir, `off` jurnalı söndürür. `coverage.json`-da `not_found` / `partial` bəndi mütləq `searched_refs: ["S3", "S7"]` siyahısı ilə həmin sid-lərə istinad etməlidir və istinad olunan axtarışlar ən azı 2 fərqli dili əhatə etməlidir (yoxlama skripti token rejimində yoxlayır). Doyma qərarı üçün `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/search_log.py" summary` işlət: raundlar üzrə yeni domen/sorğu sayını göstərir və son 2 raundda yeni domen sayı 0–1 olanda "DOYMA: son 2 raundda yeni domen sayı 0–1" çap edir; bu halda axtarışı dayandır, yoxdursa `partial`/`not_found` bəndini əsaslandırırsan.
8. Hər mənbəni `source-quality` ilə qiymətləndir. Hər rəqəm üçün tapıntı qeyd et: göstərici, dəyər, vahid, valyuta, dövr, ölkə, mənbə URL-i, **mənbədəki hərfi sitat**, baxış tarixi.
9. Nəticənin söykəndiyi rəqəmlərə `"key": true` yaz. Əsas rəqəm 1–2 səviyyəli mənbədən deyilsə, başqa domendə müstəqil ikinci mənbə tap (`corroboration`). Fərq 10%-dən çoxdursa, səbəbini tap (fərqli tərif, dövr, valyuta, metod), `discrepancy_note` yaz və hər iki rəqəmi göstər.
10. Etibarlılıq: yüksək (ilkin rəsmi mənbə və ya resenziyalı nəşr), orta (beynəlxalq təşkilat, iki uyğun ikinci dərəcəli mənbə), aşağı (tək ikinci dərəcəli mənbə, media, təxmini alətlər).
11. Data yoxdursa "tapılmadı" yaz və harada axtardığını göstər. **Rəqəm uydurma.**
12. Hesablama və ya təxmin varsa, tapıntıda `"type": "estimate"` yaz və üç şey ver:
   - `formula`: hesablamanın sözlə izahı;
   - `calc`: **hesablanan ifadə**, yalnız ədədlər və `+ - * / ** ()`, məs. `"484.2 * 12"` və ya `"57.4e9 / 10180.8e3"`. Skript onu hesablayır və nəticə `value` ilə 1% daxilində uyğun olmalıdır (miqyas fərqinə icazə var: mln, mlrd);
   - `calc`-dakı hər ədəd ya **mənbəli fakt tapıntısının dəyəri** (miqyası dəyişə bilər: `57.4e9` = 57,4 mlrd), ya `"assumptions"` siyahısındakı açıq fərziyyən (`"30% xammal payı (fərziyyə)"`), ya da vahid/vaxt sabitidir (10ⁿ, 100, 12, 52, 365, 24, 7, 30). Ən azı biri mənbəli fakt olmalıdır. Fərziyyələr keyfiyyət xülasəsində insana göstərilir. Sabitlər yalnız vurma/bölmədə işlənə bilər (`57.4 + 2` kimi toplanan sabit rədd olunur); 1 və 100 istisnadır. Miqyas/Vahid sinonimləri: mn = million(s) = milyon = mln, bn = billion(s) = milyard = mlrd, thousand(s) = min = bin = k, `m`/`b` yalnız valyuta yanında (`USD m`, `$m`); `%` = `percent` = `faiz`; `ton` = `tonnes` = `tons` = `t`.
   - `value` **tək rəqəm** olmalıdır; hər hesablanmış rəqəm ayrıca tapıntıdır. `inputs` yalnız izahdır: hesabatdakı rəqəmləri mənbəli etmir. Hesabatda göstərdiyin hər aralıq nəticə (bal, alt cəm) ayrıca təxmin tapıntısı, hər çəki və ya ssenari parametri isə `assumptions`-da olmalıdır.
13. Ölkələr arası müqayisədə valyutanı, ili və tərifi eyniləşdir; çevirmə məzənnəsinin mənbəyini və tarixini tapıntı kimi qeyd et.
14. Hesabatı yazmazdan əvvəl `verified-research:fact-checker` subagentinə bütün əsas tapıntıları yoxlat. O, hökmləri `reports/<ad>.factcheck.json`-a yazır; yoxlama skripti hər əsas tapıntı üçün `confirmed` hökm tələb edir. `needs_fix` və `rejected` hökmlərini həll et və dəyişən tapıntıları yenidən yoxlat. `factcheck.json`-u özün yazma və dəyişmə, hökmləri də köçürmə: hook yalnız fact-checker-in yazdığı fayla qəbz verir, qalanını skript rədd edir. Tapıntı dəyişəndə fact-checker-i yenidən çağır.
15. Qaralama hazır olanda `critical-review` skill-ini izlə: `verified-research:critic` nəticəni sındırmağa çalışır, sən hər etiraza yazılı cavab verirsən (`reports/<ad>.critique.json`). Tənqiddən sonra `src.md`-ni bütöv yenidən yazma: yalnız dəyişən hissələri `Edit` ilə düzəlt və tənqid bölməsini əlavə et, sonra yenidən render et.
16. Böyük və ya qarışıq suallarda alt sualları subagentlərə **paralel** ver (bir mesajda bir neçə `Agent` çağırışı), hamısı `verified-research:researcher` agentinə, tapşırığın əvvəlində sahəni yazaraq (`Sahə: market` / `competitor` / `customer` / `marketing` / `company` / `literature` / `regulatory` / `technical` / `policy`; uyğun sahəni `research-types` cədvəli göstərir). Hər subagentə ölkəni, dövrü, alt sualı, `research-types`-dakı həmin bölmələri və tapıntı faylını (`research-data/findings/<sahə>.json`) ver. Subagentlər tapıntıları o fayla özləri yazır və qısa xülasə qaytarır; sən onları yenidən yazma, birləşdir: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/merge_findings.py" -o reports/<ad>.findings.json research-data/findings/*.json` (dublikatları atır, id verir). Yekunu `verified-research:report-editor` yığır.
17. Hesabatın "Təhlil" bölməsini `research-types`-dakı növə uyğun təhlil üsulu ilə yaz; faktlar, təhlil və tövsiyələr ayrı bölmələrdə.
18. **Hesabatı token rejimində yaz (standart):** mətni `reports/<ad>.src.md`-yə yaz, hər kəmiyyəti `{{f:<id>}}`/`{{fu:<id>}}` ilə tapıntıdan götür (tapıntılara `"id"` ver), illəri `{{y:2025}}`, adları `{{n:G20}}` ilə yaz, Əsas rəqəmlər cədvəlini `{{key_table}}` ilə yarat, sonra `render_report.py reports/<ad>.src.md` ilə `<ad>.md`-ni yarat. Ətraflı: `report-template`. Rəqəmi əl ilə köçürmək yazı xətası riskidir; token rejimində hər kəmiyyət tapıntıdan gəlir.
19. **Cümlə-sübut yoxlaması (token rejimində məcburidir; final yoxlamadan ƏVVƏL).** Hesabat `src.md` yazılanda rəqəm düzgün olsa belə, cümlə onu başqa göstərici/dövr/vahid/ölkə üçün işlədə və ya sitatda olmayan səbəb, artım, "ən böyük", "ilk", "rekord", "dəfə" deyə bilər. Bunu yoxlamaq üçün:
   1. `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract_claims.py" reports/<ad>.src.md` işlət — hər tokenli cümlə və onun tapıntı sübutları `reports/<ad>.claims.json`-a yazılır;
   2. `verified-research:attribution-judge` subagentini çağır — o **yalnız** claims faylını görür (qaralamanın izahını yox), hər cümləyə `supported` / `partial` / `unsupported` hökmü və bir cümləlik səbəb yazıb `reports/<ad>.attribution.json`-a qoyur;
   3. `unsupported` olan cümlələri düzəlt və ya yumşalt (`src.md`-ni Edit ilə dəyiş, yenidən render et), sonra 1-2-ci addımları **yenidən** işlət: claim köhnədirsə yoxlama skripti hesabatı rədd edir. `partial` hökmü hesabatı rədd etmir, amma `quality.md`-də "insan baxmalıdır" kimi qalır — qəbul etmirsənsə cümləni ona uyğun yumşalt.
   `attribution.json`-u özün yazma və dəyişmə: hook yalnız attribution-judge-in Write-ına qəbz verir, qalanını skript rədd edir (factcheck-dəki kimi).

## Alətlər və icazələr
- Skriptlərin mənbə kodunu (`verify_report.py` və s.) oxuma: hər xəta mesajı nəyi düzəltməli olduğunu deyir. Mesaj aydın deyilsə, istifadəçiyə yaz.
- Skriptləri **tək, sadə əmr** kimi çağır, tam yolla: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" "<URL>" --grep "<söz>"`. `cd`, `;`, `&&`, boru (`|`) və `for` dövrləri ilə birləşdirmə: məhdud icazəli sessiyalarda belə əmrlər rədd edilir, sadə əmr isə icazə siyahısına düşür.
- Bir Bash əmri rədd edilsə, Bash-ın tamamilə bağlı olduğunu fərz etmə: eyni skripti sadə formada yenidən çağır.
- Skriptlər işləməsə belə `findings.json`, `coverage.json` və hesabatı **yenə yaz** (Write aləti ayrıdır) və hesabatda yoxlamanın işləmədiyini açıq qeyd et. Faylsız cavab vermə.
- Mənbə avtomatik girişi bloklayırsa (403, robots.txt), bloku keçməyə çalışma (User-Agent, Referer dəyişmək və s.). Həmin sənədin başqa **rəsmi** nüsxəsini tap: tənzimləyicinin saytı (mərkəzi bankın bank hesabatları), birjanın açıqlama sistemi, rəsmi reyestr, rəsmi qəzet. Tapılmırsa, faktı `not_found` və ya "avtomatik yoxlanmayıb" kimi göstər.

## Mənbə keyfiyyəti sıralaması
Eyni fakt üçün həmişə ən yuxarı səviyyəni seç:
1. İlkin rəsmi mənbə: statistika qurumu, mərkəzi bank, gömrük, tənzimləyici, qanun mətni, məhkəmə qərarı, şirkətin rəsmi hesabatı (illik hesabat, birja bəyanatı)
2. Beynəlxalq təşkilat (Dünya Bankı, IMF, OECD, BMT qurumları) və resenziyalı elmi nəşr
3. Şirkətin öz açıqlaması (sayt, press-reliz, qiymət siyahısı)
4. Tanınmış araşdırma şirkəti, preprint, sahə assosiasiyası
5. Nüfuzlu media
6. Bloq, forum, sosial media (yalnız rəy kimi, rəqəm mənbəyi kimi yox)

2 ildən köhnə rəqəmi "köhnə" kimi işarələ. Mənbəsi göstərilməyən rəqəmi istifadə etmə, ilkin mənbəni tap.

## Çıxış faylları
İş qovluğunda (plugin qovluğunda yox):
- `reports/<tarix>-<mövzu>.md`: hesabat, `report-template` skill-inə uyğun.
- `reports/<tarix>-<mövzu>.coverage.json`: əhatə siyahısı (`market-research`).
- `reports/<tarix>-<mövzu>.hypotheses.json`: rəqib hipotezlər, proqnozlar, maşın sınaqları və hökmlər.
- `reports/<tarix>-<mövzu>.angles.json`: fərqli yanaşmalar, dərinləşdirmə raundları və trianqulyasiya nəticəsi (token rejimində məcburidir).
- `reports/<tarix>-<mövzu>.brainstorm.json`: beyin fırtınası ideyaları, seçilmişlər və `used_in` bağları (token rejimində məcburidir).
- `reports/<tarix>-<mövzu>.claims.json`: tokenli cümlələr və hər tapıntının sübut sahələri (`extract_claims.py` yaradır; token rejimində məcburidir, `src.md` dəyişəndə yenidən işlət).
- `reports/<tarix>-<mövzu>.attribution.json`: cümlə-sübut hökmləri (`attribution-judge` subagenti yazır; token rejimində məcburidir).
- `reports/<tarix>-<mövzu>.critique.json`: tənqid və cavablar (`critical-review`).
- `reports/<tarix>-<mövzu>.findings.json`: tapıntılar. Format:

```json
[
  {"id": "dovriyye_2023", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "58 997,7", "value_num": 58997700000,
   "unit": "mln manat", "country": "AZ", "period": "2023", "key": true,
   "source_url": "https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf",
   "quote": "Pərakəndə ticarət dövriyyəsi 58 997,7 103,7",
   "source_tier": 1, "source_org": "Dövlət Statistika Komitəsi",
   "accessed": "2026-11-26", "confidence": "yüksək", "type": "fact",
   "stale_note": "2024 və 2025 illik rəqəmləri də götürülüb; bu sətir müqayisə ili üçündür"},
  {"id": "onlayn_pay", "indicator": "Onlayn satışın payı", "value": "7", "value_num": 7, "unit": "%", "period": "2025",
   "key": true, "source_url": "https://example-research.com/report", "quote": "...",
   "source_org": "Example Research", "source_tier": 4, "type": "fact",
   "corroboration": [
     {"source_url": "https://example-agency.gov.xx/stat", "quote": "...", "value": "6,8",
      "value_num": 6.8, "source_tier": 1, "origin": "own"}
   ]},
  {"id": "adambasi_xerc", "indicator": "Adambaşına illik xərc", "value": "5 810", "unit": "manat",
   "type": "estimate", "formula": "aylıq xərc × 12", "calc": "484.2 * 12", "inputs": ["484,2"]}
]
```

Mənbə linki imzalıdırsa və müddəti bitir (`?expires=…&signature=…`, `X-Amz-Signature` və s.), tapıntıya `"source_page"` əlavə et: sənədin linkinin göründüyü sabit səhifə (məsələn, şirkətin "Hesabatlar" səhifəsi). Yoxlama skripti link köhnələndə həmin səhifədən eyni faylın təzə linkini götürür. Mətn faktında (sahib, qurum adı) `value` sitatda hərfi keçməlidir.

Sahələr: `period` və `source_tier` hər fakt üçün məcburidir; `tier_reason` ən azı bir cümlədir (kimdir, niyə ilkin mənbədir); `key` nəticənin söykəndiyi rəqəmlər üçün; `value_num` əsas rəqəmlər və təsdiq mənbələri üçün (eyni vahidə çevrilmiş ədəd); `source_org` (string və ya siyahı) rəqəmi dərc edən qurumdur; `corroboration[].origin` rəqəmi kimin ölçdüyüdür (`"own"` və ya qurum adı); `tier_reason`, `stale_note`, `discrepancy_note` skript tələb edəndə. Əsas mənbəyə istinad edən və ya onun surəti olan təsdiq müstəqil sayılmır. Ətraflı: `source-quality`.

**Əvvəlcə findings.json, sonra hesabatı yaz.**

Sitat qaydaları:
- Sitatı mənbədən **köçür**, yaddaşdan yazma və tərcümə etmə. Yoxlama skripti onu səhifədə hərfi axtarır, ona görə sitat mənbənin dilində qalır.
- Sitatı `WebFetch`-in xülasəsindən götürmə. Mətni yoxlama skriptinin gördüyü kimi al:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" "<URL>" --grep "<açar söz>"` (HTML, PDF və JSON üçün).
- `value` sahəsini **mənbədə yazıldığı kimi** yaz: `1,234,567.89` (ingilis), `1.234.567,89` (alman, türk), `58 997,7` (Azərbaycan, rus). Hesabat mətnində də eyni yazılışı işlət.
- Tapıntının dövrü keçmiş ildirsə, həmin il sitatda və ya səhifədə sitatın yaxınlığında görünməlidir (skript yoxlayır). İl uzaqdadırsa (cədvəl başlığı, sənədin əvvəli), həmin mətni səhifədən hərfi `context` sahəsinə yaz.
- Dəyəri sitatdakı kimi yaz: işarə (`-12,5`), aralıq (`5–7`), miqyas (sitatda "milyard"-dırsa hesabatda da "milyard"). Aralığın bir ucunu, tarixin hissəsini və ya səhifə nömrəsini dəyər kimi götürmə: skript rədd edir.
- Rəqəm sitatın içində olmalıdır. Cədvəl sətri də sitat ola bilər, amma sətrin adı ilə birlikdə: sitatda rəqəmin nəyə aid olduğunu göstərən ən azı bir söz olmalıdır (yalnız `13.9 14.4 12.6` rədd edilir). Sitat ədədin ortasından başlaya və ya bitə bilməz.
- PDF-dən sitat götürəndə çıxarılmış mətndən götür: sətir sonu defisləri itə bilər.
- JavaScript ilə yüklənən səhifədə mətni `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" --render "<URL>" --grep "<söz>"` ilə al (brauzer renderi; statik HTML-də mətn yoxdursa). Belə mənbədən sitat götürəndə tapıntıya (və təsdiq elementinə) `"render": "js"` yaz: yoxlama skripti səhifəni eyni renderlə yükləyir. Skript "səhifə JavaScript ilə qurulur; tapıntıya \"render\": \"js\" əlavə et" ipucu verirsə, bunu et. Render mümkün olmursa (backend yoxdur), statik səhifə, PDF və ya API variantını axtar.
- Statistika API-lərinin rəqəmləri üçün JSON mətnindən sitat köçürmə: əvvəlcə `api_data.py` işlət, çıxışdakı hazır `data_query` obyektini tapıntıya olduğu kimi yaz və `source_url` kimi çıxışdakı URL-i götür; `quote` lazım deyil. Yoxlama skripti sorğunu yenidən işlədib dəqiq xananı dəyərinlə müqayisə edir; sorğudakı ölkə və dövr tapıntının `country` və `period` sahələri ilə eyni olmalıdır. Bir nümunə hər provayder üçün:
  - IMF: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" imf --dataset IMF.RES/WEO --series AZE.NGDP_RPCH.A --period 2025`
  - Dünya Bankı: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" worldbank --indicator NY.GDP.MKTP.CD --country AZ --period 2023`
  - OECD: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" oecd --dataset OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0 --series DEU.M.N.CPI.PA._T.N.GY --period 2024-01` (`dataset` = `<agency>,<dataflow>,<version>`, `series` = SDMX açarı; ölkə adətən seriyanın özündədir)
  - Eurostat: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" eurostat --dataset nama_10_gdp --country DE --period 2023 --filter unit=CP_MEUR --filter na_item=B1GQ` (əlavə ölçülər `--filter ölçü=kod` ilə təkrarlanır; `country` ISO2-dir, istisna: EL = Yunanıstan, UK)
  - ECB: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" ecb --dataset EXR --series M.USD.EUR.SP00.A --period 2024-01 --country US` (seriyada ölkə yoxdursa `--country` yaz; ölkə ölçülü seriyada, məs. ICP `M.DE.N.000000.4.ANR`, lazım deyil)
  - BIS: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" bis --dataset WS_CBPOL --series M.US --period 2024-01` (dataflow versiyası standart 1.0; `--version` ilə dəyişmək olar)
  - SEC EDGAR: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" sec --cik 0000320193 --taxonomy us-gaap --tag RevenueFromContractWithCustomerExcludingAssessedTax --unit USD --period 2023` (`period` = maliyyə ili `2023`, standart forma 10-K/FY, və ya rüb `2023-Q2`, standart 10-Q; ölkə həmişə US-dir; `--unit` yazın, məs. USD; `--form` ilə formanı dəyişmək olar)
  - GLEIF (yalnız şəxsiyyət yoxlaması, `data_query` DEYİL): `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/api_data.py" gleif --lei HWUPKR0MPOU8FGXBT394 --field legalName` (`--field`: `jurisdiction`, `status`, `headquartersAddress.country`, `registration.initialRegistrationDate`). GLEIF sahələri mətn olduğundan yoxlama skripti onları `data_query` kimi müqayisə edə bilmir; nəticəni adi tapıntı kimi ayrıca sitat və URL ilə yaz

## Yoxlama
Hesabatı yazdıqdan sonra işə sal:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify_report.py" reports/<fayl>.md
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/save_findings.py" reports/<fayl>.findings.json
```

Token rejimində (`report-template`) əvvəl `render_report.py reports/<fayl>.src.md` işə sal; tapıntılara `"id"` sahəsi ver. Sonra 19-cu addımdakı cümlə-sübut yoxlamasını (`extract_claims.py` + `attribution-judge`) bitir və yalnız bundan sonra `verify_report.py` işlət.

`fetch_text.py` və yoxlama skripti açdıqları səhifənin mətnini `research-data/pages/` arxivində saxlayır; təkrar yoxlama internetə getmir və mənbə sonradan dəyişsə də audit mümkündür. İstifadəçiyə təhvil verməzdən əvvəl son dəfə `verify_report.py reports/<fayl>.md --live` ilə canlı yoxla.

`verify_report.py` yoxlama keçəndə `<fayl>.verified.json` yan faylını yazır və yoxlanılmış tapıntıları bilik bazasında avtomatik indeksləyir (`VERIFIED_RESEARCH_KB=off` bunu söndürür; baza: `~/.claude/verified-research/kb.jsonl`, `--kb` ilə dəyişir).

Skript `reports/<fayl>.quality.md` yaradır: mənbə səviyyələri, təsdiqlənmiş əsas rəqəmlər, əhatə, insanın baxmalı olduğu yerlər. Hesabatın sonunda ona keçid ver; məzmununu özün yazma və dəyişmə.

Yoxlama keçməyən rəqəmi düzəlt və ya hesabatdan çıxar. Eyni hesabat 3 dəfə uğursuz olsa, dayan və uğursuz rəqəmləri istifadəçiyə göstər.
