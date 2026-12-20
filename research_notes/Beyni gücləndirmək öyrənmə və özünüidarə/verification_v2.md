# Final verification of report v2 — 20 Dec 2026

Target: `reports/Beyni gücləndirmək öyrənmə və özünüidarə.md` (v2, commit 9aba7c4) and diff vs v1 (6dbfa5c).
Method: numbers that are new in v2 were found by a script that compares the numeric tokens in v2 with v1. Every new citation link in v2 was listed and checked. Each priority claim was checked against the primary source: PubMed E-utilities abstracts, PMC full-text XML (Cortese, Kreider, Antonio, Gordji-Nejad), OpenAlex and Crossref metadata, EFSA and NHS pages, and the UK SmPCs on medicines.org.uk. Line numbers refer to v2 after these edits.

## 1. New or changed claims

### Safety table and safety-related text

| Claim (location) | Verdict | Detail / source |
|---|---|---|
| Creatine standard dose 3–5 g/day (safety row) | VERIFIED | Kreider 2017 full text: "creatine stores can generally be maintained by ingesting 3–5 g/day" (PMC5469049) |
| Creatine: with kidney disease, only with a doctor | VERIFIED | Kreider 2017: "individuals with pre-existing renal disease consult with their physician prior to creatine supplementation" |
| Creatine "raises serum creatinine and can be misread as kidney problem" | FIXED | Old: "Qanda kreatinin göstəricisini qaldırır". New: "bir qədər qaldıra bilər". Kreider does not state this. The supporting source is Antonio et al. 2021 (PMID 33557850; increases usually within normal range, "exercise caution when using blood creatinine and estimated … GFR" in people who supplement). That citation was added. |
| Creatine: "Mədə narahatlığı, su hesabına çəki artımı ola bilər" | FIXED | Kreider says weight gain/water retention is "the only consistently reported side effect" and finds no support for GI upset at normal doses. Antonio 2021: GI distress with single doses >10 g. New text: "Ən çox rast gəlinən yan təsir su hesabına çəki artımıdır; 10 q-dan böyük tək doza mədə-bağırsaq narahatlığı verə bilər". |
| β-thalassemia carrier rate in Azerbaijan 4–8.6% | VERIFIED | Aliyeva 2020 abstract: "With the carrier rate of 4%-8.6%, β-thalassemia is one of the most prevalent hereditary disorders in Azerbaijan" (PMID 31755088) |
| Mandatory premarital hemoglobinopathy screening | VERIFIED | Mammadova 2024: "mandatory premarital screening and prenatal diagnosis" (PMID 39523367) |
| Iron row: thalassemia microcytosis mimics iron deficiency; hemochromatosis; keep from children | UNVERIFIABLE from the cited papers (standard clinical knowledge) | Kept. The "Əsas" cell now states which part each paper supports, plus "qalanı ümumi klinik qaydadır". |
| Modafinil weakens hormonal contraceptives; extra method during use and for 2 months after | VERIFIED, source added | The EMA 2010 press release does **not** mention contraception. The UK SmPC (Modafinil 100 mg, emc 4319) does: "Adequate contraception will require continuation of these methods for two months after…" (CYP3A4/5 induction). SmPC link added. |
| Stimulants are not taken with MAO inhibitors | VERIFIED, made precise, sources added | Methylphenidate SmPC (emc 102481) and lisdexamfetamine SmPC (Elvanse, emc 14091) both list as a contraindication use during MAOI treatment or within 14 days of stopping (hypertensive crisis). Text now says "…və onlar dayandırıldıqdan sonra 14 gün ərzində". |
| Caffeine + fluvoxamine / ciprofloxacin raise caffeine exposure (CYP1A2) | VERIFIED, sources added | Neither EFSA nor Drake (the row's only citations) covered this. Added Truong et al. 2025 (PMID 39870954): fluvoxamine "increased concentrations of caffeine". Added Healy et al. 1989 (PMID 2729942): ciprofloxacin raised caffeine half-life from 5.2 to 8.2 h and cut clearance by about 45%. |
| Caffeine "enerji içkilərini qəhvə ilə toplamayın" | FIXED (wording) | This was unclear ("don't add up"). New: "enerji içkisini qəhvə ilə eyni gündə içəndə dozaları toplayın". |
| EFSA: single dose ≤200 mg, ≤400 mg/day, pregnancy ≤200 mg/day; 100 mg near bedtime can affect sleep | VERIFIED | EFSA caffeine topic page (the efsajournal/4102 link is behind Cloudflare 403, but the topic page gives the same conclusions) |
| One cup (220 ml) of black tea ≈ 50 mg caffeine | VERIFIED | EFSA topic page: "A cup of black tea (220ml) 50mg" |
| Caffeine cut-off ≥6 h before bed (3 things, 2-week plan, protocol A, safety row) | VERIFIED + consistent | Drake 2013 (n = 12), labelled Orta. Same rule in all four places. |
| Fasting contraindications (diabetes on insulin/sulfonylurea, eating disorder, pregnancy, etc.) | UNVERIFIABLE from cited source; caveat added | Bamberg & Moreau 2025 studied healthy adults only and lists no contraindications. The "Əsas" cell now reads "Ümumi klinik ehtiyat qaydası; meta-analiz yalnız sağlam yetkinləri əhatə edib". |
| Bamberg & Moreau: "uşaqlarda nəticə daha pis idi" (line 149) | FIXED | The primary abstract (PMID 41182703) covers healthy **adults** only: 222 effect sizes, 3,484 participants, median 12 h, g = 0.02. It reports "modest reductions … for longer fasting intervals and for younger (vs. older) participants". It says nothing about children. The claim came from the v1 press-release citation, and that link now returns an empty page. New: "(g = 0.02); daha uzun aclıqda və daha gənc iştirakçılarda performans bir qədər aşağı düşdü". |
| Cold water: cold shock, drowning, arrhythmia | VERIFIED (abstract level) | Tipton 2017 abstract: cold-water immersion "as a precursor to drowning, cardiac arrest and hypothermia" (PMID 28833689). Full text not reachable (Wiley 403). |
| Cold water contraindications: uncontrolled hypertension, pregnancy, Raynaud, cold urticaria | UNVERIFIABLE; softened | Not in the reachable Tipton text. Changed from "…varsa etməyin" to: heart disease → don't; the others → "əvvəlcə həkimlə danışın". The cell is marked "əks-göstərişlər ümumi klinik ehtiyatdır". |
| Antidepressant: do not stop without your doctor (line 145 + safety row) | VERIFIED (present in both places) | Advice line requested by critique C5. |
| tDCS single session: no reliable effect on working memory (line 191, safety row) | FIXED (wrong paper) | PMID 25448853 is Horvath et al. 2015 *Neuropsychologia*, about **neurophysiological** outcomes, not cognition. The critique's suggested replacement was itself the wrong Horvath paper. The correct source is Horvath, Forte & Carter 2015, *Brain Stimul* (PMID 25701175): "no effect on any working memory outcome". Link replaced in both places. |
| Emergency numbers 112 (unified) and 103 (ambulance) | VERIFIED (secondary) | The Wikipedia list of emergency numbers, citing the Ministry of Emergency Situations portal, gives Azerbaijan: 112 or 103 for ambulance |

### Trials and meta-analyses

| Claim | Verdict | Detail / source |
|---|---|---|
| Whitfield 2022: 56 studies, n = 2,931, g = 0.15; WM 0.23, EF 0.15; no attention effect; only vs passive controls (line 153, ranking row 11) | VERIFIED | PMID 34350544: "g = 0.15 … executive function (g = 0.15) and working memory (g = 0.23) only … outperformed inactive, but not active comparators" |
| Cortese 2018: modafinil adults SMD 0.16 (−0.28–0.59), children 0.62; amphetamines adults 0.79, MPH 0.49 | VERIFIED | PMC6109107 Table 1: modafinil clinicians' ratings −0·62 (−0·84 to −0·41) in children and 0·16 (−0·28 to 0·59) in adults; adults: amphetamines −0·79, methylphenidate −0·49. Text: "except modafinil in adults" |
| LIFE: 1,635 sedentary older adults, 24 months, no cognitive improvement | VERIFIED | PMID 26305648. Note: subgroup ≥80 y and low baseline physical function had better executive-function change (P = .01 interaction); not in report, acceptable. |
| DAPA: 494 with dementia; exercise group slightly worse | VERIFIED | PMID 29769247: ADAS-cog difference −1.4 (−2.6 to −0.2), "greater cognitive impairment in the exercise group" |
| ACTIVE 20-y: HR 0.75 (0.59–0.95) with boosters, 1.01 without; no memory/reasoning effect | VERIFIED | PMID 41669119 |
| ACTIVE: co-author has financial tie to company selling training | VERIFIED | The PubMed COI statement says K. Ball consults for and owns stock in Posit Science, which markets the speed-training software. The Johns Hopkins link returns 403 from here. |
| "Keller et al. 2024", 642 tests, d 0.27–0.66, larger with if–then format, motivation, rehearsal (line 227; critique M1) | FIXED (author attribution) | The numbers are VERIFIED. But Crossref and OpenAlex give the DOI 10.1080/10463283.2024.2334563 as **Sheeran, Listrom & Gollwitzer 2024**, *Eur Rev Soc Psychol*, "The when and how of planning…". "Keller et al." came from critique_scientific.md. Citation label corrected in the report and in changelog_v2.md. |
| Lim & Dinges 2010: g 0.776, 70 articles | VERIFIED | PMID 20438143 |
| Hampshire 2024: ~6 IQ points in persistent symptoms | VERIFIED (derived) | −0.42 SD × 15 = 6.3 IQ points (PMID 38416429) |
| Milkman 2021: 61,293; 54 interventions; 45% raised visits 9–27%; 8% lasting | VERIFIED | PMID 34880497 |
| Hagger 2016: 23 labs, N = 2,141, d = 0.04; Vohs 2021: k = 36, N = 3,531, d = 0.06 | VERIFIED | PMIDs 27474142, 34520296 |
| Hofmann 2012 sentence: "ən çox uğursuzluq media və iş istəklərində idi" | FIXED (citation) | That phrase is in Hofmann, Vohs & Baumeister 2012 (PMID 22547657), not in the cited JPSP paper (22149456). The second citation was added. |
| Snitz 2009 GEM: 3,069, no domain differed | VERIFIED | PMID 20040554 |
| Lehtonen 2018: 152 studies, no advantage after bias correction | VERIFIED | PMID 29494195 |
| Srámek 2000: plasma dopamine +250% at 14 °C | VERIFIED | PMID 10751106 |
| Daviet 2022: 36,678; association at 1–2 units/day | VERIFIED | PMID 35246521 |
| NHS: 1 UK unit = 8 g (10 ml) pure alcohol | VERIFIED | nhs.uk: "One unit equals 10ml or 8g of pure alcohol" |
| Gordji-Nejad 2024: >20 g single dose | VERIFIED | PMC10902318: 0.35 g/kg single dose (>20 g above ~57 kg) |
| Loneliness HR 1.306, N = 608,561 | VERIFIED | PMID 39802418 |
| Wittbrodt 2018: impairment beyond 2% body-mass loss | VERIFIED | PMID 29933347 |
| Guest 2021 (ISSN caffeine) gives no wake-time timing advice | VERIFIED | PMID 33388079: timing is only pre-exercise (60 min) |
| Inzlicht & Schmeichel 2012: motivation/attention shift | VERIFIED (abstract level) | PMID 26168503 |
| Stothart 2015, Sana 2013, Saito & Plonsky 2019, Wohl 2010, Science 2016 (Lumosity), Bisra 2018 DOIs | VERIFIED (links resolve to the right papers) | OpenAlex/Crossref metadata |
| POINTER 0.029 SD/yr | VERIFIED | PMID 40720610. "38 komanda görüşü" is not in the abstract and was carried from v1, so it is not re-checked. |
| SCORE 49.3% papers / 55.1% claims; OSC 36% | VERIFIED | fact_check.md 10b (Nature 2026); OSC 2015 is well known |

### "2 dəqiqəlik xülasə", "Yalnız 3 şey", "İlk 2 həftə"

| Claim | Verdict | Detail |
|---|---|---|
| "özünüzü yoxlayın və təkrarları günlərə yayın … 26%-dən 68%-ə qalxdı" (summary) and ranking row 2 "həftəlik yaddaş 26% → 68%" placed next to "yenidən oxumağa qarşı" | FIXED (framing) | Rawson & Dunlosky 2022 compares one correct recall in each of 3 spaced sessions (68%) with 3 correct recalls in 1 session (26%). Both arms use retrieval, so neither is re-reading. Summary now reads: "materialı bir seansda yox, 3 ayrı seansda xatırlamaq … 26%-dən 68%-ə qaldırdı". Ranking row now says "1 seans əvəzinə 3 ayrı seans". |
| B2 ≈ 500–600 guided hours → "gündə 1 saatla 1.5–2 il" (summary, line 121) | FIXED (arithmetic) | 500–600 h ÷ 365 h/yr = 1.4–1.6 yr. Changed to "təxminən 1.5 il, fasilələrlə daha çox" in both places. Cambridge B2 500–600 is from v1 (fact-checked). |
| Chinese/Arabic professional "6 ildən çox" | VERIFIED (arithmetic) | 2,200 h ÷ 365 = 6.0 yr |
| Sleep ≥7 h; caffeine ≥6 h; 15-min SRS; 25–50-min phone-free block; if–then plan; 10–20-min walk | VERIFIED / consistent | All agree with the body and the protocols. The phone-free block of 25–50 min sits inside protocol D's 25–90 min. Exercise is not oversold (plan only). |
| "Protokollar … bütöv paket kimi heç vaxt sınanmayıb" | VERIFIED | Consistent with Mənbələr və metod |

## 2. Critique_scientific.md: C1–C5 and M1–M13 status

| Item | Status in v2 | Action now |
|---|---|---|
| C1 Mindfulness | Fixed (line 153, ranking row 11) | — |
| C2 Cortese modafinil adults vs children | Fixed (line 187) | — |
| C3 Mayer / Cromley & Chen | Fixed (line 89; no longer called "independent"; multimedia principle among largest; VR null) | — |
| C4 Ultradian | Fixed (myths row; "Mif (qayda kimi), mexanizm kimi yox") | — |
| C5 Safety omissions (creatine, fasting, cold, iron/β-thal, modafinil–contraception, CYP1A2, meditation, antidepressant line) | All rows present | Rows corrected for sourcing (see §1). Creatine, caffeine and modafinil rows now carry primary sources. Fasting, cold and iron rows say which part is general clinical caution. |
| M1 Cross & Sheffield → 642-test meta-analysis | Fixed, but misattributed to "Keller et al." | Author label corrected to Sheeran, Listrom & Gollwitzer 2024 |
| M2 Pan & Rickard bias correction | Fixed (line 83) | — |
| M3 Newbury bias and low power | Fixed (line 131 + ranking row 1) | — |
| M4 Hofmann limited-resource counter-finding | Fixed (line 219, myths row) | Citation for "media və iş" added |
| M5 Kornell & Bjork 83% / 85% | Fixed (line 91) | — |
| M6 Sala & Gobet 0.34/0.16/0.12 | Fixed (myths row "Beyin oyunları") | — |
| M7 "76%" and "~50% uzun" | Both removed; Bowman text now uses the authors' "4 baldan çox" wording | — |
| M8 Caffeine timing | Fixed: 6 h everywhere | — |
| M9 Creatine for sleep deprivation | Removed from ranking ("tövsiyə olunmur") | — |
| M10 Labels (Səs → Orta; exercise before work → Orta; omega-3 → Zəif/şərti; cold bath → "Rəqəm doğru, nəticə yanlış") | All four fixed | — |
| M11 Norris & Ortega explicit vs implicit instruction | Fixed (line 101, myths row) | — |
| M12 Saito & Plonsky measurement framing | Fixed (line 107) | — |
| M13 Prevagen (no "nationwide ban", no "8 claims") | Fixed (line 179) | — |

Minor items m1–m15 were also checked: all addressed or removed. Sauna, flow citation, Wikipedia and Anki "1,700 cards" were removed; Snitz, B12, CPAP, 8%, d 0.91/0.53, chronotype 80%, Hamada, nicotine, VITAL and Steel were corrected. The critique's §6 internal contradictions (POINTER vs multivitamin, omega-3, vitamin D, caffeine, creatine, noise, ego depletion, SRS grade) are resolved in v2.

**Note:** two errors came from the critique itself and were carried into v2: the "Keller et al." attribution and the wrong Horvath PMID (25448853). Both are now corrected.

## 3. Internal consistency

- Caffeine cut-off: "≥6 h before bed (~17:00 for 23:00)" is the same in the summary, 2-week plan, protocol A and safety table. The n-of-1 example (12:00 vs 17:00) is a test design, not a rule. OK.
- Creatine: ranking ("Yuxusuzluq üçün tövsiyə olunmur. Böyrək xəstəliyində yalnız həkimlə"), body and safety row agree. OK.
- Fasting: the body points to the safety table. The Ramadan note is labelled "sınanmayıb". The protocol header mentions Ramadan. OK.
- Exercise label: Orta for cognition everywhere (ranking, body, protocol A). OK.
- If–then: Güclü, with real-life effect stated as small-to-medium, in ranking, body and protocol D. OK.
- Mindfulness: ranking and body both give WM 0.23 and no attention effect. OK.
- Iron d 0.53, depression d 0.52–0.61, Lumosity $2 M, the Hofmann counter-finding and ego-depletion labels are the same everywhere. OK.
- Terminology: "etibarlılıq" was used both for evidence certainty and for "etibarlılıq intervalı" (CI). For certainty it is now "sübutun etibarlılığı" (ranking row 6, Noetel sentence, Xu creatine sentence), so it no longer clashes with the CI term in the glossary.

## 4. Azerbaijani language fixes in new sections

- 2-week plan: "Telefonun adapterini" → "Telefonun şarj cihazını"; "Kartları etdim?" → "Kartları təkrarladım?".
- Caffeine safety row: "enerji içkilərini qəhvə ilə toplamayın" (unclear) → "enerji içkisini qəhvə ilə eyni gündə içəndə dozaları toplayın".
- Glossary, "Necə oxumalı", "Mənbələr və metod" and the other safety rows were read and no obvious errors were found. The emergency block wording is fine.
- One sentence was added to "Mənbələr və metod" saying the new and changed figures and safety rows were re-checked against primary sources.

## 5. Not re-checked / left as is

- Claims unchanged from v1 and already covered by fact_check.md or by the critique's 46-item spot-check. Examples: Drake 41 min (p = 0.08), Lally, Singh "23%", Castelo 467/266, POINTER "38 meetings".
- The EMA page does not name Stevens–Johnson syndrome. It speaks of "skin or hypersensitivity reactions", and the SmPC is where SJS appears. Wording carried from v1 and left.
- fact_check.md says "23 figure groups" in its takeaway but numbers 22. The report's "22 rəqəm qrupu" follows the table.

## Residual risks

The main remaining risk is in the safety table. Several contraindication lists are standard clinical caution and have no primary source in the report: fasting in diabetes, eating disorders and pregnancy; cold-water immersion with hypertension, pregnancy, Raynaud's and cold urticaria; and iron with hemochromatosis or thalassemia trait mimicking iron deficiency. They are now labelled as such, but a clinician should review them before publication. The full text of Tipton 2017 could not be reached, and the Johns Hopkins, EFSA-journal and APA press-release pages returned 403 or empty content; equivalent primary or official sources were used where available. Two citation errors came from the earlier scientific critique itself (a misnamed meta-analysis and a wrong tDCS paper). Other critique-suggested citations that were not re-opened here may carry similar slips. Azerbaijani-specific facts remain unconfirmed and are flagged in the report's limitations: drug scheduling, local availability of CBT-I and ADHD assessment, and a national mental-health hotline. Finally, the Bamberg & Moreau finding is now stated as in the abstract ("younger vs older"); whether "younger" means children or young adults could not be checked without the full text.
