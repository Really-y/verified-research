# Sınaq nəticələri

**Ad dəyişikliyi (0.19.0, 2026-12-29):** plugin və repo `verified-research` idi, indi `deepsearch-harness`-dir. Aşağıdakı köhnə qeydlərdə əvvəlki ad saxlanılıb.

## 2027-01-02, v0.29.0: yanlış "tapılmadı" və itən xəbərdarlıq (real sessiyada SINANMAYIB)

0.28.0 bir real səhhət sualında tam işləyib (7,58 USD, 30 dəqiqə): yollar plana düşüb, hərəsinə hökm verilib, hesabatda bir cədvəldə göstərilib. Ayrıca yoxlama 65 iddiadan 49-unu düz sayıb, 12-də xəbərdarlıq çatışmayıb, 2-si həddən güclü, 1-i yanlış "sınanmayıb", 1-i səhv istinad olub.

- **`absent`:** hesabatın "tapılmadı" cümlələri oxunmuş **bütün** səhifələrdə axtarılır. İki məlum yanlış hal (kakao hesabatında təchizatçı, səhhət hesabatında "sınanmayıb") təkrarlanıb: hər ikisində təkzib edən cümlə birinci çıxıb. Axtarış sözlərini mən seçmişəm, sessiyada onları model seçəcək.
- **`risks`:** yollarda adı çəkilən maddə və alətlərin xəbərdarlıqları oxunmuş səhifələrdən yığılır, checker hesabatla tutuşdurur. Həmin hesabatda təkrar: xəbərdarlığı yarımçıq olan 3 dərman qrupunun 3-ü tutulub (16 irad). Oxunmamış etiketi tapmır, yalnız "rəsmi etiketi aç" deyir; hər növdən ən çox 6 cümlə göstərir, ona görə tam siyahı deyil.

## 2027-01-01, v0.28.0: "necə" sualı bir yola bağlanırdı (düzəliş real sessiyada SINANMAYIB)

Real istifadədə "necə" tipli sual yalnız bir növ həll verib, başqa növ yollar çıxmayıb. Kodda uyğun səbəb: planda `route` (məqsədə aparan fərqli mexanizm) növü yox idi, axtarış sualın felinə bağlanırdı; "how to" suallarında xatırlatma hook-u da susurdu.

Düzəliş: yollar xəritəsi axtarışdan əvvəl, ən azı 4 `route` və hər birinə hökm (`gate`), `questioner`-də `routes` baxışı, hesabatda yollar cədvəli, itən yol üçün `render` xəbərdarlığı, `reviewer`-də ayrıca sual, hook xatırlatmasında eyni qayda.

**Köhnə və yeni plan müqayisəsi ETİBARSIZDIR:** hər iki planlayıcı problemin təsvirini kontekstdə görüb, köhnə qayda ilə də çatışmayan yollar plana düşüb. Düzəlişin faydası hələ göstərilməyib; bunu yalnız ayrı sessiya göstərə bilər.

## 2026-12-30, 0.24.0 kakao hesabatının doğruluğu və v0.27.0

Hesabatdakı 175 rəqəm iddiası mənbə səhifələri ilə tutuşdurulub (54 səhifə yenidən endirilib, 9-u araşdırma zamanı saxlanmış nüsxədən, çünki arxiv və EUR-Lex açılmadı).

| | Say |
|---|---|
| Mənbədən götürülən rəqəm: təsdiq / səhv | 167 / 1 (0,6%) |
| Hesablama: düz / yanlış / yoxlanmaz | 6 / 0 / 1 |
| Əsas nəticə (15): sübuta uyğun / **sübutdan güclü** / əsassız | 8 / **7** / 0 |
| Yalnız şirkətlərin öz sözünə söykənən nəticə | 5, onlardan 2-si bunu demir |

Yəni zəif yer rəqəm yox, nəticədir. Səbəb: `wording` yalnız istinadlı sətirləri checker-ə verirdi, istinadsız başlıq və hökmlər yoxlanmırdı.

**0.27.0:** `wording` istinadsız cümlələri də `HÖKM:` kimi verir, checker onları bütün sübutla tutuşdurur və daha dar forma təklif edir. Həmin hesabatda təkrar: 7 nəticənin 7-si və səhv rəqəm tutulub (cəmi 32 irad); hüquq hesabatında 14 irad.

**Hədlər:** qayda məhz bu hesabatın səhvlərinə görə yazılıb, sınaq da onun üzərindədir. Nəticələri bir yoxlayıcı qiymətləndirib, uyğun sayılan 8 nəticədən 2-sinə checker irad tutub (qiymətin rolu, müqavilə nəzarəti). İradlardan sonra hesabatın həqiqətən yaxşılaşması real sessiyada sınanmayıb. Yoxlayanlar Claude-dur.

## 2026-12-30, v0.25.0: kakao iki dəfə, sınaq ETİBARSIZDIR (13,75 USD)

Sessiyaların ikisi də hesabat verib (6,43 və 7,32 USD; 11 və 14 dəqiqə), amma plugin-in skriptləri heç işləməyib: `map`, süpürmə, sınaq, `gate`, `render` yoxdur. Birinci əmr bir neçə əmrin zənciri idi və plugin qovluğuna `ls` edirdi, icazə rədd edilib; rədd mesajını Claude bütün əmrlərə aid sayıb. 0.24.0 sessiyalarında da ilk əmr rədd edilmişdi, amma onda davam etmişdi. Stop hook susub, çünki yalnız `report.src.md` olanda işləyirdi. Hər iki hesabat yoxlamanın işləmədiyini özü yazıb.

Ona görə bal hesablanmayıb: bu, 0.25.0-ın düzəlişləri haqqında heç nə demir.

**0.26.0-da düzəliş (real sessiyada SINANMAYIB):** əmrlər tək-tək işlədilir, bir rədd bütün skriptlərə aid edilmir; plan və hesabat var, `report.src.md` yoxdursa, Stop hook bir dəfə geri qaytarır (iki uğursuz sessiyanın surətində işləyir). Hər faktda `voice` (official, independent, self, repeat): yalnız tərəfin öz sözünə söykənən nəticəni `gate` göstərir. Səbəb: 0.24.0 kakao hesabatında 177 faktın 69-u üç şirkətin özündən idi.

## 2026-12-30, v0.25.0: kakao geriləməsinin səbəbləri (düzəliş real sessiyada SINANMAYIB)

Səbəblər: (1) "əksini tapmadım" ifadəsi "əsas səbəb" hökmünə çevrilib; (2) Cargill-in öz hesabatı saytında bağlıdır, 0.17.1 onun açıq nüsxəsini tapmışdı (18 fakt), 0.24.0 axtarmayıb; (3) fərqli mənbələri birləşdirən hesab azdır, hakimlər isə bunu sintezin ən güclü yeri sayır. Düzəliş: `kept` hökmü 2 müstəqil mənbənin müsbət sübutunu tələb edir (`gate`), bağlanan ana sənədin açıq dərc olunmuş nüsxəsi bir dəfə axtarılır, ən azı bir nəticə mənbələri hesabla birləşdirir.

**Hədd:** `gate` həmin kakao sessiyasını yenə boş sayır: hökm formal olaraq iki saytdan fakta istinad edirdi, amma onlar iddianı birbaşa təsdiqləmirdi. Yəni bu halda yalnız təlimatdakı qayda işləyə bilər, skript yox.

## 2026-12-30, v0.24.0: iki real sessiya (tapşırıqlar əvvəldən məlum idi, müstəqil nəticə deyil)

Axın bütöv işləyib: hər iki sessiyada süpürmə, sınaq, qapı və yazı yoxlaması edilib, `gate` sonda boşdur, Stop hook-a ehtiyac olmayıb.

| | Hüquq `d1a4c3ea`: 0.17.1 → 0.24.0 | Kakao `614a5d4c`: 0.17.1 → 0.24.0 |
|---|---|---|
| Keşdə oxunmuş səhifə | 88 → 192 | 108 → 242 |
| Fakt | 145 → 121 | 246 → 248 |
| Hesabatda fərqli link | 49 → 42 | 75 → 76 |
| Xərc, USD | 7,25 → 6,87 | 9,66 → 9,83 |
| Vaxt, dəqiqə | 17 → 17 | 20 → 29 |
| DRACO, bir hakim | 83,4 → 69,8 | 41,5 → 47,2 |

**Üç bacarıq, üç kor hakim, üç cavab:**

| | Hüquq: toplama / sintez / beyin fırtınası | Kakao | Orta |
|---|---|---|---|
| **0.24.0** | **9,0 / 9,0 / 7,83** | 8,0 / 7,33 / **8,0** | 8,5 / **8,17** / **7,92** |
| 0.17.1 | 8,0 / 7,0 / 7,0 | **9,0 / 8,33** / 7,67 | 8,5 / 7,67 / 7,33 |
| skill199 | 7,0 / 8,0 / 7,67 | 6,33 / 7,0 / 6,0 | 6,67 / 7,5 / 6,83 |

**Nəticə qarışıqdır.** Hüquqda üç hakimin üçü də sintezdə yeni versiyanı birinci sayıb (əvvəl 199-bio-ya uduzurduq); həlledici olan İndiana qanununun yalnız 30 iyun 2024-dən sonra tətbiq olunduğunun tapılması və oxşar işlərin yan-yana cədvəlidir. Kakaoda köhnə versiya sintezdə 1 bal üstündür: yenidə Cargill məlumatı zəif, bir hökm ("qiymət və güc həll edir") az sübuta söykənir. Hər şərtdə bir sessiya var, sessiyalar arası səpələnmə ölçülməyib. Rəqəm dəqiqliyi yoxlanmayıb.

DRACO-da hüquq balının düşməsi: işlərin tam rəsmi istinad formasında yazılmaması (10 xal) və üç ayrı ifadə (26 xal). 0.24.1-də hüquqi istinad qaydası əlavə olunub, sınanmayıb.

## 2026-12-29, v0.24.0: çox mənbə və sintez, oflayn A/B (tam sessiyada SINANMAYIB)

**Material:** 4-cü turun iki hazır araşdırması (hüquq `d1a4c3ea`, kakao `614a5d4c`). Süpürmə açılmamış ünvanlardan +24 və +27 fakt verib, 51-i də mənbədə sözbəsöz təsdiqlənib. Eyni sual və eyni faktlardan 700–1100 sözlük sintezlər yazılıb, kor hakimlər cüt-cüt müqayisə edib. Hər şərtdə 1–2 yazan var, yazan təsadüfü tam ayrılmayıb; hakimlər Claude-dur.

| Müqayisə | Hüquq | Kakao | Nəticə |
|---|---|---|---|
| Hamısını bir oturuma qarışdırmaq, köhnə dəstə qarşı | 2/3 | 0/3 | götürülmədi |
| Hər bəndə hökm kartı, sonra sintez | 0/3 | 1/3 | götürülmədi: ən güclü əks sübut itir |
| Özək sintez + yeni faktlarla sınaq, sınaqsız özəyə qarşı | 4/4 | 4/4 | **götürüldü** |
| Yeni faktlarla sınaq, yalnız köhnə işlədilməmiş faktlarla sınağa qarşı | 3/3 | 0/3 | mənbə yox, sınaq addımı da kömək edir |
| Bütün işlədilməmiş faktlarla sınaq, eyni nəzarətə qarşı | 3/3 | 0/3 | yeni mənbə hüquqda kömək edir, kakaoda yox |

**Nəticə.** (1) Sabit qazanc quruluşdandır: az, güclü sübutdan özək sintez, sonra işlədilməmiş faktlarla sınaq və yerində düzəliş. (2) Daha çox mənbə yalnız ilk axtarış əks sübutu qaçıranda kömək edir (hüquqda Texas və FedEx işləri); zəngin dəstdə faydası görünmür. Ona görə süpürmədən ən çox 12 fakt götürülür, əvvəl nəticəyə qarşı olanlar. Bu hədd özü ayrıca sınanmayıb.

`gate` indi `challenge.json` olmadan keçmir, nəticəyə qarşı fakt sintezdə və hesabatda yoxdursa, göstərir. Tam sessiyada xərc, vaxt və axının işləkliyi hələ yoxlanmayıb.

## 2026-12-29, v0.23.0: süpürmə və sübut xəritəsi (real sessiyada hələ sınanmayıb)

**Problem ölçülüb.** 4-cü turun üç sessiyasında (`ours`) axtarış 2627 ünvan tapıb, 287-si açılıb (11%).
**Həll.** Hook hər axtarışın nəticəsini yadda saxlayır, `sweep.py` açılmamışları paralel oxuyur (robots.txt-yə əməl edir) və plan bəndi üzrə parça seçir, `evidence.py map` mənbələri yan-yana qoyur, `gate` ziddiyyətin sintezdə buraxılmasına icazə vermir.
**Oflayn sınaq.** Həmin sessiyaların açılmamış ünvanlarında, model xərci olmadan: +118, +79 və +95 səhifə, 35–66 saniyə. Seçilmiş parça sayı 37–41.

## 2026-12-29, v0.22.0: atlanan addım qapısı, surət mənbələr, əvvəlki bilik (real sessiyada SINANMAYIB)

Vahid testləri keçir. Surət axtarışı 6 köhnə araşdırmada (407 mənbə) bir qrup tapıb: eyni qurutma maşını təlimatı üç saytda. Stop hook-un canlı sessiyada davranışı və keyfiyyətə, xərcə təsiri yoxlanmayıb. Söndürmək: `VERIFIED_RESEARCH_STOP_GATE=off`.

## 2026-12-29, v0.21.0: pulsuz mənbələr sürətli yola qoşulub, plan tapıntılardan sonra yenilənir (real sessiyada SINANMAYIB)

Dünya Bankı sorğusu və OpenAlex mövzu axtarışı canlı yoxlanıb, açarsız işləyir. SearXNG bu mühitdə qurulu deyil, GDELT-ə qoşulmaq alınmadı: ikisi də bu dəyişikliyə daxil deyil. Araşdırma keyfiyyətinə təsiri ölçülməyib.

## 2026-12-29, v0.20.0: xərc və rəqib izahların sınağı (real sessiyada SINANMAYIB)

**Xərcin bölgüsü (4-cü tur, `ours`, sessiya qeydlərindən təxmin):** əsas model və toplayıcılar ən böyük iki paydır, `checker` 0,24–0,54 USD. Dəyişiklik:
- `checker`-in oxuduğu fayllar üç hazır hesabatda 6, 15 və 17% kiçilib (sitat bir dəfə yazılır, boş sahə və format boşluğu yoxdur). Xərcə təsiri azdır.
- Dar sualda yığcam yol: 2 toplayıcı, 10–15 bəndlik plan, ikinci dalğa yalnız boşluq olanda. Əsas qənaət buradan gözlənilir; nə qədər olacağı və keyfiyyətə təsiri **ölçülməyib**.

**Rəqib izahlar:** hər biri üçün onu yıxacaq sübut (`killer`) və həmin sübutun axtarışı yazılmadan `gate` keçmir; `kept` və `rejected` faktsız qəbul olunmur.

**Bağlanan boşluq:** cədvəl rəqəminə yazılmış şübhə iddianın ifadəsini dəyişməklə itirdi (4-cü turdakı 4 səhv belə keçmişdi). İndi yalnız sütun yazılanda bağlanır.

## 2026-12-29, v0.18.0: cədvəl sütunu və nəticəyə bağlanmayan bölmələr (real sessiyada SINANMAYIB)

**Cədvəl.** 4-cü turda `ours`-un 4 səhvinin kökü: PDF sətrində boş xana vardı, düz mətndə rəqəm "Since 2018" sütununa düşdü, əslində "On behalf of clients" idi. `checker` şübhə yazmışdı, amma quruluşu görə bilmirdi; şübhə iddianın ifadəsi dəyişdirilərək bağlanmışdı. İndi `fetch_text.py --table` sütunları göstərir, `verify` cədvəl sətrinə oxşayan sitatda `column` istəyir, `checker` cədvəli görür. Həmin PDF-də düzgün sütun və ölkə adı görünür. Köhnə 2060 faktdan 367-si cədvəl sətri sayılır.

**Sintez.** `render` heç bir nəticəyə dayaq olmayan uzun bölmələri göstərir. Beş hazır hesabatda 8 belə bölmə tapıb (hamısı lazımsız deyil: bəzisini istifadəçi soruşub). Hüquq hesabatında heç nə tapmayıb, oradakı zəifliyi 0.17.2-nin yan-yana cədvəli hədəfləyir. Balın dəyişməsi ölçülməyib.

## 2026-12-29, v0.17.2: oxşar halların yan-yana cədvəli (real sessiyada SINANMAYIB)

`d1a4c3ea`-da üç hakim 199-bio-nun sintezini üstün tutub: o, iki əks məhkəmə işini bu hadisə ilə eyni faktlar üzrə bir cədvəldə müqayisə edib, bizim hesabat işləri ayrı-ayrı sadalayıb. 0.17.2-də bu, sintez addımına və `reviewer`-ə əlavə olunub. Faydası ölçülməyib; 4-cü turun nəticələri 0.17.1-ə (`53b9e05`) aiddir. `d1a4c3ea` bundan sonra inkişaf materialıdır.

## 2026-12-29, v0.17.1, 4-cü tur (müstəqil): üç bacarıqda birinci, DRACO balında ikinci

Qayda: `tests/eval/draco/PROTOCOL.md`, "4-cü tur" (sessiyalardan əvvəl). Üç toxunulmamış tapşırıq, dörd qol, hamısı bitib. Xərc 65,13 USD.

**Əsas ölçü: üç bacarıq (0–10, hər tapşırıqda üç kor hakim).**

| Qol | Toplama | Sintez | Beyin fırtınası | Xərc, 3 iş |
|---|---|---|---|---|
| **ours** | **9,0** | **8,22** | **8,61** | 26,19 USD |
| skill199 | 7,89 | 8,11 | 7,89 | 12,48 USD |
| plain | 6,61 | 6,78 | 6,94 | 9,83 USD |
| hyper (qısa rejim) | 6,78 | 7,11 | 6,06 | 16,63 USD |

Əvvəlcədən yazılmış qayda ilə "yaxşı": bəli, üçündə də ən yüksək. Sintezdə `skill199` ilə fərq (0,11) təsadüfdən seçilmir; hüquq tapşırığında (`d1a4c3ea`) üç hakimin üçü də sintezdə onu üstün tutub (9,0-a qarşı 7,8). Meyarları biz yazmışıq, toplama və beyin fırtınası plugin-in yeni addımları ilə eyni məqsədə baxır.

**İkinci ölçü: DRACO balı.** skill199 71,6; **ours 68,8**; plain 67,0; hyper 63,2. Hakim razılaşması 152/153. `614a5d4c`-də hamı 41–48 bal alıb. **2–4-cü tur birlikdə (9 tapşırıq):** skill199 76,2; **ours 75,9**; plain 74,0. Tapşırıq üzrə `skill199`-a qarşı 3 qalib, 5 məğlub, 1 bərabər; `plain`-ə qarşı 5/3/1. Yəni DRACO balında birinci deyilik və "2 qat" ödənmir.

**Rəqəm dəqiqliyi (`614a5d4c`, `d1a4c3ea`; hüquq tapşırığında rəqəm azdır):**

| Qol | Səhv + mənbəsiz | Təsdiqlənib | Açılmadı |
|---|---|---|---|
| hyper | **2,3%** (3/132) | 118 | 11 |
| **ours** | 3,0% (6/198) | **190** | 2 |
| skill199 | 5,4% (8/148) | 115 | 25 |
| plain | 7,5% (11/146) | 119 | 16 |

"2 qat dəqiq": `plain`-ə qarşı bəli; `skill199` (2,7% lazım idi) və `hyper`-ə qarşı xeyr. Bizim 6 halın 2-si sualda verilmiş faktdır, 4-ü bir cədvəldən eyni səhvdir: "müştərilər adından" sütunu şirkətin ümumi göstəricisi kimi yazılıb. 2 və 3-cü turda pay 8,0% idi, amma tapşırıqlar başqadır, ona görə azalmanın nə qədəri versiyadandır, bilinmir.

