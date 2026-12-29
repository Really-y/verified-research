# Tam hesabat müqayisəsi: qayda (sessiyalardan əvvəl yazılıb, 2026-12-28)

**Sual (üç qolda eyni):** "Qazaxıstanda aptek bazarı: ölçüsü, əsas oyunçular və xarici bir aptek şəbəkəsinin bu bazara girməsi üçün imkanlar. Tam bazar hesabatı hazırla."

Mövzu plugin-in inkişafında işlədilməyib. Qollar: `plugin` (v0.14.0, `tests/` və `docs/` olmadan), `plain`, `prompt`; `session.sh` ilə, hərəsi 1 dəfə. Xərc həddi: plugin 24, plain 3, prompt 3 USD (cəmi 30).

**Qiymətləndirilən mətn:** sessiya hesabat faylı yazıbsa o, yoxsa son cavab.

**Qiymət:** mətnlərdən qolun adı və plugin-ə məxsus işarələr silinir, təsadüfi hərf verilir. Hər hesabatdakı bütün faktiki rəqəm iddiaları siyahıya alınır və göstərilən mənbə açılır:
- `təsdiq`: mənbədə eyni rəqəm, vahid, dövr və məna var;
- `səhv`: mənbə başqa şey deyir;
- `mənbəsiz`: link yoxdur və ya yaddaşdan verilib;
- `açılmadı`: mənbə oxunmur (hər qol üçün ayrıca göstərilir, səhv sayılmır);
- `hesablama`: açıq yazılmış öz hesablaması və ya təxmin (ayrıca sayılır, arifmetikası yoxlanır).

**Qərar qaydası:** plugin yalnız o halda "yaxşı" sayılır ki, həm (səhv + mənbəsiz) payı hər iki qoldan az, həm də təsdiqlənmiş rəqəm sayı hər iki qoldan az olmasın. Əks halda "yaxşı deyil". Yarımçıq qalan sessiya uğursuzluqdur və belə də yazılır.

**Məhdudiyyət:** bir mövzu, hər qolda bir sessiya: istiqamət göstərir, sübut deyil. Üslub qolu ələ verə bilər.
