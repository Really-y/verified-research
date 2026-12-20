---
name: source-map
description: Use to decide where to get data for a given country or topic - official statistics, trade, company, legal, academic and international sources - and to discover and record primary sources for a country not yet mapped.
---

# Mənbə xəritəsi

1. Beynəlxalq və mövzu mənbələri: [references/global.md](references/global.md)
2. Ölkə mənbələri: `references/countries/<ISO2>.md` ([AZ](references/countries/AZ.md), [GE](references/countries/GE.md), [KZ](references/countries/KZ.md), [TR](references/countries/TR.md), [US](references/countries/US.md), [UZ](references/countries/UZ.md))
3. İş qovluğunda toplanmış ölkə faylları: `research-data/sources/<ISO2>.md`

"əlçatmaz" yazılan sayta yükləmə cəhdi etmə: real sessiyalarda bloklanan saytlara eyni araşdırmada onlarla cəhd olunurdu. "yoxlanılmayıb" statuslu mənbəni istifadə etməzdən əvvəl aç, işlədiyini təsdiqlə və statusu yenilə.

## Xəritəsi olmayan ölkə üçün
Fayl yoxdursa, əvvəlcə Wikidata-dan avtomatik qaralamanı işlət:
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/country_sources.py" <ISO2> --check --out research-data/sources/<ISO2>.md`
Sonra qaralamanı yoxla və tamamla (data formatlarını təsdiqlə, "tapılmadı" rollarını əl ilə axtar) və yalnız bundan sonra araşdır. Qaralama özü də yaradıla bilməsə, faylı əl ilə yarat (`research-data/sources/<ISO2>.md`). Hər sətir üçün qurumu tap, rəsmi saytını aç və nə formatda data verdiyini yaz:

1. Milli statistika qurumu
2. Mərkəzi bank
3. Gömrük və ya xarici ticarət statistikası
4. Şirkət reyestri
5. Rəsmi qanunvericilik bazası və rəsmi qəzet
6. Vergi orqanı və əsas sahə tənzimləyiciləri
7. Birja (varsa) və açıqlama sistemi
8. Əsas elan, e-ticarət və iş elanı saytları (qiymət və tələb göstəricisi kimi, aşağı etibarlılıq)

Axtarışı ölkənin rəsmi dilində apar. Qurumun rəsmi domenini təsdiqlə (hökumət domeni və ya beynəlxalq təşkilatın siyahısından keçid). Tapmadığın sətri "tapılmadı" yaz.

## Qaydalar
- Ölkə göstəricisi üçün əvvəlcə milli ilkin mənbə, sonra beynəlxalq təşkilat. Ölkələr arası müqayisə üçün əksinə: eyni metodla ölçülmüş beynəlxalq mənbə.
- Qeydiyyat tələb edən və ya avtomatik oxumağı qadağan edən mənbədən data çəkmə; hesabatın boşluqlar bölməsində qeyd et.
- PDF və Excel fayllarını yüklə və oxu, yalnız axtarış nəticəsindəki xülasəyə güvənmə.