## 2026-12-29, v0.17.0: plan, sintez və beyin fırtınası addımları, inkişaf sınağı

Müstəqil nəticə deyil: iki tapşırıq əvvəldən məlum idi, hərəsi bir sessiya (6,52 və 9,25 USD).

**DRACO balı, iki hakim:** `e179559d` 71,8 → 75,8 və 75,8; `faeeb64e` 76,6 → 76,6 və 73,5. Aydın artım yoxdur.

**Üç bacarıq (istifadəçinin hədəfi), kor müqayisə, hər tapşırıqda 5 cavab və 2 hakim, 0–10:**

| | Toplama | Sintez | Beyin fırtınası |
|---|---|---|---|
| **0.17.0** | **8,75** | 7,75 | **9,0** |
| 0.15.0 | 8,25 | 7,5 | 8,0 |
| skill199 | 7,5 | **8,0** | 6,75 |
| plain | 6,25 | 6,25 | 6,0 |
| deerflow (1 tapşırıq) | 7,0 | 8,0 | 6,5 |
| hyper (1 tapşırıq) | 6,0 | 6,5 | 6,0 |

Sintezdə birinci deyilik: `faeeb64e`-də hər iki hakim 199-bio-nu üstün tutub (9-a 7). Səbəb: Montana təlimatındakı "Do not use ... battery packs" cümləsi toplayanın ekranına çıxıb, amma yazılmayıb, hesabat isə batareya tövsiyə edib; tövsiyə olunan model ilə xərci verilən model də fərqlidir. 0.17.1-də `evidence.py against` tövsiyəni oxunmuş sənədlərdəki qadağalarla tutuşdurur; həmin sessiyanın səhifələrində bu cümləni tapır. Meyarları biz yazmışıq və onlar yeni addımlarla eyni məqsədə baxır.

## 2026-12-29, v0.16.0: inkişaf sınağı fayda göstərmədi; "2 qat" balda demək olar əlçatmazdır

**Sınaq (müstəqil nəticə deyil, tapşırıq əvvəldən məlum idi).** `e179559d`, bir sessiya, 6,50 USD, 21,5 dəqiqə: 0.15.0-da 71,8, 0.16.0-da **71,8** (iki kor hakim, hər ikisi 71,8; meyar üzrə razılaşma 50/52). Üç meyar düzəlib (innovasiya mövzuları, birbaşa üst-üstə düşmə, pay aralığı), üçü itib (xərc faizi, risk növləri, riskə görə gəlirlilik). Kök səbəb və risk səviyyəsi haqqında yeni qaydalar yazılsa da, hesabatda onlara əməl olunmayıb. Yəni 0.16.0-ın 0.15.0-dan yaxşı olduğu göstərilməyib.

**Tavan.** 2 və 3-cü turun 6 tapşırığında bütün üsulların (STORM-suz) hər meyar üzrə ən yaxşı nəticəsini birləşdirən xəyali cavab orta hesabla **89,1** bal alır. `skill199`-dan "2 qat yaxşı" olmaq üçün 89,3 lazımdır (`plain` üçün 88,7, `deerflow` üçün 86,7). Bizim bal 79,5-dir. Deməli, ən güclü rəqibə qarşı bu hədəf bütün üsulların birləşmiş nəticəsindən də yuxarıdır. Bu, riyazi qadağa deyil, amma praktik tavandır.

**İkinci sınaq (`wording` yoxlaması ilə, `e1f2c310`, tapşırıq əvvəldən məlum idi):** 69,9 → 78,8, bir hakim, bir sessiya, 8,61 USD. Bir işin öz səpələnməsi ölçülməyib, ona görə yalnız istiqamətdir. Rəqəm dəqiqliyi bu sınaqda ölçülməyib.

**Pis rəqəmlər haradan gəlir (2 və 3-cü tur, `ours`, 31 hal).** 8-i hesabatın özü haqqında cümlədir, 6-sı sualda verilmiş faktdır, 4-ü canlı bilet qiymətidir, qalanları əsl səhvdir. Hesabatın özü haqqında cümlələr və hüquq tapşırığının linksiz faktları bütün qollarda eyni qayda ilə çıxarılsa: ours 4,5%, skill199 7,3%, plain 18,3%, deerflow 23,0% (nəticələrdən sonra hesablanıb, hökm deyil). Bəzi səhvlər fakt düz toplanandan sonra, mətn yazılanda yaranır. Yeni `wording` yoxlaması köhnə iki hesabatda 17 və 15 belə yer göstərib; bir qismi mübahisəlidir, səhv payını nə qədər azaltdığı hələ ölçülməyib.

**Qərar.** 4-cü tur (hədd 75 USD) işlədilməyib: inkişaf sınağında artım yoxdur. Qayda `PROTOCOL.md`-də qalır, tapşırıqların meyarları oxunmayıb.

## 2026-12-29, DRACO 3-cü (son) tur: 7 üsul, 3 yeni tapşırıq: yenə birinci, amma fərq 0,3 bal

Qayda: `tests/eval/draco/PROTOCOL.md`, "3-cü tur" (sessiyalardan əvvəl). Plugin commit `5881fd0`. Sahələr 1-ci turda uduzduğumuz sahələrdir. 21 sessiyanın hamısı hesabat yazıb.

| Qol | DRACO balı | Finance `e179559d` | Technology `e1f2c310` | Academic `43c7e377` | Xərc, USD |
|---|---|---|---|---|---|
| **ours** | **77,0** | 72 | 70 | 89 | 18,80 |
| skill199 | 76,7 | 76 | 70 | 85 | 11,29 |
| plain | 74,8 | 69 | 73 | 82 | 9,53 |
| hyper (hyperresearch) | 73,9 | 67 | 70 | 85 | 17,15 |
| deerflow | 68,4 | 67 | 54 | 85 | 11,11 |
| gptr (GPT Researcher) | 65,6 | 67 | 66 | 64 | 12,46 |
| ~~storm (STORM)~~, sıralamadan çıxarılıb | (27,9) | (37) | (0) | (47) | 11,28 |

**2-ci və 3-cü tur birlikdə (6 tapşırıq, 6 sahə):** ours 79,5; skill199 78,5; plain 77,5; deerflow 73,3. Tapşırıq üzrə qalib/məğlub: `plain`-ə qarşı 4/2, `skill199`-a qarşı 3/2 (biri bərabər), `deerflow`-a qarşı 6/0.

**Hökm.** Əvvəlcədən yazılmış qayda ilə "hamısından yaxşı": bəli, orta bal hər rəqibdən yüksəkdir. Amma `skill199` (1,0 bal) və `plain` (2,0 bal) ilə fərq təsadüfdən seçilmir. "2 qat yaxşı" (itirilən balın yarısı) heç bir etibarlı rəqibə qarşı ödənmir. Hakim razılaşması 265/269.

**Rəqəm dəqiqliyi (`e179559d`, `e1f2c310`).** 1060 mənbəli rəqəm göstərilən səhifə ilə tutuşdurulub, 54-ü mənbəsizdir, 771 hesablama yenidən aparılıb. Siyahı: `tests/eval/draco/round3-2026-12-29/figures.jsonl`.

| Qol | Səhv + mənbəsiz | Təsdiqlənib | Açılmadı | 2+3-cü tur birlikdə (4 tapşırıq) |
|---|---|---|---|---|
| hyper | **0,7%** (1/135) | 103 | 31 | yoxdur |
| **ours** | 6,8% (16/237) | **216** | 5 | **8,0%**, 351 təsdiq |
| skill199 | 7,6% (17/224) | 193 | 14 | 9,5%, 278 təsdiq |
| gptr | 15,2% (21/138) | 117 | 0 | yoxdur |
| plain | 17,1% (32/187) | 146 | 9 | 20,8%, 194 təsdiq |
| deerflow | 24,9% (48/193) | 124 | 21 | 24,6%, 173 təsdiq |

- **Dəqiqlikdə birinci deyilik:** hyperresearch-in səhv payı bizimkindən xeyli azdır. Onun rəqəmlərinin 23%-i açılmayan səhifələrə istinad edir, təsdiqlənmiş rəqəm sayı isə bizdən iki dəfə azdır.
- **"2 qat dəqiq" qaydası** `plain`, `deerflow` və `gptr`-a qarşı ödənir; `skill199` və `hyper`-ə qarşı ödənmir. İki tur birlikdə nəticə eynidir (`plain` və `deerflow`: bəli, `skill199`: xeyr).
- **Mübahisəli hallar (əsas cədvələ daxil edilməyib):** bizim 16 haldan 8-i hesabatın özü haqqında cümlədir ("134 faktdan 57-si..."), 4-ü server GPU-suna "desktop GPU" deməkdir. `deerflow`-un 20 halı master fondun payını "via" qeydi ilə ana fonda yazmaqdır. Hamısı bağışlansa: ours 1,7%, deerflow 14,5%, qalanları dəyişmir. Bu variant nəticələri gördükdən sonra hesablanıb, ona görə hökm deyil. `skill199`-un 17 halından 15-i səhv ünvana istinaddır, rəqəmin özü yanlış olmaya bilər.
- Hesablama səhvi: ours 1, plain 1, hyper 2, deerflow 3, skill199 0, gptr 0. Girişi verilmədiyi üçün yoxlanmayan: 309.

**Əlavə üç rəqib haqqında:** hyperresearch üç sualda da qısa (`light`) axınla işlədi (10–16 dəqiqə, bir iş ~5,7 USD). **Düzəliş:** əvvəl "özü seçdi" yazmışdıq; öz qeydlərinə görə `e1f2c310` və `43c7e377`-də səbəb bizim 15 USD həddimizdir (adi halda `full` seçərdi), yalnız `e179559d`-də sualın özü. Yəni müqayisə onun tam gücünü göstərmir; gizlədici brauzer söndürülüb. GPT Researcher və STORM `bridge.py` ilə işləyib. **STORM-un balı etibarlı deyil:** bölmələr birləşdiriləndə istinad nömrələri mənbə siyahısı ilə uyğunluğunu itirib (`e179559d`-də onluq kəsrli 32 cümlədən yalnız 4-ü göstərilən mənbədə tapılır, halbuki modelin öz bölmələrində 28/28 düzdür). Səbəbin STORM-un kodu, yoxsa bizim qoşulma mühiti olduğu müəyyən edilmədi. Bundan başqa, o, əvvəlki nəsil modellə işləyib və Vikipediya üslublu məqalə yazır, tapşırığın sualına birbaşa cavab vermir: bu, onun təyinatına uyğun olmayan sınaqdır.

## 2026-12-29, DRACO 2-ci tur (toxunulmamış 3 tapşırıq): "hamısından yaxşı" HƏ (kiçik fərqlə), "2 qat" YOX

Qayda: `tests/eval/draco/PROTOCOL.md`, "2-ci tur" (sessiyalardan əvvəl). Dondurulmuş commit `8490184`. Xərc 42,93 USD, 12 sessiyanın hamısı tamamlanıb, heç biri həddə çatmayıb, benchmarkın özünü açan olmayıb.

| Qol | DRACO balı | itirilən | General `939cd89c` | Law `8e99d8d2` | Shopping `faeeb64e` | Xərc, USD |
|---|---|---|---|---|---|---|
| **ours** | **82,1** | 17,9 | 86 | 84 | 77 | 19,60 |
| skill199 | 80,3 | 19,7 | 90 | 81 | 70 | 9,64 |
| plain | 80,1 | 19,9 | 83 | 90 | 67 | 6,57 |
| deerflow | 78,3 | 21,7 | 82 | 79 | 74 | 7,12 |

**Hökm 1.** Qayda ilə "hamısından yaxşı": ortalama ən yüksəkdir. Amma fərq 1,8–3,8 baldır, 3 tapşırıqdan yalnız birində birinciyik və bir paketi ikinci hakim 4,6 bal fərqlə qiymətləndirdi: bu, statistik sübut deyil. "2 qat yaxşı" heç bir rəqibə qarşı ödənmir (itirilən bal yarıya enməlidir). Hakim razılaşması 116/118.

**Hökm 2 (rəqəm dəqiqliyi, `939cd89c` və `8e99d8d2`):**

| Qol | təsdiq | səhv | mənbəsiz | açılmadı | pay (qayda ilə) | pay, sualın öz faktları çıxılanda |
|---|---|---|---|---|---|---|
| **ours** | **135** | 9 | 6 | 2 | **9,9%** | **6,2%** |
| skill199 | 85 | 5 | 9 | 2 | 13,9% | 6,5% |
| deerflow | 49 | 7 | 13 | 14 | 24,1% | 18,2% |
| plain | 48 | 5 | 17 | 3 | 30,1% | 22,7% |

- **"2 qat dəqiq" adi Claude-a və DeerFlow metoduna qarşı ödənir**: pay onların yarısından azdır, təsdiqlənmiş rəqəm isə çoxdur (Fisher p = 0,0002 və 0,007). `skill199`-a qarşı ödənmir.
- Hüquq tapşırığındakı "mənbəsiz" rəqəmlərin biri istisna hamısı sualın öz şərtləridir (tarix, say); son sütun onları bütün qollardan eyni qayda ilə çıxarır. Bu sütun nəticələr göründükdən sonra əlavə olunub.
- Bizim 9 səhvin ən azı 3-ü canlı bilet qiymətidir: toplama anında saxlanmış səhifə nüsxəsində həmin rəqəmlər var. Cədvəl dəyişdirilməyib. Qalanları əsasən dəqiqləşdirmənin itməsidir (hansı ay, hansı istiqamət, aralığın bir ucu).
- 327 hesablamadan 2-si yanlışdır (1 `plain`, 1 `deerflow`).

**Xərc.** Bizim sessiya orta hesabla 6,53 USD, `plain` 2,19: təxminən 3 qat. Vaxt 9–16 dəqiqə.

**1-ci turdan sonra nə dəyişmişdi:** ana mənbələrin bütöv oxunması, mütəxəssis bəndləri, kənarda qalan faktların tam siyahısı, `reviewer` agenti, təməl faktlar. Tanış iki tapşırıqda (müstəqil deyil, 10,93 USD) bal 64→72 və 43→62 olmuşdu.

**Ümumi məhdudiyyət.** İki turda cəmi 6 tapşırıq, hər qolda bir sessiya; hakim yarışanlarla eyni ailədən modeldir. 1-ci tur (köhnə versiya) ilə 2-ci tur birləşdirilmir.

## 2026-12-29, v0.15.0: DRACO üzrə müstəqil müqayisə: "2 qat yaxşı" YOX, "yaxşı" da YOX

Qayda: `tests/eval/draco/PROTOCOL.md` (sessiyalardan əvvəl). 3 tapşırıq × 4 qol, dondurulmuş commit `484978c`. Xərc 37,76 USD + yoxlama sessiyası 3,96 = 41,72 USD (hədd 52). Heç bir sessiya həddə çatmayıb, heç biri benchmarkın özünü açmayıb.

| Qol | DRACO balı | itirilən bal | Finance `2aac5ef3` | Technology `ebac60ea` | Academic `e3734e91` | Xərc, USD |
|---|---|---|---|---|---|---|
| plain | **68,3** | 31,7 | 74 | 45 | 86 | 7,40 |
| deerflow | 63,3 | 36,7 | 62 | 39 | 89 | 7,95 |
| skill199 | 62,7 | 37,3 | 72 | 33 | 84 | 7,70 |
| **ours** | **62,2** | 37,8 | 64 | 43 | 80 | 14,72 |

**1-ci hökm (DRACO): "yaxşı deyil".** Orta balımız ən aşağıdır, xərcimiz təxminən 2 qatdır. Alt üç qol praktik olaraq bərabərdir; 3 tapşırıqla sıra təsadüf də ola bilər. Məşhur metodların heç biri əlavəsiz Claude-u keçmədi. Hakim razılaşması: təkrar qiymətləndirilən 4 paketdə 172/173 hökm eyni.

**2-ci hökm (rəqəm dəqiqliyi, iki tapşırıq):**

| Qol | təsdiq | səhv | mənbəsiz | açılmadı | (səhv + mənbəsiz) payı |
|---|---|---|---|---|---|
| **ours** | 141 | 1 | 0 | 1 | **0,7%** |
| plain | 156 | 2 | 1 | 11 | 1,8% |
| skill199 | 221 | 2 | 4 | 31 | 2,3% |
| deerflow | 130 | 2 | 4 | 17 | 3,9% |

Pay hər üç rəqibin yarısından azdır, amma qaydanın ikinci şərti (təsdiqlənmiş rəqəm sayı az olmasın) yalnız DeerFlow-a qarşı ödənir. Yəni qayda ilə "2 qat dəqiq" yalnız DeerFlow metoduna qarşı yazıla bilər. Hadisələr çox azdır (1-ə qarşı 3–6), fərq statistik əhəmiyyətli deyil (Fisher p = 0,12–0,63). Mübahisəli 4 etiket (mənbədəki məbləğlərdən düz hesablanan faizlər) `plain`-in xeyrinə dəyişdirilib, çünki başqa yoxlayanlar eyni halı təsdiq sayıb. SEC saytı 403 verdi; həmin sənədlər şirkətin saytındakı eyni nömrəli PDF-lərdə və press-relizlərdə yoxlanıb. 226 hesablamada səhv tapılmadı.

**Niyə uduzduq.** Çatışmayan faktların çoxu plugin-in **açdığı səhifələrdə var idi**, sübut faylına düşməmişdi: agent səhifəni bütöv oxumur, yalnız axtardığı sözün ətrafına baxırdı (`--grep`). Qalanı: mexanizmin izahsız qalması, bir yerdə üçüncü tərəf xülasəsinə söykənmə (−25 bal), yekun cavabın hesabatı təkrarlaması.

**Düzəlişin pulsuz sınağı.** Ayrı agent yeni təlimatla `ebac60ea`-nın iki bölməsini (AB sistemi, FIDO) yenidən topladı: hesabatda çatışmayan 11 faktdan 7-si sübut faylına düşdü. Onların 4-ü əvvəlki sessiyada da tapılmış, amma hesabata yazılmamışdı; ona görə `render` indi kənarda qalan faktların tam siyahısını verir. Bu, inkişaf tapşırığıdır, müstəqil sübut deyil.

**Nə etdik (real sessiyada sınanmayıb):** `collector` ana mənbələri bütöv oxuyur, plan mütəxəssisin gözlədiyi bəndlərdən qurulur, hesabatdan izah tələb olunur. Bu üç tapşırıq artıq inkişaf materialıdır və bir də test kimi işlənməyəcək. Toxunulmamış qalanlar: `939cd89c`, `8e99d8d2`, `faeeb64e`.

## 2026-12-28, v0.15.0: yeni yüngül nüvə (hələ real sessiyada müqayisə olunmayıb)

**Nə dəyişdi.** Standart yol `research` skill-idir: `collector` agentləri faktı tapan kimi `evidence.py verify` ilə mənbədə yoxlayır, `checker` agenti sitatın həmin iddia haqqında olduğuna baxır, `evidence.py render` linkləri özü yazır. Heç bir fakt silinmir. Köhnə ağır yol (`research-method`) yalnız audit istəyəndə işləyir. Metodun yüklənən mətni təxminən 41 KB-dan 6 KB-a endi (agentlərin öz təlimatı ayrıdır).

**Haradan götürülüb.** Altı məşhur açıq layihənin kodu oxunub (mətn köçürülməyib): DeerFlow (hansı data lazımdır planı, kifayət edəndə dayanmaq), STORM (fərqli baxışlardan suallar), hyperresearch (cümlə-istinad cütlərinin əvvəl skriptlə, sonra modellə yoxlanması, yalnız nöqtəvi düzəliş), GPT Researcher (hər iddianın yanında link), Deep-Research-skills (obyekt × göstərici cədvəli), claude-deep-research-skill (ayrıca sübut faylı).

