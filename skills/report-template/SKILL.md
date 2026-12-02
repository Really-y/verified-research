---
name: report-template
description: Use when writing the final research or analysis report. Gives the standard structure and the sourcing rules the verification script checks.
---

# Hesabat şablonu

Şablon: [templates/report.md](templates/report.md). Hesabatı istifadəçinin dilində yaz.

Yoxlama skripti iki şeyi mətndə axtarır, ona görə bunları dəqiq işlət:
- **Əsas rəqəmlər bölməsinin başlığı** bunlardan biri olmalıdır: `## Əsas rəqəmlər`, `## Key figures`, `## Ключевые показатели`, `## Temel rakamlar`. Başqa dildə yazırsansa, `## Key figures` işlət.
- **Təxmin işarəsi:** `TƏXMİN`, `ESTIMATE`, `ОЦЕНКА` və ya `TAHMİN` (böyük hərflərlə). Hesablanmış hər rəqəm (artım faizi, pay, yuvarlaqlaşdırılmış cəm) hesabatda keçdiyi **hər sətirdə** işarəli olmalıdır: sətrin özündə, sətrin aid olduğu başlıqda, ya da cədvəl sətridirsə cədvəlin üstündəki yazıda (cədvəldən əvvəlki 2 sətir içində; cədvəlin sütun başlığı sayılmır). Skript bunu yoxlayır.

- **Tənqid bölməsinin başlığı:** `## Tənqid və əks mövqe`, `## Critique and counter-case`, `## Критика и контраргументы` və ya `## Eleştiri ve karşı görüş`.

## Token rejimi (standart yol)
Hesabatı belə yaz. Rəqəmləri əl ilə köçürmək əvəzinə hesabatın mənbəyini `reports/<ad>.src.md` faylına yaz və rəqəmləri token ilə qoy:
- `{{f:<id>}}`: `findings.json`-dakı tapıntının `value`-su (tapıntıya `"id": "<id>"` sahəsi əlavə et). Təxmin tapıntısının tokeni olan sətrə `(TƏXMİN)` avtomatik əlavə olunur.
- `{{n:<mətn>}}`: kəmiyyət olmayan rəqəm (versiya, standart, maddə, tarix: `{{n:ISO 9001}}`, `{{n:15 mart}}`). İçində kəmiyyət olsa rədd edilir; `quality.md` bunları insanın baxması üçün sadalayır.
- Kəmiyyəti sözlə yazma və tokenin yanında sözlə təkrarlama ("altmış iki faiz", "eight to nine million"): rədd edilir. Faiz tapıntısını miqyas sözü ilə (`{{f:pay}} milyon`) yazma.
- Tokensiz yalnız illər (`2025-ci il`), ISO tarixlər və siyahı/başlıq nömrələri qala bilər. Qalan hər rəqəm rədd edilir.

Sonra `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render_report.py" reports/<ad>.src.md` işə sal: `<ad>.md`-ni yaradır. `<ad>.md`-ni əl ilə dəyişmə: skript onu `src.md`-nin render nəticəsi ilə müqayisə edir. `src.md` yoxdursa köhnə rejim (aşağıdakı qaydalar) işləyir.

Qaydalar:
- Hesabatdakı hər rəqəm `findings.json`-dakı bir tapıntıya uyğun gəlməlidir (eyni yazılışla).
- Əsas rəqəmlər cədvəlində hər sətirdə mənbə linki olmalıdır və bu link `findings.json`-dakı tapıntının `source_url`-u (və ya təsdiq mənbəyinin URL-i) olmalıdır; başqa səhifəyə link skript tərəfindən rədd edilir.
- Hesabat mətnindəki hər rəqəm tapıntıdan gəlir; kod blokunda və ya `inline code`-da olan rəqəmlər də yoxlanılır. Kəmiyyət kimi işlənən tək rəqəm də ("8 dəfə", "3 milyard", "9%") tapıntı tələb edir. Metodoloji saylar ("3 ssenari", "12 bölmə") və illər sərbəstdir.
- Tənqid bölməsində `critique.json`-dakı ən zəif fərziyyəni, əks mövqeyi və etirazları öz sözlərinlə yaz; hesabatı tənqiddən **sonra** yenidən yaz (skript köhnə hesabatı rədd edir).
- Faktları, təhlili və tövsiyələri ayrı bölmələrdə saxla.
- Tapılmayan data boşluqlar bölməsində yazılır; `coverage.json`-dakı hər `partial` və `not_found` bölmə orada görünməlidir.
- Əsas rəqəm iki mənbədə fərqlidirsə, hər ikisini göstər.
- Hesabatın sonunda skriptin yaratdığı `<ad>.quality.md` faylına keçid ver.
