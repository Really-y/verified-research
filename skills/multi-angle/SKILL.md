---
name: multi-angle
description: Use whenever a single research question risks a one-sided answer ("how big is the X market?", "why is Y growing?", "is company Z reliable?"): reframe it into several DIFFERENT questions, each researched with a different approach (top-down, bottom-up, analogue, historical, stakeholder, mechanism, inverse, definitional, extreme, supply-side, demand-side), then compare the answers and dig deeper where they disagree. Always used together with research-method, and usually before or with research-types for the question type. Produces the skeleton reports/<name>.angles.json (scripts/reframe.py) and the report section "## Fərqli yanaşmalar" ({{angles}} token).
---

# Fərqli yanaşmalar (multi-angle)

> **Əvvəlcə `research-method`.** Bu skill təkbaşına işləmir: tapıntı formatı, hərfi sitat qaydası, fayl adları və avtomatik yoxlama `verified-research:research-method`-dadır. Araşdırma növünü (`research-types`) də əvvəlcədən müəyyən et: standart yanaşmalar dəsti ondan asılıdır. O, bu sessiyada hələ yüklənməyibsə, indi `Skill` aləti ilə onu çağır, sonra buraya qayıt.

## Məqsəd

Bir sual adətən bir cavaba yox, bir bucağa aparır: soruşursan "bazar nə qədərdir?" — bir rəqəm tapıb dayanırsan. Bu skill sualı **bir neçə fərqli suala** çevirir; hər biri **başqa yanaşma** ilə, **öz sübutu ilə** cavablandırılır. Sonra cavablar müqayisə olunur: razılaşırlarsa, nəticə güclənir; ayrılırlarsa, fərqin səbəbi (tərif, dövr, metod, qərəz) araşdırılıb dərinləşdirmə sualı yazılır. Sonda hesabatda ayrıca bölmə olur: `## Fərqli yanaşmalar`.

**Yorum yanaşma deyil.** Yorum istifadəçinin *nəyi* soruşduğudur (nominal, yoxsa əldə qalan maaş; Georgia ölkəsi, yoxsa ştatı) və `readings.json`-dadır; yanaşma eyni sualın *necə* ölçülməsidir. Bu skill yalnız `primary` yoruma tətbiq olunur. İki yanaşmanın cavabı tərif fərqindən ayrılırsa, bu, çox vaxt buraxılmış yorumdur: onu `readings.json`-a `"added_by": "main"` ilə əlavə et.

Token rejimli tam hesabatda (`reports/<ad>.src.md` varsa) `reports/<ad>.angles.json` **məcburidir**. Bucağın `answer`-indəki hər kəmiyyət tapıntının dəyəri olmalıdır: cədvəl hesabata köçür, mənbəsiz rəqəm rədd edilir.

## İş axını

