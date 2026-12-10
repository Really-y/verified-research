---
name: lead-list
description: Use when the user wants a list of companies to contact - potential partners, distributors, importers, suppliers, B2B customers (leads), dealers or agents - with their contact emails. Builds a verified list in reports/<name>.leads.json; every fit criterion and every email must be found verbatim on a fetched page. Always used together with research-method.
---

# Tərəfdaş və lead siyahısı (e-poçtla)

> **Əvvəlcə `research-method`.** Bu skill təkbaşına işləmir: tapıntı formatı, hərfi sitat qaydası, fayl adları və avtomatik yoxlama `verified-research:research-method`-dadır. O, bu sessiyada hələ yüklənməyibsə, indi `Skill` aləti ilə onu çağır, sonra buraya qayıt.

Növ: `"type": "leads"` (və ya qarışıq: `["leads", "market"]`). Əhatə bölmələri: `criteria`, `sources_searched`, `shortlist`, `contacts`, `exclusions`. Skript `reports/<ad>.leads.json`-u yoxlayır və `reports/<ad>.leads.csv` (CRM üçün) yaradır.

## Addımlar
1. **Meyarlar (əvvəlcə yaz):** ölkə/şəhər, rol (idxalçı, distribyutor, topdan satıcı, HoReCa təchizatçısı, istehsalçı, agent), məhsul/HS kodu, ölçü (işçi sayı, filial, dövriyyə, əgər açıqdırsa), məcburi şərtlər (`"required": true`), istisnalar (rəqiblər, mövcud tərəfdaşlar). Meyar yoxlana bilən olmalıdır: "etibarlı" yox, "2024–2025-də fəaliyyət göstərir".
2. **Mənbə kanalları (`sources_searched`, ən azı 3):** rəsmi şirkət reyestri (`source-map` ölkə faylı), sahə assosiasiyalarının üzv siyahıları, sərgi iştirakçıları kataloqları, ticarət palatası bazaları, dövlət satınalma qalibləri, UN Comtrade (hansı ölkədən kim idxal edir: ölkə səviyyəsində), brendlərin "where to buy / distribyutorlar" səhifələri, yerli dildə axtarış ("qəhvə distribyutoru", "дистрибьютор кофе", "kahve distribütörü").
3. **Geniş siyahı → qısa siyahı:** hər namizəd üçün şirkətin **rəsmi saytını** tap (`website`). Meyarları sübutla yoxla: hər meyar üçün `evidence` = `criterion`, `source_url`, səhifədən HƏRFİ `quote`. Sübut şirkətin öz saytında, reyestrdə və ya şirkətin adını çəkən səhifədə olmalıdır (skript adı yoxlayır). Məcburi meyarı təsdiqlənməyən şirkət `excluded`-ə (səbəbi ilə) gedir.
4. **Əlaqə (info@ son çarədir):** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" <səhifə> --emails` səhifədəki ünvanları (mətn, `mailto:`, gizlədilmiş) və əlaqə/haqqımızda linklərini göstərir; skript eyni üsulla yoxlayır. info@/office@ çox vaxt qərar verən adama çatmır, ona görə bu ardıcıllıqla axtar:
   - (a) **Şöbə ünvanı:** sales@, export@, b2b@, purchasing@, procurement@, partners@, horeca@, wholesale@, dealer@. Yerləri: Əlaqə səhifəsinin bütün blokları, "Topdan satış / B2B / Partnyorlar / HoReCa / Dilerlər / Vakansiyalar" səhifələri, kataloq və qiymət siyahısı PDF-ləri, footer, Impressum.
   - (b) **Adlı əlaqə şəxsi** (`contacts`): satınalma/satış/ixrac meneceri, direktor, təsisçi. Ad və vəzifə **şirkətin öz saytında** (Komanda, Rəhbərlik, Haqqımızda, mətbuat bölməsi) və ya **rəsmi reyestrdə** (məs. direktor adı) hərfi yazılmalıdır; sitatda ad olmalıdır. Şəxsin e-poçtunu yalnız şirkət onu öz saytında dərc edibsə əlavə et; yoxdursa `email` boş qalsın (ad + vəzifə + şirkətin şöbə ünvanı yenə də dəyərlidir).
   - (b2) **Rəsmi reyestr** (`legal_name`, `legal_name_source`, `registry`): əvvəl şirkətin öz saytında hüquqi adı və kodu tap (şərtlər, rekvizitlər, footer, JSON-LD `legalName`): `legal_name_source` = həmin səhifə və sitat. Sonra dövlət reyestrində yoxla və nəticəni `registry`-yə yaz (`source_url` + sitat: kod, ad, forma, status). Gürcüstan: `https://enreg.reestri.gov.ge/main.php?c=search&m=find_legal_persons&s_legal_person_idnumber=<kod>&s_legal_person_name=` (kod yoxdursa `s_legal_person_name=<gürcü dilində ad>`). Ad üzrə axtarışda bir neçə eyni adlı şirkət çıxa bilər: kod saytda yoxdursa reyestr sətrini şirkətə bağlama. Reyestrin şirkət səhifəsi (direktor, təsisçilər) captcha ilə qorunur: **captcha-nı keçməyə cəhd etmə**, `contact_note`-da "direktor: reyestrdə əl ilə yoxla" yaz. Aqreqator saytlar (companyinfo, opencorporates və s.) reyestr sayılmır.
   - (c) **Ümumi ünvan** (info@, office@, contact@) yalnız (a) və (b) tapılmayanda. Belə şirkətlər quality.md-də "Yalnız ümumi ünvanı olan şirkətlər" bölməsində ayrıca sadalanır.
   - **Ünvanı heç vaxt təxmin etmə** (info@ + domen, ad.soyad@ nümunəsi): səhifədə hərfi yoxdursa skript rədd edir.
   - Fiziki şəxs haqqında üçüncü tərəf mənbəsi (LinkedIn, xəbər saytı, kataloq, sızdırılmış baza) **qəbul edilmir**; skript rədd edir. Şəxsi telefon, şəxsi sosial media hesabı toplama.
