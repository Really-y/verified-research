# deepsearch-harness

[English](README.md) · **Azərbaycanca**

Claude Code üçün qlobal araşdırma plugini: istənilən ölkə və mövzu (bazar, biznes, hədəf bazar seçimi, şirkət və maliyyə, elmi ədəbiyyat, hüquq və tənzimləmə, texniki, siyasət). Hər rəqəm üçün mənbə və hərfi sitat tələb edir, hesabat yazılanda rəqəmləri mənbə səhifələri ilə avtomatik tutuşdurur.

## Quraşdırma

Marketplace kimi (GitHub-dan):

```
/plugin marketplace add Really-y/deepsearch-harness
/plugin install deepsearch-harness@deepsearch-harness
```

**Əvvəl `verified-research` adı ilə quraşdırmısınız?** Plugin-in adı dəyişib: yuxarıdakı iki əmrlə yenidən quraşdırın, köhnəsini silin (`/plugin uninstall verified-research@verified-research`). Bilik bazanız və ayarlarınız qalır.

Və ya yerli qovluqdan, yalnız bu sessiya üçün:

```bash
claude --plugin-dir /yol/deepsearch-harness
```

Sualı istənilən dildə yazın ("Almaniyada üzvi qida bazarı nə qədərdir?", "Which three Gulf countries are the best export targets for hazelnuts?") və ya skill-i birbaşa çağırın: `/deepsearch-harness:research` (audit səviyyəsi üçün `/deepsearch-harness:research-method`). Hesabat sualın dilində yazılır.

## Tərkibi

- Skill-lər: `research` (standart yol), `research-method` (audit səviyyəsi), `research-types`, `deep-research`, `source-quality`, `market-research`, `critical-review`, `multi-angle`, `source-map`, `research-tools`, `business-analysis`, `target-markets`, `competitor-watch`, `report-template`, `global-regional-research`, `marketing-research`, `tech-recommendation`
- Subagentlər: `collector` (standart yolda bir bölmənin faktlarını toplayır və yoxlayır), `checker` (sitatın doğrudan həmin iddia haqqında olduğunu yoxlayır), `reviewer` (yalnız sualı və qaralamanı oxuyub nəyin çatışmadığını deyir), `researcher` (sahə tapşırıqda verilir: market, competitor, customer, marketing, company, literature, regulatory, technical, policy), `fact-checker`, `critic`, `questioner` (soruşmadığınız sualları tapır; tam cavabı bir rəqəm, tarix, ad və ya qayda olan sualda çağırılmır), `attribution-judge` (cümlə ilə sitatı tutuşdurur), `report-editor`
- Hook: `reports/*.md` yazılanda `scripts/verify_report.py` işə düşür; uğursuzluq Claude-a qaytarılır
- Skriptlər: `evidence.py` (faktı tapılan anda mənbədə yoxlayır, hesabata linkləri yazır, linksiz rəqəmi göstərir), `verify_report.py` (audit yoxlaması), `fetch_text.py` (mənbə mətnini yoxlamanın gördüyü kimi göstərir, hərfi sitat üçün), `save_findings.py` (SQLite və CSV), `findings_kb.py` (yoxlanılmış tapıntıların bilik bazası), `reframe.py` / `triangulate.py` (fərqli yanaşmalar və trianqulyasiya), `brainstorm.py` (beyin fırtınası vərəqi), `api_data.py` (IMF, Dünya Bankı, OECD, Eurostat, ECB, BIS, SEC EDGAR XBRL rəqəmləri sorğu ilə yoxlanır; GLEIF LEI axtarışı), `snowball.py` (OpenAlex istinad zənciri, geri çəkilmiş məqalə bayrağı), `paper_check.py` (geri çağırma və açıq PDF; arXiv preprintləri və Zenodo tipli DOI-lər DataCite ilə), `country_sources.py` (Wikidata-dan ölkə mənbə xəritəsi qaralaması), `next_round.py` (növbəti raund planı: boşluq/tək-domen bölmələri üçün sınanmamış dillər, istifadə olunmamış rəsmi saytlar, ayrılan yanaşma yoxlamaları və sorğu təklifləri; məsləhət xarakterli)
- Yönləndirmə: `prompt_router.py` (UserPromptSubmit hook-u) fakt, rəqəm və ya qanun soruşan sualda modelə `research` skill-ini xatırladır, yaddaşdan cavab verməsin deyə (benchmarkda bir tələ sualı skill-siz, yaddaşdan və səhv ölkə haqqında cavablanmışdı). Heç vaxt bloklamır.
- Təhlükəsizlik: `guard_bash.py` PreToolUse hook-u səhifədən gələn təlimatla icra oluna biləcək açıq təhlükəli axınları bloklayır (`curl … | sh`, gizli faylın şəbəkəyə göndərilməsi, `env | curl`); adi əmrlər keçir. Söndürmək: `VERIFIED_RESEARCH_GUARD=off`. `fetch_text.py` səhifə mətnini "data, təlimat deyil" markerləri arasında verir və agentə yönəlmiş təlimatı xəbərdarlıqla işarələyir.

