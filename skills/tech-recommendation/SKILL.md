---
name: tech-recommendation
description: Use when the user asks which technology, tool, vendor, stack, architecture or equipment to choose, or asks for a technical recommendation, comparison, migration or build-vs-buy decision ("which database should we use", "X or Y for our case", "hansı texnologiyanı seçək"). Used together with research, which holds the fact and citation rules.
---

# Texnologiya tövsiyəsi

> **Əvvəlcə `deepsearch-harness:research`.** Standart yolda bu skill yalnız **sual və meyar siyahısıdır**: faktlar `research` qaydası ilə (`ev/*.json`, `[[id]]`) yazılır. Aşağıdakı `coverage.json`, `findings.json`, `brief.json`, token, subagent və skript tələbləri yalnız istifadəçi audit səviyyəsi istəyəndə (`research-method`) qüvvədədir.

Texniki müqayisə (`technical`) faktları toplayır. Tövsiyə isə **qərardır**: tələblərdən başlayır və şərtlidir ("əgər A, onda X").

## Əhatə siyahısı (`"type": "tech_recommendation"`, skript məcbur edir)
| Açar | Sual |
|---|---|
| `requirements` | İstifadəçinin halı: yük, data həcmi, komanda bacarığı, büdcə, mövcud sistemlər, uyğunluq tələbləri. Verilməyibsə, fərziyyə kimi yaz və nəticənin ondan necə asılı olduğunu göstər |
| `candidates` | 3–5 real namizəd və niyə onlar; kənarda qalanlar bir cümlə ilə |
| `versions_support` | Hər namizədin cari versiyası, buraxılış tarixi, dəstəyin bitmə tarixi |
| `fit_comparison` | Eyni meyarlarla müqayisə cədvəli: funksiya, miqyas, əməliyyat yükü |
| `security` | Məlum zəifliklər (**eyni dövr və eyni sayma üsulu ilə**), düzəliş sürəti, ən ciddi açıq zəiflik |
| `performance` | Benchmark-lar: kim ölçüb, hansı aparat, versiya və yüklə. Satıcının öz ölçməsi 3-cü səviyyədir |
| `ecosystem_maturity` | İcma, buraxılış tezliyi, işə götürmə bazarı, idarə olunan xidmətlər, inteqrasiyalar |
| `cost_tco` | Lisenziya, infrastruktur, əməliyyat, miqrasiya və təlim xərci: 3 illik ümumi sahiblik xərci (TƏXMİN, düsturla) |
| `licensing_lockin` | Lisenziya şərtləri, satıcıdan asılılıq, çıxış yolu |
| `risks` | Satıcı riski, yol xəritəsi, sanksiya və ixrac nəzarəti, komandanın öyrənmə riski |
| `decision` | Şərtli tövsiyə və onu dəyişən şərtlər; ilk sınaq (proof of concept) üçün nə ölçülməlidir |

## Qaydalar
1. **Versiya və tarix hər faktda.** Köhnə versiyanın sənədi və ya 2 ildən köhnə benchmark işarələnir.
2. **Müqayisə pəncərəsi eyni olmalıdır.** Zəiflik sayını bir namizəd üçün bir buraxılışdan, digəri üçün iki aydan götürmə. Eyni olmursa, müqayisə cümləsi yazma, fərqi izah et.
3. **Xülasə datanın ən pisini gizlətməməlidir.** "Ən yüksək CVSS" yazmazdan əvvəl bütün siyahını kodla sırala.
4. **Satıcı iddiası fakt deyil.** "Ən sürətli", "sənaye lideri" kimi ifadələri müstəqil ölçmə ilə təsdiqlə və ya satıcı iddiası kimi göstər.
5. **Benchmark yoxdursa, "tapılmadı" yaz** və istifadəçinin öz yükü ilə nəyi ölçməli olduğunu göstər. Performans üstünlüyü uydurma.
6. **Tövsiyə şərtlidir.** Tək qalib yox: "idarə olunan xidmətdə X; özünüz idarə edirsinizsə və komanda kiçikdirsə Y". Hər şərtin hansı tapıntıya söykəndiyini göstər.
7. **Avadanlıq və fiziki texnika** üçün də eyni siyahı: `versions_support` model və istehsal ili, `security` təhlükəsizlik sertifikatları və geri çağırışlar, `ecosystem_maturity` servis şəbəkəsi və ehtiyat hissələri (ölkədə).

## Təhlil
- **Çəkili qərar matrisi:** meyarlar tələblərdən çıxır, çəkilər göstərilir, bal kodla hesablanır; çəkilər dəyişəndə qalib dəyişirmi (həssaslıq).
- **TCO cədvəli:** 3 il, üç ssenari (kiçik, gözlənilən, böyük yük).
- **Qərarı dəyişən şərtlər:** hansı yeni fakt tövsiyəni əksinə çevirər.
- **Miqrasiya yolu:** addımlar, geri qayıtma imkanı, ən riskli addım.

Mənbələr və statusları: `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/regions.md` (Texnologiya bölməsi): endoflife.date, NVD, OSV, deps.dev açarsız JSON verir. Subagent: `researcher` (`Sahə: technical`).