1. **Skeleti yarat:** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/reframe.py" "<sual>" --type <növ> --out reports/<ad>.angles.json` (`--lang az|en|ru|tr`, standart `az`). Skript növə uyğun 4–6 yanaşma seçir, hər birinə şablon sual yazır və hər bucaq üçün 2–3 axtarış nümunəsi çap edir. Bax: `angles.json` bölməsi.
2. **Şablonları öz sualına düzəlt** (hər skelet sualı `[YENİDƏN YAZ]` işarəsi ilə başlayır; işarə qalsa və ya sual "şablon + orijinal sual" kimi qalsa, yoxlama rədd edir). Skelet başlanğıc nöqtəsidir, yekun sual deyil: ölkəni, dövrü, seqmenti dəqiqləşdir, lazımsız yanaşmanı uyğun başqası ilə əvəz et və ya əlavə et — amma aşağıdakı qaydaları pozma.
3. **Hər bucağı ayrıca araşdır.** Mümkünsə hər bucaq üçün bir `verified-research:researcher` subagentini paralel işə sal (`research-method`-dəki paralel subagent addımı kimi; tapşırıqda bucağın yenidən qurulmuş sualını və yanaşma adını yaz). Hər bucağın tapıntıları öz faylında toplanır, əsas sessiya onları yenidən yazmır.
4. **Hər bucağı doldur:** `findings` (tapıntı id-ləri), qısa `answer`, rəqəm cavabı varsa `answer_id`, `status` və lazım olduqda `note`. Yalnız `answered` olmayan bucaqda `note` məcburidir.
5. **Cavabları müqayisə et.** Eyni vahidə gətirilmiş rəqəm cavabları (`answer_id`-li bucaqlar) `scripts/triangulate.py`-dəki `triangulate(items)` ilə yoxlanılır (`items`: `[{"id": "A1", "value": 123.4, "tier": 1}]`). **Ayrılma:** `spread_pct > 30` və ya hər hansı outlier. Onda səbəbi tap (fərqli tərif, dövr, valyuta, metod) və dərinləşdirmə raundu yaz (aşağıda). Aralıq cavab (`"3–4"` kimi `value`) sükutla atılmır: trianqulyasiya onun orta nöqtəsindən istifadə edir və sərhədlərini `spread_pct`-ə daxil edir — geniş aralıq ayrılma sayılır. Vahid sinonimləri eynidir: mn/million(s)/milyon, bn/billion(s)/milyard, thousand(s)/min/bin/k, `m`/`b` yalnız valyuta yanında (`USD m`, `$m`); `%` = `percent` = `faiz`; `ton` = `tonnes` = `tons` = `t`.
6. **Triangulyasiyanı yaz:** `triangulation.converged` və `explanation` — bucaqlar harada razılaşır, harada ayrılır və niyə.
7. **Hesabata sal:** mənbəyə `## Fərqli yanaşmalar` başlığının altında ayrıca sətirdə `{{angles}}` yaz; render `angles.json`-dan cədvəli özü yaradır.

## Qaydalar

- **Ən azı 3 bucaq, ən azı 3 fərqli yanaşma.** Standart dəst 4–6 bucaqdır; 3-dən az bucaqla və ya eyni yanaşmanın üç müxtəlif yazılışı ilə başlamazsan.
- **Hər bucağın öz sübutu.** Hər bucaqda başqa bucaqda olmayan ən azı bir tapıntı id-si olmalıdır (və ya eyni girişlərdən fərqli hesablanmış, fərqli `answer_id`-li nəticə). Eyni tapıntını iki bucağa yazıb "iki üsul razılaşdı" demək qadağandır — bu, özün-özünü təsdiqləməkdir.
- **Təsdiq qərəzinə qarşı:** hər dəstdə həmişə bir `inverse` **və ya** bir `stakeholder` bucağı olsun. Standart dəstlər bunu özü təmin edir; öz dəstini quranda silmə.
- **Şablon = başlanğıc.** `reframe.py` skeletində status hamısında `not_found`, qeyd "hələ araşdırılmayıb" olur və skelet bu halda yoxlamadan **keçmir** — bu, bilərəkdən belədir. Bucağı doldurmadan hesabatı yoxlamaya göndərmə.
- **Yanaşma adları kataloqdan kənara çıxmasın** (`approach` sahəsi yalnız aşağıdakı 11 dəyərdən biri ola bilər), əks halda yoxlama rədd edir.

## Yanaşma kataloqu