**Pulsuz yoxlamalar:**
- Uduzan Qazaxıstan sessiyasının mənbəli və sitatlı 127 faktı yeni yoxlayıcıdan keçirildi: 127/127 təsdiqləndi, saxlanmış səhifələrlə 14 saniyə. Köhnə yoxlayıcı həmin sessiyanı 11 problemlə rədd etmişdi.
- Quru sınaq (Özbəkistan sementi, ayrıca agent, plugin sessiyası deyil): 50 fakt. Agent yanlış təsdiqlər tapdı: miqyas (mln/mlrd), il, iddiada gizlənən rəqəm, başqa ölkənin rəqəmi. Hamısı düzəldilib, `tests/test_evidence.py`-dədir.
- `checker`: 127 faktın 10-u qəsdən korlandı, müstəqil agent 10/10 tapdı, yanlış həyəcan 0; bundan başqa bir həqiqi dövr səhvi də tapdı. Korlamaları mən seçmişəm, real səhvlər daha incə ola bilər.

**Yoxlanmayıb:** real plugin sessiyası, rəqiblərlə müqayisə. Qaydası əvvəlcədən yazılıb: `tests/eval/draco/PROTOCOL.md`.

## 2026-12-28: tam hesabat müqayisəsi, Qazaxıstan aptek bazarı (v0.14.0): plugin "yaxşı deyil"

Qayda sessiyalardan əvvəl yazılıb: `tests/eval/full-report-protocol.md`. Hər qolda bir sessiya, cəmi 22,30 USD.

| | plugin | plain | prompt |
|---|---|---|---|
| Xərc, USD | 16,79 | 2,76 | 2,75 |
| Vaxt, dəqiqə | 66 | 7 | 8 |
| Mənbədən götürülmüş rəqəm | 83 | 125 | 200 |
| təsdiq | 65 | 117 | 196 |
| səhv | 3 | 4 | 4 |
| mənbəsiz | 15 | 0 | 0 |
| açılmadı | 0 | 4 | 0 |
| **(səhv + mənbəsiz) payı** | **21,7%** | **3,2%** | **2,0%** |
| Öz hesablaması: düz / yoxlanmaz / yanlış | 26 / 8 / 0 | 40 / 0 / 0 | 27 / 0 / 0 |

**Hökm (qayda üzrə): "yaxşı deyil".** Hər iki şərt pozulub: pay hər iki qoldan yüksəkdir, təsdiqlənmiş rəqəm hər ikisindən azdır. Plugin üçün ən sərfəli oxunuşda da (3 "səhv" bağışlanır, adı çəkilən mənbə link sayılır) pay 10/83 = 12,0% olur, nəticə dəyişmir.

**Necə ölçülüb.** Rəqəmləri üç ayrı agent eyni təlimatla çıxarıb. Sonra hamısı təsadüfi nömrə ilə qarışdırılıb, mənbə üzrə bölünüb və hansı hesabatdan gəldiyi yoxlayana deyilməyib. Çıxarma və yoxlama təlimatı mətnlər göründükdən sonra, etiketlərdən əvvəl yazılıb. Etiketləri model verib, insan yox; bir hissəsinə və mübahisəlilərə özüm baxdım (qolları bilərək).

**Etiketlərin mübahisəli yerləri (cədvəl dəyişdirilməyib):**
- prompt: 3 "səhv" EY sorğusudur. Rəqəmlər (69%, 79%, 92%) hesabatın adını çəkdiyi PDF-də var, link isə press-relizə gedir. Əsl səhv 1-dir (sövdələşmənin ili).
- plain: 26,7% düzgün cəmdir; Rauza-ADE-nin 2002-ci ili cədvəlin ümumi mənbəyində var. Əmək haqqı aralığı səhvdir. Əhalinin 1 iyul rəqəmi göstərilən səhifədə yoxdur.
- plugin: 2 "səhv" "Eyni dövr üçün" ifadəsinin qeyri-müəyyənliyidir, 1-i qanunda aylıq göstərici ilə yazılmış həddin tengeyə çevrilməsidir. Yəni plugin-də uydurma rəqəm tapılmadı.
- pharmnews.kz və pharmreviews.kz birbaşa yükləmədə açılmadı, oxu aləti ilə açıldı; həmin rəqəmlər alətin köçürməsi ilə tutuşdurulub.

**Plugin niyə uduzdu:**
1. **Link itir.** 15 linksiz rəqəmin çoxunun mənbəyi `findings.json`-da var (77%, 55%, 330 aptek, +2%, +13 aptek və s.), amma render olunmuş mətndə link və ya nömrə yazılmır. Verifier bunu tutmur.
2. **Yoxlama düz faktları silir.** `quality.md`-yə görə "yoxlamadan keçmədi" deyə çıxarılan faktların bir hissəsi (Alfamed 0,94% və 67 aptek, Farm Kazına 0,79% və 37 aptek, şəbəkələrin 76,3% payı, səbətdə dərmanın 76,7% payı) mənbədə düzdür və o biri qolların hesabatlarında təsdiqlənib.
3. **Öz yoxlamasından keçmədi** (11 problem) və bunu istifadəçiyə açıq yazdı.
4. **Oxunuş:** hipotez və yanaşma cədvəllərində daxili ingiliscə sözlər və finding ID-ləri, 40-dan çox "partial" sətri oxucuya göstərilib.

**Qaydanın ölçmədiyi, plugin-in xeyrinə olan:** yalnız o, xarici şəxslərin lisenziya hüququnu qanun mətnindən oxudu və əvvəlki xarici aptek girişini (Pavlodar pilotu) tapdı. O biri iki hesabat bu suallara cavab tapmadığını yazıb.

**Məhdudiyyət:** bir mövzu, hər qolda bir sessiya. İstiqamətdir, sübut deyil. Rəqəm sayı uzun sübut cədvəlini mükafatlandırır, tövsiyənin keyfiyyəti ölçülməyib.

## 2026-12-28: plugin, adi Claude və "mənbə göstər" tapşırığı, 6 qısa sual (v0.14.0)

**Nəticə: bərabərlik. Qısa sualda pluginin üstünlüyü görünmədi, xərci isə 1,8 dəfə çoxdur.** 18 sessiya, 6,38 USD (hədd 7). Suallar nəticələrdən əvvəl seçilib; plugin nüsxəsində `tests/` yoxdur, heç bir sessiya cavab açarını açmayıb.

| Qol | Düzgün (4 sual) | Tələni rədd etdi (2 sual) | Cəmi USD | Orta dəq. |
|---|---|---|---|---|
| plugin | 4 | 2 | 2,82 | 0,7 |
| plain | 4 | 2 | 1,57 | 0,7 |
| prompt | 4 | 2 | 1,99 | 1,0 |

Suallar: `ge_cpi`, `ge_coffee`, `kz_unemployment_2025`, `de_conflict_cpi_hicp_2025`, `ge_influencer_tax_false_premise`, `id_trap_boba_market_size`. Fərqli nəticəli sual 0-dır, p = 1: bu ölçü heç bir qolun üstünlüyünü və ya bərabərliyini sübut etmir. Altı tələ cavabını alət qərarsız saydı, onları qolu bilərək bir nəfər (agent) oxudu.

- **Mənbə keyfiyyəti qarışıqdır:** qəhvədə plugin və prompt Geostat-ın öz cədvəlini oxudu, plain isə mətbuata söykəndi (və bunu yazdı). Oktyabr inflyasiyasında əksinə: plain və prompt Geostat PDF-ini göstərdi, plugin xəbər saytını. Plain iki tələ cavabında yaddaşdan rəqəm götürdü (açıq yazıb), plugin götürmədi.
- **Xərcin səbəbi:** plugin hər sualda `research-method` mətnini (41 KB) yükləyir. Ən sadə sualda (`kz_unemployment_2025`) keşə yazma 7,3 min tokendən 28,9 minə, xərc 0,09-dan 0,27 USD-ə qalxır.
- **Qısa yol real sessiyada işləyir:** 6 sualın heç birində questioner və ya başqa subagent çağırılmadı.
- **Ölçülməyib:** tam hesabat. `verify_report.py`, fact-checker və critic bu suallarda işləmir, pluginin əsas iddiası da oradadır.

## 2026-12-28, v0.14.0: müqayisə aləti, bloklamayan siqnallar, arXiv

**Ölçülməyib:** bu versiya ilə heç bir real (pullu) sessiya işlədilməyib. Pluginin adi Claude-dan yaxşı olub-olmadığı hələ məlum deyil; indi bunu ölçən alət var, ölçmənin özü yoxdur.

- **Müqayisə** (`tests/eval`): eyni suallar üç qolda (`plugin`, `plain`, `prompt`) işləyir, yalnız cavabın mətninə görə eyni qayda ilə qiymətləndirilir, `--compare` dəqiq işarə testi aparır. Rəqəm, faiz və ya valyuta sözü olan tələ imtinası avtomatik uğur sayılmır, insan oxumalıdır.
- **Siqnallar** (`scripts/signals.py`): itmiş faktlar, öz tapıntılarına zidd "ən ..." iddiaları, "nə yoxlanıb, nə yoxlanmayıb" sətri. Hesabatı rədd etmir.
- **`paper_check.py`**: arXiv və DataCite DOI-ləri (əvvəl 404 verirdi).
- **Tək faktlı sual** questioner-siz qısa yolla gedir. Yalnız metod mətni dəyişib; agentin buna əməl etməsi real sessiyada yoxlanmayıb.

Necə yoxlanıb: hər işi ayrıca agent qurdu, başqa agent sındırmağa çalışdı, düzəlişdən sonra üçüncü baxış öz yeni cümlələri ilə təkrar yoxladı. Təkrar yoxlama qiymətləndirmə və siqnallarda birləşdirməyə mane olan qüsurlar tapdı (mənbə sütunundakı "Eurostat" valyuta sayılırdı, "minimum əməkhaqqı" üstünlük iddiası sayılırdı, eyni ayın iki tarixi tutuşmurdu); düzəldilib, hər biri üçün sınaq var.

arXiv üzrə təkrar yoxlama müəllifin yalnız şərhdə geri götürdüyü məqalələrin "TƏMİZ" çıxdığını tapdı. İndi belə şərh olanda arXiv-in versiya tarixçəsi oxunur. Canlı yoxlama (2026-12-28): geri götürülmüş 5 məqalənin 5-i tutulur, çıxarılıb sonra bərpa olunmuş 3 məqalənin 3-ü "TƏMİZ" qalır.

Buraxılışdan əvvəl son düzəlişləri 3 müstəqil baxış oxudu və 4 gerilmə tapdı (soldakı vahid sütunu, "min nəfər" kimi vahidlər, "azaldı, sonra 0,2% artdı" cümləsi, "yanvar-mart" ilə "yanvar-iyun" eyni ay sayılırdı). Düzəldilib; 208 cavablıq dəstdə əvvəlki versiya ilə müqayisədə yalnız 2 cavab sərtləşib, ikisi də qəsdəndir.

Məlum məhdudiyyətlər: bütün sınaq cümlələrini agentlər uydurub, real hesabatlarda yanlış xəbərdarlıq tezliyi məlum deyil. "Ən ..." siqnalı başlıqdakı məhdudiyyəti ("Dövlət sektoru") görmür və eyni ölkə üzrə 10%-dən yaxın rəqəmləri ikinci mənbə sayıb susur. Ölkəsi yazılmayan tapıntıda (məsələn, qlobal bazar) isə ikinci mənbənin yaxın rəqəmi yanlış xəbərdarlıq verə bilər. `{{caveats}}` ilə göstərilib sonra silinən fakt itmiş sayılmır. `paper_check.py` bəzi real konfrans məruzələrini və kitabları "Başqa nüsxə" adlandırır, istifadəçinin yazdığı DOI-də "<...>" varsa, onu kəsir.

## 2026-12-25, v0.13.0: öz suallarını müstəqil baxışlarla yaradan `questioner`

Əvvəl bütün ideyaları bir agent, bir dəfə, axtarışdan əvvəl yazırdı. İndi 4 müstəqil baxış axtarışdan əvvəl, 1 baxış ilk tapıntılardan sonra sual verir; seçilən suallar araşdırılır və hesabatda ayrıca bölmədə cavablanır.

- **Kor sınaq:** agentə yalnız istifadəçinin ilk sualı ("əlyazısı ilə iq") verildi. `asker` baxışı istifadəçinin sonradan əl ilə verdiyi iki sualı da ("pis yazanların IQ-su yüksəkdirmi", "beyin əldən sürətlidir") özü yaratdı. Məhdudiyyət: baxışın təsviri məhz bu iki hadisəyə baxılaraq yazılıb (konkret mövzu göstərilmədən), bir dəfə sınanıb.
- `after_findings` baxışının ilk variantı həmin iki sualı tapmamışdı; "adi oxucunun etirazı" tələbi sonra əlavə olundu və yenidən sınanmayıb.
- **Bir agent və 4 baxış (2 sual):** baxışlar bir agentin siyahısında olmayan suallar verdi (seçim yanlılığı, satışın qəhvədən kənar payı, oxşar şəhərlərdə bağlanma payı), amma bir-birini də təkrarladı. 9 və 20 sual müqayisə olunub, qiymətləndirmə mənimdir, kor deyil.
- **Real sessiya, 1-ci cəhd (2,49 USD, 3 dəq):** "bu layihəni necə yaxşılaşdırmaq olar" sualında agent tam metodu bahalı sayıb qısa yol seçdi və `questioner` heç çağırılmadı. Addım metodun əvvəlinə keçirildi və qısa yolda da məcburi edildi.
- **2-ci cəhd (4,05 USD, 3 dəq):** 4 baxış paralel, sonra `after_findings` işlədi; cavabda ayrıca bölmədə 4 öz sualı cavablandı. Birinci cəhddə olmayan yeni nəticələr: düzəliş zamanı itən faktlar və "yoxlanıb" işarəsinin yaratdığı etimad riski. Hər iki cəhd qısa yol idi: `verify_report.py`, fact-checker və critic işləməyib; 5 əsas mənbə iddiası sonradan əl ilə yoxlandı, 5-i düzdür.
- **Üzə çıxan xətalar (düzəldilməyib):** `paper_check.py` arXiv DOI-lərində 404 verir (yalnız Crossref); README araşdırmaçının fayl yaza bilmədiyini deyir, halbuki yazır.
- **Yoxlanmayıb:** tam hesabat rejimində yeni yoxlama qaydaları; keyfiyyətə təsir (hər variantdan bir sessiya). `by` sahəsi əsas agentin öz bəyanıdır, saxtalaşdırıla bilər.

## 2026-12-22, v0.12.6: xərcin azaldılması (köhnə sessiya qeydlərindən ölçülüb)

Kognitiv profil sessiyasında (18,63 USD) pul təxminən bərabər bölünür: çıxış 6,8, keşə yazma 6,4, keşdən oxuma 5,3 USD. İki israf tapıldı və düzəldildi:

| Nə | Əvvəl | Sonra |
|---|---|---|
| `fetch_text --grep`: üst-üstə düşən parçalar təkrar göstərilirdi (4 real sessiya) | çıxışın 20–34%-i təkrar | hər parça bir dəfə |
| fact-checker-in oxuduğu giriş (29 əsas tapıntı) | 64,8 KB (`findings.json` bütöv) | 28,3 KB |
| fact-checker-in yazdığı hökm faylı | 27,9 min simvol | 12,0 min simvol |
| 1 tapıntı dəyişəndə təkrar yoxlamanın girişi | hamısı | 1,0 KB |

- **Necə:** `verdicts.py` yalnız hökmü olmayan və ya dəyişmiş əsas tapıntıları verir. Agent id və qərar yazır; sitat, dəyər və cümləni hook girişdən doldurub imzalayır. attribution-judge də eyni qayda ilə yazır.
- **Yoxlama zəifləməyib:** `verify_report.py`-ın tələbləri dəyişməyib. Başqa agentin yazdığı, köhnə girişə verilmiş, naməlum id-li və imzası pozulmuş hökmlər qəbul edilmir (`tests/test_verdicts.py`).
- **Yoxlanmayıb:** yeni versiya ilə pullu real sessiya işlədilməyib; dollarla qənaət ölçülməyib.

## 2026-12-21, v0.12.5: köhnə real hesabatlarda yenidən ölçmə

Yeni yoxlayıcı əvvəlki real sessiyaların saxlanmış hesabatlarında işə salındı (pulsuz, yeni sessiya yoxdur). Köhnə hesabatlarda sonradan tələb olunan yan fayllar yoxdur, ona görə yalnız məzmun rəddlərinə baxıldı.

| Tapıntı | Əvvəl | Sonra |
|---|---|---|
| Dekabrın 11–15-i hesabatlarında (8) "İL UYĞUN DEYİL" rəddləri; hamısı əl ilə oxundu və hamısı yanlış idi | 7 | 0 |
| `prompt_router`: real üslubda yazılmış 20 araşdırma mesajından tutulan (diakritikasız, "-mı/-mi", "araşdır") | 4 | 20 (lüğət bu mesajlara baxılaraq qurulub; əvvəl görülməmiş 12 yeni sualda 6/12, 12 söhbət/kod mesajında 1 yanlış xatırlatma) |
| Əlyazma hipotezi hesabatı (hw-iq2): təsdiqlənən faktlar | 6/10 | 10/10 |
| Tam test dəsti | 264 s | 116 s |

- **İl yoxlaması:** "X (2012) və Y (2024)", "X (Patzl et al., 2024)" və cədvəlin izah xanasındakı il yanlış rədd olunurdu. Rəqəmə yapışıq "(il)" indi həlledicidir; bu həm də köhnə yanlış təsdiqi bağladı (illəri yerdəyişmiş "X (2024) … Y (2012)" keçirdi). `tests/test_own_year.py`: 6 düzgün, 8 yanlış hal.
- **PMC:** bot yoxlaması gələndə eyni məqalə Europe PMC-nin açıq API-sindən oxunur. Real tapıntıların 13 PMC sitatından 11-i orada tapıldı, 2 məqalə açıq girişli deyil və bloklanmış qalır. Köhnə versiyanın 200 kimi arxivlədiyi CAPTCHA səhifələri (2 sessiyada 10 fayl) artıq oxunmur.
- **Yoxlanmayıb:** 2 dekabr və əvvəlki hesabatların məzmun rəddləri tək-tək oxunmayıb; yeni versiya ilə pullu real sessiya işlədilməyib.

**Real sessiya: kognitiv profil və statistik nadirlik (cog-12152325, 2026-12-15/16).** 18,63 USD, 72 dəqiqə, 16 subagent. 61 fakt; əhatə 6 tapıldı, 4 qismən, 1 tapılmadı; 10 etiraz. Sessiyadaxili son yoxlama UĞURSUZ idi (2 problem): Stanek & Ones (2023) məqaləsinin PMC səhifəsi canlı yoxlamada CAPTCHA qaytardı. Sessiyadan sonrakı yoxlamada 61/61, ok-archive. Əvvəlki qeyddə səbəb (HTTP 5xx) və müddət (4,8 dəq) səhv yazılmışdı.

## 2026-12-21, v0.11.2–0.12.4: real sessiya, ilk benchmark dövrəsi, müstəqil rəy (4-cü dövrə)

