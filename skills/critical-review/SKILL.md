---
name: critical-review
description: Use before finalising any report that draws conclusions or makes recommendations, and whenever the user asks for critique, a devil's advocate view, risks, weaknesses or a second opinion on an idea or plan.
---

# Tənqidi baxış

Hesabatı yazan özünü tənqid edə bilmir. Buna görə tənqidi ayrı subagent aparır və hər etiraza yazılı cavab verilir.

## Addımlar
1. Hesabatın qaralaması, `findings.json`, `coverage.json`, `readings.json`, `hypotheses.json` və `angles.json` hazır olanda `verified-research:critic` subagentini çağır. Ona öz nəticəni müdafiə edən izahat vermə; yalnız faylları ver.
2. critic faylı `reports/<ad>.critique.json`-a **özü yazır** (Write); hook onu imzalayır. Faylı sən yenidən yaratma: yalnız hər etirazın `response` və `response_note` sahələrini doldur (Edit). Etirazın mətnini, ciddiliyini, fərziyyələri və ya əks mövqeyi dəyişsən və ya silsən, imza pozulur və yoxlama rədd edir (`TƏNQİD İMZASIZDIR`).
3. Hər etiraza cavab ver:
   - `accepted`: etiraz haqlıdır. Hesabatı dəyiş (nəticəni yumşalt, rəqəmi çıxar, ssenari əlavə et) və `response_note`-da nə dəyişdiyini yaz.
   - `partially`: qismən haqlıdır. Nəyi qəbul etdiyini və nəyi yox, yaz.
   - `rejected`: haqsızdır. Hansı sübuta görə, yaz. "Razı deyiləm" yetərli deyil.
4. `high` ciddilikli etiraz qəbul olunubsa, nəticə və tövsiyələr bölməsi dəyişməlidir. Dəyişmirsə, bu `accepted` deyil.
5. Hesabata `## Tənqid və əks mövqe` bölməsi əlavə et: ən zəif fərziyyə, əks mövqe, əsas etirazlar və cavabların. Rədd etdiyin etirazları da göstər ki, oxucu özü qərar versin.
6. Tənqiddən sonra əminlik səviyyəni yenidən yaz: yüksək / orta / aşağı və niyə.

`critique.json`-da `"author": "critic"` **məcburidir** (critic subagenti yazır); müəllifsiz və ya başqa müəllifli tənqid rədd edilir. Tənqidi **özün yazma**. `Agent` aləti bu sessiyada yoxdursa və ya critic işləmirsə, critique.json-a `"author": "self"` yaz: skript bunu müstəqil olmayan tənqid kimi rədd edir və istifadəçi bunu görür. Bunu gizlətmə.

## critique.json formatı
```json
{"author": "critic",
 "assumptions": [
   {"text": "Tələb növbəti üç ildə indiki tempdə artacaq", "weakest": true},
   {"text": "İdxal rüsumu dəyişməyəcək"}],
 "counter_case": "Bazar artıq doymuş ola bilər: artım qiymət artımından gəlir, həcm sabitdir.",
 "failure_cases": [{"text": "...", "source_url": "https://..."}],
 "objections": [
   {"text": "Bazar həcmi tək media mənbəyinə söykənir", "severity": "high",
    "response": "accepted", "response_note": "Rəsmi mənbə ilə təsdiq əlavə olundu, hər iki rəqəm göstərilir"}]}
```

## Skript nəyi məcbur edir
- tənqid faylı var; ən azı 3 etiraz; hər birində ciddilik, cavab və izahat;
- əks mövqe yazılıb; ən zəif fərziyyə işarələnib;
- hesabatda tənqid bölməsi var (başlıq: `## Tənqid və əks mövqe`, `## Critique and counter-case`, `## Критика и контраргументы` və ya `## Eleştiri ve karşı görüş`);
- rədd edilmiş `high` etirazlar `quality.md`-də "insan baxmalıdır" bölməsində göstərilir.

## Fərqli yanaşmaların tənqidi
Critic `readings.json`-u da yoxlayır: cavabı dəyişən yorum buraxılıb və ya zəif səbəblə atılıbmı, xülasə hansı yoruma cavab verdiyini deyirmi, sualdakı yanlış fərziyyə gizlənibmi. Buraxılmış yorum təklif olunursa, onu `"added_by": "main"` ilə `readings.json`-a əlavə et, ya araşdır (limit dolmayıbsa), ya da `dropped` səbəbini yaz.

Critic `angles.json`-u da yoxlayır və etiraz yazır: aşkar yanaşmanın buraxılması, eyni sübutun başqa adla təkrarlanması, divergence və ya boşluğun izahsız örtülməsi. Əminlik tək yanaşmaya söykənirsə, critic ən azı bir əlavə yanaşma təklif edir (`approach`, `question`). Təklif olunan yanaşma yeni raund kimi `angles.json`-a əlavə olunur və ayrıca researcher ilə araşdırılır.

Skript etirazın və ya cavabın **haqlı** olduğunu yoxlamır; bunu istifadəçi qərar verir.

## İstifadəçi fikir və ya plan təqdim edəndə
İstifadəçi öz ideyasını qiymətləndirməyi istəyirsə, onu razı salmağa çalışma. Güclü tərəfləri qısa, zəif tərəfləri konkret yaz. İdeya zəifdirsə, bunu açıq de və nəyin onu gücləndirəcəyini göstər.
