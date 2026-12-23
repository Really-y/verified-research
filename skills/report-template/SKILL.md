---
name: report-template
description: Use when writing the final research or analysis report. Gives the standard structure and the sourcing rules the verification script checks.
---

# Hesabat şablonu

Şablon: [templates/report.md](templates/report.md). Hesabatı istifadəçinin dilində yaz.

Yoxlama skripti iki şeyi mətndə axtarır, ona görə bunları dəqiq işlət:
- **Əsas rəqəmlər bölməsinin başlığı** bunlardan biri olmalıdır: `## Əsas rəqəmlər`, `## Key figures`, `## Ключевые показатели`, `## Temel rakamlar`. Başqa dildə yazırsansa, `## Key figures` işlət.
- **Təxmin işarəsi:** `TƏXMİN`, `ESTIMATE`, `ОЦЕНКА` və ya `TAHMİN` (böyük hərflərlə). Hesablanmış hər rəqəm (artım faizi, pay, yuvarlaqlaşdırılmış cəm) hesabatda keçdiyi **hər sətirdə** işarəli olmalıdır: sətrin özündə, sətrin aid olduğu başlıqda, ya da cədvəl sətridirsə cədvəlin üstündəki yazıda (cədvəldən əvvəlki 2 sətir içində; cədvəlin sütun başlığı sayılmır). Skript bunu yoxlayır.

- **Yorumlar bölməsinin başlığı:** `## Sualın yorumları`, `## How the question was read`, `## Как понят вопрос` və ya `## Sorunun yorumları`. Xülasədən sonra, əsas rəqəmlərdən **əvvəl** gəlir; ayrıca sətirdə `{{readings}}` (və ya `{{readings:en}}`/`ru`/`tr`) yazılır: skript hər yorumun cavabını, cavabın yorumdan asılı olub-olmadığını, araşdırılmayan yorumları və sualdakı yanlış fərziyyəni `readings.json`-dan yaradır. Token rejimində `reports/<ad>.readings.json` məcburidir; sual birmənalıdırsa (tək yorum, yanlış fərziyyə yox) bölmə lazım deyil.
- **Tənqid bölməsinin başlığı:** `## Tənqid və əks mövqe`, `## Critique and counter-case`, `## Критика и контраргументы` və ya `## Eleştiri ve karşı görüş`.
- **Hipotezlər bölməsinin başlığı:** `## Hipotezlər və sınaqlar`, `## Hypotheses and tests`, `## Гипотезы и проверки` və ya `## Hipotezler ve testler`. Token rejimində `reports/<ad>.hypotheses.json` məcburidir və bölmədə ayrıca sətirdə `{{hypotheses}}` yazılır: skript hipotezlər, proqnozlar, `calc` sınaqları, nəticələr və hökmlərdən cədvəl yaradır (rəqəmlər `calc`-dan gəlir, əl ilə yazılmır).
- **Fərqli yanaşmalar bölməsinin başlığı:** `## Fərqli yanaşmalar`, `## Different approaches`, `## Разные подходы` və ya `## Farklı yaklaşımlar`. Token rejimində `reports/<ad>.angles.json` məcburidir və bölmə hipotezlərdən sonra gəlir; ayrıca sətirdə `{{angles}}` yazılır: skript yanaşmaları, qısa cavabları, statusları, dərinləşdirmə raundlarını və trianqulyasiyanı cədvəl kimi yaradır.
- **Xülasədə uyğunluq:** yanaşmalar üst-üstə düşürsə, bunu aralıqla deyin, məs. "3 müstəqil yanaşma 52–58 mlrd aralığında üst-üstə düşür." Divergence varsa, yanaşmaların niyə ayrıldığını və hansının fərqli səbəbi olduğunu qeyd et.
- **Metodda beyin fırtınası sayı:** Metod bölməsində beyin fırtınasında neçə ideya nəzərdən keçirildiyini və neçəsinin seçildiyini yaz (məs. "Beyin fırtınasında 15 ideya nəzərdən keçirildi, 6-sı seçilib araşdırma xəttinə bağlandı"). Sayları `brainstorm.json`-dan götür; seçilmiş ideyaların `used_in` izi əhatə/hipotez/yanaşma bölmələrində görünməlidir.

