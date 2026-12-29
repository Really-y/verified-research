# deepsearch-harness: təkmilləşdirmə araşdırması (2026-12-20)

Bu sənəd pluginin indiki vəziyyətini (README, `skills/*/SKILL.md`, `agents/*.md`, `scripts/`, `tests/RESULTS.md`, iş gedən `skills/multi-angle` + `scripts/reframe.py` / `triangulate.py`) dərin araşdırma sistemləri, faktların yoxlanması üzrə elmi işlər və peşəkar araşdırma praktikası ilə müqayisə edir. Hər iddianın yanında açdığım ilkin mənbə var. Mənbədə rəqəm yoxdursa və ya yalnız vendor iddiasıdırsa, bunu ayrıca qeyd etmişəm. API əlçatanlığını bu konteynerdən 2026-12-20 tarixində `curl` ilə yoxlamışam (HTTP kodları aşağıda).

---

## 1. Qısa xülasə: ən dəyərli təkmilləşdirmələr

1. **Cümlə ilə sübut arasında məna yoxlaması (attribution / entailment).** İndi skript yalnız rəqəmin səhifədə olub-olmadığını yoxlayır. Cümlənin həmin rəqəm haqqında dediyinin sitatdan çıxıb-çıxmadığını yoxlamır. `RESULTS.md`-də bu açıq qalan boşluq kimi qeyd olunub ("təsdiqlənmiş rəqəm başqa göstərici üçün təkrar işlənə bilir"). Ədəbiyyat göstərir ki, ən böyük xəta məhz buradadır. ALCE-də ən yaxşı modellərin cavablarının 50%-də sitat tam dəstək vermir. SourceCheckup-da veb axtarışlı GPT-4o-nun ifadələrinin ~30%-i dəstəksizdir.
2. **Ölçmə sistemi.** İndiki 465 rəqib hal yoxlama skriptinin özünü sınayır, araşdırmanın keyfiyyətini yox. `evals/`-dəki 9 halda isə qızıl rəqəm yoxdur, yalnız LLM-in PASS/FAIL qərarı var. Ona görə `angles.json` və `hypotheses.json` kimi yeni qatların cavabı yaxşılaşdırıb-yaxşılaşdırmadığı bilinmir. Təklif: qızıl rəqəmli kiçik dəst, ablation (komponentlərin bir-bir söndürülməsi) və DeepResearch Bench-in FACT ölçüsü.
3. **Gətirilən səhifələrdən prompt injection-a qarşı qoruma.** `researcher` agentinin Bash-ı var və ixtiyari veb səhifələri oxuyur. Dolayı prompt injection (Greshake et al.) bu tip agentlər üçün sənədləşmiş təhlükədir, pluginin isə buna qarşı heç bir qatı yoxdur.
4. **ACH-ni tamamlamaq: sübutun diaqnostikliyi.** `hypotheses.json` ACH-nin yarısını edir. Çatışmayan hissə matrisdir: hər sübut bütün hipotezlərə qarşı qiymətləndirilməlidir. Bütün hipotezlərlə uyğun gələn sübut hökmə təsir etməməlidir (CIA Tradecraft Primer).
5. **Axtarış jurnalı və dayanma qaydası (PRISMA-S + Undermind).** `not_found` / `partial` iddiaları indi yoxlanmayan sərbəst mətnə söykənir. Bunu `searx_search.py`-ın artıq yazdığı faylların əsasında maşınla yoxlanan axtarış jurnalına bağlamaq lazımdır. "Daha nə qədər axtarmalı" sualını da yeni relevant mənbə tapılma sürəti ilə ölçmək olar (doyma əyrisi).
6. **Səy miqyası, plan nöqtəsi və xərc büdcəsi.** Anthropic-in multi-agent sistemi təxminən 15× token xərcləyir. Pluginin öz v0.7 sınağı $29 tutub və əsas rəqəmlərin 0/73-ü təsdiqlənib, yəni həcmi artırmaq tək başına kömək etməyib. Sualın növünə görə agent və alət çağırışı limiti, bahalı işdən əvvəl istifadəçiyə planı göstərmək (Gemini Deep Research kimi) və `cost.json` lazımdır.
7. **Təkrar işlədilə bilən yeni API mənbələri.** IMF/WB üçün `data_query` var. Onu ümumi SDMX klientinə çevirməklə OECD, Eurostat, ECB, BIS və Bundesbank əlavə olunur, hamısı buradan 200 qaytardı. Şirkət və hüquq üçün GLEIF, EUR-Lex SPARQL, SEC EDGAR FTS, legislation.gov.uk və Federal Register əlavə olunur. Elm üçün OpenAlex-lə istinad zənciri (snowballing) qurmaq olar.
8. **SEO və press-reliz bazar rəqəmlərinə tavan.** Anthropic öz sistemində agentlərin SEO content farm-larına üstünlük verdiyini müşahidə edib. GEO işi göstərir ki, məzmunu generativ cavablarda görünürlüyü 40%-ə qədər artıracaq şəkildə optimallaşdırmaq olur. Press-reliz yayımçıları və hesabat satıcıları üçün səviyyə tavanı və `origin` tələbi ucuz, amma təsirli addımdır.

---

## 2. Prioritetləşdirilmiş cədvəl

Səy: S ≈ 1–2 gün, M ≈ 3–7 gün, L ≈ 2+ həftə (bir developer + Claude). Təsir: təxmini qiymətdir, bölmə 3-dəki ölçmə ilə yoxlanmalıdır.

