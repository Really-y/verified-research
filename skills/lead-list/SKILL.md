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
4. **E-poçt:** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" <saytın əlaqə səhifəsi> --emails`. Bu əmr səhifədəki ünvanları (mətn, `mailto:`, gizlədilmiş) və əlaqə/haqqımızda linklərini göstərir; skript eyni üsulla yoxlayır. Ardıcıllıq: (a) şirkətin öz saytı (Əlaqə, Contact, Kontakt, Impressum, footer); (b) rəsmi reyestr çıxarışı; (c) assosiasiya və ya sərgi kataloqu (yalnız ümumi ünvan: info@, sales@).
   - **Ünvanı heç vaxt təxmin etmə** (info@ + domen, ad.soyad@ nümunəsi): səhifədə hərfi yoxdursa skript rədd edir.
   - **Ümumi (rol) ünvanlara üstünlük ver:** sales@, export@, info@, purchasing@. Şəxsə bağlı iş ünvanı yalnız şirkət onu **öz saytında** əlaqə üçün dərc edibsə götürülür (quality.md-də insan baxışına çıxır); üçüncü tərəf saytındakı şəxsi ünvanı skript rədd edir. Şəxsi telefon, şəxsi sosial media hesabı, sızdırılmış baza toplama.
   - E-poçt yoxdursa (yalnız əlaqə forması): `contact_note`-da formanın linkini yaz.
5. **Fayl:** `reports/<ad>.leads.json`:
```json
{"criteria": [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": true},
              {"id": "c2", "text": "HoReCa kanalına satış"}],
 "leads": [{"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": "https://alfa.ge", "role": "idxalçı",
            "evidence": [{"criterion": "c1", "source_url": "https://alfa.ge/about", "quote": "<səhifədən hərfi>"}],
            "emails": [{"email": "sales@alfa.ge", "source_url": "https://alfa.ge/contact"}],
            "contact_note": ""}],
 "excluded": [{"name": "Beta LLC", "reason": "yalnız pərakəndə satır (c1 təsdiqlənmədi)"}]}
```
6. **Hesabat:** `src.md`-də ayrıca sətirdə `{{lead_table}}` (və ya `{{lead_table:en}}`): cədvəl leads.json-dan avtomatik yaranır, əl ilə yazma. Mətndə siyahının necə yığıldığını, meyarları, kanalları, kənarlaşdırılanları və boşluqları yaz. Bazar rəqəmləri varsa adi tapıntılardır (`{{f:id}}`).

## Skript nəyi rədd edir
- e-poçt səhifədə hərfi tapılmır (təxmin); e-poçt başqa şirkətin səhifəsindəndir (şirkətin adı səhifədə yoxdur); şəxsə bağlı ünvan üçüncü tərəf saytındandır;
- sübut sitatı səhifədə yoxdur və ya başqa şirkətə aiddir; meyar id-si tanınmır; məcburi meyar təsdiqlənməyib;
- eyni sayt iki dəfə; saytı olmayan şirkət; nə e-poçt, nə `contact_note`.

quality.md-də: neçə şirkət, neçəsində e-poçt, neçə ünvan şirkətin öz domenində; şəxsə bağlı, pulsuz poçt (gmail və s.), domeni saytdan fərqli və üçüncü tərəfdən götürülmüş ünvanlar insan baxışı üçün sadalanır.

## Hədlər
- Siyahı dəqiqlik üçündür, həcm üçün yox: 15–40 yoxlanmış şirkət, minlər yox.
- E-poçtun **hazırda işlədiyi** yoxlanmır (göndərmə yoxdur); yalnız şirkətin onu dərc etdiyi təsdiqlənir.
- Kütləvi soyuq e-poçt göndərməzdən əvvəl istifadəçiyə ölkənin qaydalarını (GDPR, CAN-SPAM, yerli qanun) xatırlat.