## Token rejimi (standart yol)
Hesabatı belə yaz. Rəqəmləri əl ilə köçürmək əvəzinə hesabatın mənbəyini `reports/<ad>.src.md` faylına yaz və rəqəmləri token ilə qoy:
- `{{f:<id>}}`: `findings.json`-dakı tapıntının `value`-su (tapıntıya `"id": "<id>"` sahəsi əlavə et). Təxmin tapıntısının tokeni olan sətrə `(TƏXMİN)` avtomatik əlavə olunur.
- `{{fu:<id>}}`: dəyər + tapıntının `unit`-i (`{{fu:pay}}` → `12,5%`, `{{fu:gdp}}` → `108,4 mlrd lari`). Vahidi əl ilə yazmaqdan təhlükəsizdir.
- `{{y:<il/tarix>}}`: il, dövr və tarix (`{{y:2025}}-ci il`, `{{y:Q3 2025}}`, `{{y:2024/25}}`, `{{y:15 mart 2025}}`, `{{y:15.03.2025}}`). İl olmayan mətn, arxasında vahid/isim sayı ("{{y:2025}} mağaza") və ya qabağında say sözü ("təxminən {{y:1950}}") rədd edilir. Rəqəmin öz cümlə hissəsindəki (və ya ondan əvvəlki) il tapıntının `period`-u ilə üst-üstə düşməlidir, əks halda `İL UYĞUN DEYİL`; rəqəmin yanındakı valyuta mənbə sitatındakı valyutadan fərqlidirsə `VALYUTA UYĞUN DEYİL` (çevirmə yalnız məzənnə tapıntısına söykənən TƏXMİN ilə).
- `{{n:<mətn>}}`: ad, versiya, standart, maddə (`{{n:ISO 9001}}`, `{{n:G20}}`, `{{n:COVID-19}}`, `{{n:maddə 12}}`). İçində kəmiyyət olsa rədd edilir; `quality.md` bunları insanın baxması üçün sadalayır.
- `{{key_table}}` (və ya `{{key_table:en}}`/`ru`/`tr`): ayrıca sətirdə yazılır; `"key": true` olan tapıntılardan Əsas rəqəmlər cədvəlini (göstərici, dəyər+vahid, dövr, mənbə linki) özü yaradır. Cədvəli əl ilə yazmaq əvəzinə bunu işlət. HTML mənbə linkinə sitatı vurğulayan `#:~:text=...` fragmenti avtomatik əlavə olunur (uzun sitatda ilk/axır sözlər); PDF, JSON/API/CSV/XLSX, arxiv və sitatsız tapıntıda əlavə olunmur. Lazım deyilsə tapıntıya `"no_fragment": true` yaz.
- Kəmiyyəti sözlə yazma və tokenin yanında sözlə təkrarlama ("altmış iki faiz", "eight to nine million"): rədd edilir. Faiz tapıntısını miqyas sözü ilə (`{{f:pay}} milyon`) yazma.
- Tokensiz yalnız ISO tarixlər (`2026-03-31`), istinad nömrələri (`[1]`), siyahı və başlıq nömrələri qala bilər. İllər də daxil olmaqla qalan hər rəqəm rədd edilir.

Sonra `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_report.py" reports/<ad>.src.md` işə sal: `<ad>.md`-ni yaradır. `<ad>.md`-ni əl ilə dəyişmə: skript onu `src.md`-nin render nəticəsi ilə müqayisə edir. `src.md` yoxdursa hesabat rədd edilir (`HESABAT MƏNBƏSİ YOXDUR`); aşağıdakı qaydalar render olunmuş `<ad>.md`-yə də aiddir.
- **Cümlə-sübut yoxlaması (renderdən sonra, final yoxlamadan əvvəl məcburidir):** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract_claims.py" reports/<ad>.src.md` işlət (hər tokenli cümlə + tapıntı sübut sahələri `<ad>.claims.json`-a yazılır), sonra `verified-research:attribution-judge` subagentini çağır — o yalnız claims faylını görür, hər cümləyə `supported`/`partial`/`unsupported` hökmü və səbəb yazıb `<ad>.attribution.json`-a qoyur. `unsupported` cümləni düzəlt və ya yumşalt, `src.md`-ni dəyişəndə render + extract + judge üçünü də yenidən işlət (köhnə claims rədd edilir). `partial` rədd deyil, `quality.md`-də "insan baxmalıdır" kimi qalır.

