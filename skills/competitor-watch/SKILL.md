---
name: competitor-watch
description: Use when researching or periodically monitoring competitors in any market - their offers, prices, advertising, social media, reviews and hiring. Used together with research, which holds the fact and citation rules.
---

# Rəqib izləmə

> **Əvvəlcə `deepsearch-harness:research`.** Standart yolda bu skill yalnız **sual və meyar siyahısıdır**: faktlar `research` qaydası ilə (`ev/*.json`, `[[id]]`) yazılır. Aşağıdakı `coverage.json`, `findings.json`, `brief.json`, token, subagent və skript tələbləri yalnız istifadəçi audit səviyyəsi istəyəndə (`research-method`) qüvvədədir.

Hər rəqib üçün topla: rəsmi sayt (təklif, qiymət), illik hesabat və ya reyestr məlumatı (varsa), sosial media səhifələri, Meta Ad Library-də aktiv reklamlar, xəritə və mağaza rəyləri (reytinq, əsas şikayətlər), iş elanları (hansı istiqamətdə böyüyür), yerli elan və e-ticarət saytlarındakı təkliflər.

Qaydalar:
- Yalnız açıq məlumat. `robots.txt` və saytın qaydalarına əməl et, sorğular arasında gecikmə qoy.
- Yerli rəqibləri yerli dildə axtar; beynəlxalq siyahılar onları göstərmir.
- Birbaşa rəqiblərlə yanaşı əvəzediciləri də daxil et.
- Hər qiymət və rəqəm üçün `research-method`-dakı tapıntı formatını istifadə et; valyutanı göstər.
- Dövri izləmədə əvvəlki nəticəni `data/research.db`-dən oxu və yalnız dəyişiklikləri bildir.
