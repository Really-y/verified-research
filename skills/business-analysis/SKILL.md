---
name: business-analysis
description: Use for business analysis in any market - market sizing (TAM/SAM/SOM), competition, SWOT, PESTEL, Porter's five forces, unit economics, break-even, or evaluating a business idea. Used together with research, which holds the fact and citation rules.
---

# Biznes təhlili

> **Əvvəlcə `deepsearch-harness:research`.** Standart yolda bu skill yalnız **sual və meyar siyahısıdır**: faktlar `research` qaydası ilə (`ev/*.json`, `[[id]]`) yazılır. Aşağıdakı `coverage.json`, `findings.json`, `brief.json`, token, subagent və skript tələbləri yalnız istifadəçi audit səviyyəsi istəyəndə (`research-method`) qüvvədədir.

Çərçivələr: [references/frameworks.md](references/frameworks.md).

## Qaydalar
1. Suala uyğun 1–3 çərçivə seç və niyə seçdiyini bir cümlə ilə yaz. Hamısını birdən tətbiq etmə.
2. Hesabatda üç şeyi ayrı bölmələrdə saxla: **Faktlar** (mənbəli, yoxlanılmış), **Təhlil** (hansı faktlara əsaslandığı göstərilir), **Tövsiyələr** (əminlik səviyyəsi və əsas fərziyyələrlə).
3. Hər hesablamanı addım-addım göstər: düstur, giriş rəqəmləri, mənbələri. Hesablamanı kodla (Python) apar.
4. Hər nəticə üçün "bu nə vaxt yanlış olar?" sualına cavab yaz.
5. Data çatmırsa, çərçivəni yarımçıq doldurma: hansı xananın boş qaldığını və onu doldurmaq üçün nə lazım olduğunu yaz.
6. Hüquq, vergi və investisiya qərarları üçün yekun söz mütəxəssisindir; hesabatda qeyd et.

Faktları toplamaq üçün `research-method`, ölkə seçimi üçün `target-markets`.

Qərar çərçivəsi (`brief.json`) və bazar həcmi üçün iki üsul məcburidir: `research-method` (addım 0) və `market-research`.