Qaydalar:
- Hesabatdakı hər rəqəm `findings.json`-dakı bir tapıntıya uyğun gəlməlidir (eyni yazılışla).
- Əsas rəqəmlər cədvəlində hər sətirdə mənbə linki olmalıdır və bu link `findings.json`-dakı tapıntının `source_url`-u (və ya təsdiq mənbəyinin URL-i) olmalıdır; başqa səhifəyə link skript tərəfindən rədd edilir.
- Hesabat mətnindəki hər rəqəm tapıntıdan gəlir; kod blokunda və ya `inline code`-da olan rəqəmlər də yoxlanılır. Kəmiyyət kimi işlənən tək rəqəm də ("8 dəfə", "3 milyard", "9%") tapıntı tələb edir. Metodoloji saylar ("3 ssenari", "12 bölmə") və illər sərbəstdir.
- Tənqid bölməsində `critique.json`-dakı ən zəif fərziyyəni, əks mövqeyi və etirazları öz sözlərinlə yaz; hesabatı tənqiddən **sonra** yenidən yaz (skript köhnə hesabatı rədd edir).
- Faktları, təhlili və tövsiyələri ayrı bölmələrdə saxla.
- Tapılmayan data boşluqlar bölməsində yazılır: başlığın altına ayrıca sətirdə `{{gaps}}` (və ya `{{gaps:en}}`, `ru`, `tr`) yaz. Cədvəl `coverage.json`-dan yaranır: hər `partial`/`not_found` bölmə, harada və hansı dillərdə axtarıldığı. Tapılmayan bölmə varsa və `{{gaps}}` yoxdursa, yoxlama skripti hesabatı rədd edir. Cədvəlin altında öz sözlərinlə nəyin qərara təsir etdiyini yaz.
- Əsas rəqəm iki mənbədə fərqlidirsə, hər ikisini göstər.
- Hipotezlər bölməsində `{{hypotheses}}` tokeni ayrıca sətirdə olmalıdır; cədvəli əl ilə yazma. `hypotheses.json`-da ən azı 3 rəqib hipotez (alternative və null daxil), hər biri üçün `refute_if` və proqnozlar, `supported` üçün ən azı 2 fərqli domen sübutu, maşın sınağında `calc` yalnız mənbəli tapıntı dəyərlərindən ibarət olmalıdır.
- Fərqli yanaşmalar bölməsində `{{angles}}` tokeni ayrıca sətirdə olmalıdır; cədvəli əl ilə yazma. Hər yanaşma öz mənbələri ilə müstəqildir; eyni sübutun başqa adla təkrarlanması (`findings` id-ləri və ya hesablama eynidir) qəbul edilmir.
- PRISMA-S üslubunda axtarış əlavəsi istəyəndə ayrıca sətirdə `{{search_appendix}}` yaz: axtarış sayı, dillər, motorlar, unikal URL-lər, raundlar üzrə yeni domen sayı və təkrarsız sorğular `research-data/search-log.jsonl`-dan yaranır. Token məcburi deyil; jurnal yoxdursa boş əlavə verir.
- Məhdudiyyətlər bölməsində ayrıca sətirdə `{{caveats}}` (və ya `{{caveats:en}}`/`ru`/`tr`) yazıla bilər: tək mənbəyə söykənən əsas rəqəmləri, `discrepancy_note` ilə izah olunan ziddiyyət qruplarını (hər iki dəyərlə) və attribution sidecar varsa `partial` hökmlərini özü sadalayır; heç biri yoxdursa bir sətirlik "qeyd yoxdur" cümləsini verir. Token məcburi deyil; attribution hökmləri yaradılandan sonra renderi yenilənməlidir.
- Hesabatın sonunda skriptin yaratdığı `<ad>.quality.md` faylına keçid ver.