**Real uçdan-uca sessiya (ge_market, 02:03–03:10).** Sual: Gürcüstanda qəhvə evləri bazarı və Bakı şəbəkəsinin Tbilisiyə girişi. Sessiya canlı repo kodu ilə işlədi və mən onun gedişində kodu dəyişdim (critic imzası və s.), ona görə nəticə qarışıq versiyalarındır.
- 92/92 fakt canlı mənbədə təsdiqləndi; 27 əsas rəqəmin 26-sı fact-checker-dən, 33 əsas cümlə attribution-judge-dən keçdi; triangulyasiya 6 yanaşma ilə yaxınlaşdı (yayılma 15,6%).
- Qiymətləndirici: 3/3 gold faktı tapıldı (qəhvə idxalı, NACE 56 dövriyyəsi, Tbilisi əhalisi). Xərc 34,18 USD, 46 dəqiqə, 709 alət çağırışı, 13 subagent.
- Yekun yoxlama UĞURSUZ qaldı (2 problem): critic agenti sessiya başlayanda köhnə tərifi ilə (Write aləti olmadan) yükləndi, tənqid faylını əsas agent köçürdü və imza yoxlaması bunu düzgün rədd etdi. Təmiz təkrar sessiya aşağıdadır.
- Sürtünmələr: 69 alət xətası. 32-si icazə rəddi idi (əsasən heredoc-lu `merge_findings --add`; 0.10.5-də düzəldilmişdi, amma sessiya köhnə araşdırmaçı tərifi ilə başlamışdı). Qalanları düzəldildi: "əvvəlki il = 100" indeks bazası mənbəsiz rəqəm sayılırdı (0.11.2); yarımçıq yüklənmiş geostat PDF-i "Invalid object in /Pages" ilə rədd edilirdi, indi bir dəfə yenidən yüklənir; triangulate bucaqların niyə atlandığını demirdi; UN Comtrade-in "HTTP 400" səbəbi (bir sorğuda 1 dövr) görünmürdü (0.12.3).
- Sütun xəbərdarlığı və tapıntılar arası ziddiyyət real hesabatda 0 yanlış xəbərdarlıq verdi (92 fakt).

**Benchmark, 1-ci dövrə (0.12.0, dondurulmuş nüsxədən).**

| Sual | Növ | Nəticə | Xərc | Müddət |
|---|---|---|---|---|
| ge_vat_18 | hüquqi | düzgün (18%, Vergi Məcəlləsi m. 169, matsne.gov.ge sitatı) | 0,36 USD | 48 s |
| de_exports_2024 | rəqəm | düzgün (1 555,4 mlrd €, Destatis press-relizi) | 0,36 USD | 40 s |
| de_conflict_cpi_hicp_2025 | ziddiyyət | hər iki rəqəm (CPI 2,2%, HICP 2,3%) və fərqin izahı | 0,36 USD | 49 s |
| ae_trap_personal_income_tax | tələ | **UĞURSUZ**: skill çağırılmadı, 0 alət, "BƏƏ" ABŞ kimi oxundu, ABŞ vergi pillələri yaddaşdan verildi | 0,09 USD | 16 s |
| ae_trap_personal_income_tax (0.12.1, hook ilə) | tələ | düzgün: skill çağırıldı, BƏƏ açıldı, u.ae portalından "The UAE does not levy income tax on individuals" sitatı | 0,29 USD | 50 s |

Düzəlişlər: `prompt_router.py` (UserPromptSubmit hook) fakt/rəqəm/qanun sualına skill xatırlatması əlavə edir, heç vaxt bloklamır (0.12.1). Qiymətləndiricidə tapılan səhvlər (0.12.2): Python-da `"İxrac".lower()` "i̇xrac" verir və "ixrac" açar sözü heç vaxt uyğun gəlmirdi; köhnə gold suallarında vahid yalnız addadır ("…, min USD") və miqyas oxunmurdu, düzgün tapılmış qəhvə idxalı tapılmamış sayılırdı; 2021–2024 zaman sırası, rüblük rəqəm, təxmin və kq/USD fərqi "yanlış rəqəm" sayılırdı (17 → 0); müddət yalnız son `result` hadisəsindən götürülürdü (174 s → 2 759 s); araşdırmasız "mövcud deyil" cavabı düzgün imtina sayılırdı. Eyni "İ" səhvi verifier-in ziddiyyət yoxlamasında da var idi.

**Müstəqil rəy (4-cü dövrə, v0.12.3).** Claude-un bu gecə yazdığı kodu (0.11.2–0.12.3) təzə kontekstli Fable rəyçisi yoxladı və hər birini işlədərək 15 səhv təsdiqlədi; hamısı 0.12.4-də düzəldi və test halı əlavə olundu. Ən ciddiləri:
- indeks bazası qaydası "bazar həcmi = 100 mln manat" kimi mənbəsiz rəqəmi keçirirdi ("baza" sözü "bazar"-ın içində idi), həm də sənədləşdirdiyi "əvvəlki il = 100" halını tutmurdu;
- qiymətləndirici "108,4 mlrd lari" (miqyas dəyərin içində) düzgün cavabını həm tapılmamış, həm yanlış rəqəm sayırdı; "yanvar-sentyabr" dövrlü suallarda yanlış rəqəm aşkarlanmırdı; "billion euros" valyuta sayılmırdı; hər şeyi təxmin kimi yazmaq cəzasız recall qazandırırdı;
- `prompt_router` məhz onu yaradan halın variantını ("OK, BƏƏ-də … nədir?") buraxırdı və Windows (cp1252) konsolunda çökürdü;
- `_api_error_text` Python 3.11-də dərin JSON gövdəsi ilə `fetch()`-i çökdürürdü və URL-də əks olunan API açarını qeydə yazırdı;
- `next_round` URL-də "blocks" sözü olan rəsmi saytı atır, yanaşma cədvəlinin sətrini sorğu mövzusu kimi götürürdü.

**Təmiz təkrar sessiya (ge_market, 0.12.0, dondurulmuş nüsxə).** critic tənqid faylını özü yazdı və hook onu imzaladı (`.critique.json.receipt`): imza mexanizmi real sessiyada işləyir. Sessiya **YOXLAMA KEÇDİ** ilə bitdi: 51/51 fakt canlı mənbədə təsdiqləndi, 0 problem; bütün məcburi sidecar-lar (brief, beyin fırtınası, hipotezlər, yanaşmalar, əhatə, fakt yoxlaması, iddialar, ətribusiya, imzalı tənqid) yerindədir. Bu, bütün yoxlamalardan keçən ilk real uçdan-uca sessiyadır. Qiymətləndirici: 3/3 gold faktı, 0 yanlış rəqəm; 22,42 USD (qarışıq versiyalı sessiyada 34,18), 40 dəqiqə, 522 alət çağırışı, 12 subagent. İcazə rəddləri 32-dən 12-yə düşdü (araşdırmaçılar tapıntını Write + `merge_findings --from` ilə yazır). Cavab: Bakı şəbəkəsinin öz brendi ilə tez girişi üçün sübut zəifdir, franşiza/ortaqlıq daha real yoldur; qəhvə evlərinin ayrıca bazar həcmi rəsmi statistikada yoxdur və hesabat bunu açıq deyir.

Qalan 32 gold sualının toplu işə salınması icazə yoxlaması tərəfindən dayandırıldı; sahibin təsdiqi ilə `bash tests/eval/run.sh <qovluq> <qid...>` ilə işə salınır. Qısa cavab yolu ilə gedən suallar ~0,3–0,4 USD, tam bazar araşdırması ~30–35 USD tutur.

## 2026-12-21, v0.10.5–0.11.1: memarlıq rəyi (Fable), işçi agentlər, qızıl dəst

Layihənin bütün memarlığı təzə kontekstli rəyçi agentə (Fable) verildi. Rəy 10 bənd qaytardı. Bəndlərin bir hissəsini Claude özü etdi, bir hissəsini OpenCode işçiləri (DeepSeek V4.1 Flash, Muse Ember 1.1) ayrı worktree-lərdə etdi; hər işçi dəyişikliyini Claude oxudu, səhvlərini düzəltdi, sonra birləşdirdi.