| # | Təkmilləşdirmə | Niyə (sübut) | Pluginə konkret nə qurulmalı | Səy | Gözlənilən təsir |
|---|---|---|---|---|---|
| 1 | **Cümlə ↔ tapıntı məna yoxlaması (attribution judge)** | ALCE: ELI5-də ən yaxşı modellər "lack complete citation support 50% of the time" ([2305.14627](https://arxiv.org/abs/2305.14627)). SourceCheckup: 7 LLM, 58 000 ifadə–mənbə cütü; cavabların 50–90%-i öz mənbələri ilə tam dəstəklənmir, veb axtarışlı GPT-4o-da ifadələrin ~30%-i dəstəksizdir ([PMC12003634](https://pmc.ncbi.nlm.nih.gov/articles/PMC12003634/)). Avtomatik attribution qiymətləndirməsi çətindir: fine-tune olunmuş GPT-3.5 ~80% macro-F1 ([2402.15089](https://arxiv.org/abs/2402.15089)). Deməli, judge tək hakim ola bilməz, yalnız bayraq qoya bilər. | `scripts/extract_claims.py`: render olunmuş `.md`-dən `{{f:id}}` olan hər cümləni çıxarır və `{cümlə, finding.indicator/period/unit/country, quote, context}` cütlərini `reports/<ad>.claims.json`-a yazır. Yeni `agents/attribution-judge.md` (yalnız Read/Write): hər cüt üçün `supported / partial / unsupported` hökmü və səbəb yazır. Bu, `factcheck.json` kimi hook-un qəbzi ilə imzalanır. `verify_report.py`: əsas rəqəmli cümlədə `unsupported` hökmü rədd səbəbidir, `partial` isə `quality.md`-də "insan baxmalıdır" kimi göstərilir. Judge cümləni görür, qaralamanı yazan agentin izahını görmür. İki müstəqil çağırış edilir, razılaşmayanda bayraq qoyulur. | M | Yüksək: `RESULTS.md`-dəki açıq boşluğu bağlayır. Ən çox rast gəlinən xəta növünə (sitat var, amma iddianı dəstəkləmir) birbaşa təsir edir. |
| 2 | **Ölçmə sistemi: qızıl dəst, ablation, ictimai benchmark** | Anthropic: "about 20 queries" kiçik dəst erkən mərhələdə böyük dəyişiklikləri göstərir (30%→80%). LLM-judge rubrikası: faktiki dəqiqlik, istinad dəqiqliyi, tamlıq, mənbə keyfiyyəti, alət səmərəliliyi ([Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)). DeepResearch Bench FACT istinad dəqiqliyini və effektiv istinadları ölçür ([repo](https://github.com/Ayanami0730/deep_research_bench)). | Bölmə 3-ə bax: `evals/gold/` (40 sual, qızıl rəqəmlər), `scripts/eval_score.py`, `evals/ablations.md`, DRB uyğunlaşdırıcısı `scripts/export_drb.py`. | M–L | Yüksək (dolayı): sonrakı bütün qərarlar ölçüyə söykənəcək. `angles` və `hypotheses` öz xərcini doğrultmursa, bu görünəcək. |
| 3 | **Prompt injection və alət qoruması** | Dolayı prompt injection: alınan məzmundakı göstərişlər məlumat oğurlamağa, API çağırışlarını idarə etməyə və ixtiyari kod icrasına apara bilər ([2302.12173](https://arxiv.org/abs/2302.12173)). `researcher`-in alətləri: `WebSearch, WebFetch, Bash, Read, Grep, Glob`. Hook-larda injection yoxlaması yoxdur. | (a) `hooks/hooks.json`-a `PreToolUse` əlavə et. `scripts/guard_bash.py` subagentlərdə Bash-a yalnız `${CLAUDE_PLUGIN_ROOT}/scripts/*.py` çağırışlarına icazə versin. `curl`, `pip`, `rm`, `>`-a yazmaq və şəbəkə alətləri bloklansın. (b) `fetch_text.py` çıxışı `<<<SOURCE_TEXT … >>>` markerləri ilə əhatə olunsun. Səhifədə "ignore previous instructions", "you are now" və sistem promptu təqlidi kimi tipik göstəriş nümunələri varsa, `⚠ injection-like text` xəbərdarlığı versin və finding-ə `"injection_flag"` yazılsın. (c) `agents/researcher.md`-ə qayda: mənbə mətnindəki göstərişlər data sayılır, heç vaxt icra olunmur. (d) `tests/adversarial`-a injection səhifələri olan fixture əlavə et. | S–M | Orta-yüksək: təhlükəsizlik riskini azaldır. Saxta "rəqəm sitatı" yerləşdirmə hücumlarının qarşısını da qismən alır. |
| 4 | **ACH diaqnostiklik matrisi** | CIA Tradecraft Primer (2009) ACH addımları: hipotezlər yuxarıda, sübut yanda olan matris qurulur, hər sübut "consistent, inconsistent, or not applicable" kimi qiymətləndirilir. "Focus on disproving hypotheses rather than proving one". Bütün hipotezlərlə uyğun sübut "can be judged as unimportant". Həssaslıq analizi, gözlənilən amma görünməyən sübut və monitorinq indikatorları da tələb olunur ([CIA PDF](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf)). | `hypotheses.json`-a `matrix` əlavə et: hər `evidence` id üçün hər hipotezə `C/I/NA`. `verify_report.py → check_hypotheses`: (1) matrisdə hər hipotez üçün sütun olmalıdır; (2) `supported` hökmü yalnız **diaqnostik** sübuta söykənə bilər, yəni rəqiblərdən ən azı biri ilə `I` olan sübuta; bütün sütunlarda `C` olan sübut sayılmır; (3) hökm inkar sayına görə verilir (ən az `I` olan hipotez öndədir); (4) `sensitivity`: hökmün dayandığı 1–2 sübut göstərilir; (5) `missing_expected`: hər hipotez üçün görünməli olan, amma tapılmayan sübut. `critic.md` 4a bəndi matrisi yoxlasın. | S | Orta-yüksək: təsdiq qərəzinə qarşı ən ucuz struktur müdafiə. Mövcud kod üzərində qurulur. |
| 5 | **Maşınla yoxlanan axtarış jurnalı (PRISMA-S) və doyma qaydası** | PRISMA 2020 item 7: "Present the full search strategies for all databases, registers and websites, including any filters and limits used" ([PMC8005924](https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/)). PRISMA-S-in 16 bəndi var: verilənlər bazası, onlayn resurslar, istinad axtarışı, tam strategiya, limitlər, tarixlər, ümumi qeyd sayı, dublikatların silinməsi ([PMC8270366](https://pmc.ncbi.nlm.nih.gov/articles/PMC8270366)). Undermind relevant tapıntı sürətinin eksponensial azaldığını izləyib dayanma nöqtəsini təxmin edir ([whitepaper](https://www.undermind.ai/whitepaper.pdf); vendorun öz qiymətləndirməsidir, müstəqil yoxlanmayıb). `RESULTS.md`: "Əhatə siyahısı zəif məcbur edir: `partial` + iki axtarış yeri kifayətdir". | `searx_search.py` hər çağırışı `research-data/search-log.jsonl`-a yazsın: sorğu, dil, motorlar, tarix, nəticə sayı, açılan URL-lər, istifadə olunan finding id-ləri. `coverage.json`-da `not_found` / `partial` bəndi `searched_refs: [log id]` tələb etsin, verifier jurnalda həmin id-lərin və ən azı 2 dilin olduğunu yoxlasın. `render_report.py` `{{search_appendix}}` tokeni ilə PRISMA-S-ə bənzər əlavə yaratsın (sorğular, dillər, motorlar, tapılan/açılan/istifadə olunan sayları, dublikat). Doyma: hər axtarış raundunda yeni relevant domen və yeni finding sayı yazılsın. Son 2 raundda sayı 0–1 olanda "doyma" qeyd olunsun, yoxdursa `partial` daha bahalı olsun. | M | Orta-yüksək: "tapılmadı" iddiası audit oluna bilən olur. Gap bölməsinin etibarlılığı artır. |
| 6 | **Səy miqyası, plan nöqtəsi, xərc jurnalı** | Anthropic: sadə fakt üçün 1 agent və 3–10 alət çağırışı, müqayisə üçün 2–4 subagent, mürəkkəb iş üçün 10+. Erkən versiyalar sadə suala 50 subagent işə salırdı. Multi-agent ~15× token istifadə edir. Subagent brifində məqsəd, çıxış formatı, alət/mənbə və sərhədlər olmalıdır, əks halda iş təkrarlanır. Gemini Deep Research istifadəçiyə planı başlamazdan əvvəl göstərib düzəltdirir ([Gemini](https://gemini.google/overview/deep-research/)). Pluginin v0.7 sınağı: $29, 214 sorğu, 2 435 oxunan sənəd; korpusdan gələn fakt 245-dən 9, ikinci mənbə ilə təsdiq 0/73 (`tests/RESULTS.md`). | `research-method` addım 14-ə səy cədvəli. `multi-angle`: bucaq sayı növ və büdcəyə görə 3–6. Brif şablonu (`skills/research-method/references/brief-template.md`): məqsəd, sərhəd (nəyi ETMƏ), gözlənilən fayl, maksimum alət çağırışı. `reports/<ad>.plan.md`: brief + coverage + angles + hypotheses xülasəsi. Təxmini xərc müəyyən həddi (məs. $5) keçirsə, interaktiv sessiyada davam etməzdən əvvəl istifadəçiyə göstərilsin. `cost.json` (subagent sayı, alət çağırışları, müddət) `quality.md`-yə düşsün. | S–M | Orta: xərc və gecikmə azalır, keyfiyyət dəyişmir. Təkrarlanan iş azalır. |
| 7 | **Rəqəmsiz faktiki iddiaların əhatəsi (VeriScore üslubu)** | FActScore və SAFE mətni atom faktlara bölüb hər birini yoxlayır ([2305.14251](https://arxiv.org/abs/2305.14251), [2403.18802](https://arxiv.org/abs/2403.18802)). VeriScore yalnız **yoxlanıla bilən** iddiaları çıxarır, çünki yoxlanmayan məzmunu da faktlaşdırmaq metrikanı pozur ([2406.19276](https://arxiv.org/abs/2406.19276)). Parçalama üsulu skoru dəyişir ([2403.11903](https://arxiv.org/abs/2403.11903)). DEER və DeepResearchEval istinadsız iddiaları da yoxlayır ([2512.17776](https://arxiv.org/abs/2512.17776), [2601.09688](https://arxiv.org/abs/2601.09688)). Plugin indi yalnız rəqəmləri məcbur edir. Səbəb, sıralama və "ilk/ən böyük" kimi iddialara yalnız critic baxır. | `extract_claims.py`-ı genişləndir: Xülasə və Təhlil bölmələrindən yoxlanıla bilən rəqəmsiz iddiaları (sahib, qanun var/yox, ən böyük oyunçu, tarix) çıxarsın. Hər iddia ya mətn tipli finding-ə (`value` sitatda hərfi) bağlanır, ya da `[mühakimə]` kimi işarələnir. Verifier əhatəni hesablayıb `quality.md`-yə yazır: "faktiki iddiaların X%-i tapıntıya bağlıdır". Əvvəlcə yalnız hesabat kimi, sonra hədd kimi. | M | Orta-yüksək: rəqəm verifikasiyası olan alətdə ən çox qalan risk mətndəki "yumşaq" iddialardır. |
| 8 | **Ümumi SDMX/REST `data_query`** | `api_data.py` yalnız `imf` və `worldbank` dəstəkləyir. 2026-12-20 yoxlaması (bu konteyner): OECD SDMX 200, Eurostat API 200, ECB Data API 200, BIS SDMX v2 200, Bundesbank API 200, ILO rplumber 200 (ILO SDMX 403), UN SDG API 200, UN Comtrade preview 200, WHO GHO 200. FAOSTAT 521, GDELT 429. | `api_data.py`-a `sdmx` alt əmri: `--agency oecd|eurostat|ecb|bis|bbk --flow … --key … --period`, eyni `data_query` obyekti ilə. Verifier sorğunu yenidən işlədib xananı müqayisə edir (IMF yolu təkrar istifadə olunur). `comtrade` alt əmri (preview, açarsız). Hər provayder üçün `tests/fixtures/api/` sabit cavabı. `source-map/references/global.md`-də statusları yenilə. | M | Orta-yüksək: tier-1/2 rəqəmlərin böyük hissəsi HTML/PDF sitatı əvəzinə yenidən hesablanan sorğu ilə yoxlanır. Bu, cədvəl parçası problemini ("13.9 14.4 12.6") aradan qaldırır. |
| 9 | **Şirkət və hüquq mənbələri** | Bu konteynerdən: GLEIF API 200 (açarsız), SEC EDGAR full-text 200, EUR-Lex/CELLAR SPARQL 200, legislation.gov.uk XML 200, Federal Register 200, govinfo (DEMO_KEY) 200. Açar tələb edənlər: UK Companies House 401, OpenCorporates 401, CourtListener v4 401, OpenSanctions (RESULTS-də 401). | `scripts/registry.py`: `gleif <ad|LEI>` (hüquqi ad, ölkə, ana şirkət əlaqələri, LEI statusu). `edgar-fts "<ifadə>"`. `eurlex <CELEX>` (konsolidə mətn və qüvvədə olma statusu). Bunları `company` və `legal` növlərinin coverage-inə "yoxlanılıb" mənbəyi kimi bağla. Açar tələb edən API-lər üçün `.env` açarı varsa istifadə olunsun, yoxdursa gap kimi göstərilsin, susqun keçilməsin. | M | Orta: `company` və `due_diligence` növlərində ilkin mənbə payı artır. |
| 10 | **Elmi ədəbiyyat: istinad zənciri və qərəz riski** | PRISMA 2020 item 11 (risk of bias) və 15 (certainty) ([PMC8005924](https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/)). Undermind istinad izləri ilə adaptiv axtarış edir (vendor iddiası). Elicit üzrə müstəqil iş: 20 RCT-də mürəkkəb dəyişənlərdə ("intervention effects" 95% "partially equal") insan yoxlaması lazımdır ([PMC12462964](https://pmc.ncbi.nlm.nih.gov/articles/PMC12462964)). OpenScholar: GPT-4o istinadları 78–90% hallüsinasiya edir ([2411.14199](https://arxiv.org/abs/2411.14199)). OpenAlex API buradan 200 qaytarır. | `paper_check.py snowball <DOI>`: OpenAlex `referenced_works` və `cited_by` ilə bir addım geri və irəli. Nəticələr `searx_search` balı ilə sıralanır. Akademik finding-lərə `study`: `{design, n, preregistered, funding_conflict}` sahələri. `research-types` academic coverage-ə "qərəz riski" bəndi. Verifier sahələrin dolu olduğunu yoxlayır, mühakiməni fact-checker edir. DOI-nin mövcudluğu artıq Crossref ilə yoxlanır. | M | Orta: `academic` növündə tamlıq və sübutun gücü. |
| 11 | **SEO, press-reliz və hesabat satıcısı tavanı** | Anthropic: erkən agentlər "preferred SEO-optimized content farms over authoritative sources", prompt-dakı mənbə keyfiyyəti evristikası bunu düzəltdi. GEO görünürlüyü "up to 40%" artırır ([2311.09735](https://arxiv.org/abs/2311.09735)). OpenAI Deep Research özü "may struggle with distinguishing authoritative information from rumors" deyir ([OpenAI](https://openai.com/index/introducing-deep-research/)). | `trusted_domains.txt`-ə **mənfi** siyahı: press-reliz yayımçıları (məs. prnewswire, globenewswire, einpresswire, openpr) maks. tier 5. "Market size" satan hesabat saytları maks. tier 4, `origin` olaraq hesabat sahibi yazılmalıdır. Belə mənbədən gələn əsas rəqəm üçün tier 1–2 təsdiq məcburidir. `searx_search.py` reranking-də bu domenlərə cərimə. Siyahı nümunədir, domenləri real nəticələrdən toplamaq lazımdır. | S | Orta: bazar ölçüsü suallarında ən çox rast gəlinən zəif mənbə növü. |
| 12 | **Təzəlik: daha yeni buraxılış yoxlaması** | FreshQA: bütün modellər sürətlə dəyişən bilikdə və yanlış premisli suallarda çətinlik çəkir. Sübutun sayı və sırası düzgünlüyə təsir edir ([2310.03214](https://arxiv.org/abs/2310.03214)). Plugin 2 ildən köhnə datanı işarələyir, amma daha yeni dövrün mövcudluğunu yoxlamır. | `data_query` olan finding üçün verifier eyni seriyanın son dövrünü də soruşsun. Daha yeni dövr varsa `TƏZƏ DATA VAR` xəbərdarlığı versin (rədd yox). HTML mənbələr üçün `country_sources` xəritəsindəki "son buraxılış" səhifəsinə baxmaq fact-checker addımı olsun. | S | Orta-aşağı, ucuzdur. |
| 13 | **Düzəlişlər siyasəti və bilik bazasının etibarsızlaşdırılması** | IFCN: "Open and Honest Corrections Policy" və mənbə şəffaflığı ([IFCN](https://www.ifcncodeofprinciples.poynter.org/the-commitments)). Plugin `findings_kb.py`-da yoxlanılmış tapıntıları təkrar istifadə edir. | `findings_kb.py recheck`: KB-dəki tapıntıları dövri yenidən yoxlayır. Uğursuz olanı `invalidated` edir və onu işlədən hesabatların siyahısını çıxarır (`reports/*.verified.json` vasitəsilə). Hesabata `## Düzəlişlər` jurnalı (tarix, nə dəyişdi). `competitor-watch` cron-u bunu işə salsın. | S | Orta-aşağı: uzunmüddətli etibar. |
| 14 | **Dil balansı ölçüsü** | Multilingual RAG-da modellər ingilis sorğularında ingilis mənbələrə üstünlük verir, bu meyil aşağı resurslu dillərdə güclənir və bəzən daha relevant sənədin əvəzinə seçilir ([2509.13930](https://arxiv.org/abs/2509.13930)). Plugin artıq ən azı 2 dildə axtarışı tələb edir. | `verify_report.py` `quality.md`-yə əsas tapıntıların dil və domen-ölkə paylanmasını yazsın. Ölkə statistikası sualında yerli dildə ilkin mənbə yoxdursa, xəbərdarlıq versin. `country_sources.py` yerli dildə termin lüğəti də yaratsın (Wikidata label-ləri; Wikidata hazırda rate-limit edir, `RESULTS.md`-yə bax). | S | Orta-aşağı. |
| 15 | *(Tövsiyə edilmir, indilik)* Multi-agent debate və ya self-consistency ilə hər rəqəmin təkrar hesablanması | Debate və self-consistency faydalıdır ([2305.14325](https://arxiv.org/abs/2305.14325); GSM8K +17.9% [2203.11171](https://arxiv.org/abs/2203.11171)), amma hər ikisi riyazi və qısa cavab tapşırıqlarında ölçülüb. Xarici rəy olmadan öz-özünü düzəltmə etibarsızdır, bəzən nəticəni pisləşdirir ([2310.01798](https://arxiv.org/abs/2310.01798)). Plugin artıq xarici, deterministik yoxlamaya söykənir. | Yalnız `estimate` tipli əsas rəqəmlər üçün: `angles`-də eyni kəmiyyəti iki müstəqil yanaşma artıq hesablayır, bu self-consistency-nin ucuz versiyasıdır. Əlavə debate agenti yazmamaq. | — | Xərc artımı qeyri-müəyyən faydadan böyükdür. Ölçmə (#2) başqasını göstərərsə, yenidən baxılmalıdır. |

Qeyd: Claude API-nin Citations xüsusiyyəti `cited_text`-i sənəddən birbaşa çıxarır ("citations are guaranteed to contain valid pointers to the provided documents"; [docs](https://platform.claude.com/docs/en/build-with-claude/citations)). Bu, eval qoşqusunda və ya başsız işdə sitat çıxarmaq üçün faydalı ola bilər. Amma Claude Code plugin daxilində API açarı olmadan işləmir və structured outputs ilə birgə işlətmək olmur. Ona görə əsas axına daxil etməyi təklif etmirəm.

---

## 3. Qiymətləndirmə: konkret benchmark planı

### 3.1 Niyə lazımdır
- `tests/adversarial` (~465 hal) **verifier-in** yanlış təsdiq və yanlış rəddini ölçür. Bu, yaxşıdır və saxlanmalıdır, amma "hesabat düzgündürmü və tamdırmı" sualına cavab vermir.
- `evals/0*-…/graders` LLM-in PASS/FAIL qərarı və regex-dir (məs. `stat\.gov\.az`), qızıl rəqəm yoxdur. Bir işə salma üçün təsadüfi dəyişkənlik də ölçülmür.
- Nəticə: `hypotheses.json` və `angles.json` kimi bahalı qatların faydası bilinmir.

### 3.2 Xüsusi qızıl dəst: `evals/gold/` (40 sual)
- **Tərkib:**
  - 8 ölkə və dil (AZ, GE, TR, KZ, DE, AE, BR, ID və ya oxşar);
  - 5 növ (market, target_markets, legal, academic, policy);
  - 24 "rəqəm" sualı;
  - 6 "ziddiyyət" sualı: iki rəsmi mənbə fərqli rəqəm verir, məs. milli statistika ilə güzgü ticarət datası;
  - 6 "tələ" sualı: data yoxdur, yanlış premis var (FreshQA-dakı false-premise ideyası) və ya yalnız press-reliz rəqəmi var;
  - 4 "yeniləmə" sualı: yaxın vaxtda yeni buraxılış çıxıb.
- **Hər sual üçün `gold.json`:**
  - qızıl dəyər və tolerantlıq;
  - vahid, dövr, ölkə;
  - 1–2 qəbul edilən ilkin URL və saxlanmış snapshot;
  - "tapılmamalıdır" bayrağı;
  - ekspertin yazdığı coverage bəndləri (5–8 ədəd).
- Qızıl dəyərləri iki nəfər müstəqil yoxlayır. Snapshot-lar `research-data/pages`-də saxlanılır ki, mənbə dəyişəndə nəticə pozulmasın.
- **Ölçülər** (`scripts/eval_score.py`):
  1. *Rəqəm dəqiqliyi:* qızıl rəqəmlə uyğunluq (±1% və ya mənbədəki yuvarlaqlaşdırma; dövr və vahid də uyğun gəlməlidir).
  2. *Attribution dəqiqliyi:* hər hesabatdan təsadüfi 20 cümlə götürülür, insan "sitat cümləni dəstəkləyirmi" sualına cavab verir. Eyni nümunədə #1-dəki judge-un insanla razılaşması da ölçülür.
  3. *Tələ halları:* "tapılmadı" deyilməli olan yerdə deyilibmi. Uydurulan rəqəm sayı ayrıca hesablanır.
  4. *Ziddiyyət halları:* hər iki rəqəm göstərilib və fərqin səbəbi izah olunubmu.
  5. *Əhatə recall-u:* ekspert bəndlərinin neçəsi `found` və ya əsaslandırılmış `not_found`-dur.
  6. *Xərc:* USD, müddət, alət çağırışı, subagent sayı.
  7. *Sabitlik:* 10 sual 3 dəfə işlədilir, rəqəm cavablarının yayılması ölçülür.
- **Statistika:** 40 sualla yalnız böyük fərqlər görünür. Cüt müqayisə və bootstrap CI istifadə olunur. Kiçik fərqlər "fərq aşkarlanmadı" kimi yazılır. Ölçünün gücü haqqında bundan artıq iddia etmək olmaz.

### 3.3 İctimai benchmark-lar (seçmə alt dəstlər)
| Benchmark | Nə ölçür | Niyə uyğundur / uyğun deyil | Plan |
|---|---|---|---|
| **DeepResearch Bench** ([2506.11763](https://arxiv.org/abs/2506.11763), [repo](https://github.com/Ayanami0730/deep_research_bench)) | 100 PhD səviyyəli tapşırıq, 22 sahə (50 ingilis, 50 çin dilində). RACE hesabat keyfiyyətini, FACT isə istinad dəqiqliyini və effektiv istinad sayını ölçür. | FACT pluginin əsas iddiasını birbaşa ölçür. Dezavantajları: judge xarici LLM-dir (repo defaultu OpenRouter/OpenAI modelləri), skraping üçün Jina açarı lazımdır, tapşırıqlar pluginin bazar/ölkə fokusundan fərqlidir. | Əvvəlcə ingiliscə 50 tapşırıqdan 20-si, sonra 50-si. `scripts/export_drb.py` render olunmuş `.md`-ni `{id, prompt, article}` jsonl-a çevirir, linklər normal URL kimi saxlanır. Əsas ölçü FACT Citation Accuracy-dir, RACE ikinci dərəcəlidir. İstinad nöqtəsi: LangChain open_deep_research RACE 0.4344 (repo-dakı cədvəl). |
| **LiveResearchBench** ([2510.14240](https://arxiv.org/abs/2510.14240)) | 100 ekspert tapşırığı. DeepEval: əhatə, təqdimat, istinad dəqiqliyi və əlaqəsi, ardıcıllıq, təhlilin dərinliyi. | Real həyat, korporativ və akademik tapşırıqlar, 17 sistemlə müqayisə. Kod və judge tələblərini yoxlamamışam. | DRB-dən sonra, 20 tapşırıq. |
| **FRAMES** ([2409.12941](https://arxiv.org/abs/2409.12941), [HF](https://huggingface.co/datasets/google/frames-benchmark)) | 824 multi-hop sual, qısa cavab. "Numerical / Tabular reasoning" tipləri var. Axtarışsız SOTA 0.40, multi-step retrieval ilə 0.66. | "Tez rəqəm" rejimini ucuz ölçmək üçündür. Mənbələr Vikipediyadır, plugin isə Vikipediyanı əsas rəqəm mənbəyi kimi qəbul etmir. Bu, plugin üçün mənfi bal yarada bilər və bu fərq hesabatda göstərilməlidir. | `Numerical reasoning` tipli 100 sual. Ölçülər: exact-match və "tapılmadı" payı. |
| **BrowseComp** ([2504.12516](https://arxiv.org/abs/2504.12516), [OpenAI](https://openai.com/index/browsecomp/)) | 1 266 çətin tapılan qısa cavab. Deep Research 51.5%, GPT-4o browsing ilə 1.9%. | Israrlı axtarışı ölçür. Uzun hesabatı və verifikasiyanı ölçmür. Bahalıdır. | Yalnız 30 suallıq smoke test, axtarış alətlərindəki (SearXNG, `--official-sites`) dəyişikliklərin reqressiyasını tutmaq üçün. Əsas ölçü deyil. |
| GAIA ([2311.12983](https://arxiv.org/abs/2311.12983)) | 466 ümumi köməkçi sualı. | Fayl, multimodal və ümumi agent qabiliyyətləri. Pluginin məqsədinə uyğun deyil. | Tövsiyə edilmir. |

### 3.4 Baseline-lar və ablation
1. **B0:** eyni model, Claude Code, pluginsiz (yalnız WebSearch/WebFetch). Bu, əsas müqayisədir.
2. **B1:** plugin, hook və verifier söndürülüb. Verifier-in öz töhfəsini göstərir.
3. **B2:** plugin, `angles` + `hypotheses` söndürülüb. Yeni qatların töhfəsini göstərir.
4. **B3:** plugin, SearXNG söndürülüb (yalnız daxili axtarış).
5. **Xarici:** GPT Researcher deep mode ([repo](https://github.com/assafelovic/gpt-researcher); README ~$1.30 və 7–12 dəq deyir) və LangChain open_deep_research. Kommersiya Deep Research məhsulları yalnız əl ilə, kiçik nümunədə və istifadə şərtlərinə uyğun olarsa.
6. **Hesabat:** `tests/RESULTS.md`-yə hər buraxılış üçün cədvəl: ölçü × sistem, CI ilə. Pozitiv nəticə alınmayan qat sadələşdirilir və ya söndürülür.

---

## 4. Artıq edilənlər: ədəbiyyatla uyğunluq (təkrar etməmək üçün)

| Pluginin xüsusiyyəti | Ədəbiyyatdakı qarşılığı | Qeyd və boşluq |
|---|---|---|
| Hər rəqəm ayrıca finding, hərfi sitat, mənbə URL-i | FActScore və SAFE-in atom faktları ([2305.14251](https://arxiv.org/abs/2305.14251), [2403.18802](https://arxiv.org/abs/2403.18802)), AIS ([2112.12870](https://arxiv.org/abs/2112.12870)) | Rəqəm üçün güclüdür: deterministik sətir uyğunluğu NLI-dən etibarlıdır. Rəqəmsiz iddialar əhatə olunmur (#7). |
| Verifier səhifəni yenidən açır və rədd səbəbini agentə qaytarır (hook, 3 cəhd) | RARR "research & revise" ([2210.08726](https://arxiv.org/abs/2210.08726)). Xarici rəy olmadan öz-özünü düzəltmə zəifdir ([2310.01798](https://arxiv.org/abs/2310.01798)), plugin isə xarici rəy verir. | Düzgün istiqamətdir, saxlanmalıdır. |
| Ayrı fact-checker agenti canlı yoxlayır və imzalı hökm yazır | Chain-of-Verification: yoxlama suallarına ayrıca cavab verilir ki, qaralama təsir etməsin ([2309.11495](https://arxiv.org/abs/2309.11495)) | Fact-checker indiki halda yalnız `key` tapıntıları yoxlayır və cümlə səviyyəsinə baxmır (#1). |
| Critic (əks mövqe, ən zəif fərziyyə, ≥3 etiraz, cavab məcburi) | CIA: Devil's Advocacy, Key Assumptions Check ([CIA PDF](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf)) | KAC-ın "nə baş versə fərziyyəni yenidən düşünmək lazımdır" hissəsi (indikatorlar) yoxdur. Bunu #4-ə `indicators` sahəsi kimi əlavə etmək olar. |
| `hypotheses.json` (≥3, alternative + null, `refute_if`, maşın sınağı, 2 domen) | ACH ([CIA PDF](https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf)) | Matris və diaqnostiklik yoxdur (#4). |
| `angles.json` (top-down, bottom-up, analogue, stakeholder, inverse…) + `triangulate.py` | STORM-un perspektivə əsaslanan sual yaratması ([2402.14207](https://arxiv.org/abs/2402.14207)), Co-STORM ([2408.15232](https://arxiv.org/abs/2408.15232)), reference class forecasting, yəni "outside view" ([1302.3642](https://arxiv.org/abs/1302.3642)) | STORM-un ekspert rəyi iki riski göstərir: "source bias transfer" və "over-association of unrelated facts". Hər bucağın öz sübutu qaydası birinciyə qarşıdır. İkincisinə qarşı #1 lazımdır. STORM-dakı "sual verən perspektiv ilə ekspert arasında simulyasiya olunmuş dialoq" yoxdur. Onu əlavə etməyi təklif etmirəm (xərc), bucaq sualları bu rolu qismən oynayır. |
| Paralel researcher subagentləri, fayla yazılan tapıntılar | Anthropic orchestrator-worker sistemi: subagent nəticələrini xarici yaddaşa yazır, lead agentə yalnız istinad ötürülür ([Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)) | Səy miqyası və brif sərhədləri çatışmır (#6). |
| Mənbə səviyyəsi 1–6, `trusted_domains.txt`, `tier_reason` | CIA "Quality of Information Check"; IFCN "Prefer primary sources" ([IFCN](https://www.ifcncodeofprinciples.poynter.org/the-commitments)) | Mənfi siyahı yoxdur (#11). |
| Başqa domendə müstəqil təsdiq; surət, güzgü və istinad edən mənbə rədd olunur | Lateral reading və SIFT-in "Trace claims… to the original context" addımı ([SIFT](https://hapgood.us/2019/06/19/sift-the-four-moves/), [Stanford](https://ed.stanford.edu/news/stanford-scholars-observe-experts-see-how-they-evaluate-credibility-information-online)). IFCN "cross-check… against more than one named source". | Güclü tərəfdir. |
| Coverage checklist + gaps (`not_found` üçün ≥2 yer) | PRISMA axın diaqramı və axtarış hesabatı ([PMC8005924](https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/), [PRISMA-S](https://pmc.ncbi.nlm.nih.gov/articles/PMC8270366)) | Axtarış jurnalı maşınla yoxlanmır (#5). |
| Köhnə data bayrağı, `stale_note` | FreshQA ([2310.03214](https://arxiv.org/abs/2310.03214)) | Daha yeni buraxılış yoxlanmır (#12). |
| `paper_check.py` (geri çağırma, Unpaywall), `--science` (OpenAlex, Crossref, S2, arXiv) | OpenScholar: hallüsinasiya olunmuş istinadlar problemi ([2411.14199](https://arxiv.org/abs/2411.14199)) | DOI və geri çağırma yoxlaması var. Qərəz riski və snowballing yoxdur (#10). |
| `data_query`: IMF və WB sorğusu verifier tərəfindən yenidən işlədilir | Strukturlaşdırılmış mənbələr HTML sitatından daha etibarlı yoxlanır | Yalnız 2 provayder var (#8). |
| Token rejimi `{{f:id}}` | Rəqəmin əl ilə yazılması zamanı səhvin qarşısını alır | Bu, səhv rəqəmi aradan qaldırır, amma səhv kontekstdə işlədilən düzgün rəqəmi yox (#1). |
| Çoxdilli axtarış (≥2 dil, SearXNG, Yandex/Naver) | Multilingual RAG-da dil meyli ([2509.13930](https://arxiv.org/abs/2509.13930)) | Ölçülmür (#14). |
| Snapshot və arxiv fallback, `--live` son yoxlama | IFCN reproduksiya ("so readers can replicate") | Yaxşıdır. |
| Yoxlanmış tapıntılar KB-si | Anthropic: xarici yaddaş, fazaların xülasəsi | Etibarsızlaşdırma yoxdur (#13). |

---

## 5. Zəif yerlər: tipik xəta və plugin üçün konkret cavab

| Tipik xəta | Sübut | Pluginin indiki vəziyyəti | Əlavə tədbir |
|---|---|---|---|
| Uydurulmuş istinad və ya URL | OpenScholar: GPT-4o 78–90% ([2411.14199](https://arxiv.org/abs/2411.14199)). Tow Center: 8 AI axtarış aləti, 1 600 sorğu, >60% səhv cavab. Gemini və Grok 3 düzgündən çox uydurma link verib ([Nieman Lab](https://www.niemanlab.org/2025/03/ai-search-engines-fail-to-produce-accurate-citations-in-over-60-of-tests/)). | Həll olunub: verifier URL-i açır və sitatı tapmalıdır. | — |
| İstinad var, amma iddianı dəstəkləmir | ALCE 50%, SourceCheckup 50–90% cavab, ~30% ifadə | Yalnız rəqəm səviyyəsində həll olunub | #1, #7 |
| SEO və content farm mənbələri | Anthropic müşahidəsi, GEO 40% | Tier və reranking var | #11 |
| Qeyri-müəyyənliyi bildirməmə | Nieman Lab: ChatGPT 134 səhv istinadın yalnız 15-də ehtiyatlı dil işlədib. OpenAI Deep Research "weakness in confidence calibration" deyir. | `confidence` sahəsi, gaps bölməsi, TƏXMİN işarəsi | Etibarlılıq səviyyəsini tier, təsdiq və attribution hökmündən **skript** hesablasın, model yazmasın |
| Köhnə data | FreshQA | 2 il qaydası | #12 |
| Xərc və gecikmə | Multi-agent ~15× token; pluginin v0.7 sınağı $29 | Ölçülmür | #6 |
| Həcm keyfiyyət demək deyil | Anthropic: BrowseComp-da token istifadəsi variasiyanın 80%-ni izah edir. Pluginin öz v0.7 təcrübəsi: oxunan sənədlərin 21%-i mövzuya aiddir, 1 586 domendən 1 243-ündə tək sənəd var, təsdiq 0/73. | Deep-research rejimi buraxılışa daxil edilməyib | Kəmiyyət əvəzinə hədəfli `site:` və API sorğuları. Doyma qaydası (#5). Bu ikisi ziddiyyət deyil: BrowseComp qısa cavab tapmağı ölçür, pluginin hədəfi isə təsdiqlənmiş rəqəmdir. |
| Prompt injection | Greshake et al. | Qoruma yoxdur | #3 |
| İngilis mənbələrinə meyl | 2509.13930 | ≥2 dil qaydası | #14 |
| Avtomatik judge-un özü səhv edir | AttributionBench ~80% F1; parçalama skoru dəyişir (2403.11903) | — | #1-də iki judge, razılaşmayanda insan. #2-də judge-insan razılaşması ölçülür. |

---

## 6. Əlavə: API yoxlaması (bu konteyner, 2026-12-20, `curl`, HTTP kodu)

| Kod | Endpoint |
|---|---|
| 200 | `api.gleif.org/api/v1/lei-records` · `sdmx.oecd.org/public/rest/dataflow` · `ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/…` · `data-api.ecb.europa.eu/service/data/EXR/…` · `stats.bis.org/api/v2/structure/dataflow/BIS` · `api.statistiken.bundesbank.de/rest/data/…` · `rplumber.ilo.org/data/indicator/…` · `unstats.un.org/sdgapi/v1/sdg/Goal/List` · `comtradeapi.un.org/public/v1/preview/…` · `ghoapi.azureedge.net/api/Indicator` · `api.worldbank.org/v2/…` · `api.openalex.org/works` · `api.crossref.org/works` · `www.ebi.ac.uk/europepmc/webservices/rest/search` · `scholar.archive.org/search` · `zenodo.org/api/records` · `efts.sec.gov/LATEST/search-index` · `publications.europa.eu/webapi/rdf/sparql` · `www.legislation.gov.uk/…/data.xml` · `www.federalregister.gov/api/v1/documents.json` · `api.govinfo.gov/collections?api_key=DEMO_KEY` · `data.europa.eu/api/hub/search/search` · `index.commoncrawl.org/collinfo.json` · `archive.org/wayback/available` |
| 401 (açar lazımdır) | `api.company-information.service.gov.uk` · `api.opencorporates.com` · `www.courtlistener.com/api/rest/v4/search` |
| 403 | `sdmx.ilo.org` · `data.imf.org` (pluginin IMF yolu `api.imf.org`-dur) · `www.trademap.org` · `data.oecd.org` |
| 429 | `api.gdeltproject.org` · `api.core.ac.uk` · `api.semanticscholar.org` |
| 521 / bağlantı yoxdur | `fenixservices.fao.org/faostat/api` (521) · `filings.xbrl.org/api` (cavab yoxdur) |

Status kodu yalnız əlçatanlığı göstərir. Hər provayderin məzmunu və şərtləri inteqrasiyadan əvvəl ayrıca yoxlanmalıdır. Pullu divarlar üçün qanuni yol bunlardır: Unpaywall və OpenAlex OA lokasiyaları, Europe PMC, arXiv, scholar.archive.org, müəllif repozitoriyaları. Bloklayan saytı keçməmək qaydası (`research-method`) saxlanmalıdır.

---

## 7. Açdığım mənbələr

Deep research sistemləri:
- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
- OpenAI, Introducing deep research: https://openai.com/index/introducing-deep-research/
- Google, Gemini Deep Research overview: https://gemini.google/overview/deep-research/
- STORM: https://arxiv.org/abs/2402.14207
- Co-STORM: https://arxiv.org/abs/2408.15232
- GPT Researcher: https://github.com/assafelovic/gpt-researcher
- LangChain open_deep_research: https://github.com/langchain-ai/open_deep_research
- Undermind whitepaper (vendor): https://www.undermind.ai/whitepaper.pdf
- OpenScholar: https://arxiv.org/abs/2411.14199
- Bianchi et al. 2025, Elicit vs human extraction: https://pmc.ncbi.nlm.nih.gov/articles/PMC12462964
- Claude Citations docs: https://platform.claude.com/docs/en/build-with-claude/citations

Faktların yoxlanması və attribution:
- SAFE / LongFact: https://arxiv.org/abs/2403.18802
- FActScore: https://arxiv.org/abs/2305.14251
- Chain-of-Verification: https://arxiv.org/abs/2309.11495
- RARR: https://arxiv.org/abs/2210.08726
- ALCE: https://arxiv.org/abs/2305.14627
- AIS: https://arxiv.org/abs/2112.12870
- MiniCheck: https://arxiv.org/abs/2404.10774
- AttributionBench: https://arxiv.org/abs/2402.15089
- VeriScore: https://arxiv.org/abs/2406.19276
- Claim decomposition (Wanner et al.): https://arxiv.org/abs/2403.11903
- SourceCheckup (Nature Communications 2025): https://pmc.ncbi.nlm.nih.gov/articles/PMC12003634/
- Multi-agent debate: https://arxiv.org/abs/2305.14325
- Self-consistency: https://arxiv.org/abs/2203.11171
- LLMs cannot self-correct reasoning yet: https://arxiv.org/abs/2310.01798

Benchmark-lar:
- DeepResearch Bench: https://arxiv.org/abs/2506.11763, https://github.com/Ayanami0730/deep_research_bench
- BrowseComp: https://arxiv.org/abs/2504.12516, https://openai.com/index/browsecomp/
- FRAMES: https://arxiv.org/abs/2409.12941, https://huggingface.co/datasets/google/frames-benchmark
- GAIA: https://arxiv.org/abs/2311.12983
- LiveResearchBench: https://arxiv.org/abs/2510.14240
- DeepResearchEval: https://arxiv.org/abs/2601.09688
- DEER: https://arxiv.org/abs/2512.17776
- FreshQA / FreshLLMs: https://arxiv.org/abs/2310.03214

Peşəkar praktika:
- CIA, A Tradecraft Primer (2009): https://www.cia.gov/resources/csi/static/955180a45afe3f5013772c313b16face/Tradecraft-Primer-apr09.pdf
- PRISMA 2020: https://pmc.ncbi.nlm.nih.gov/articles/PMC8005924/
- PRISMA-S: https://pmc.ncbi.nlm.nih.gov/articles/PMC8270366
- IFCN Code of Principles: https://www.ifcncodeofprinciples.poynter.org/the-commitments
- SIFT (Caulfield): https://hapgood.us/2019/06/19/sift-the-four-moves/
- Lateral reading (Stanford): https://ed.stanford.edu/news/stanford-scholars-observe-experts-see-how-they-evaluate-credibility-information-online
- Reference class forecasting (Flyvbjerg): https://arxiv.org/abs/1302.3642

Zəif yerlər:
- Tow Center tədqiqatı, Nieman Lab xülasəsi: https://www.niemanlab.org/2025/03/ai-search-engines-fail-to-produce-accurate-citations-in-over-60-of-tests/ (CJR-in orijinal səhifəsi bu konteynerdən 403 qaytardı)
- GEO: https://arxiv.org/abs/2311.09735
- Indirect prompt injection: https://arxiv.org/abs/2302.12173
- Linguistic Nepotism (multilingual RAG): https://arxiv.org/abs/2509.13930

Açmadığım, amma tapşırıqda adı çəkilən sistemlər: Perplexity, Consensus, SciSpace. Bunlar haqqında yuxarıda heç bir iddia yazmamışam.