| `approach` | Nə soruşur ("hansı sualı verirəm?") | Tipik mənbələr | Tipik uğursuzluq |
|---|---|---|---|
| `top_down` | Ümumi (aqreqat) göstəricidən pay götürməklə: milli/ümumi rəqəm × bu seqmentin payı = ? | Statistika qurumu, mərkəzi bank, Dünya Bankı/IMF/OECD seriyaları, sahə assosiasiyasının illikləri | Ümumi kateqoriyanın tərifi bu seqmentə uyğun deyil; pay əhali payı ilə fərz olunur və fərziyyə olduğu hesabatda görünmür |
| `bottom_up` | Aşağıdan-yuxarı: vahid sayı × vahid başına göstərici = ? (məs. mağaza sayı × orta çek) | Reyestr və assosiasiya siyahıları, qiymət siyahıları, sahə sorğuları, elanlar | Vahid siyahısı köhnədir və ya qeyri-rəsmi seqmenti itirir; "orta" göstərici az sayda böyük vahidin təsirini gizlədir |
| `analogue` | Oxşar ölkə, şəhər və ya şirkətdə bu necə olub? Ölçülə bilən müqayisə nə verir? | Müqayisə ölkənin statistikası, beynəlxalq bazalar (Comtrade, Dünya Bankı), oxşar şirkət hesabatları | Ölkələr/şirkətlər fərqlidir (gəlir, tənzimləmə, iqlim), amma rəqəm köçürülür; "eyni tərif" yoxlanılmayıb |
| `historical` | Zaman silsiləsi nə göstərir? Artım/kəmiyyət hərəkəti nə vaxt qırıldı və niyə? | Eyni seriyanın illik məlumatları, arxiv məlumatları, əvvəllər dərc olunmuş seriyalar | Trend extrapolyasiyası qırılma nöqtəsini (müharibə, pandemiya, qanun dəyişməsi) qaçırır; nominal artım real kimi təqdim olunur |
| `stakeholder` | Fərqli maraqlı tərəf (alıcı, satıcı, tənzimləyici, işçi, investor) bunu necə görür? | Tərəflərin öz bəyanatları, tənzimləyici qərarlar, sorğular və müsahibələr (rəy kimi), məhkəmə sənədləri | Ən səsli tərəfin mövqeyi ümumi rəy kimi təqdim olunur; maraq qarşıdurması açıqlanmır, müsahiblər seçmə qərəzlidir |
| `mechanism` | Hansı səbəb mexanizmi bunu hərəkətə gətirir? Hansı halqa hansını doğurur? | Qiymətləndirmə tədqiqatları (RCT, kvazi-eksperimental), sektor araşdırmaları, proses sənədləri | Korrelyasiya səbəb kimi təqdim olunur; mexanizmin bir halqası atlanır, rəqib mexanizm yoxlanılmır |
| `inverse` | Niyə belə **deyil**? Nə maneə olur, hansı əks sübut var? | Tənqidçi və rəqib mənbələr (qərəzi qeyd olunaraq), təkziblər, məhkəmə/sanksiya reyestrləri, mənfi rəylər | Əks axtarış bilərəkdən zəif qurulur ("saman adam"): yalnız asan təkziblər tapılır, güclü qarşı arqument soruşulmur |
| `definitional` | Bu termin necə müəyyən edilir və ölçülür? Fərqli təriflə rəqəm nə olur? | Rəsmi metodologiya sənədləri, təriflər və standartlar (ISO, qanun, statistika metadata) | Tərif fərqi tapılır, amma rəqəmlər yenə eyni cədvəldə qarışdırılır; və ya tərif mübahisəsi ilə əhəmiyyətli fərq "izah olunmuş" kimi örtülür |
| `extreme` | Ən yaxşı və ən pis hallar, kənar dəyərlər nədir? Aralıq nə qədər genişdir? | Benchmark paylanmaları, hadisə araşdırmaları, kənar müşahidələrin öz sənədləri | Kənar hal ümumi hal kimi təqdim olunur; tək uğur/uğursuzluq hekayəsi orta mənzərəni əvəz edir |
| `supply_side` | Təklif tərəfi: istehsal gücü, təchizatçılar, idxal və məhdudiyyətlər nədir? | İstehsalçı/təchizatçı hesabatları, gömrük idxal datası, tutum və lisenziya elanları | İstehsal tutumu satış qəbul edilir; qeyri-rəsmi təklif və idxal itir |
| `demand_side` | Tələb tərəfi: kim alır, nə qədər ödəməyə hazırdır, davranışı necədir? | İstehlakçı sorğuları, satış kanalları datası, qiymət və alış məlumatları | "Almaq istəyirəm" cavabı ödəmək qəbul edilir; seçim qərəzi (yalnız cavab verənlər) və mövsümilik nəzərə alınmır |

## İşlənmiş yenidənqurma nümunələri