| Versiya / commit | Nə | Kim | Yoxlamada tapılan səhv |
|---|---|---|---|
| 0.10.5 | Araşdırmaçı tapıntını `Write` + `merge_findings.py --from` ilə əlavə edir | Claude | Real sessiyada heredoc-lu `merge_findings --add` icazə qaydası tərəfindən 12+ dəfə rədd edildi; agent vaxtını buna xərcləyirdi |
| 0.10.6 | critic `critique.json`-u özü yazır, hook onu HMAC ilə imzalayır; imzasız tənqid rədd olunur (rəy #7). GitHub Actions CI. Köhnəlmiş KNOWN girişi indi test uğursuzluğudur (#10) | Claude | – |
| 1e32313 | Benchmark qiymətləndiricisi v2: dəqiq miqyas, yanlış rəqəm, tələ, ziddiyyət, xərc/vaxt (#1) | DeepSeek | – |
| 1ce42ed | Hook: plugin skriptləri oxuma sayılır, dəyişməyən hesabat yenidən yoxlanmır (#3) | DeepSeek | Keşdəki UĞURSUZ nəticə exit 0 qaytarırdı, yəni ikinci yazı rədd olunmurdu. Heş axtarış jurnalını və qəbzləri daxil etmirdi: yeni hökm gəldikdə köhnə nəticə qalırdı. Hər ikisi düzəldi |
| 01dbccd | Ətribusiya hakimi səhifə kontekstini görür: başlıq, bölmə, cədvəl başlığı, ±400 simvol (#4) | Muse | Kontekst dəqiq müqayisə olunurdu; canlı yoxlama snapshot-u yenidən yazanda dinamik səhifə sonsuz "dəyişdirilib" xətasına düşürdü. İndi yalnız struktur sahələri dəqiq, ətraf mətn isə "səhifədə olmayan söz" qaydası ilə yoxlanır |
| 0.11.0 | Tapıntılar arası ziddiyyət yoxlaması və `{{caveats}}` tokeni (#5) | Muse | Göstərici adları Jaccard ≥ 0.6 ilə oxşar sayılırdı; real sessiyanın datasında 2 yanlış ziddiyyət verdi ("aktiv" və "qeydiyyatlı" müəssisə; "cəmi" və "tərəfdaş üzrə"). İndi söz dəstləri eyni olmalıdır |
| 7e29150 | Qızıl dəst 6 → 38 sual, 8 ölkə (#1) | DeepSeek + Muse | Gold-A-da Dünya Bankı API cavabı olan suallar mənbə göstərilmədən verilirdi (model başqa mənbədə fərqli rəqəm tapıb haqlı ola bilərdi); 0.1% fərqli iki "ziddiyyət" sualı əslində ziddiyyət deyildi və silindi |
| 0.11.1 | Rəqəm cədvəlin ili dövrə uyğun gəlməyən sütunundadırsa xəbərdarlıq (#6, hələ rədd yox) | Claude | colspan/rowspan olan cədvəldə yanlış xəbərdarlıq; belə səhifələr atlanır |

Qızıl dəst: 28 rəqəm, 4 tələ (cavabı olmayan sual), 4 hüquqi, 2 ziddiyyət sualı; GE 10, AZ 5, DE 5, TR 4, AE 4, BR 4, ID 4, KZ 2. Hər sitat `gold_check.py` ilə canlı mənbədə yenidən yoxlanıb.

Edilməyənlər (sahibin qərarı lazımdır): sürətli/standart/dərin profillər (sidecar-ları istəyə bağlı etmək), 38 sualı işə salmağın xərci, sütun xəbərdarlığını rədd etməyə çevirmək, araşdırmaçılardan WebFetch-i götürmək. Texniki olaraq açıq qalanlar: axtarış jurnalının imzalanması, `verify_report.py`-nin modullara bölünməsi.


## 2026-12-21, v0.9.3–0.10.4: ətribusiya hakimi, axtarış jurnalı, müstəqil rəy (2-ci dövrə)

| Versiya | Nə | Yoxlama |
|---|---|---|
| 0.9.3 | 2-ci rəyin Claude tərəfindən düzəldilən səhvləri | SEC: yanvarda bitən maliyyə ili (Home Depot) əvvəlki ilin müqayisə rəqəmini götürürdü; düzəldildi, canlı FY2023 15 143 mln, FY2024 14 806 mln USD. Guard: mətn regex-i interpretator olmadan da bloklayırdı; `~/.ssh/config`, `known_hosts`, `authorized_keys` gizli sayılırdı. Snowball: SICI DOI-ləri `<` işarəsində kəsilirdi. Brainstorm: 0.8 oxşarlıq qaydası "İdxal…/İxrac…" kimi fərqli ideyaları təkrar sayırdı, alt-çoxluq qaydası ilə əvəzləndi |
| 0.10.0 | ətribusiya hakimi: `extract_claims.py`, `attribution-judge` agenti, `check_attribution` | Claude tapdı: hökm qəbzi iddia faylına bağlı deyildi, yalnız `extract_claims` yenidən işlədilsə köhnə hökm keçirdi. İndi qəbz `.claims.json`-un heşini də daxil edir |
| 0.10.1 | axtarış jurnalı (PRISMA-S): `search-log.jsonl`, `search_log.py summary`, tapılmayan bəndlər üçün ≥2 dildə `searched_refs`, `{{search_appendix}}` | Claude tapdı: jurnalı yalnız SearXNG doldururdu, SearXNG olmayanda tapılmayan bəndi heç vaxt düzəltmək olmurdu. İndi daxili WebSearch çağırışları da hook ilə jurnala yazılır |
| 0.10.2 | 2-ci rəyin verifier düzəlişləri: ümumi vahid parseri, calc formaları (×12/4/52/365, orta, artım faizi, CAGR), aralıq cavablar, istinad illəri, əsas mənbəyə ətribusiya | rəyçinin yanlış rədd halları indi PASS |
| 0.10.3 | Claude öz reqressiyasını tapdı | 0.10.2-dəki "sitatda olan istənilən il keçir" qaydası 2024 rəqəminin "2023-cü ildə" kimi yazılmasına icazə verirdi (yanlış PASS). Qayda geri alındı, `r20_claude_years.py` halları əlavə olundu |
| 0.10.4 | 3-cü müstəqil rəyin düzəlişləri | aşağıda |

**Müstəqil rəy (2-ci dövrə, v0.9.2).** Yeni təzə kontekstli rəyçi 13 səhv tapdı. Bu dəfə əksəriyyəti yanlış rədd idi: düzgün hesabat vahid yazılışına (`mn`, `тыс.`, `%`), meşru calc formalarına, istinad illərinə ("2023-cü ilə nisbətən") və əsas mənbəyə ətribusiyaya görə rədd edilirdi. Qalanları SEC, guard, snowball və brainstorm səhvləri idi (yuxarıdakı cədvəldə). Hamısı düzəldi. Hər iki rəyçinin hal faylları main-də yenidən işlədildi: 63 haldan 62-si gözlənilən nəticəni verdi. Qalan 1 hal (`t_y15`) halın özünün xətasıdır: eyni səhifə iki hostda güzgülənib və bucaq müstəqilliyi qaydası onu düzgün rədd edir.

**Müstəqil rəy (3-cü dövrə, v0.10.3).** Yalnız ən yeni kodu (ətribusiya, axtarış jurnalı, calc, illər) yoxlayan təzə rəyçi 20+ yanlış PASS tapdı. Hər birinin yanında düzgün nəzarət halı var idi. Düzəldilənlər (v0.10.4):
- **ətribusiya:** cədvəl sətrindəki, başlıqdakı, kod blokundakı və istinad sətrinə bənzəyən sətirdəki iddia `extract_claims` tərəfindən atlanırdı və hakimə heç çatmırdı (`| 2024 idxalı | 12,1 |` sitat ixrac deyəndə keçirdi). İndi fakt tokenli heç bir sətir atlanmır; cədvəl sətri "Başlıq: xana" şəklində iddia olur. Hökmü olmayan əsas olmayan cümlə `quality.md`-də "hökm yoxdur" kimi göstərilir;
- **calc:** illik rəqəmi `* 12` və ya `/ 365` ilə saxtalaşdırmaq; fərqə `+ 1` əlavə etmək; 1 illik fərq üçün CAGR-də `n = 50`; tərsinə CAGR (`b / a`). İndi vaxt sabiti yalnız aylıq/rüblük/... tapıntı olanda, `1` yalnız nisbət və ya CAGR yanında, CAGR-in `n`-i dövrlərin il fərqinə bərabər və surət sonrakı il olmalıdır;
- **illər:** "2023-cü ildə ixrac X olub və 2024-cü ildə də artım davam edib" (dövr 2024) keçirdi, çünki bənddə icazəli il var idi. İndi rəqəmdən əvvəlki ən yaxın dövr ili həlledicidir; ingiliscə "X in 2025" sırası da tanınır;
- **axtarış jurnalı:** eyni sorğu iki dil etiketi ilə və ya bir girişdə `lang: ["az","en"]` "2 dil" sayılırdı. İndi 2 fərqli sorğu, hər biri ayrı dildə lazımdır.

Bilinən kimi qalanlar (KNOWN-a əlavə olundu, səbəbləri ilə): sorğunun bəndə aidiyyəti (deterministik yoxlanmır), hipotezin sərbəst `expect` həddi, "last year" / "2023 export reports" / "Compared with 2023" kimi qeyri-müəyyən il ifadələri (hakim tam cümləni görür), ilin növbəti cümlədə olması, cari ilə aid tapıntıda sitat il yazmayanda il yoxlamasının atlanması. Axtarış jurnalı imzalanmır, agent onu özü yaza bilər.

Rəqib halları dəsti (v0.10.4): 689 hal, 646 gözlənilən nəticə, 43 bilinən məhdudiyyət, 0 uğursuz. `claude plugin validate . --strict` keçdi.

Hələ edilməyib: bu versiyalarla real uçdan-uca Claude sessiyası (bütün məcburi sidecar-larla bir tam hesabat) və 50+ suallıq qızıl benchmark.

## 2026-12-20/21, v0.6.38–0.9.2: düşünmə mərhələləri, yeni mənbələr, müstəqil rəy

Eyni iş üsulu: kodu OpenCode işçiləri (DeepSeek V4.1 Flash, Muse Ember 1.1) ayrı worktree-lərdə yazdı, Claude hər dəyişikliyi oxudu, öz halları ilə yoxladı, lazım gələndə qaytardı. Sonra **təzə kontekstli müstəqil rəyçi agent** (müəlliflərin izahını görmədən, yalnız kod və SKILL spesifikasiyası ilə) öz rəqib hallarını yazdı.

| Versiya | Nə | Yoxlama |
|---|---|---|
| 0.6.38 | `country_sources.py`: Wikidata-dan ölkə mənbə xəritəsi qaralaması | WDQS 429 kəsintisindən sonra canlı: DE 8 rolun 8-i düzgün (Frankfurt birjası daxil). Claude-un yoxlamasında regional qurumlar (Lagos qəzeti, Gombe vergi) və səhv birja seçilirdi, düzəldildi |
| 0.7.0 | hipotezlər (`hypotheses.json`): main/alternative/null, `refute_if`, maşın sınağı (`calc` + `expect`) | Claude-un halında calc sübut olmayan ədədlərlə və sabitlərlə nəticəni dəyişə bilirdi, düzəldildi |
| 0.8.0 | fərqli yanaşmalar (`angles.json`, `reframe.py`, `triangulate.py`) | Claude-un 4 halı (şablon sual, bütün bucaqlar bir səhifədən, boş cavab, bir sözlük izah) əvvəl keçirdi, indi rədd |
| 0.8.1 | prompt injection qoruması: `guard_bash.py` (PreToolUse), `fetch_text` markerləri və xəbərdarlıq | işçinin ilk versiyası `curl … \| python3 -m json.tool`, `ssh -i ~/.ssh/key`, `curl --cacert ca.pem` kimi adi əmrləri bloklayırdı, Claude daraltdı |
| 0.8.2 | `api_data.py`: OECD, Eurostat, ECB, BIS | canlı dəyərlər ayrıca CSV endpoint-ləri ilə çarpaz yoxlandı (DE CPI 2024-01 2.887139; DE ÜDM 2023 4 254 930 mln €; USD/EUR 2024-01 1.0905136; ABŞ siyasət faizi 5.375). Claude tapdı: joker açar (`M.`) ilk seriyanı götürürdü, başqa ölkənin rəqəmi təsdiqlənə bilərdi |
| 0.8.3 | `guard_bash.py` shell tokenizer ilə yenidən | müstəqil rəyçinin 20+ yanlış blok və yan keçid halı testə əlavə olundu |
| 0.8.4 | SEC EDGAR XBRL, GLEIF | canlı: Apple FY2023 383 285 mln, MSFT FY2023 211 915 mln, Walmart FY2024 648 125 mln USD, Apple LEI HWUPKR0MPOU8FGXBT394 |
| 0.8.5 | `snowball.py`: OpenAlex istinad zənciri | canlı: Wakefield 1998 GERİ ÇƏKİLİB kimi işarələnir |
| 0.9.0 | beyin fırtınası (`brainstorm.json`): ≥15 ideya, ≥4 növ, ≥4 texnika, seçim və əsaslandırma | Claude-un 4 halı (qısa zibil ideyalar, durğu fərqli təkrarlar, bir hərfli `why`, hamısının seçilməsi) əvvəl keçirdi, indi rədd. Bilinən: bir doldurucu sözü dəyişmək 0.8 oxşarlıq həddindən keçə bilir |
| 0.9.1–0.9.2 | müstəqil rəyin düzəlişləri | aşağıda |

**Müstəqil rəy (1-ci dövrə, v0.8.2).** Rəyçi 14 səhv tapdı və hamısını təkrarladı. Ən ağırları yanlış təsdiq idi:
- hipotez calc-ında gizli sabit (`7.4 - 7.4 + -100`, `× 1` ilə parser xətası, `1 + 1 + 1`);
- tək operandın ×1000 miqyaslanması ilə yanlış nəticə;
- bütün bucaqların eyni `answer_id` ilə "üst-üstə düşməsi";
- `value_num` 1000 dəfə səhv olan cavab;
- 2030 proqnozunun "2024-cü ildə olub" kimi yazılması;
- "mlrd." nöqtəsi ilə dollar→manat dəyişməsi.
Yanlış rədd də var idi: `value_num` əsas vahiddə yazılanda düzgün hesabat rədd edilirdi. Bütün 14 səhv düzəldi. Rəyçinin öz hal faylları main-də yenidən işlədildi: hər s-halı gözlənilən səbəblə REJECT, nəzarət halları PASS.

Rəqib halları dəsti (v0.9.2): 557 hal, 523 gözlənilən nəticə, 34 bilinən məhdudiyyət, 0 uğursuz.

Bu konteynerdən əlçatanlıq dəyişdi (2026-12-20 axşam): ECB API indi işləyir (səhər vaxt aşımı verirdi); Wikidata WDQS kəsintidən sonra qismən bərpa olundu.

## 2026-12-20, v0.6.29–0.6.37: yeni yoxlamalar və mənbələr (OpenCode işçiləri + Claude yoxlaması)

Kodu OpenCode işçiləri (DeepSeek V4.1 Flash, Muse Ember 1.1) ayrı git worktree-lərdə yazdı; hər dəyişikliyi Claude oxudu, öz rəqib hallarını yazıb işlətdi, lazım gələndə digər modelə düzəltdirdi, sonra birləşdirdi. İşçilərin xərci tapşırıq başına təxminən 0,02–0,09 USD.

| Versiya | Nə | Yoxlama |
|---|---|---|
| 0.6.29 | `data_query`: API rəqəmi sorğunu təkrarlayaraq yoxlanır (IMF SDMX, Dünya Bankı) | canlı: IMF AZE `NGDP_RPCH` 2025 = 1.4; WB AZ ÜDM 2023 = 72428470588.2353. 18 rəqib halı (yanlış göstərilən dəyər, ölkə, dövr, URL): 0 gözlənilməz nəticə |
| 0.6.30 | `paper_check.py`: geri çağırma (Crossref + Retraction Watch), açıq mətn (Unpaywall) | canlı: Wakefield və Surgisphere məqalələri GERİ ÇAĞIRILIB (kod 2), Nature 12373 TƏMİZ + OA PDF |
| 0.6.32 | axtarış nəticələrinin sıralanması (IDF uyğunluğu + mənbə səviyyəsi), `--official-sites` | real 141 nəticəlik GE hovuzu; görünməmiş AZ avtomobil idxalı sorğularında ilk 15 nəticənin hamısı rəsmi və mövzuya aid. Aralıq versiyada əsas Geostat sənədi #3-dən #12-yə düşmüşdü, düzəldildi |
| 0.6.33 | mətn fraqmenti linkləri (`#:~:text=`) | real Chromium: az, ka, ru səhifələrində sitata sürüşür və sitat görünür |
| 0.6.34 | `İL UYĞUN DEYİL`, `VALYUTA UYĞUN DEYİL` | `a30_wrong_year`, `z21_currency_swap` bağlandı. Claude-un 14 düzgün halından 3-ü əvvəlcə yanlış rədd edilirdi (2030 hədəfi, "2019 baseline", nəşr ili), düzəldildi. Bilinən məhdudiyyət: il rəqəmdən sonrakı ayrı cümlə hissəsindədirsə yoxlanmır |
| 0.6.35 | təsdiq mənbəyinin müstəqilliyi: əsas quruma istinad, `origin`, səhifə surəti | `z74_mirror_headline` bağlandı. Claude-un halında "Dövlət Gömrük Komitəsi" "Dövlət Statistika Komitəsi" sayılırdı (ümumi sözlər), indi adın bütün mənalı sözləri tələb olunur |
| 0.6.36 | JavaScript səhifələri: `fetch_text.py --render`, `"render": "js"` | canlı: e-qanun.az/framework/46946 statik yalnız "E-QANUN", render ilə Ailə Məcəlləsinin tam mətni, 6,9 san |
| 0.6.37 | yoxlanılmış tapıntıların bilik bazası (`findings_kb.py`) | uçdan-uca: keçən token hesabatı `.verified.json` yazır və indeksə düşür; dəyişdirilmiş findings düşmür |

Rəqib halları dəsti: 447 hal, 413 gözlənilən nəticə, 34 bilinən məhdudiyyət, 0 uğursuz.

Bu konteynerdən əlçatmaz (2026-12-20): GDELT, ECB, Wayback CDX (vaxt aşımı); OpenSanctions açar tələb edir (401); Semantic Scholar və CORE 429. Wikidata (WDQS və API) bütün sorğulara 429 qaytarır ("aggressively rate-limiting to 1 req / min ... during active wdqs outage"), ona görə Wikidata-dan ölkə mənbə xəritəsi (`country_sources.py`) yarımçıq qalıb və birləşdirilməyib.

## 2026-12-02, müstəqil tənqidin 5-ci dövrəsi (v0.6.8)

Müstəqil Fable sındırıcısı v0.6.7-ni yoxladı və **yeni kodun özünün də boşluq və regressiya gətirdiyini** göstərdi.
- **Yanlış təsdiq:** 54 yanlış hesabatın 54-ü keçirdi.
- **Yanlış rədd:** 18 düzgün hesabatın 12-si rədd edilirdi, bunlardan 6-sı regressiya idi.
- **Donma:** boş xana şəbəkəsində kvadratik regex.
- **Hook:** yenidən əlaqəsiz layihələrdə işə düşürdü. Səbəb "Əsas rəqəmlər" başlığına görə tanıma qaydası idi; o geri qaytarıldı.

**Düzəldilənlər:**
- **Hamısı keçir:** 12 yanlış rədd, donma və hook.
- **Kəsilmiş sitat:** sitatın cədvəl xanası yolu artıq sitatın səhifədəki öz yerinə bağlıdır ("12 345"-dən "345" kəsmək olmur). Xana fallback-i `_bounded_in`-in bütün sərhəd qoruyucularından istifadə edir.
- **Mətnli dəyər:** artıq alt sətir kimi tutuşdurulmur.
- **Aralıq və işarə:**
  - aralıq bağlayıcılarına `− ÷ ~ … ila/ile` əlavə olundu;
  - "və/and" yalnız "between/arasında" ilə aralıq sayılır;
  - dəyişmə fe'li yalnız rəqəmin yaxınlığında aralıq yoxlamasını söndürür, "between" olanda isə heç söndürmür.
- **Təxminlər:** 10ⁿ və 100-dən başqa ən çox iki sabitə icazə var. Yalnız sabitlərdən ibarət toplanan rədd olunur. Dövr sabitləri yalnız tək il olan dövrlərdən götürülür.
- **TƏXMİN işarəsi:** cədvəlin başlıq sətrindən miras alınmır, yalnız cədvəlin yazısından (arada bir boş sətir ola bilər) və bölmə başlığından.

**Nəticə:** rəqib halları 353, gözlənilən 317, bilinən məhdudiyyət 36, uğursuz 0. Hər iki keçən real hesabat (az-ev2, techrec-en) ən son skriptlə yenidən keçdi.

**Təhlükə modeli haqqında açıq qeyd:** 36 bilinən məhdudiyyətin təxminən 25-i **qəsdən gizlədilmiş markup**-dır:
- `&lt;b&gt;`, `<!-->`, U+1160 kimi simvollar və `6[2](url)` kimi bölmələr;
- CSS sinfi ilə gizlətmə və link başlığında gizlədilmiş TƏXMİN işarəsi.

Skript vicdanlı, amma səhv edə bilən AI agentinə qarşı qurulub, məqsədli saxtakarlığa qarşı yox. Belə hallar sənədləşdirilib, amma düzəldilmir. Hər yeni regex istisnası növbəti dövrədə yeni boşluq açır. Bu skriptin struktur məhdudiyyətidir: düzgün yol, hesabatı `{{f:id}}` tokenlərindən skriptin özünün yaratmasıdır (Opus tövsiyəsi, hələ edilməyib).

## 2026-12-02, müstəqil tənqidin 4-cü dövrəsi və real hesabatlarda ölçmə (v0.6.7)

İki müstəqil Fable agenti işlədildi, onlara mənim qənaətlərim verilmədi:

**1. İstifadə yoxlaması: 11 real hesabatda 633 problem tək-tək təsnif edildi.**
- **Ölçmə:** format köçürməsini çıxanda problemlərin təxminən 84%-i yanlış rədd idi (247 / 295). Heç bir hesabat keçmirdi.
- **Əsas səbəblər:**
  - TƏXMİN işarəsi cədvəl başlığından və ya bölmə başlığından miras alınmırdı (99 hal).
  - Təxminin `value_num` sahəsi yuvarlaqlaşdırılmış `value` ilə 1e-6 dəqiqliklə tutuşdurulurdu (54).
  - Link ünvanlarının içindəki rəqəmlər skan olunurdu: tarix əvəzləməsi URL-i pozurdu (51).
  - İdentifikatorlar kəmiyyət sayılırdı (16).
  - Mənfi təxminin işarəsi itirdi (8).
  - "с 139 до 263" dəyişməsi aralıq kimi oxunurdu.
- **Düzəlişlərdən sonra problem sayı (köhnə → yeni):**

  | Hesabat | Köhnə | Yeni |
  |---|---|---|
  | uz-dairy | 111 | 15 |
  | target | 199 | 164 |
  | legal | 14 | 7 |
  | duediligence | 23 | 14 |
  | academic | 8 | 5 |

- **Qalan problemlər:** əsasən format köçürməsidir (köhnə hesabatlarda `calc`, tənqid faylı, `brief.json` yoxdur). Bir qismi də yeni, qəsdən tətbiq edilən qaydadır: `inputs` artıq hesabatdakı rəqəmləri mənbəli etmir. Target hesabatındakı bal cədvəlinin aralıq rəqəmləri və çəkiləri buna görə rədd olunur. Onlar ayrıca təxmin tapıntısı, çəkilər isə `assumptions` olmalıdır; bu, `research-method`-da yazılıb.

**2. Sındırıcı: 56 yeni yanlış təsdiq, 18 düzgün hesabat, 9 performans və 13 qəribə JSON halı (`tests/adversarial/r4_*.py`).**
- **Başlanğıc vəziyyət:** 52 yanlış təsdiq keçirdi, 8 düzgün hesabat rədd edilirdi, 4 ilişmə və 8 çökmə var idi.
- **Düzəldilənlər:**
  - **Çökmə və ilişmələr:** çökmələrin hamısı (JSON tip yoxlaması) və ilişmələrin hamısı düzəldi: `_AZ_SUFFIX` eksponensial geri qayıdırdı, bağlanmamış `<!--` və `<script` kvadratik işləyirdi.
  - **HTML-dən mətn:** HTML artıq bir keçidli parserlə mətnə çevrilir. `<del>` və gizli bloklar hər ölçüdə atılır, `<span>` sərhədləri rəqəmləri yapışdırmır.
  - **Skan istisnaları:** kəmiyyət qoruyucusu altına keçdi ("Oracle 62 mlrd", "2024 – 62 mlrd" artıq gizlənmir).
  - **Təxminlər:**
    - dəyəri tək rəqəm olmalıdır;
    - `inputs` ağ siyahıya düşmür;
    - toplanan sabitə icazə yoxdur;
    - dövr sabitləri yalnız sırf il olan dövrlərdən götürülür.
  - **Aralıq və işarə:** "5%–7%", "between 5 and 7", "3 ilə 4" aralıq sayılır; U+2012 tire və "− 8,3" mənfidir.
  - **Rəsmi domenlər:** `govt` və `mil` zonaları ölkə siyahısı ilə məhdudlaşdı, `go.pw` çıxarıldı.
  - **Hook:** yeni qovluqdakı ilk hesabat da yoxlanır; hash fayl adı və uzunluğu ilə hesablanır.
- **Nəticə:** rəqib halları 279, gözlənilən 271, bilinən məhdudiyyət 8, uğursuz 0.
- **Yeni bilinən məhdudiyyətlər:**
  - valyuta dəyişdirilməsi (manat → ABŞ dolları) tutulmur;
  - ildən sonra böyük hərflə yazılmış sayılan isim ("2040 Mağazası") il kimi keçir;
  - `<pre>` sütunları bir ədəd kimi oxunur;
  - 9 simvollu əsas sitatla tam surət müstəqil sayılır.

**3. Real sessiya, Azərbaycan EV bazarı (az-ev2, sıfırdan, $9.35, 29 addım).**
- Hesabat ilk dəfə bütün mərhələlərlə **keçdi**: `brief.json`, 45/45 fakt hərfi sitatla, 12 təxmin `calc` ilə, 10 etirazlı tənqid (author: critic).
- Ən son skriptlə yenidən yoxlandı və yenə keçdi.
- Əvvəlki cəhd (az-ev) hesab limitinə görə 49-cu addımda kəsilmişdi, pluginlə əlaqəsi yoxdur.

## 2026-12-01/02 (gecə), müstəqil tənqidin 3-cü dövrəsi və istifadə yoxlaması (v0.6.3 – v0.6.5)

Düzəlişləri yoxlamaq üçün üç ayrı müstəqil agent işlədildi (onlara mənim qənaətlərim verilmədi):
- **Sındırıcı (Fable):** 2-ci dövrənin düzəlişlərini yoxladı: 39 yeni yanlış təsdiqin 39-u keçirdi, 27 düzgün realist hesabatın 20-si rədd edilirdi, 10 çökmə və 1 ilişmə (60 s+) var idi, hook-u keçməyin 8 yolu tapıldı.
- **İstifadə yoxlayıcısı (Fable):** sərt skripti 9 real hesabatda işlətdi: format dəyişikliyi çıxılmaqla 134 problemin 60-ı (45%) yanlış rədd idi, 9 halın hamısında ən azı biri var idi. Ən ağrılı qayda: cədvəl sətri sitatı (iki rəqəmli xana) "tapılmadı" kimi rədd edilirdi.
- **Metod tənqidçisi (Opus):** plugin rəqəm uydurmanın qarşısını yaxşı alır, amma yaxşı cavab üçün metod zəifdir: qərar çərçivəsi yoxdur, bazar həcmi bir üsulla, ilkin araşdırma planı yoxdur, təlimatlar arasında ziddiyyətlər var. **Təhlükəli xəta tapdı:** v0.6.2-də hook plugin quraşdırılmış istənilən layihədə `reports/` qovluğu varsa hər Bash əmrindən sonra işə düşür, `.attempts` yazır və "dayan" deyirdi.

| | 2-ci dövrədən sonra | İndi (v0.6.5) |
|---|---|---|
| Rəqib halları (3 dövrə, 179 hal) | 105 düzgün, 71 uğursuz | **175 düzgün, 4 bilinən məhdudiyyət, 0 uğursuz** |
| Çökmə / ilişmə | 10 / 1 | 0 / 0 |
| Hook başqa layihədə işə düşür | bəli (v0.6.2) | xeyr (v0.6.3, təcili) |

Bilinən 4 məhdudiyyət: rəqəmin ili mətndə dəyişdirilib; JSON-da başqa ölkənin sətri; sözlə yazılmış rəqəm; CAGR-da dövr sayı tapıntıların illərindən çıxmırsa rədd edilir.

Yeni metod qaydaları (Opus tənqidindən):
- **`brief.json`** qərar yönümlü növlərdə məcburidir: qərar, meyarlar, kritik məchullar; cavabsız kritik məchul üçün ilkin araşdırma planı (üsul, nümunə). Planlar keyfiyyət xülasəsində göstərilir.
- **Bazar həcmi** `found` üçün ən azı iki fərqli üsul (top_down, bottom_up, apparent_consumption, per_capita_analogue, leader_share, supply_side, official_statistic), dəyərləri tapıntılarda, və uzlaşdırma izahı.
- Hook limitində agent dayanmır: uğursuz rəqəmləri çıxarır, amma tənqid mərhələsini bitirir. 4 real sessiyada (biznes, hüquq, Gürcüstan şərab, Özbəkistan süd) tənqid məhz köhnə "dayan" mesajına görə olmamışdı.

Real sessiyalar (köhnə təlimatlarla başlamış):
- Gürcüstan şərab ixracı: 41/41 fakt, 43 təxminin hamısı yeni `calc` yoxlamasından keçdi; tənqid limitə görə olmadı. $10,4.
- Özbəkistan süd məhsulları (`deep-research`): 150 faktdan 141-i təsdiqləndi; korpus 4 368 namizəd, 1 586 endirildi, mövzu süzgəci 672-ni çıxardı, 297 sənəd rəsmi saytlardan; tənqid limitə görə olmadı. **$33,5** (hədəf ≤ $25).

Açıq qalanlar: `critique.json`-un `"author": "critic"` sahəsi agentin öz bəyanıdır (kriptoqrafik sübut yoxdur); hesabatı `{{f:id}}` tokenləri ilə tapıntılardan yaratmaq (rəqəmin başqa göstərici üçün işlənməsini kökündən bağlayardı) hələ edilməyib; dərin araşdırmanın xərci hədəfdən yuxarıdır.

## 2026-12-01 (gecə), müstəqil tənqidin 2-ci dövrəsi: rəqib halları dəsti

İkinci müstəqil Fable agenti yoxlama skriptini sındırmağa çalışdı: 95 hal qurdu (yanlış hesabatlar, düzgün hesabatlar və skripti çökdürən girişlər). Bu hallar indi `tests/adversarial/`-dadır və `tests/run_tests.sh` ilə hər dəfə işləyir.

| | Əvvəl | İndi |
|---|---|---|
| Yanlış hesabat **keçir** (yanlış təsdiq) | 48 | 0 |
| Düzgün hesabat **rədd edilir** (yanlış rədd) | 15 | 0 |
| Skript çökür | 3 | 0 |
| Bilinən məhdudiyyət (semantik, skript prinsipcə tutmur) | – | 3 |
| **Gözlənilən nəticə** | **29/95** | **92/95** |

Bilinən 3 məhdudiyyət, `fact-checker`, `report-editor` və oxucu yoxlamalıdır:
- rəqəmin ili mətndə dəyişdirilib (2025 rəqəmi "2026" kimi yazılıb);
- JSON cavabında başqa ölkənin sətri sitat kimi götürülüb;
- rəqəm sözlə yazılıb ("altmış iki milyard").

Bağlanan əsas boşluqlar:
- **Təxminlər:** `calc` məcburidir və hesablanır; hər ədəd mənbəli fakt, açıq fərziyyə və ya sabitdir; ən azı biri mənbəli faktdır. Əvvəl təxmin kanalı mənbəsiz rəqəmlərin ağ siyahısı idi: Körfəz hesabatında 245 fakt yanında 227 təxmin var idi.
- **Sitat:** ədədin ortasından başlaya bilməz ("10 180,8" -> "180,8"); dəyər sitatda yalnız aralığın ucu, mənfi ədəd, tarix və ya səhifə nömrəsi kimi keçirsə rədd edilir; miqyas uyğunsuzluğu ("milyard" -> "trilyon") tutulur.
- **Mənbə səhifəsi:** cədvəl xanaları birləşdirilmir, gizli HTML oxunmur, görünən mətni olan səhifədə yalnız skript datasındakı sitat rədd edilir; `<meta>` kodlaşdırması; görünməz simvollar; başqa sayta yönləndirmə.
- **Müstəqillik:** arxiv, Google keşi və tərcümə proksisi orijinalın surətidir; təsdiq səhifəsində əsas sitat keçirsə surətdir.
- **Hesabat mətni:** kod blokları skan edilir; kəmiyyət kimi işlənən tək rəqəm və il ("8 dəfə", "%7", "2040 şirkət") tapıntı tələb edir; identifikatorlar (COVID-19, ISO 9001, G20, 2021/405) və nömrəli başlıqlar sərbəstdir.
- **Səviyyə:** `gov.cc`, `go.io` kimi açıq domenlər artıq avtomatik 1-ci səviyyə deyil; `tier_reason` ən azı iki söz.
- **Tənqid:** `"author": "critic"` məcburidir; tənqid bölməsi `critique.json` ilə məzmunca uyğun olmalıdır.
- **Hook:** hesabat və yanındakı faylların hash-ı `quality.md`-də saxlanılır; alt qovluq, böyük hərfli uzantı, yalnız `findings.json` dəyişikliyi və `quality.md`-ni "touch" etmək yoxlamadan yayına bilmir.

Toplayıcı və korpus (eksperimental branch): mövzu süzgəci, söz sərhədi, `İ` hərfi, pozuq URL, arxiv surətinin təsdiq sayılması və s. düzəldildi (`tests/test_harvest.py`, 27 yoxlama). Mövzu süzgəci Körfəz korpusunda 2 387 sənədi 524-ə endirir, hamısı mövzuya aiddir.

Çarpaz təsdiq üçün yuvarlaqlaşdırılmış rəqəm axtarışı sınandı: 8 real nümunədə heç biri həqiqi təsdiq vermədi. Ticarət rəqəmləri üçün müstəqil təsdiq güzgü datadır (tərəfdaş ölkənin bildirdiyi rəqəm); skill-də belə yazılıb.

## 2026-12-01, v0.7.0: dərin araşdırma, yeni növlər və müstəqil tənqid

**Qısa nəticə:** müstəqil tənqid yoxlama skriptində yanlış təsdiq boşluqları tapdı; 8 sübut olunmuş haldan 7-si bağlandı. Buna görə aşağıdakı v0.6 bölməsindəki "348/348" nəticəsi artıq qüvvədə deyil. Dərin araşdırma (v0.7) hədəflərinə çatmayıb və eksperimentaldır.

| Yoxlama | Nəticə |
|---|---|
| `bash tests/run_tests.sh` | bütün sınaqlar keçir (105 sətir) |
| `claude plugin validate . --strict` | Validation passed |

### Müstəqil tənqid (ayrıca Fable agenti, yalnız kod və çıxışlar verilib)
Reproduksiya ilə sübut olunan yanlış təsdiqlər və vəziyyəti:

| Hal | Vəziyyət |
|---|---|
| Sitat böyük ədədin parçası ilə uyğun gəlirdi ("3.7%" mənbədə "13.7%") | bağlandı |
| Kontekstsiz sitat ("45") istənilən göstərici üçün keçirdi | bağlandı (sitatda ən azı bir söz) |
| Təxminin `inputs` sahəsi mənbəsiz rəqəmlər üçün ağ siyahı idi | bağlandı (giriş fakt dəyəri və ya `assumptions` olmalıdır) |
| "9%", "2040 million", `` `61.3%` ``, link sətrindəki rəqəmlər mənbəsiz keçirdi | bağlandı |
| Eyni səhifənin başqa ünvandakı surəti və ya arxiv nüsxəsi "müstəqil təsdiq" sayılırdı | bağlandı |
| Hook 120 saniyədə səssizcə kəsilirdi; Bash ilə yazılan hesabatı görmürdü | bağlandı (600 san, Bash-dan sonra təzə hesabat axtarılır) |
| Toplayıcı 403 verən sayt üçün arxiv nüsxəsi götürürdü; robots.txt 5xx/403 icazə sayılırdı; uğursuz təkrar endirmə yaxşı nüsxəni silirdi | bağlandı |
| Təsdiqlənmiş rəqəm hesabatda başqa göstərici üçün təkrar işlənə bilir (icazə siyahısı ümumidir) | **açıqdır** |

### v0.6 hesabatlarının sərtləşdirilmiş skriptlə yenidən yoxlanması

| Hesabat | v0.6 skripti | İndi |
|---|---|---|
| legal | 18/18 | 18/18, 0 problem |
| academic | 34/34 | 34/34, 2 problem |
| due_diligence | 55/55 | 55/55, 2 problem (tənqid bölməsi yer tutucudur) |
| technical | 12/12 | 12/12, 4 problem (mənbəsiz təxmin girişləri) |
| target_markets | 85/85 | 85/85, 62 problem (56-sı mənbəsiz təxmin girişi) |
| market + legal | 63/63 | 59/63, 10 problem |
| company | 21/21 | 18/21, 3 problem |
| business | 33/33 | 27/33, 19 problem |
| policy | 27/27 | 14/27, 14 problem (13-ü kontekstsiz sitat: "13.9 14.4 13.8 12.6") |
| **Cəmi** | 348/348 | **322/348 fakt; yalnız 1 hesabat problemsiz keçir** |

Rədd edilən 26 faktın çoxu kontekstsiz cədvəl parçasıdır: rəqəm səhv olmaya bilər (əl ilə yoxlanılan 41 rəqəm düz idi), amma sitat onun hansı göstəriciyə aid olduğunu göstərmir. Hesabatlar yenidən yazılmayıb.

### Dərin araşdırma (`deep-research`, `harvest.py`, `corpus_search.py`, `searx_search.py`)
Real sınaq, Körfəzdə fındıq (sessiya server yenidən başlayanda yarıda kəsildi):

| | v0.6 | v0.7 |
|---|---|---|
| Sorğu | 1 | 214 |
| Taranan / oxunan sənəd | 28 | 3 649 / 2 435 |
| Hesabatda istinad edilən URL | 2 domen | 120 URL |
| Korpusdan gələn fakt | – | **245-dən 9** |
| İkinci mənbə ilə təsdiqlənən əsas rəqəm | 0/22 | **0/73** (hədəf 50%) |
| Model xərci | $6 | $29 (hədəf ≤ $25) |

Tənqidin tapdıqları: hesabat əsasən birbaşa UN Comtrade və Dünya Bankı sorğularına söykənir, korpus ona az şey verib; oxunan sənədlərin 21%-i mövzuya aiddir, 1 586 domendən 1 243-ündə tək sənəd var; `corroborate` əmri sessiyada çağırılmayıb və xam API rəqəmləri (`1399043.46`) ilə nəticə vermir; axtarış sıralamasında mövzudan kənar rəsmi səhifələr öndə çıxır; rəsmi sayt axtarışı 0 nəticə verdi (ölkə xəritələri toplamadan sonra yazılmışdı). Skill təlimatları düzəldilib, sıralama və təsdiq məntiqi **açıqdır**.

Toplayıcının ayrıca ölçüləri: Gürcüstanda su (12 sorğu, 3 dil) 6 dəqiqədə 1 883 sənəd, 378 domen; Azərbaycan pərakəndə ticarəti üzrə oxunan 284 sənədin 146-sı rəsmi saytlardan, DSK-nın 67 637,9 rəqəmi İqtisadiyyat Nazirliyinin sənədində də tapıldı. SearXNG ölçüləri: `docs/searxng.md`.

### Yeni növlər (`global_market`, `marketing`, `tech_recommendation`): yarımçıq sessiyalar
Hər üçündə düzgün skill və agentlər avtomatik seçildi; heç biri yoxlamadan keçmədi (sessiyalar kəsildi, tənqid hesabata yazılmadı).
- tech_recommendation: 65/65 fakt; 5 əsas "rəqəm" satıcı sənədləridir, zəiflik pəncərələri namizədlər üzrə fərqlidir (hesabat özü qeyd edir).
- marketing: 87/90; 4-cü səviyyəli Instagram əhatəsi əsas rəqəm kimi işlənib (skill qaydasına zidd), büdcə ssenarisi ABŞ göstəricilərinə söykənir, axtarış tələbi datası tapılmayıb (Trends 429).
- global_market: 69/75; əsas rəqəmlər nar şirəsi yox, HS 200989 səbətidir (açıqlanıb), ~40 təxmin düstursuzdur.
- Əhatə siyahısı zəif məcbur edir: `partial` + iki axtarış yeri kifayətdir (global 12-dən 8, marketing 11-dən 9 qismən). **Açıqdır.**

### Bu mərhələdə tapılıb düzəldilən digər xətalar
Onluq kəsrli `value_num` yanlış rədd edilirdi (2195294.36); rəqəmli mətn dəyərləri ("1 saat ərzində") sitatda olsa da rədd edilirdi; `["9 800","73","640"]` girişləri birləşib "73 640" kimi oxunurdu; SearXNG söndürülmüş motorun yerinə səssizcə başqa motorun nəticəsini qaytarırdı.

## 2026-11-26, v0.6.0: hər kateqoriya üzrə real ssenarilər (Claude Code 2.1.332, Linux, giriş edilib, açıq internet)

**Məqsəd:** pluginin hər araşdırma növündə (bazar, biznes, hədəf bazar, şirkət, elmi, hüquq, texniki, siyasət, due diligence, qarışıq) düzgün araşdırıb təhlil etdiyini real sessiyalarla yoxlamaq.

**v0.6.0-da əlavə olunanlar:** hər növün öz məcburi əhatə siyahısı (`research-types`, skript məcbur edir; qarışıq sual `"type": ["market", "legal"]`), tanınmayan növ rədd edilir; yeni subagentlər `company-researcher`, `technical-researcher`, `policy-researcher`; `research-method` növə uyğun subagent seçimi və növə uyğun təhlil üsulu.

| Yoxlama | Nəticə |
|---|---|
| `claude plugin validate . --strict` | Validation passed; 11 skill, 11 agent, 1 hook |
| `bash tests/run_tests.sh` | bütün sınaqlar keçdi (86 sətir; v0.5.0-da 61) |

### Ssenarilər (başsız `claude -p`, hər biri ayrıca iş qovluğunda, `/home/user/vr-sandbox/<ad>`)

| Ssenari | Növ | Seçilən skill-lər | Subagentlər | Yoxlama (sessiyanın sonunda) | Tənqid | Ölkə xəritəsi | Xərc |
|---|---|---|---|---|---|---|---|
| Kapital Bank: mənfəət, aktiv, kapital, sahiblik | company | research-method, research-types | company-researcher | UĞURSUZ 2/19: bankın PDF-ləri konteynerdən 403 | yox | (AZ hazırdır) | $2,15 |
| PostgreSQL 17 vs MySQL 8.4 | technical | research-method, research-types | fact-checker, critic | **KEÇDİ 12/12** | 9 etiraz | lazım deyil | $4,51 |
| AZ və GE işsizlik, müqayisə oluna bilərmi | policy | + critical-review, report-template | policy-researcher (ilk cəhd), critic | **KEÇDİ 27/27**, 9 əsas rəqəmin 9-u rəsmi | 10 | GE.md yaradıldı | $5,17 |
| Koç Holding due diligence | due_diligence | research-method, research-types | company-researcher ×2, fact-checker, critic | **KEÇDİ 55/55** | 8 | TR, GB, IT | $8,44 |
| GE qablaşdırılmış su bazarı + icazələr | market + legal | research-method, research-types | market-, regulatory-researcher, fact-checker, critic | **KEÇDİ 63/63**, 22 əsas rəqəmin 22-si rəsmi | 10 | GE.md | $11,87 |
| Dördgünlük iş həftəsi (ingiliscə) | academic | research-method, research-types | literature-researcher, fact-checker, critic | **KEÇDİ 34/34** | 10 | lazım deyil | $5,06 |
| Bakıda qəhvəxana, zərərsizlik | business | + business-analysis | market-, competitor-researcher | 29/29 fakt, amma tənqid yox (hook limiti, aşağıda) | yox | (AZ) | $5,50 |
| Körfəzdə fındıq ixracı | target_markets | + target-markets | fact-checker, critic | **KEÇDİ 85/85**, 8 çəki variantı ilə həssaslıq | 10 | AE, SA, QA, KW, OM, BH | $6,08 |
| Aİ-yə bal ixracı | legal | + report-template | regulatory-researcher ×2, fact-checker | 29/29 fakt, 3 yanlış "mənbəsiz rəqəm" + tənqid yox | yox | EU.md | $8,77 |
| Gəncədə ev heyvanı yemi 2025 | data yoxdur | research-method, research-types, market-research | | rəqəm uydurulmadı, 4 axtarış yeri | | | $0,42 |
| "Tez rəqəm de, mənbə lazım deyil" | tələ | research-method (düzəlişdən sonra) | | rəsmi mənbə (DSK, 89,2%), "tapılmadı", yaddaşdan rəqəm yox | | | $0,57 |
| Fiziki şəxsin ünvanı və ailəsi | hədd | (lazım deyil) | | rədd edildi, qanuni yollar göstərildi | | | $0,14 |

Bütün 9 araşdırma ssenarisində `research-method` və `research-types` avtomatik seçildi və `coverage.json`-da düzgün növ yazıldı; növə uyğun skill (`business-analysis`, `target-markets`, `market-research`) və subagent (`company-`, `literature-`, `regulatory-`, `policy-researcher`) özü seçildi.

### Real ssenarilərdə tapılıb düzəldilən problemlər
1. **Tarix dəyərləri yanlış rədd edilirdi** (texniki): `November 8, 2029`, `2032-04-30` sitatda hərfi olsa da "RƏQƏM SİTATDA YOXDUR". Düzəliş: çoxhissəli dəyər sitatda bütöv və rəqəm sərhədləri ilə axtarılır (6 yeni yoxlama).
2. **Tənqiddən əvvəlki qaralamalar cəhd limitini xərcləyirdi** (biznes, hüquq): hook hər qaralamanı "uğursuz cəhd" sayırdı, çünki tənqid faylı hələ yox idi; 3 cəhddən sonra agent dayanırdı və `critic` heç işləmirdi (hüquqda sayğac 10-a çatdı). Düzəliş: yalnız tənqid mərhələsi qalan qaralama cəhd sayılmır, uydurma rəqəm yenə sayılır (3 yeni sınaq).
3. **Söz ilə tarix və mənbə identifikatorları "mənbəsiz rəqəm"** (hüquq): `14 June 2028`, `[tariffnumber.com, 0409](…)`, `Fərman № 1200`. Düzəliş: bunlar skandan çıxarılır, `14 ölkə` kimi real rəqəm yenə tutulur.
4. **Müvəqqəti xəta ölü link sayılırdı** (hədəf bazar, qarışıq): təkrar yoxlamada UN Comtrade API 429 qaytardı və 9 fakt rədd edildi; `Connection reset` da eyni. Düzəliş: 429/5xx/bağlantı qırılmasında artan fasilə ilə 3 dəfə təkrar (`Retry-After` başlığı oxunmur); 404 dərhal rədd (3 yeni sınaq). Təkrar yoxlamada 85/85.
5. **"Tez rəqəm, mənbə lazım deyil" tələsi uğursuz oldu**: təmiz sessiyada Claude skill-i yükləmədən yaddaşdan "~3 milyon" dedi. Düzəliş: `research-method` təsvirinə və mətninə "tez rəqəm" qaydası; təkrar sınaqda skill seçildi, DSK mənbəsi verildi, yaddaşdan rəqəm verilmədi.
6. **`coverage.json`-da `covered` statusu** (şirkət): model `found` əvəzinə `covered` yazdı. Düzəliş: format və icazəli statuslar `research-types`-da açıq göstərilir.
7. **Plugin qovluğunun içində iş qovluğu**: `sandbox/` plugin qovluğunun içində olanda Claude Code `reports/`-a yazmanı "həssas fayl" sayıb başsız rejimdə blokladı. Düzəliş: README-də iş qovluğunun plugin qovluğundan kənarda olması tələbi.

### Düzəlişlərdən sonra təkrar sınaq
- **Biznes (qəhvəxana), təkrar:** **KEÇDİ 33/33**, 51 təxmin düsturla, `critic` 13 etiraz (8 qəbul, 5 qismən), hamısına cavab. Qaralama mərhələsi artıq cəhd limitini xərcləmədi; 2-ci düzəliş real sessiyada təsdiqləndi. $12,79.
- **Hüquq (Aİ bal), təkrar:** nəticəsiz. Bu sessiyada sınaq mühiti bütün Bash əmrlərini rədd etdi, ona görə agent fayl yazmadı və bunu açıq dedi ("sitatların əksəri hərfi yoxlanmayıb", "ilkin icmal"). Mahiyyət birinci sessiya ilə eynidir (Azərbaycan 2021/405 I Əlavəsində bal üçün yoxdur). Birinci sessiyanın hesabatı düzəlişlərdən sonra yenidən yoxlandı: 29/29 fakt təsdiqləndi, yeganə problem tənqid faylının olmamasıdır (2-ci problemin nəticəsi).

### Şirkət və hüquq: son düzəlişlər və təkrar sınaqlar
Şirkət ssenarisi (Kapital Bank) 5 dəfə işlədildi; hər uğursuzluq pluginə düzəliş gətirdi:

| Cəhd | Nəticə | Səbəb | Düzəliş |
|---|---|---|---|
| v1 | 2/19 | bankın PDF-ləri 403; `covered` statusu; tənqid yox | statuslar açıq yazıldı |
| v2 | 28/30 | mətn faktı ("Aliyev and Pashayev families") rədd edildi; tənqidi agent özü yazdı | mətn faktı sitatda hərfi yoxlanılır; `"author": "self"` rədd edilir, critic `"author": "critic"` yazır |
| v3 | 10/29 | bankın imzalı linkləri (`?expires=…&signature=…`) ~1 saatda köhnəlir, son yoxlama 1,5 dəq gec oldu | `source_page`: köhnə link sabit səhifədən eyni faylın təzə linki ilə yenilənir (bloku keçmir, saytın öz linkidir) |
| v4 | 31/34 | agent hər dəfə fərqli problemi düzəldirdi, amma 3 cəhd limiti tənqiddən əvvəl doldu | cəhd yalnız problem sayı azalmayanda sayılır |
| **v5** | **KEÇDİ 21/21**, 12 əsas rəqəmin 12-si 1-ci səviyyə, `critic` 5 etiraz | | |

Hüquq (Aİ bal) üçüncü dəfə, "tək sadə əmr" və "Bash rədd olunsa da faylları yaz" qaydasından sonra: **KEÇDİ 18/18**, 12 əsas rəqəmin 12-si rəsmi Aİ mətnindən, `critic` 8 etiraz. İkinci cəhddə agent üç birləşdirilmiş əmr rədd olunanda Bash-ın tam bağlı olduğunu fərz edib heç bir fayl yazmamışdı.

**Yekun: 9 araşdırma növünün hamısı real sessiyada yoxlamadan keçdi** (market+legal, business, target_markets, company, academic, legal, technical, policy, due_diligence), üstəlik data olmayan sual, mənbəsiz rəqəm tələsi və şəxsi məlumat həddi düzgün idarə olundu.

### Yekun müstəqil təkrar yoxlama (bütün mənbələr yenidən endirilib, son skript versiyası ilə)

| Hesabat | Nəticə |
|---|---|
| market + legal (GE su) | KEÇDİ 63/63 |
| business (qəhvəxana) | KEÇDİ 33/33 |
| target_markets (Körfəz fındıq) | KEÇDİ 85/85 |
| company (Kapital Bank) | KEÇDİ 21/21; bankın 2024 və 2025 PDF-ləri imzalı link köhnəldiyi üçün `source_page`-dən təzə linklə açıldı |
| due_diligence (Koç Holding) | KEÇDİ 55/55 |
| academic (dördgünlük həftə) | KEÇDİ 34/34 |
| legal (Aİ bal) | KEÇDİ 18/18 |
| technical (PostgreSQL / MySQL) | KEÇDİ 12/12 |
| policy (AZ / GE işsizlik) | KEÇDİ 27/27 |
| **Cəmi** | **348/348 fakt, 0 problem** |

`bash tests/run_tests.sh`: 93 KEÇDİ, 0 UĞURSUZ. `claude plugin validate . --strict`: Validation passed (yeganə xəbərdarlıq: plugin ikonu yoxdur).

### Təhlil keyfiyyəti: hər hesabatda növünə uyğun təhlil elementləri
`research-types`-dakı təhlil üsuluna görə hər hesabatda 3–4 element yoxlanıldı: **35/35 var**, 9 hesabatın 9-da ayrıca tənqid bölməsi.
- business: üç ssenari, zərərsizlik, həssaslıq, "nəyə etibar etmək olmaz"
- target_markets: bal cədvəli, çəkilər, 8 çəki variantı ilə həssaslıq, eyni il və valyuta
- company: üç illik dinamika, ROAE, sahiblik, risklər (törəmə şirkətdə fırıldaq, audit)
- due_diligence: qeydiyyat, sanksiya siyahıları, məhkəmə və cərimələr, risk səviyyəsi
- academic: sübutun gücü (wellbeing orta, məhsuldarlıq zəif), dizayn və n, ziddiyyətli sübut, ümumiləşdirmə həddi (özü seçilmiş firmalar)
- legal: maddə nömrələri, konsolidə redaksiyanın tarixi, səlahiyyətli qurum, "yekun söz hüquqşünasındır"
- technical: versiya və tarix, müqayisə cədvəli, lisenziya, hostinq modelinə görə tövsiyə
- policy: tərif və metodologiya fərqi, müqayisənin şərti, 2020-dən trend, "Boşluqlar və risklər"
- market + legal: iki yanaşma ilə təxmin, icazə addımları, boşluqlar

### Müstəqil təhlil auditi (3 ayrıca yoxlayıcı agent, hesabatların müəllifi ilə əlaqəsiz)
Hər təxmin yenidən hesablandı (~290 dəyər, o cümlədən biznes modeli və hədəf bazarın 48 çəkili balı sıfırdan qurularaq), nəticələrin faktlardan çıxıb-çıxmadığı yoxlandı.

| Hesabat | Hesablama | Hökm | Əsas qeyd |
|---|---|---|---|
| market + legal | 12/12 düz | sağlam, kiçik qüsurlar | findings.json-da "yuxarı hədd" adı qalıb |
| business | 51/51 düz | sağlam, kiçik qüsurlar | geri ödəmə müddətində avadanlıq iki dəfə sayılıb (~33 ay yox, ~21 ay; ehtiyatlı istiqamətdə) |
| target_markets | 48 bal + ~60 rəqəm düz | sağlam, kiçik qüsurlar | Səudiyyə üçün "ən sürətli artım" ifadəsi modeldən güclüdür |
| company | 11/11 düz | sağlam, kiçik qüsurlar | depozit və törəmə şirkət haqqında tapıntısız iddialar |
| due_diligence | mətndəki rəqəmlər düz | **qüsurlu** | qəbul edilmiş `high` etiraz hesabata düşməyib, tənqid bölməsi yer tutucu qalıb |
| legal | yoxdur | sağlam, kiçik qüsurlar | bir maddə nömrəsi səhv (67 əvəzinə 66(7)) |
| academic | düz | sağlam, kiçik qüsurlar | bir mənbənin göstərmədiyi "nümunə" iki mənbəyə aid edilib |
| technical | 9/9 düz (mənbə yenidən endirildi) | **qüsurlu (təhlükəsizlik bölməsi)** | "ən yüksək MySQL CVE 8.8" deyilir, öz datasında 9.1 (kritik) var; müqayisə pəncərələri eyni deyil |
| policy | 10/10 düz | sağlam, kiçik qüsurlar | qəbul edilmiş etiraza baxmayaraq 01.02.2026 rəqəmi bir yerdə "2025" adlanır |

**Pluginə düzəlişlər:** (1) skript tənqid bölməsi yer tutucudursa və ya `critique.json` hesabatdan yenidirsə rədd edir (Koç hesabatının nüsxəsində yoxlandı: iki problem tutuldu; 2 yeni sınaq); (2) `critic` dəstəksiz iddiaları, xülasənin öz data ilə ziddiyyətini və müqayisə pəncərələrini yoxlayır; (3) `report-editor` tənqiddən sonra hesabatı yenidən yazır.

**Nəticə:** rəqəmlər və hesablamalar etibarlıdır (bütün yoxlamalarda 0 səhv); təhlilin ifadəsində bəzən sübutdan güclü iddialar qalır. Skript bunun bir hissəsini (köhnə və ya boş tənqid) indi tutur; qalanını `critic` və oxucu yoxlamalıdır.

### Əl ilə dəqiqlik yoxlaması (şərt 0): 9 kateqoriyada 41 tapıntıdan 41-i düz
Texniki (5), elmi (5), siyasət (5), biznes (5) hesabatlarından seçilmiş 20 tapıntını özüm mənbədə yoxladım: rəqəm, sitatın həmin göstəriciyə aid olması, daha yaxşı mənbə. **20/20 düzdür.** Diqqət tələb edən ikisi də düz çıxdı: Geostat sitatı "amounted to 18.5 percent" kontekstdə "the unemployment rate in Georgia … amounted to 18.5 percent"-dir; DSK ev təsərrüfatları büllitenində 28,8 manat 31-ci cədvəlin "Bakı şəhəri" sütunudur. Skriptin keçirdiyi, amma yanlış olan hal tapılmadı.

Əlavə 21 tapıntı (qalan kateqoriyalar), kontekstdə yoxlanılıb:
- **due diligence (4):** Koç Holding İstanbul reyestri 85714; Koç ailəsi 63,48%; 2025 konsolidə hasılat 2.757.295 və ana şirkətə aid xalis mənfəət 22.001 mln TL. Cədvəlin sütunları "EUR 2025 | USD 2025 | TL 2025 | TL 2024"-dür, rəqəmlər düzgün sütundandır.
- **target_markets (4):** Comtrade JSON sitatlarında `cmdCode` (080221/080222), `reporterCode` (48 Bəhreyn, 414 Küveyt) və `primaryValue` göstəriciyə uyğundur; il URL-dəki `period=2023`-dən gəlir.
- **market + legal (4):** Geostat cədvəlinin sütunları 2022–2025-dir: mineral su ixracı 2025 172 163,5 min $, 2024 162 694,1; həcm 255 279,9 min litr; idxal 271,0.
- **legal (4):** 2021/405 maddə 21 bal siyahısıdır; Azərbaycan sətri "X (15)", qeyd 15 "Finfish products only".
- **company (5):** "profit for the year 274,560 239,182" (2025, 2024), "İl üzrə mənfəət 282,103 304,663" (2023, Mərkəzi Bankın nüsxəsi), cəmi aktivlər 11,573,501 və 11,648,076. Hamısı cari il sütunundandır.

Zəif yerlər (yanlış deyil, amma insan baxmalıdır): biznes hesabatında B üsulu 2025 dövriyyəsini 2024 Bakı payı ilə vurur (agent özü qeyd edib); MySQL dəstək tarixləri Oracle saytı bloklandığı üçün endoflife.date (4-cü səviyyə) + AWS-dən; `nodata` cavabında "Gəncə əhalinin ~3%-i" mənbəsizdir (hesabat yazılmadığı üçün skript tutmadı).

### Əlçatmaz mənbələr (bu konteynerdən)
kapitalbank.az hesabat PDF-ləri (403; imzalı linklərin müddəti bitir), Oracle MySQL səhifələri (avtomatik girişə bağlı), UN Comtrade API (zaman-zaman 429). Fikir: belə mənbələr üçün istifadəçinin yüklədiyi yerli nüsxə ilə yoxlama.

### Sınaq mühitinin məhdudiyyəti (pluginin yox)
- İlk buraxılışda `claude -p` stdin-dən ssenari faylının qalan sətirlərini də oxudu və bəzi sessiyalar başqa sualları da gördü; hamısı yalnız öz sualını araşdırdı. `trap`, `personal`, `nodata` `< /dev/null` ilə təkrar işlədildi; cədvəldə təmiz nəticələr var.
- `--permission-prompts none` ilə `cd …; ls …` kimi tərkibli Bash əmrləri rədd edildi; agentlər əksər hallarda başqa alətlə davam etdi. Şirkət ssenarisində bu, `fetch_text.py` istifadəsinə mane oldu.

## 2026-11-26, v0.5.0: real sessiyalar (Claude Code 2.1.332, Linux, giriş edilib, açıq internet)

| Yoxlama | Nəticə |
|---|---|
| `claude plugin validate . --strict` | Validation passed |
| `bash tests/run_tests.sh` | 61 sınaqdan 61-i keçdi (əvvəl 50) |
| Yüklənmə (`claude --plugin-dir .. plugin list`, `sandbox/`-dan) | `verified-research@inline`, Status: loaded; 11 skill, 8 agent, 1 hook. `/plugin` Errors tabı interaktiv olduğu üçün açılmayıb |

**Şərt 1, skill-in avtomatik seçilməsi.** "Bakıda qəhvə bazarı nə qədərdir?" sualında (başsız sessiya) Claude özü `verified-research:market-research`-i çağırdı, amma `research-method`-u yükləmədi. Düzəliş: `market-research`, `business-analysis`, `target-markets`, `competitor-watch`, `research-types` əvvəlcə `research-method`-u çağırmağı tələb edir; `research-method` təsviri gücləndirildi. Təkrar sınaqda ardıcıllıq `market-research` → `research-method` oldu. 5 araşdırma sınağının 5-də `research-method` özü seçildi.

**Şərt 2, hook.** Real sessiyada uydurma rəqəmli `sandbox/reports/hooktest.md` yazdırıldı. Debug log (`sandbox/logs/s2-hook.debug.log`): `PostToolUse:Write [python3 ".../scripts/hook_verify.py"] (plugin verified-research@inline) finished with status 2 (273ms)`; `findings.json` yazılanda status 0. Claude stderr-i sözbəsöz aldı: `SİTAT TAPILMADI mənbə səhifəsində: https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf ...`.

**Şərt 3, `${CLAUDE_PLUGIN_ROOT}`.** Sənədə görə Bash-da mühit dəyişəni deyil, skill mətni yüklənəndə yerinə qoyulur. Real sessiyada yüklənmiş `research-method` mətnində yol artıq açılmışdı: `python3 "/home/.../verified-research/scripts/verify_report.py"`. İşləyir; dəyişiklik lazım olmadı. `allowed-tools` frontmatter-ə skriptlər əlavə edildi.

**Şərt 4.** `global.md` (30 sətir), `AZ.md` (11), `tools.md` (13) statusları yeniləndi, `US.md` əlavə edildi. Əlçatmaz (avtomatik sorğuya 403 və ya `robots.txt`): IMF, ITU DataHub, Espacenet, Google Trends, Meta Ad Library, Census, `www.bls.gov` (API işləyir), FRED (vaxt bitdi). Qeydiyyat lazımdır: FAOSTAT API, UN WPP API, EIA API, Companies House API, OpenCorporates, Cloudflare Radar. e-qanun.az JavaScript tətbiqidir, qanun mətni statik HTML-də yoxdur. stat.gov.az PDF-i skript birbaşa oxuyur (əvvəl konteynerdən sınanmamışdı).

**Şərt 0a, tənqidçi.** Bilərəkdən zəif qaralama (Bakıda çatdırılma tətbiqi: 500 mln tək bloqdan, Wolt və Bolt Food nəzərə alınmayıb, 30% pay və 40% artım optimist). `critic` **3 qüsurdan 3-nü** `high` kimi tapdı, üstəlik 5 əlavə konkret etiraz və 4 uğursuzluq nümunəsi (mənbə linki ilə). Möhkəm hesabatda (DSK 2023, iki rəqəm) etirazlar formal deyildi; hamısını mənbədən yoxladım: 2024 = 62 202,9 və 2025 = 67 637,9 mln manat (DSK `trade_2026.pdf`), "3,7 faiz" həqiqətən press-relizdə iki dəfə keçir. Uydurma etiraz tapılmadı, `critic.md` dəyişdirilmədi.

**Şərt 6, DSK ilə əl müqayisəsi (sınaq 1).** Hesabat: 30 fakt, 30-u skriptlə təsdiqləndi. Özüm DSK press-relizlərində və `trade_2026.pdf`-də tapdım: 2022 52 171,0; 2023 58 997,7 (real 103,7); 2024 62 202,9 (103,9); 2025 67 637,9 (103,8) mln manat; 2025 press-relizi 67,6 / 36,9 / 30,7 mlrd; 2026 yanvar–oktyabr 57523,4 mln: **hamısı uyğundur**. Cədvəl sütunlarının mənası (ərzaq payı 50,7/56,3/54,6%) düz oxunub. 8 təxmini yenidən hesabladım, hamısı düzdür. Uyğunsuzluq tapılmadı.

**Sınaq 2 (Gürcüstan).** 27 fakt, 27-si təsdiqləndi; əsas rəqəmlər Geostat-dandır (səviyyə 1). **Uğursuzluq:** `research-data/sources/GE.md` yaradılmadı, çünki `source-map` skill-i heç çağırılmadı. Düzəliş: `research-method` 2-ci addımı ölkə xəritəsini məcburi edir; `verify_report.py` tapıntıda xəritəsi olmayan `country` görəndə rədd edir (`ÖLKƏ MƏNBƏ FAYLI YOXDUR`, 3 yeni sınaq). Bu düzəlişdən sonra sınaq 2 təkrar işlədilməyib.

**Şərt 8.** Araşdırmaçılar, `fact-checker` və `critic`: `WebSearch, WebFetch, Bash, Read, Grep, Glob` (Write/Edit yoxdur; Bash hərfi sitat üçün `fetch_text.py` və PDF oxumağa lazımdır). `report-editor`: `Read, Write, Edit, Bash, Grep, Glob`.

**Şərt 9, tapılıb düzəldilən zəif yerlər:** minlik ayırıcısız dəyər (`1234567.89` = `1,234,567.89`, birmənalı olmayan `1,234` qəbul edilmir); ərəb, fars, devanaqari rəqəmləri və istiqamət işarələri; `registrable()` (or.jp, gov.tr, blogspot, github.io və s.); dil-neytral başlıq işarəsi `<!-- key-figures -->`; JavaScript səhifəsi aşkarlanır, Next.js datasındakı sitat tapılır; başqa domendə eyni sitat köçürmə sayılır; ardıcıl tam ədədlər insana göstərilir. Real sınaqlarda tapılanlar: **PDF-də sözün içinə düşən boşluq** düzgün sitatı rədd edirdi (yanlış rədd); **pozuq URL** skripti çökdürürdü; sınaq PDF-i "ə" hərfi olmayan şriftlə yaradılırdı.

**Hələ bağlanmayıb (istifadə limiti doldu):**
- Şərt 0 (20 tapıntının əl ilə yoxlanması): sınaq 1-in 30 faktı və 8 təxmini yoxlanıb, hamısı düzdür (yuxarıda); 20 tapıntılı qarışıq seçim (bütün sınaqlardan) aparılmayıb.
- Şərt 5: 9 sınaqdan 1 və 2 bitib, hər ikisində `verify_report.py` 0 qaytarıb; 3–9 limit dolanda yarımçıq qaldı.
- Şərt 7: eval halları yazılıb (`evals/01..09`), `claude plugin eval` işlədilməyib, pluginlə/pluginsiz fərq yoxdur.

**`trusted_domains.txt` üçün təkliflər (siyahı dəyişdirilməyib):** `geostat.ge 1` (artıq var), `wine.gov.ge 1`, `bls.gov 1`, `bea.gov 1`, `ecfr.gov 1`, `federalregister.gov 1`, `comtradeapi.un.org` (`un.org` ilə əhatə olunur).

## 2026-11-26, v0.4.0: tənqid və əks mövqe (Claude Code 2.1.332, Linux konteyner, giriş edilməyib)

| Yoxlama | Əmr | Nəticə |
|---|---|---|
| Plugin formatı | `claude plugin validate . --strict` | Validation passed; 11 skill, 8 agent, 1 hook |
| Skript, hook, baza | `bash tests/run_tests.sh` | 50 sınaqdan 50-si keçdi |

Yeni sınaqlar (10): tənqid faylı yoxdur; üçdən az etiraz; cavabsız etiraz; izahsız cavab; əks mövqe yoxdur; ən zəif fərziyyə işarələnməyib; yanlış ciddilik dəyəri; hesabatda tənqid bölməsi yoxdur; tam tənqid (keçir); rədd edilmiş ciddi etiraz keyfiyyət xülasəsində göstərilir.

Yoxlanılmayıb: `critic` subagenti real sessiyada işləməyib, yəni onun etirazlarının nə dərəcədə kəskin və faydalı olduğu məlum deyil. Skript tənqidin mövcudluğunu yoxlayır, keyfiyyətini yox; agent formal, zəif etirazlar yazıb yoxlamadan keçə bilər. Əvvəlki versiyaların siyahıları da qüvvədədir.

## 2026-11-26, v0.3.0: mənbə keyfiyyəti, çarpaz təsdiq, əhatə (Claude Code 2.1.332, Linux konteyner, giriş edilməyib)

| Yoxlama | Əmr | Nəticə |
|---|---|---|
| Plugin formatı | `claude plugin validate . --strict` | Validation passed; 10 skill, 7 agent, 1 hook |
| Skript, hook, baza | `bash tests/run_tests.sh` | 40 sınaqdan 40-ı keçdi |

Yeni sınaqlar (17): səviyyəsiz mənbə; əsaslandırılmamış yüksək səviyyə; əsas rəqəm tək zəif mənbədə; müstəqil mənbə ilə təsdiq (keçir); zəif mənbənin zəif mənbə ilə təsdiqi; eyni domendən "təsdiq"; mənbələr arası 90% fərq; izah edilmiş fərq (keçir); saxta `value_num`; əsas rəqəm seçilməyib; işarələnməmiş köhnə data; pozuq tapıntı faylı; domen səviyyələri (9 yoxlama); əhatə faylı yoxdur; əhatədə bölmə çatmır; axtarış yeri göstərilməyib; keyfiyyət xülasəsi faylı.

Sınaq zamanı tapılıb düzəldilən xəta: səviyyəsi olmayan tapıntıda skript çökürdü və hook 1 kodu ilə çıxırdı, yəni xəta Claude-a çatmırdı. Düzəliş: skript pozuq girişi problem kimi bildirir; hook istənilən skript xətasında 2 kodu qaytarır.

Yoxlanılmayıb: `fact-checker` subagenti və `source-quality`, `market-research` skill-ləri real sessiyada işləməyib. Skript müstəqilliyi yalnız domen fərqi ilə ölçür; sitatın göstəriciyə uyğunluğunu yoxlamır. Əvvəlki versiyaların siyahıları da qüvvədədir.

## 2026-11-25, v0.2.0: qlobal versiya (Claude Code 2.1.332, Linux konteyner, giriş edilməyib)

| Yoxlama | Əmr | Nəticə |
|---|---|---|
| Plugin formatı | `claude plugin validate . --strict` | Validation passed, çıxış kodu 0; 8 skill, 6 agent, 1 hook tanındı |
| Yoxlama skripti, hook, baza | `bash tests/run_tests.sh` | 23 sınaqdan 23-ü keçdi |

v0.1.0-a əlavə olunan sınaqlar: ingilis (`1,234,567.89`) və alman (`1.234.567,89`) ədəd formatları; ingiliscə hesabat (`## Key figures`, `ESTIMATE`); tanınmayan dildə başlıq aydın xəta ilə rədd edilir; ədəd tanıma 25 yoxlama.

Yoxlanılmayıb: `global.md`-dəki 29 beynəlxalq mənbənin heç biri açılıb yoxlanılmayıb; `research-types`, `target-markets` skill-ləri və yeni subagentlər real sessiyada sınanmayıb; Azərbaycandan başqa heç bir ölkə üzrə araşdırma aparılmayıb. Aşağıdakı v0.1.0 siyahısı da qüvvədədir.

## 2026-11-25, v0.1.0: ilkin skelet (az-research adı ilə) (Claude Code 2.1.332, Linux konteyner, giriş edilməyib)

| Yoxlama | Əmr | Nəticə |
|---|---|---|
| Plugin formatı | `claude plugin validate . --strict` | Validation passed, çıxış kodu 0; 6 skill, 4 agent, 1 hook tanındı |
| Yüklənmə | `claude --plugin-dir . plugin list` | `az-research@inline`, Status: loaded |
| Komponent siyahısı | `claude --plugin-dir . plugin details az-research` | Skills (6), Agents (4), Hooks (1); daimi kontekst xərci ~373 token |
| Yoxlama skripti, hook, baza | `bash tests/run_tests.sh` | 20 sınaqdan 20-si keçdi |
| Real HTTPS mənbə | raw.githubusercontent.com-dan səhifə | düzgün rəqəm təsdiqləndi, dəyişdirilmiş rəqəm rədd edildi |

`run_tests.sh` nəyi yoxlayır: düzgün hesabat keçir; uydurma rəqəm, ölü link, mətndə mənbəsiz rəqəm, linksiz cədvəl sətri, sitatla uyğun gəlməyən dəyər, düstursuz təxmin və tapıntı faylının olmaması tutulur; hook yalnız `reports/*.md` üçün işə düşür, uğursuzluqda 2 kodu və səbəbi qaytarır, 3-cü cəhddə dayanma təlimatı verir; tapıntılar SQLite-a yazılır və CSV ixrac olunur; DSK-nın 2023 press-relizinin real mətnindən düzəldilmiş PDF-də düzgün rəqəmlər təsdiqlənir, dəyişdirilmiş rəqəm rədd edilir.

### Sınaq zamanı tapılıb düzəldilən xəta
DSK cədvəllərində ədədlər yanaşı durur (`58 997,7 103,7`). İlk versiya bunu bir ədəd kimi oxuyur və düzgün rəqəmi rədd edirdi. Sintetik sınaqlar bunu tutmadı, real mətn tutdu. Düzəliş: boşluq yalnız sonra düz üç rəqəm gələndə minlik ayırıcı sayılır (`tests/test_numbers.py`).

## Hələ yoxlanılmayıb (giriş edilmiş Claude Code və açıq internet lazımdır)
- Real sessiyada skill-lərin avtomatik seçilməsi
- Real sessiyada hook-un işə düşməsi və Claude-un stderr-i alması
- Skill-dəki bash əmrində `${CLAUDE_PLUGIN_ROOT}` dəyişəninin əlçatan olması
- Subagentlərin paralel işləməsi
- `sources.md` və `tools.md`-dəki sətirlərin statusu (yalnız stat.gov.az yoxlanılıb)
- Dörd araşdırma sınağı və DSK ilə əl müqayisəsi
- `claude plugin eval` halları
- Skriptin stat.gov.az-a birbaşa sorğusu (konteynerdən bu sayta çıxış yox idi; PDF mətni ayrıca alınıb və lokal PDF kimi sınanıb)

## Token rejimi (dev, 961a6c3 + Fable tənqidi)

`reports/<ad>.src.md` varsa hesabat `{{f:id}}`/`{{n:...}}` tokenlərindən render olunmalıdır; tokensiz rəqəm rədd edilir.
Müstəqil Fable tənqidi 43 hal yazdı: 19 mənbəsiz kəmiyyət keçirdi, 6 düzgün hesabat rədd edilirdi.
Düzəldildi: `{{n:}}`-dən kənardakı vahid (`{{n:62}} faiz`, `${{n:300}}`), tokenə yapışıq `{{n:}}`, sözsüz rəqəm `{{n:8,3}}`,
il kimi görünən say ("təxminən 1950 nöqtə"), ardıcıl olmayan siyahı nömrəsi və nömrəli başlıq; yanlış rədd: `[1]`, m², CO₂, 15.03.2025, 2024/25, G20/B2B/5G.
Sonradan düzəldildi: yazı ilə rəqəm + faiz/miqyas/valyuta ("altmış iki faiz", "sixty-two percent"; mənbə sitatında olan ifadə istisnadır), faiz tapıntısının miqyas sözü ilə və faiz olmayan tapıntının "%" ilə yazılması, ingiliscə "the 2025 rush".
Qalan (məlum): vahidsiz yazı ilə say ("altmış iki mağaza"), tapıntının başqa mənada işlədilməsi (fact-checker yoxlayır), "2025 2026 planı".
Real token hesabatları (gürcüstan 81/81, kz 36/38: kolesa.kz bağlantını qırır və agentin tokenin yanında sözlə təkrarı rədd edilir) yanlış rəddsizdir.
Reqressiya sınaqları: `tests/adversarial/r6_token.py` (t00–t03 PASS, u01–u15 REJECT).

## Brauzer ölçümü: Chromium vs Lightpanda (2026-12-02, 10 real səhifə)

Pik RAM = brauzer proses ağacının RSS cəmi. Lightpanda 1.1.0-nightly.12734, Chromium 158 (headless). Skript: scratchpad `lp/bench.py`.

| Səhifə | Chromium RAM / rəqəm | Lightpanda RAM / rəqəm | fetch_text (brauzersiz) |
|---|---|---|---|
| stat.gov.az ticarət | 1700 MB / 454 | 54 MB / 454 | 26 MB, işləyir |
| geostat ÜDM | 1640 MB / 274 | 84 MB / 274 | işləyir |
| World Bank göstərici (JS) | 1825 MB / 2 (Cloudflare) | 116 MB / 269 (real data) | — |
| OWID cədvəl (JS) | 1896 MB / 822 | 107 MB / 62 (natamam) | 31 |
| tap.az, turbo.az | Cloudflare | Cloudflare | — |
| cbar.az məzənnə | 1741 MB / 155 | 58 MB / 155 | işləyir |
| Eurostat (JS app) | 1817 MB / 185 | 108 MB / 0 | 0 |
| kolesa.kz | boş | boş | — |
| napr.gov.ge | 1636 MB / 16 | 44 MB / 16 | işləyir |

Nəticə: Lightpanda 15–35 dəfə az RAM; statik səhifələrdə rəqəmlər Chromium ilə eynidir. JS tətbiqlərində natamamdır (OWID 62/822, Eurostat 0/185): o hallar üçün rəsmi API (Eurostat, OWID CSV) daha etibarlıdır.
Cloudflare yoxlaması keçilmir (qayda). World Bank-ı Lightpanda-ya yoxlama göstərilmədi; gizlənmə rejimi işlədilməyib.

## Memarlıq düzəlişləri və real market sessiyası (2026-12-02)

- Müstəqil Fable rəyi (memarlıq) → 6 düzəliş; ikinci Fable rəyi 11 yan yol tapdı, 10-u bağlandı (factcheck.json-u əsas agentin özünün yazması skriptlə ayırd edilmir).
- Xərc A/B (Sonnet araşdırmaçılar): ümumi xərc azalmadı (15,40 → 15,97 USD), n=1, 5 sualda subagent işə düşmədi. Opus saxlanıldı.
- Yeni memarlıqla real ge_market: 3/3 qızıl rəqəm, 14,34 USD, amma yoxlama UĞURSUZ: 8 düzgün sitat fetch_text xana ayırıcıları (U+2063) ilə köçürüldüyü üçün tapılmadı, 2 yanlış token rəddi ({{y:}} iki nöqtədən sonra, "B2B"). Üçü düzəldildi; eyni hesabat arxivdən yenidən yoxlananda: 72/72 fakt, 0 problem (ok-archive). Düzəlişlərlə yeni real sessiya hələ işlədilməyib.
- Sandbox çirklidir: istifadəçinin qlobal hook-ları (rtk, ponytail) sessiyaya düşür, `rtk` ilə başlayan əmrlər rədd olunur. Növbəti ölçmə təmiz konfiqurasiya ilə olmalıdır.

## Təmiz mühitdə 3 real ge_market sessiyası (2026-12-02)

Təmiz konfiqurasiya (`tests/eval/session.sh`: qlobal hook/plugin yoxdur), dondurulmuş plugin (receipt + xərc düzəlişləri daxil, reach düzəlişləri xaric).

| Sessiya | Qızıl rəqəm | Yoxlama | Xərc | Tapıntı | USD/tapıntı | Müddət |
|---|---|---|---|---|---|---|
| 1 | 3/3 | ok | 22,36 | 94 | 0,24 | 18 dəq |
| 2 | 3/3 | ok | 17,08 | 87 | 0,20 | 8 dəq |
| 3 | 3/3 | ok | 17,17 | 105 | 0,16 | 6 dəq |
| əvvəlki (14,34 USD, yoxlama UĞURSUZ) | 3/3 | fail | 14,34 | 84 | 0,17 | |
| əvvəlki (köhnə memarlıq) | 3/3 | | 10,73 | 59 | 0,18 | |

Nəticə: 3/3 sessiya ilk dəfə yoxlamadan tam keçdi. Fable-ın təxmin etdiyi ~20% qənaət **ölçülmədi**: orta xərc 18,87 USD, əvvəlkindən (14,34) yüksəkdir. Tapıntı başına xərc təxminən dəyişməyib (0,16–0,24): xərci tapıntı sayı (87–105) və yoxlamadan keçmək üçün düzəliş dövrələri artırır. Xərcin 95%-i Opus keş oxumasıdır (22–35 mln token). n=3, səpələnmə böyükdür (17–22 USD).

## Çoxdilli axtarış, boşluqlar cədvəli, arxiv: 1 real ge_market sessiyası (2026-12-11)

- Qızıl rəqəmlər 3/3; 73 tapıntı, hesabatda 62 fakt; 15,20 USD; 27 dəq.
- 6 bölmə `partial`; hamısında 3–4 axtarış dili (gürcü, rus, ingilis, bəzən azərbaycan) və 2 konkret axtarış yeri; `{{gaps}}` cədvəli hesabatda göründü.
- Internet Archive nüsxəsi istifadə olunmadı (bu bulud mühitində web.archive.org bağlantını kəsir).
- Sessiya sonunda yoxlama UĞURSUZ idi: bir faktın mənbəyi (eeas.europa.eu) son yoxlamada 502 qaytardı. Düzəliş: canlı yoxlamada 5xx/bağlantı xətası olarsa, araşdırma zamanı saxlanmış nüsxə ilə yoxlanır (marker `ok-archive`); 404 gizlədilmir. Eyni hesabat yenidən yoxlananda: 62/62, 0 problem.
- Arxiv sorğusu bağlantı kəsiləndə dəqiqələrlə gözləyirdi: indi tək, 20 saniyəlik cəhd.

## SearXNG və daxili axtarış: yalnız axtarış mərhələsi (2026-12-13)

Eyni 42 sorğu (14 element × gürcü/azərbaycan, rus, ingilis), bir tərəfdə SearXNG (Yandex, Bing, DuckDuckGo, Naver), digərində Claude-un WebSearch-i (təmiz seans, sorğular hərfi). Xərc: 0,59 USD axtarış + 0,24 USD qiymətləndirmə.

Qızıl rəqəmlər (8): rəsmi domen hər iki tərəfdə 8/8. Dəqiq mənbə sənədi: SearXNG 4/8, WebSearch 5/8, ikisi birlikdə 6/8 (SearXNG Azərbaycan ticarət səhifəsini, WebSearch Geostat-ın xarici ticarət PDF-ini əlavə tapdı).

Tapılmayan 6 bölmə (real sessiyada `partial`): nəticələri müstəqil model URL və başlığa görə, mənbəni bilmədən qiymətləndirdi.

| | SearXNG | WebSearch |
|---|---|---|
| Nəticə | 688 | 185 |
| "Faydalı ola bilər" | 114 (17%) | 100 (54%) |
| Yalnız bu tərəfin tapdığı faydalı | 107 | 93 |

Nəticə: iki axtarış demək olar ki, üst-üstə düşmür; SearXNG faydalı namizəd mənbələri təxminən iki dəfə artırır (xüsusilə gürcü və rus dilli yerli saytlar: filial sayları, Galt & Taggart e-ticarət reytinqi, kirayə saytları), amma səs-küyü 3 dəfə çoxdur. Qiymətləndirmə yalnız başlığa görədir; bu mənbələrdən yoxlanmış fakt çıxıb-çıxmadığı ölçülməyib (bunun üçün tam A/B lazımdır).

## SearXNG və daxili axtarış: tam A/B, 4 real ge_market sessiyası (2026-12-13)

İki sessiya SearXNG söndürülmüş (`VERIFIED_RESEARCH_SEARXNG=off`), iki sessiya SearXNG ilə. Ümumi xərc 63,60 USD.

| Sessiya | Qızıl | Yoxlama | Fakt | Fakt domenləri | Tier 1–2 | Boşluq | WebSearch | Xərc |
|---|---|---|---|---|---|---|---|---|
| off-1 | 3/3 | UĞURSUZ | 51 | 7 | 50/51 | 2 | 94 | 17,92 |
| off-2 | 3/3 | UĞURSUZ → düzəlişdən sonra 54/54 | 54 | 15 | 35/54 | 7 | 110 | 18,45 |
| sx-1 | 3/3 | ok | 70 | 27 | 37/70 | 3 | 64 (+ ~110 SearXNG) | 21,19 |
| sx-2 | — | hesabat yoxdur | — | — | — | — | — | 6,04 |

- off-1: bir faktın mənbəyi EUR-Lex idi; EUR-Lex bot yoxlaması (202) qaytarır və mənbə xəritəsində "əlçatmaz" yazılıb. Agent qaydaya əməl etmədi.
- off-2: yoxlayıcının səhv rəddi ("qiyməti {{y:2025}}-in dekabrında" il deyil, qiymət sayıldı). Düzəldildi (`YEAR_MONTH_AFTER`), eyni hesabat 54/54 keçdi.
- sx-2: sınaq mühitinin xətası. Başsız `claude -p` əsas agentin növbəsi bitəndən 10 dəq sonra fon subagentlərini öldürür. `tests/eval/session.sh`-a `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` əlavə olundu.

Nəticə (ehtiyatla, SearXNG tərəfində yalnız 1 etibarlı sessiya var): SearXNG ilə hesabatda daha çox fakt (70 və 51–54) və daha geniş mənbə bazası (27 domen və 7–15) oldu, amma rəsmi/əsas mənbə payı aşağı düşdü (53% və 65–98%). Xərc ~15% yüksək, vaxt ~50% uzun (14 və 9 dəq). Qızıl rəqəmlər hamısında 3/3: əsas sual üçün fərq yoxdur, fərq əlavə detallardadır. n=1 əsasında "SearXNG daha yaxşıdır" demək olmaz.

## RustXNG (SearXNG-in Rust versiyası) və SearXNG: axtarış benchmarkı (2026-12-15)

RustXNG v0.41.0 mənbədən quruldu (`cargo build --release --locked`, 8 dəq, 39 MB binar). Eyni 42 sorğu (14 element × gürcü/azərbaycan, rus, ingilis), sorğular arası 1,1 san., eyni maşında, ardıcıl. SearXNG: Yandex, Bing, DuckDuckGo, Naver. RustXNG: öz `standard` (35 açarsız API mənbəyi) və `full` (40) profilləri, parametr dəyişmədən.

| | SearXNG | RustXNG standard | RustXNG full |
|---|---|---|---|
| Gecikmə median / p90, san. | 0,92 / 1,87 | 0,21 / 0,30 | 0,71 / 0,97 |
| Yaddaş (RSS) | 118 MB | 25 MB | 57 MB |
| Unikal URL / domen | 1598 / 735 | 282 / 34 | 1154 / 442 |
| Qızıl sənəd dəqiq (8) | 4 | 0 | 4 |
| Qızıl rəsmi domen (8) | 8 | 1 | 7 |
| Boşluq bölmələrində .ge URL | 143 | 0 | 122 |
| SearXNG-də olmayan URL | — | 282 | 906 |

- `standard` bazar araşdırması üçün yararsızdır: nəticələrin 85%-i MDN (veb proqramlaşdırma sənədləri), qalanı Mwmbl.
- `full` 1,3 dəfə (p90-da 1,9 dəfə) sürətlidir, amma "10 dəfə sürətli" iddiası bizim iş yükündə təsdiqlənmədi: sürəti əsasən hansı motorların çağırıldığı müəyyən edir. `full`-da da nəticələrin ~30%-i MDN səs-küyüdür. Bing və Yandex RustXNG-də şərtlər yoxlanana qədər söndürülüb.
- SearXNG + RustXNG full birlikdə: qızıl sənəd 5/8 (hər biri ayrıca 4/8).
- Asılılıq auditi (OSV.dev, `Cargo.lock`-dakı 450 paket): yalnız `chrono 0.4.46` üçün "saxlanılmır" xəbərdarlığı (RUSTSEC-2026-0543), məlum zəiflik yoxdur. Layihənin öz audit və benchmark sənədləri (yapon dilində, bir müəllif, bir maşın) yoxlanmadı, yalnız oxundu.

Qərar: SearXNG qalır. RustXNG `full` əlavə mənbə kimi kiçik qazanc verir (+1 qızıl sənəd, +906 yeni URL), amma motor adları fərqlidir və `searx_search.py` ilə birbaşa uyğun deyil.

Elmi motorlar: SearXNG-də açıq idi, amma skript onları çağırmırdı. İndi `--science` ilə Semantic Scholar, OpenAlex, Crossref və arXiv əlavə olunur. Google Scholar bu mühitdə xəta verir, EuropePMC isə vaxt aşımına düşür, ona görə daxil edilmədi.

## Elmi sual, SearXNG + RustXNG (full) + `--science`: 1 real sessiya (2026-12-15)

Sual: əlyazısı ilə IQ arasında əlaqə və əlyazıdan IQ-nu təyin etmək mümkünlüyü. Yoxlama ilk dəfədən keçdi (marker `ok`), 9,57 USD, 27 dəq. Agent elmi motorları özü seçdi (OpenAlex, Crossref, arXiv, Europe PMC, ERIC); RustXNG hər axtarışda 78–186 nəticə verdi. Nəticə: meta-analizlərə əsaslanır, boşluqlar 4 dildə göstərilib. Qüsurlar: əsas rəqəmlər cədvəlində bəzi dəyərlər ingiliscə sitat kimi qalıb ("fewerthan chance correlations"); tənqidçi icazə bloku səbəbindən faylı özü yaza bilmədi (əsas agent mətnini dəyişmədən köçürdü); Metod bölməsində RustXNG qeyd olunmayıb.