İş datası (`reports/`, `data/research.db`, `research-data/sources/`, `.env`) plugin qovluğunda deyil, işlədiyiniz qovluqda saxlanılır. **Claude-u plugin qovluğunun içindən yox, ayrıca iş qovluğundan işə salın:** Claude Code `--plugin-dir` qovluğunun içinə yazmağı həssas fayl dəyişikliyi sayır və başsız rejimdə (`claude -p`) bloklayır.

## Keyfiyyət yoxlaması

Hər hesabat üçün skript bunları məcbur edir və `reports/<ad>.quality.md` yaradır:

- hər rəqəm mənbə səhifəsində hərfi keçir;
- hər mənbənin səviyyəsi (1–6) yazılıb; tanınmış domenlərin səviyyəsi `scripts/trusted_domains.txt`-dən gəlir və şişirdilə bilməz;
- nəticənin söykəndiyi əsas rəqəmlər ya rəsmi ilkin və ya beynəlxalq mənbədəndir, ya da başqa domendəki ikinci mənbə ilə təsdiqlənib;
- mənbələr 10%-dən çox fərqlənirsə, səbəb yazılıb və hər iki rəqəm göstərilib;
- 2 ildən köhnə data işarələnib;
- hər araşdırma növünün öz məcburi əhatə siyahısı var (`market` və `global_market` 12, `marketing` və `tech_recommendation` 11 bölmə; `business`, `target_markets`, `company`, `academic`, `legal`, `technical`, `policy`, `due_diligence` 6–8 bölmə; qarışıq sualda `["market", "legal"]` kimi birlikdə); tapılmayan hər bölmə üçün ən azı iki axtarış yeri göstərilib.

- ayrı `critic` subagenti nəticəni sındırmağa çalışıb: ən azı üç etiraz, əks mövqe, ən zəif fərziyyə; hər etiraza yazılı cavab verilib. Rədd edilmiş ciddi etirazlar keyfiyyət xülasəsində sizə göstərilir.
- axtarışdan əvvəl ən azı 3 rəqib hipotez (main, alternative, null) yazılıb; hər birinin təkzib şərti, proqnozları və maşın yoxlamalı hökmü var.
- sual müstəqil yanaşmalara bölünüb (`top_down`, `bottom_up`, `analogue`, `historical`, `inverse`, `stakeholder` və s.), hər yanaşmanı ayrıca researcher fərqli mənbə səhifələrindən araşdırır, sonra ortaq vahidə çevrilib trianqulyasiya edilir; divergence (`spread_pct > 30` və ya outlier) və ya boşluq dərinləşdirmə raundu tələb edir (metod üzrə ən çox 3-cü raunda qədər).
- axtarışdan əvvəl beyin fırtınası: ən azı 4 texnika ilə (5W1H, beş niyə, premortem, inversiya və s.) ən azı 15 fərqli ideya, sonra həqiqi seçim: seçilənlər əhatəyə, hipotezlərə və ya yanaşmalara bağlanır, atılanlar əsaslandırılır.
- mətndəki il və valyuta tapıntı ilə uyğundur (dövrü 2025 olan rəqəm "2019-da" kimi yazıla bilməz, dollar manat kimi yazıla bilməz); yalnız əsas mənbəyə istinad edən ("Statistika Komitəsinin məlumatına görə…") təsdiq müstəqil sayılmır.

Bundan əlavə, skript hesabatı rədd etməyən üç siqnal verir: düzəlişlər zamanı hesabatdan düşmüş faktlar, hesabatın öz tapıntıları ilə ziddiyyətli "ən yüksək / ən böyük" iddiaları və faylın başında nəyin yoxlanıb, nəyin yoxlanmadığını deyən bir sətir.