Hər nümunədə orijinal sual və agentin skeletdən sonra yazacağı yenidən qurulmuş suallar verilir. Bunlar **yol göstərən nümunələrdir**: öz sualında şablonları olduğu kimi köçürmə, mövzuya uyğunlaşdır.

### 1. Bazar həcmi — "Bakıda qəhvə bazarı nə qədərdir?"

- `top_down`: "Azərbaycanda ərzaq və içki pərakəndə dövriyyəsindən Bakının payı nə qədərdir; qəhvə kateqoriyasının dövriyyədəki payı rəsmi statistikada necə müəyyən edilir?"
- `bottom_up`: "Bakıda neçə qəhvəxana və evdə qəhvə hazırlayan mexanizm var? Hərəsinin orta günlük satışı və orta çeki ilə bazar həcmi nə olur?"
- `analogue`: "Tbilisi və İstanbulda adambaşına qəhvə xərci nə qədərdir? Eyni ardıcıllıq Bakıya tətbiq edilərsə, bazar həcmi hansı diapazonu verir?"
- `historical`: "Son beş ildə qəhvə idxalı və pərakəndə qiymətlər necə dəyişib? Artımın nə qədəri həcm, nə qədəri qiymət artımıdır?"
- `inverse`: "Bazar rəqəmi şişirdilmiş ola bilərmi? Qiymət artımı, evdə hazırlama və qeyri-rəsmi satış səbəbindən hansı "bazar" rəqəmi əsl istehlakı həddindən böyük göstərə bilər?"

### 2. Səbəb — "Niyə Gürcüstanda turizm sürətlə artır?"

- `mechanism`: "Vizasız rejim, ucuz aviauçuşların açılması, valyuta məzənnəsi və təhlükəsizlik qəbulu kimi hansı amillər sərnişin axınını hərəkətə gətirdi? Hansı amil daha güclü sübuta söykənir?"
- `historical`: "2010–2025-ci illərdə turizm axını və gəlirləri hansı qırılma nöqtələrindən keçib? Artım hər il davamlıdır, yoxsa bir neçə ildə cəmləşib?"
- `analogue`: "Ermənistan və Moldovada eyni dövrdə turizm necə dəyişib? Gürcüstana xas artan hissə nədir?"
- `stakeholder`: "Otel investorları, tur operatorları və yerli sakinlər artımı necə qiymətləndirir? Kim qazanır, kim itirir?"
- `inverse`: "Artım iddiası niyə şişirdilmiş ola bilər? Sərhədkeçmə sayı ilə gecələmə və turizm gəliri arasında fərq nədir?"

### 3. Şirkət — "X şirkəti etibarlıdırmı?"

- `definitional`: "'Etibarlı' bu kontekstdə nə deməkdir: kredit reytinqi, ödəmə intizamı, audit rəyi, çatdırma tarixçəsi? Hansı meyarla ölçəcəyik?"
- `stakeholder`: "Bank/investor gözü ilə: borc yükü, likidlik və zəmanət strukturu şirkəti necə göstərir?"
- `historical`: "Son 3–5 ildə gəlir, mənfəət və borc dinamikası necədir? Gecikmiş hesabatlar və tez-tez rəhbər dəyişiklikləri olubmu?"
- `analogue`: "Eyni sektor və ölçüdə rəqiblərlə müqayisədə X-in marjası, borcu və ödəmə intizamı haradadır?"
- `inverse`: "Niyə etibarlı **olmay**a bilər? Məhkəmə işləri, sanksiyalar, tənzimləyici cərimələri və mənfi audit rəyləri nədir?"

### 4. Texnologiya seçimi — "PostgreSQL yoxsa MongoDB?"

- `definitional`: "'Yaxşı' meyarı nədir: yazma sürəti, tranzaksiya zəmanəti, sorğu çevikliyi, əməliyyat xərci? Hansı meyarlarla ölçəcəyik?"
- `stakeholder`: "Komanda və istifadə profili hansıdır? Hansı variant komanda bacarığına və gözlənilən yüklənməyə uyğundur?"
- `analogue`: "Oxşar iş yükündə (eyni həcm, eyni sorğu profili) keçmiş miqrasiya və miqyas təcrübələri hansı nəticəni verib?"
- `extreme`: "Ən pis halda hər variant necə sıradan çıxır: ölçü itkisi, kilidlənmə, tutum tavanı, satıcıdan asılılıq?"
- `inverse`: "Hər birini niyə **seçməməli**? Hansı bloklar (tranzaksiya tələbi, köhnə alətlərlə uyğunluq, dəstək) hər variantı sıradan çıxarır?"