5. **Fayl:** `reports/<ad>.leads.json`:
```json
{"criteria": [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": true},
              {"id": "c2", "text": "HoReCa kanalına satış"}],
 "leads": [{"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": "https://alfa.ge", "role": "idxalçı",
            "evidence": [{"criterion": "c1", "source_url": "https://alfa.ge/about", "quote": "<səhifədən hərfi>"}],
            "emails": [{"email": "sales@alfa.ge", "source_url": "https://alfa.ge/contact"}],
            "legal_name": "შპს ალფა ყავა", "legal_name_source": {"source_url": "https://alfa.ge/terms", "quote": "<hüquqi ad və kod, hərfi>"},
            "registry": {"source_url": "https://enreg.reestri.gov.ge/main.php?c=search&m=find_legal_persons&s_legal_person_idnumber=<kod>&s_legal_person_name=",
                         "quote": "<kod> შპს ალფა ყავა შეზღუდული პასუხისმგებლობის საზოგადოება აქტიური"},
            "contacts": [{"name": "Nino Beridze", "position": "satınalma meneceri", "source_url": "https://alfa.ge/team",
                          "quote": "<səhifədən hərfi, adı ilə>", "email": "<yalnız səhifədə dərc olunubsa, yoxsa boş>"}],
            "contact_note": ""}],
 "excluded": [{"name": "Beta LLC", "reason": "yalnız pərakəndə satır (c1 təsdiqlənmədi)"}]}
```
6. **Hesabat:** `src.md`-də ayrıca sətirdə `{{lead_table}}` (və ya `{{lead_table:en}}`): cədvəl leads.json-dan avtomatik yaranır, əl ilə yazma. Mətndə siyahının necə yığıldığını, meyarları, kanalları, kənarlaşdırılanları və boşluqları yaz. Bazar rəqəmləri varsa adi tapıntılardır (`{{f:id}}`).

## Skript nəyi rədd edir
- e-poçt səhifədə hərfi tapılmır (təxmin); e-poçt başqa şirkətin səhifəsindəndir (şirkətin adı səhifədə yoxdur); şəxsə bağlı ünvan üçüncü tərəf saytındandır; əlaqə şəxsi şirkətin öz saytından və ya rəsmi reyestrdən deyil; əlaqə şəxsinin adı sitatda və ya səhifədə bütöv söz kimi yoxdur; əlaqə şəxsində name/position/source_url/quote/email xaricində sahə (telefon, sosial hesab); `contact_note`-da telefon və ya fiziki şəxsin sosial hesabı; üçüncü tərəf səhifəsindəki ünvanın domeni şirkətin saytı/adı ilə uyğun gəlmir və ya ünvan ad kimidir (giorgi@, nberidze@); HTML şərhi/skript içindəki ünvan; şirkət adı yalnız ümumi sözlə ("Coffee") uyğun gəlir; eyni ad və ölkə ilə iki lead; legal_name hüquqi forma daşımır (შპს, LLC, MMC...) və ya şirkətin öz saytında göstərilməyib; reyestr qeydi rəsmi (dövlət) saytda deyil, sitat səhifədə yoxdur, başqa şirkətindir, kodu saytdakı kodla uyğun gəlmir və ya şirkət aktiv deyil (ləğv/dayandırılıb: excluded-ə köçür); `contact_note`, `role` və ya vəzifə mətnində telefon, messencer, fiziki şəxsin sosial hesabı və ya şəxsi e-poçt (şirkətin öz Facebook/Instagram səhifəsi və rol ünvanı olar); lead-də telefon/sosial sahə;
- sübut sitatı səhifədə yoxdur və ya başqa şirkətə aiddir; meyar id-si tanınmır; məcburi meyar təsdiqlənməyib;
- eyni sayt iki dəfə; saytı olmayan şirkət; nə e-poçt, nə `contact_note`.

quality.md-də: neçə şirkət, neçəsində e-poçt, neçəsində şöbə ünvanı və adlı əlaqə şəxsi, hansıları yalnız ümumi ünvanlıdır, neçə ünvan şirkətin öz domenində; şəxsə bağlı, pulsuz poçt (gmail və s.), domeni saytdan fərqli və üçüncü tərəfdən götürülmüş ünvanlar insan baxışı üçün sadalanır.

## Hədlər
- Siyahı dəqiqlik üçündür, həcm üçün yox: 15–40 yoxlanmış şirkət, minlər yox.
- E-poçtun **hazırda işlədiyi** yoxlanmır (göndərmə yoxdur); yalnız şirkətin onu dərc etdiyi təsdiqlənir.
- Kütləvi soyuq e-poçt göndərməzdən əvvəl istifadəçiyə ölkənin qaydalarını (GDPR, CAN-SPAM, yerli qanun) xatırlat.