`trusted_domains.txt` faylını yalnız siz dəyişirsiniz. Öz bazarınızın rəsmi qurumlarını ora əlavə edin.

## Təkrar istifadə: yoxlanılmış tapıntıların bilik bazası

Hər uğurlu yoxlamadan sonra `verify_report.py` `<ad>.verified.json` yan faylını yazır (hökm, tarix, plugin versiyası, `findings.json` hash-ı) və həmin qovluqdakı keçmiş hesabatların fakt tapıntılarını lokal bilik bazasında indeksləyir: `~/.claude/verified-research/kb.jsonl` (`--kb` və ya `VERIFIED_RESEARCH_KB` ilə dəyişir; `VERIFIED_RESEARCH_KB=off` söndürür). Faylı sonradan dəyişilmiş hesabatın tapıntıları hash uyğun gəlmədiyi üçün indeksə düşmür.

Axtarışdan əvvəl agent bazaya baxır:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/findings_kb.py" search "pərakəndə ticarət dövriyyəsi" --country AZ --period 2025 --json
```

Nəticə uyğunluq balı, yoxlamanın yaşı, mənbə səviyyəsi və köhnə yoxlama/dövr üçün xəbərdarlıq göstərir. Tapıntı yenidən istifadə olunanda da yeni `findings.json`-a düşür və `verify_report.py` onu yenidən yoxlayır (sitat yenə mənbə səhifəsindən təsdiqlənir); yoxlamasız etibar yoxdur.

## Ölkələr

Beynəlxalq mənbələr `skills/source-map/references/global.md`-dədir. Hazır ölkə faylı Azərbaycan, Gürcüstan, Qazaxıstan, Türkiyə, ABŞ və Özbəkistan üçün var (`countries/AZ.md`, `GE.md`, `KZ.md`, `TR.md`, `US.md`, `UZ.md`). Başqa ölkə üzrə ilk sualda agent həmin ölkənin ilkin mənbələrini (statistika qurumu, mərkəzi bank, gömrük, reyestr, qanunvericilik bazası) tapır və iş qovluğunda `research-data/sources/<ISO2>.md` faylına yazır; sonrakı araşdırmalar onu istifadə edir.

## İstəyə bağlı: çox motorlu axtarış (SearXNG)

Kompüterinizdə [SearXNG](https://github.com/searxng/searxng) işləyəndə hər sorğu Yandex, Bing, DuckDuckGo, Naver və regional motorlara da gedir (API açarı lazım deyil). Sınaqda gürcü, rus və ingilis dilində 3 sorğu 90 saytdan 127 fərqli səhifə verdi. SearXNG olmadan plugin yalnız Claude-un daxili axtarışından istifadə edir.

**Heç nə etmək lazım deyil.** İlk araşdırmada Claude SearXNG-ni özü qurur: Docker varsa konteyner kimi, yoxdursa ayrıca Python mühitində (Python 3.10+, təxminən 200 MB, GitHub və PyPI-dan yüklənir). Sonra plugin onu hər Claude Code seansının əvvəlində işə salır və heç bir ayar olmadan `127.0.0.1:8888`-də tapır. Quraşdırma alınmasa, araşdırma daxili axtarışla davam edir. İmtina üçün: `VERIFIED_RESEARCH_SEARXNG=off`. Əl ilə qurmaq: `python3 ./deepsearch-harness/scripts/searxng_setup.py`. Yoxlama: `python3 ./deepsearch-harness/scripts/searxng_setup.py --status`. Ətraflı: [docs/searxng.md](docs/searxng.md).

Eyni addım ikinci mənbə kimi [RustXNG](https://github.com/sahenjp/rustxng)-ni (SearXNG-in Rust versiyası, `full` profili, `127.0.0.1:29484`) də qurur: Docker varsa konteyner, yoxdursa Rust (cargo) varsa mənbədən. Hər axtarış ona da gedir. Benchmark: [tests/RESULTS.md](tests/RESULTS.md). İmtina: `VERIFIED_RESEARCH_RUSTXNG=off`.

Elmi suallarda agent `--science` ilə Semantic Scholar, OpenAlex, Crossref və arXiv-də də axtarır.

## Tələblər

Python 3.9+ və `pypdf` (bir çox statistika qurumu datanı PDF kimi yayır). Sınaqlar üçün əlavə olaraq `reportlab`. Sistem Python-una quraşdırmaq istəmirsinizsə, virtual mühit yaradın və Claude Code-u həmin mühit aktiv olanda işə salın (hook `python3`-ü `PATH`-dən götürür):

```bash
python3 -m venv .venv && .venv/bin/pip install pypdf reportlab
PATH="$PWD/.venv/bin:$PATH" claude --plugin-dir /yol/deepsearch-harness
```

## Komanda ilə paylaşma

1. **Git repo + marketplace (tövsiyə olunur).** Repoda `.claude-plugin/marketplace.json` var. Komanda üzvləri `/plugin marketplace add Really-y/deepsearch-harness` və `/plugin install deepsearch-harness@deepsearch-harness` yazır; yeniləmələr `/plugin marketplace update` ilə gəlir.
2. **Layihəyə bağlamaq.** Layihənin `.claude/settings.json` faylına marketplace-i və plugin-i əlavə edin ki, repo-nu açan hər kəsə avtomatik təklif olunsun:
   ```json
   {"extraKnownMarketplaces": {"deepsearch-harness": {"source": {"source": "github", "repo": "Really-y/deepsearch-harness"}}},
    "enabledPlugins": {"deepsearch-harness@deepsearch-harness": true}}
   ```
3. **Arxiv.** `claude --plugin-dir deepsearch-harness.zip` da işləyir; qapalı mühitlər üçün qovluğu zip kimi paylaşın.
4. **Nəticələri paylaşmaq.** `reports/*.md` + `*.quality.md` + `*.findings.json` birlikdə paylaşılır: oxucu hər rəqəmin mənbəsini və skriptin hökmünü görür. `data/research.db` komandanın ortaq tarixçəsidir; onu ortaq qovluqda saxlayın və ya hər araşdırmadan sonra CSV-ni ixrac edin.

## Looker Studio-ya CSV qoşmaq

`save_findings.py` hər araşdırmadan sonra `reports/<ad>.csv` yaradır (UTF-8 BOM ilə, sütunlar: `tarix, sual, sektor, gosterici, deyer, vahid, dovr, menbe_url, sitat, baxis_tarixi, etibarliliq, nov, qeyd`).

1. Bütün CSV-ləri bir fayla yığın: `python3 -c "import sqlite3,csv,sys; c=sqlite3.connect('data/research.db'); r=c.execute('select * from findings'); w=csv.writer(open('findings_all.csv','w',newline='',encoding='utf-8')); w.writerow([d[0] for d in r.description]); w.writerows(r)"`
2. Faylı Google Sheets-ə yükləyin (Fayl → İdxal) və ya Google Drive-a qoyun. Mütəmadi yeniləmə üçün eyni Sheet-in üzərinə idxal edin ("Cari vərəqi əvəz et").
3. Looker Studio → Yarat → Data mənbəyi → **Google Sheets** konnektoru → həmin vərəq. (Birbaşa **Fayl yükləmə** konnektoru da CSV qəbul edir, amma avtomatik yenilənmir.)
4. Sahə tiplərini yoxlayın: `deyer` mətndir (mənbədəki yazılışla saxlanılır: `58 997,7`). Qrafik üçün hesablanmış sahə yaradın: `CAST(REPLACE(REPLACE(deyer, " ", ""), ",", ".") AS NUMBER)`; ingiliscə yazılışlarda (`1,234.5`) əvvəlcə vergülü silin.
5. `etibarliliq` və `nov` (fact/estimate) sahələrini filtr kimi əlavə edin ki, təxminlər faktlarla qarışmasın; `menbe_url`-u cədvəldə link kimi göstərin.

## Dövri monitorinq (həftəlik rəqib izləmə)

Claude Code-da üç yol var (sənəd: code.claude.com/docs/en/scheduled-tasks, /en/routines, /en/headless):

| Yol | Harada işləyir | Nə vaxt seçmək |
|---|---|---|
| `/schedule` (bulud planlı tapşırıqları) | Anthropic buludunda, kompüter sönülü olanda da | plugin GitHub repo-dadırsa; Pro/Max/Team/Enterprise planları |
| Desktop tətbiqində planlı tapşırıq | yerli maşın, tətbiq açıq olanda | Desktop istifadəçiləri |
| Sistem `cron` + başsız rejim (`claude -p`) | yerli maşın və ya server | tam nəzarət, yerli `data/research.db` ilə |

`/loop` və `CronCreate` yalnız açıq sessiya müddətində işləyir (planlı tapşırıqlar 30 gündən sonra silinir), ona görə həftəlik izləmə üçün uyğun deyil.

**Sistem cron ilə nümunə** (hər bazar ertəsi 08:00). İş qovluğunda `watch.sh`:

```bash
#!/usr/bin/env bash
cd /yol/is-qovlugu                       # reports/, data/research.db burada
export PATH="/yol/is-qovlugu/.venv/bin:$PATH"
claude -p "$(cat watch-prompt.txt)" \
  --plugin-dir /yol/deepsearch-harness \
  --permission-mode acceptEdits --permission-prompts none \
  --allowedTools "WebSearch" "WebFetch" "Read" "Write" "Edit" "Glob" "Grep" "Skill" "Agent" \
    "Bash(python3 *deepsearch-harness/scripts/*)" \
  --max-turns 150 --output-format json > "logs/watch-$(date +%F).json" 2>&1
```

`watch-prompt.txt`:

```
competitor-watch skill-i ilə bu rəqibləri yoxla: <rəqib 1 saytı>, <rəqib 2 saytı>, <rəqib 3 saytı>.
Bazar: <ölkə, sektor>. Əvvəlki nəticəni data/research.db-dən oxu və yalnız dəyişiklikləri yaz
(qiymət, yeni məhsul, aktiv reklam, iş elanı, rəy reytinqi). Hesabatı reports/<tarix>-reqib-izleme.md kimi yaz,
yoxlamadan keçir və save_findings.py ilə bazaya əlavə et.
```

`crontab -e`:

```
0 8 * * 1  /yol/is-qovlugu/watch.sh
```

Qeydlər: `--permission-prompts none` icazə sorğularını avtomatik rədd edir (cavab verən yoxdur), ona görə lazım olan alətləri `--allowedTools`-da açıq yazın. `--bare` rejimində quraşdırılmış plugin-lər avtomatik yüklənmir; `--plugin-dir` mütləqdir. Cron mühitində `PATH` qısadır, `claude`-un tam yolunu yazın (`which claude`). Giriş: `claude` hesaba daxil olmuş istifadəçinin adından işləyir; serverdə `ANTHROPIC_API_KEY` iş qovluğundakı `.env`-dən oxuna bilər (plugin qovluğunda açar saxlamayın).

**Bulud variantı:** `/schedule` yazın, tapşırığa yuxarıdakı mətni verin və repo kimi plugin-in GitHub repo-sunu seçin. Bulud tapşırığı yerli `data/research.db`-ni görmür; tarixçəni repo-da saxlayın (məsələn, `reports/` qovluğunu commit edin).

## Sınaq

```bash
claude plugin validate . --strict
bash tests/run_tests.sh
```

## Məhdudiyyətlər

- Yoxlama rəqəmin mənbə səhifəsində olduğunu təsdiqləyir. Mənbənin özünün düzgünlüyünü və sitatın suala uyğunluğunu yoxlamır.
- Tapıntıdakı dəyər mənbədəki yazılışla eyni olmalıdır (`1,234,567.89`, `1.234.567,89`, `58 997,7`).
- Hesabatın əsas rəqəmlər başlığı dörd dildən birində olmalıdır (Azərbaycan, ingilis, rus, türk); başqa dillərdə `## Key figures` işlədilir.
- JavaScript ilə qurulan səhifələr üçün `fetch_text.py --render` işlət və tapıntıya `"render": "js"` yaz (Node+Playwright, ehtiyat kimi Chrome/Chromium).
- `global.md`, ölkə faylları və `tools.md`-dəki statuslar 2026-cı ilin noyabr–dekabrında yoxlanılıb (sanksiya siyahıları kimi bir neçə sətir hələ yoxlanılmayıb). Saytlar dəyişir, ona görə status köhnəlmiş ola bilər.
- Təhlil, bal cədvəlləri və tövsiyələr mühakimədir, avtomatik yoxlanılmır.
- Tənqid faylını critic özü yazır və hook onu imzalayır, ona görə əsas agent etirazları yumşalda bilməz; amma skript etirazların haqlı olub-olmadığını yoxlamır. Tənqidçi də yanıla bilər; hansı tərəfin haqlı olduğuna siz qərar verirsiniz.
- Fiziki şəxslər haqqında şəxsi məlumat toplanmır. Tibb, hüquq, vergi və investisiya qərarlarında yekun söz mütəxəssisindir.