### 5. Siyasət — "Minimum əmək haqqı artımı məşğulluğa necə təsir edir?"

- `mechanism`: "Əmək xərcinin artması işəgötürəni hansı mexanizmlərlə hərəkətə gətirir: daha az işə götürmə, qiymət artımı, avtomatlaşdırma, qeyri-rəsmi işə keçid? Hansı mexanizmin sübutu var?"
- `historical`: "Ölkədə əvvəlki minimum əmək haqqı artımlarından sonra məşğulluq necə dəyişib? Qırılma nöqtələri haradadır?"
- `analogue`: "Eyni gəlir səviyyəli ölkələrdə minimum əmək haqqı artımı məşğulluğa necə təsir edib? Fərqli kontekst nəticəni necə dəyişir?"
- `stakeholder`: "İşəgötürənlər, işçilər və qeyri-rəsmi sektorda işləyənlər artımı necə görür? Fayda və yük kimdə qalır?"
- `inverse`: "Məşğulluq niyə düşməyə bilər? İstehlak tələbi effekti, verimlilik artımı və ya formalizmin yüksəlməsi əks nəticə verə bilərmi?"

## Hansı yanaşma hansı növə uyğundur

Cədvəl `scripts/reframe.py`-dəki standart dəstlərdir. Agent dəsti öz sualına görə dəyişə bilər (əlavə et/əvəz et), amma qaydalar qalır: ≥3 bucaq, ≥3 müxtəlif yanaşma, hər bucağın öz sübutu, `inverse` və ya `stakeholder` mütləqdir.

| `research-types`-dakı növ | Standart yanaşmalar (`reframe.py`) | Qeyd |
|---|---|---|
| `market` | `top_down`, `bottom_up`, `analogue`, `historical`, `inverse` | Bazar həcmi iki üsulla (yuxarıdan və aşağıdan); `inverse` — rəqəmin şişirdilmə ehtimalı |
| `business` | `bottom_up`, `top_down`, `analogue`, `stakeholder`, `inverse` | TAM/SAM/SOM həm aqreqatdan, həm vahiddən; `stakeholder` — müştəri gözü |
| `target_markets` | `analogue`, `top_down`, `definitional`, `stakeholder`, `inverse` | Ölkə müqayisəsində tərif bərabərliyi (`definitional`) vacibdir |
| `company` | `stakeholder`, `inverse`, `historical`, `analogue`, `definitional` | "Etibarlı" tərifdən başlanır, əks sübut (məhkəmə, sanksiya) axtarılır |
| `academic` | `definitional`, `mechanism`, `historical`, `inverse`, `extreme` | Effektin tərifi və ölçüsü; outlier tədqiqatlar ayrıca |
| `legal` | `definitional`, `stakeholder`, `inverse`, `historical`, `mechanism` | Hansı redaksiya qüvvədədir (`definitional`); tənzimləyici baxışı (`stakeholder`) |
| `technical` | `definitional`, `stakeholder`, `inverse`, `extreme`, `analogue` | Meyarlar əvvəlcədən (`definitional`); ən pis hal (`extreme`) |
| `policy` | `mechanism`, `historical`, `analogue`, `stakeholder`, `inverse` | Səbəb mexanizmi korrelyasiyadan ayrılır; tərəflərin mövqeləri ayrıca |
| `due_diligence` | `definitional`, `inverse`, `stakeholder`, `historical`, `analogue` | İddia ilə sübut ayrılır; sanksiya/məhkəmə "əks" bucaqdır |
| `global_market` | `top_down`, `analogue`, `historical`, `definitional`, `inverse` | Ölkələr arası sıralamada eyni il/valyuta/tərif |
| `marketing` | `stakeholder`, `demand_side`, `supply_side`, `inverse`, `analogue` | Auditoriya tələbi ilə kanal təklifi qarşı-qarşıya qoyulur |
| `tech_recommendation` | `stakeholder`, `inverse`, `extreme`, `analogue`, `definitional` | Seçim meyarından başlanır; hər variant üçün "niyə yox" bucağı |
| `other` | `mechanism`, `historical`, `stakeholder`, `inverse`, `definitional` | Növ müəyyən deyil: səbəb, zaman, tərəf, əks və tərif bucaqları |

