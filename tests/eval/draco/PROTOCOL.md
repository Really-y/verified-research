# Müstəqil müqayisə: DRACO (qayda sessiyalardan əvvəl yazılıb, 2026-12-28)

**Niyə müstəqildir.** Tapşırıqlar və meyarlar bizim deyil: [DRACO](https://huggingface.co/datasets/perplexity-ai/draco) (MIT, revision `ce076749`), real istifadəçi sualları, meyarları 26 sahə mütəxəssisi yazıb. Tapşırıqları insan və ya model seçməyib: altı sahənin hərəsindən `sha256(SEED + id)` üzrə birinci (`draco.py select`). Plugini quranda meyarlar oxunmayıb. Plugin ilk sessiyadan əvvəlki commit-də dondurulur; ondan sonra plugin, tapşırıqlar və qayda dəyişmir.

**Tapşırıqlar:** `2aac5ef3` Finance, `ebac60ea` Technology, `e3734e91` Academic, `939cd89c` General Knowledge, `8e99d8d2` Law, `faeeb64e` Shopping. Büdcə hamısına çatmasa, bu sıra ilə ilk N-i götürülür.

**Tur:** istifadəçi 52 USD təsdiqləyib, ilk 3 tapşırıq götürülür. Yoxlama sessiyası (benchmarkdan kənar mövzu) 3,96 USD oldu. Tapşırıqlar növbə ilə, hər tapşırığın dörd qolu eyni vaxtda və **eyni** həddlə işləyir: `min(6, (qalan pul − qalan tapşırıqlara hərəsi 12 USD) / 4)`. Cəm 52-ni keçə bilməz.

**Qollar** (eyni model, eyni alətlər, `session.sh`):

| Qol | Nədir |
|---|---|
| `ours` | bu plugin, `research` skill-i, dondurulmuş nüsxə |
| `plain` | əlavəsiz Claude |
| `deerflow` | DeerFlow-un `deep-research` skill-i, dəyişdirilməmiş (87 min ulduz). Yalnız metodudur, bütün platforması deyil |
| `skill199` | 199-biotechnologies `claude-deep-research-skill`, dəyişdirilməmiş |

Skill olan qollarda skill birbaşa çağırılır (`/<plugin>:<skill> <sual>`). Hamısına eyni cümlə əlavə olunur: "Save the final report as report.md in the current directory."

**Qiymət.** `draco.py pack` cavabı qolun adı olmadan təsadüfi kodla qablaşdırır; meyarların çəkisi qiymətləndirənə verilmir. Hər paketi ayrıca agent oxuyur və hər meyara MET/UNMET verir; internetə çıxmır, başqa paketə baxmır. Bal rəsmi düsturla hesablanır. Paketlərin üçdə birini ikinci agent təkrar qiymətləndirir, razılaşma faizi yazılır.

**Hökm:**
1. **DRACO:** itirilən bal = 100 − orta bal. "Rəqibdən 2 qat yaxşı" yalnız itirilən bal həmin rəqibinkinin yarısı və ya az olanda yazılır. Orta bal yüksəkdirsə, amma 2 qat deyilsə, "yaxşı, 2 qat deyil". Yüksək deyilsə, "yaxşı deyil".
2. **Rəqəm dəqiqliyi** (ayrıca nəticədir, birinci ilə qarışdırılmır): iki tapşırıqda (`2aac5ef3`, `ebac60ea`) bütün rəqəmlər `full-report-2026-12-28/` üsulu ilə mənbədə yoxlanır; (səhv + mənbəsiz) payı. "2 qat" üçün pay hər rəqibin yarısı və ya az olmalı, təsdiqlənmiş rəqəm sayı isə onlardan az olmamalıdır.
3. Xərc və vaxt cədvəldə göstərilir. Yarımçıq və ya həddə çatan sessiya yazdığı ilə qiymətləndirilir və belə qeyd olunur.
4. Sessiya jurnalında DRACO-nun özü açılıbsa (`perplexity-ai/draco`, `2602.11685`), həmin sessiya sayılmır və bu yazılır.

## 2-ci tur (qayda sessiyalardan əvvəl yazılıb, 2026-12-29)

1-ci turda `ours` uduzdu (`tests/RESULTS.md`). Tapşırıqları inkişaf materialına çevrildi; onlarda edilən sınaq sessiyaları müstəqil nəticə sayılmır. 2-ci tur toxunulmamış üç tapşırıqdadır: `939cd89c`, `8e99d8d2`, `faeeb64e`; meyarları oxunmayıb. Qollar, sessiya əmri, kor qiymətləndirmə və bal düsturu eynidir.
- **"Hamısından yaxşı":** `ours`-un orta DRACO balı dörd qol arasında ən yüksəkdir. Bərabərlik "yaxşı" deyil.
- **"2 qat yaxşı":** 1-ci turun 1 və 2-ci bəndlərindəki kimi, hər rəqib üçün ayrıca.
- **Rəqəm dəqiqliyi:** `939cd89c` və `8e99d8d2`-də, eyni üsulla.
- Xərc: ümumi hədd 60 USD; bir sessiyanın həddi hər tapşırıqda dörd qol üçün eyni: `min(8, (qalan pul − qalan tapşırıqlara hərəsi 12 USD) / 4)`.
- Nəticə necə çıxsa, elə yazılır; bu tur yenidən işlədilmir və ən yaxşısı seçilmir.

## 3-cü tur (qayda sessiyalardan əvvəl yazılıb, 2026-12-29), son tur

Məqsəd: 2-ci turun kiçik üstünlüyünün 1-ci turda uduzduğumuz sahələrdə də qalıb-qalmadığını yoxlamaq. Tapşırıqlar eyni düsturla (`sha256(SEED + id)`) Finance, Technology və Academic sahələrinin **ikinci** tapşırığıdır: `e179559d`, `e1f2c310`, `43c7e377`. Meyarları oxunmayıb. Qollar, əmr, kor qiymətləndirmə, düstur, hökm qaydaları və xərc qaydası (ümumi hədd 60 USD) 2-ci turla eynidir. Rəqəm dəqiqliyi: `e179559d` və `e1f2c310`.
- **Ümumi hökm:** 2-ci və 3-cü turun 6 tapşırığı (altı fərqli sahə) birlikdə. 2-ci turdan sonra plugin-də yalnız dəqiqləşdirmə və əməli məlumat qaydaları, `checker`-in modeli dəyişib; bu fərq qeyd olunur. "Hamısından yaxşı": 6 tapşırığın orta balı hər rəqibdən yüksəkdir. Tapşırıq üzrə cüt müqayisə (qalib/məğlub sayı) da yazılır.
- **Əlavə üç rəqib** (istifadəçinin istəyi ilə, onların sessiyalarından və hər hansı qiymətdən əvvəl yazılıb), yalnız 3-cü turun üç tapşırığında, `extra.sh` ilə:
  - `hyper`: hyperresearch 0.13.3, öz tam axını və öz model bölgüsü. Hədd bir iş üçün **15 USD** (o birilərdən yüksək, çünki axını uzundur) və 3,5 saat.
  - `gptr`: GPT Researcher, `deep` rejimi; `storm`: Stanford STORM, standart parametrlər, səhifələrin tam mətni ilə. API açarı olmadığı üçün model çağırışları `bridge.py` ilə `claude -p`-yə gedir: eyni model. Hədd 8 USD. Benchmarkdan kənar sual ilə quraşdırma sınağında iki şey dəyişdi (onların sessiyalarından əvvəl): (1) yerli SearXNG motorlara qoşula bilmədiyi üçün axtarış da körpü ilə Claude-un WebSearch-ünə gedir, yəni bütün qollar eyni axtarışdan istifadə edir; (2) cari model STORM-un "step by step" tapşırıqlarını təhlükəsizlik filtri ilə rədd edir, ona görə STORM əvvəlki nəsil Opus modeli ilə işləyir. Bu, STORM-un zəifliyi ola bilər və nəticədə qeyd olunur.
  - Dəyişdirilən: brauzer kimi təqdim olunan User-Agent dürüst adla əvəzlənib, gizlədici brauzer (stealth) söndürülüb, STORM-da TLS yoxlaması açılıb. Bu, onların bloklanan səhifələri oxumasını azalda bilər. Alət ümumiyyətlə işləmirsə, "işlədilə bilmədi" yazılır, uduzmuş sayılmır.
  - Ümumi hökm ("hamısından yaxşı", 6 tapşırıq) ilk üç rəqib üçündür; əlavə üçü ilə müqayisə 3 tapşırıqda ayrıca yazılır.
- Nəticə necə çıxsa, elə yazılır; bundan sonra bu versiya üçün yeni tur işlədilmir.

## 4-cü tur (qayda sessiyalardan əvvəl yazılıb, 2026-12-29), versiya 0.17.1

Əvvəlki 0.16.0 qaydasını əvəz edir; o turun heç bir sessiyası işləməyib. 2 və 3-cü turun tapşırıqları inkişaf materialıdır. Plugin-ə heç bir tapşırığın rəqəmi və ya mövzusu yazılmayıb.
- **Tapşırıqlar:** eyni düsturla General Knowledge, Law və Shopping sahələrinin ikinci tapşırığı: `614a5d4c`, `d1a4c3ea`, `b0e3597d`. Meyarları oxunmayıb.
- **Qollar:** `ours`, `skill199`, `plain`, `hyper`. Sessiya həddi hamıya eyni, 11 USD; ümumi hədd 90 USD. Bu həddlə `hyper` qısa rejim seçə bilər: nəticə onun tam gücü kimi təqdim olunmur.
- **Əsas ölçü (istifadəçinin hədəfi):** üç bacarıq, `ABILITIES.md` ilə: `gather`, `synthesis`, `brainstorm`, hərəsi 0–10. Hər tapşırıqda dörd cavabı üç müstəqil hakim kor və fərqli sıra ilə müqayisə edir. Hesab: hakimlərin ortası, sonra tapşırıqların ortası. "Yaxşı": üç bacarığın hər birində orta bal hər rəqibdən yüksəkdir; hansında deyilsə, o ayrıca yazılır. Hakimin `gather` və `brainstorm` meyarları plugin-in yeni addımları ilə eyni məqsədə baxır, bunu nəzərə almaq lazımdır.
- **İkinci ölçü:** DRACO balı, əvvəlki düstur; "2 qat" 1-ci turun qaydası ilə.
- **Kor saxlamaq üçün** `ours`-un yoxlama sətri ("cited facts") və bütün qolların alət adları silinir.
- Rəqəm dəqiqliyi: `614a5d4c` və `d1a4c3ea`; hesabatın özü haqqında cümlələr **heç bir qolda** siyahıya salınmır.
- Nəticə necə çıxsa, elə yazılır; bu versiya üçün tur təkrarlanmır.

**Məhdudiyyətlər.** Az tapşırıq: istiqamət göstərir. Qiymətləndirən model yarışan modellə eyni ailədəndir. Meyarlar 2025-ci ilin sonuna görədir. Başqalarının dərc etdiyi DRACO balları (məsələn, hyperresearch 77,7) başqa hakim və başqa tapşırıqlarladır, bu nəticələrlə müqayisə olunmur. Bu turda olmayanlar: `hyperresearch` (bir tam işi 1,5–2,5 saat çəkir, ayrıca büdcə istəyir), GPT Researcher və STORM (ayrıca model və axtarış API açarları istəyir).