Qarışıq sualda (`"type": ["market", "legal"]`) hər iki növün dəstindən ən azı bir bucaq saxla; adətən 5–6 bucaq kifayətdir — hamısını bir-bir yazmaq lazım deyil, qaydalar pozulmasın.

## Dərinləşdirmə raundları

İlk cavablar gələndə dayanma. Bu hallarda **dərinləşdirmə sualı** yaz və onu ayrıca araşdır:

- **Ayrılma (`divergence`):** eyni vahidli rəqəm cavabları `spread_pct > 30` fərqlənirsə və ya outlier varsa. Səbəb araşdırılmadan "orta qiymət" götürmə: tərif, dövr, valyuta və ya metod fərqi tapılmalı, fərq izah edilməlidir.
- **Boşluq (`gap`):** vacib bucaq `not_found`/`partial` qaldı və yekun nəticə ondan asılıdır. Yeni sual boşluğu daraldan fərqli mənbəyə (dilə, bazaya, reyestrə) yönəlsin.
- **Təəccüb (`surprise`):** bucaqlardan biri gözlənilməzdən fərqli nəticə verdi. Əvvəlcə xəta (yanlış vahid, qarışıq seqment) ehtimalını yoxla; sonra mexanizmini soruş.

Hər raund `rounds` siyahısına belə yazılır:

```json
{"round": 2, "trigger": "divergence", "from": ["A1", "A3"],
 "question": "İzlanda ilə müqayisədə tərif fərqi ...", "angle_id": "A6"}
```

- `round` 2-dən başlayır, **ən çox 3-cü raunda qədər** gedir (2 əlavə dərinləşdirmə mərhələsi). Bundan sonra qalan fərq cavabı gözləmir: hesabatda `triangulation.explanation`-da açıq izah olunur.
- `from` — sualın doğduğu bucaqların id-ləri; `angle_id` — yeni bucağın id-si (mövcud id-ləri yenidən işlətmə).
- Yeni bucaq əvvəlki bucaqlar kimi doldurulur: öz tapıntıları, `answer`, `status`, lazımsa `note`. Raund hesabatda "oldu, amma nəticə dəyişmədi" kimi də qeyd oluna bilər — gizlətmə.

## `angles.json` necə yazılır

Skelet: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/reframe.py" "<sual>" --type market --out reports/<ad>.angles.json` — fayl var olduqda skript yazmır, yalnız `--force` ilə üzərinə yazır. "--out" verilməsə skelet stdout-a çap olunur, axtarış nümunələri stderr-ə gedir. Skeletdə hər bucaq `findings: []`, `status: "not_found"`, `note: "hələ araşdırılmayıb"`, `rounds: []`, `triangulation: {"converged": false, "explanation": ""}` olur; bu hal bilərəkdən yoxlamadan keçmir.

Doldurulmuş formanın strukturu (müqavilə):

```json
{"question": "orijinal istifadəçi sualı",
 "angles": [
   {"id": "A1", "approach": "top_down", "question": "bu yanaşma üçün yenidən qurulmuş sual",
    "findings": ["f12", "f13"], "answer": "qısa cavab",
    "answer_id": "baz_art", "status": "answered", "note": ""},
   {"id": "A2", "approach": "bottom_up", "question": "...",
    "findings": ["f20"], "answer": "qismən cavab", "answer_id": "baz_az",
    "status": "partial", "note": "qeyri-rəsmi seqment tapılmadı; harada axtarılıb: ..."}],
 "rounds": [
   {"round": 2, "trigger": "divergence", "from": ["A1", "A2"],
    "question": "tərif fərqini yoxlayan əlavə sual", "angle_id": "A6"}],
 "triangulation": {"converged": false, "explanation": "A1 və A2 harada ayrılır və niyə"}}
```

Sahələr:

| Sahə | Məna |
|---|---|
| `question` | Orijinal istifadəçi sualı (skeletdəki kimi) |
| `angles[].id` | `A1`, `A2`, ... ardıcıl; raund bucaqları yeni id alır (`A6`, ...) |
| `angles[].approach` | Kataloqdakı 11 dəyərdən biri |
| `angles[].question` | Agentin düzəltdiyi yenidən qurulmuş sual (şablon olduğu kimi qala bilər, amma suala uyğunlaşdırmaq daha yaxşıdır) |
| `angles[].findings` | Bu bucağın tapıntı id-ləri (`findings.json`-dakı `"id"`-lər); hər bucağa öz sübutu |
| `angles[].answer` | Qısa mətn cavabı |
| `angles[].answer_id` | Bu bucağın rəqəm cavabını saxlayan tapıntı/təxmin id-si (istəyə bağlı; triangulyasiyada eyni vahidli dəyərlər müqayisə olunur) |
| `angles[].status` | `answered` \| `partial` \| `not_found` |
| `angles[].note` | `partial`/`not_found`-da məcburi: niyə qismən, harada nə axtarılıb; `answered`-də boş ola bilər |
| `rounds[]` | Dərinləşdirmə raundları (`round`, `trigger`: `divergence`\|`gap`\|`surprise`, `from`, `question`, `angle_id`) |
| `triangulation.converged` | Bucaqlar konvergensiya edibmi: eyni vahidli rəqəm cavablarında `spread_pct <= 30` və outlier yoxdursa `true` (ən azı 2 belə bucaq lazımdır). Aralıq cavabların orta nöqtəsi və sərhədləri spread-ə daxildir |
| `triangulation.explanation` | Hardan razılaşma/ayrılma olduğu və səbəbi — "converged" də olsa yazılır |

## Hesabatda göstərilməsi

Mənbə faylında (`reports/<ad>.src.md`) ayrıca bölmə aç:

```markdown
## Fərqli yanaşmalar
{{angles}}
```

`{{angles}}` tokeni ayrıca sətirdə olmalıdır; `render_report.py` `angles.json`-dan cədvəli yaradır (bucaq id-si, yanaşma, yenidən qurulmuş sual, qısa cavab, status). Cədvəli əl ilə yazma. `question` və `answer` xanaları da yoxlanır: kəmiyyət `{{fu:<id>}}` ilə (və ya tapıntının dəyəri öz vahidi ilə), il `{{y:...}}`, ad `{{n:...}}`. Bölmənin altında öz sözlərinlə yaz: bucaqlar harada razılaşdı, harada ayrıldı, hansı raundlar keçirildi və nəticəyə hansı bucaq ən çox təsir edir. Rəqəmləri bu bölmədə əl ilə köçürmə — onlar `{{f:<id>}}`/`{{fu:<id>}}` tokenləri ilə tapıntılardan gəlməlidir (`report-template`).

## Məhdudiyyətlər

- Bucaqlar çoxaldıqca xərc də artır: sual kiçikdir («tez rəqəm», `research-method`-dakı qısa yol) olduqda tam multi-angle lazım deyil; bu halda hesabatın özündə bunu qeyd et və `angles.json` tələb olunursa ən azı 3 bucağı doldur.
- Hər yanaşma hər suala uyğun deyil: uyğun olmayanı zorla saxlama, qaydalar daxilində dəyiş. Amma `inverse`/`stakeholder` bucağını "vaxt yoxdur" deyib çıxarma — o, məhz birtərəfli cavabı qırmaq üçündür.
- Fiziki şəxsin şəxsi məlumatına bucaq qurma; `stakeholder` bucağı ictimai rolların ictimai fəaliyyətinə aiddir (`research-types`-dakı hədlər).
