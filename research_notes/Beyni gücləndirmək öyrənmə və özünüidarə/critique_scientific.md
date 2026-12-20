# Adversarial scientific review — "Beyni həblə deyil, sistemlə gücləndirin"

Reviewer: independent adversarial reviewer. Date: 20 Dec 2026.
Target: `/home/user/verified-research/reports/Beyni gücləndirmək öyrənmə və özünüidarə.md` (259 lines).
Scope: claims **not** already covered by `fact_check.md` (its 22 figure groups were taken as verified and not re-checked).
Method: every flagged number was re-read against the primary abstract or full text (NCBI E-utilities `efetch` for PubMed/PMC, Europe PMC, OpenAlex, publisher pages). Line numbers refer to the current file.

**Headline verdict.** The report is unusually careful by popular-science standards and most of its figures survive checking. But it has **five claims that are simply wrong against the primary source**, **three places where the cited paper contradicts or does not contain the sentence it is attached to**, a **systematic asymmetry in how generously effect sizes are labelled**, and a **safety section that omits the contraindications that matter most for its own recommendations** (creatine, fasting, cold exposure, iron in a β-thalassemia-endemic country, modafinil–contraceptive interaction). The methodological promise in line 5 — *"Rəqəmlər arasında ziddiyyət olanda ilkin mənbəyə qarşı yoxlanmış dəyər götürülüb"* — was not kept in at least five places.

---

## 1. CRITICAL

### C1. Mindfulness numbers are wrong and the direction is reversed (line 75, and ranking row 11, line 27)

**Quote (line 75):** *"Mindfulness sağlam yetkinlərdə koqnisiyaya kiçik təsir edir: ümumi **g = 0.2**, diqqət 0.18, icra nəzarəti 0.18; **işçi yaddaşa təsiri yoxdur** ([Whitfield et al. 2021])."*
**Quote (line 27, ranking):** *"Mindfulness, nəfəs, təbiət, sosial əlaqə | Diqqətə kiçik təsir (g ≈ 0.15–0.2)."*

**Problem.** Whitfield et al. (Neuropsychol Rev 2022;32:677–702, 56 studies, n = 2,931; 45 meta-analysed) report the opposite pattern. Verbatim from the abstract: *"the summary effect size for all studies … was small in magnitude (g = 0.15; [0.05, 0.24]). Across subgroup analyses of individual cognitive domains/subdomains, MBPs outperformed comparators for **executive function (g = 0.15 [0.02, 0.27]) and working memory outcomes (g = 0.23 [0.11, 0.36]) only**."* So: overall is **0.15, not 0.2**; **working memory was the single largest and clearly significant domain**, not null; and **attention was not among the significant domains**, so "diqqət 0.18" has no basis in this paper. The report inverts the one domain the paper actually supports and attributes the effect to the one it does not. The ranking table then markets the method as a *diqqət* intervention — the exact claim the evidence does not support.

**Evidence:** https://pubmed.ncbi.nlm.nih.gov/34350544/

**Fix (line 75):**
> *"Mindfulness proqramları yetkinlərdə koqnisiyaya kiçik təsir edir: 56 tədqiqatın (n = 2,931) meta-analizində ümumi effekt **g = 0.15** (95% EI 0.05–0.24) idi. Alt sahələr arasında yalnız **işçi yaddaş (g = 0.23)** və **icra funksiyası (g = 0.15)** üçün effekt əhəmiyyətli çıxdı; diqqət üçün əhəmiyyətli effekt tapılmadı. Fayda yalnız passiv nəzarət qrupları ilə müqayisədə göründü, aktiv nəzarətlə yox ([Whitfield et al. 2022](https://pubmed.ncbi.nlm.nih.gov/34350544/))."*

**Fix (line 27 ranking cell):**
> *"İşçi yaddaşa kiçik təsir (g ≈ 0.23); diqqətə əhəmiyyətli təsir tapılmayıb. Əhval və stress üçün daha faydalıdır."*

---

### C2. "Modafinil DÇHS-də plasebodan yaxşı deyil" is wrong as written (line 90)

**Quote:** *"Maraqlıdır ki, **modafinil DÇHS-də plasebodan yaxşı deyil** ([Cortese et al. 2018])."*

**Problem.** Cortese et al. (Lancet Psychiatry 2018;5:727–38, 133 RCTs) found modafinil **efficacious in children/adolescents** — SMD −0.62 (95% CI −0.84 to −0.41) on clinicians' ratings and −0.76 (−1.15 to −0.37) on teachers' ratings — and **not efficacious in adults only**: SMD **0.16 (−0.28 to 0.59)**. The paper's own summary says *"All medications we included … (**except modafinil in adults**) were more efficacious than placebo."* The report drops the age qualifier and turns an adult-specific null into a blanket one. In a document that elsewhere warns about modafinil, getting this backwards on children matters.

**Evidence:** https://pmc.ncbi.nlm.nih.gov/articles/PMC6109107 (Table 1)

**Fix:**
> *"Maraqlıdır ki, modafinil **böyüklərdə** plasebodan yaxşı deyil (SMD 0.16, 95% EI −0.28–0.59), halbuki uşaq və yeniyetmələrdə effektlidir (SMD −0.62) ([Cortese et al. 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6109107))."*

---

### C3. The "söz + şəkil" comparison is an apples-to-oranges artefact (line 40)

**Quote:** *"'Söz + şəkil' prinsipi üçün müəllifin öz icmalı median d ≈ 1.35 göstərir ([Mayer]), **müstəqil meta-analiz isə cəmi g = 0.37 tapıb** ([NSF PAR]). **Bu fərq müəllifin öz təxminlərinin şişirdildiyini göstərir.**"*

**Problem.** The PAR record is Cromley & Chen, *"A meta-analysis of Richard Mayer's multimedia learning research"* (Educational Research Review 2025;49), 92 articles / 181 studies / 591 effects **by Mayer himself**. Its g = 0.37 is the **pooled effect across all nine design principles and all media types** (including virtual reality, which was null, and games/simulations, which were inconsistent) — not the multimedia principle. The same paper lists the **multimedia principle among the principles with the *largest* effects**, and says text-plus-diagram effects were "large and consistent." So (a) 0.37 is not the comparable quantity to Mayer's 1.35, (b) a meta-analysis *of Mayer's own corpus* is not an independent test of Mayer's estimates, and (c) the conclusion drawn — that Mayer inflated his numbers — does not follow from the data cited. It is the report's own worst error of the kind it elsewhere warns against (comparing incommensurable estimates).

**Evidence:** https://par.nsf.gov/biblio/10637927 ; https://doi.org/10.1016/j.edurev.2025.100730

**Fix:**
> *"'Söz + şəkil' prinsipi üçün Mayerin öz icmalı median d ≈ 1.35 göstərir ([Mayer](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)). Mayerin 92 məqaləsini (181 tədqiqat, 591 effekt) birləşdirən müstəqil təhlildə isə **bütün dizayn prinsipləri və bütün media növləri üzrə ümumi effekt g = 0.37** idi; multimedia prinsipi bu təhlildə ən böyük effektli prinsiplər sırasında qaldı, virtual reallıq üçün isə effekt tapılmadı. Effektin illik azalma meyli də qeydə alınıb ([Cromley & Chen 2025](https://par.nsf.gov/biblio/10637927)). Deməli, prinsip real, amma orta effekt dizayndan və mühitdən çox asılıdır."*

---

### C4. The "90 dəqiqəlik ultradian" myth is sourced to a paper that supports ultradian cycles (lines 119 and 201)

**Quote (line 201, myths table):** *"'90 dəqiqəlik ultradian fokus dövrləri var' | Yuxu dövrlərindən çıxarılmış ekstrapolyasiyadır; **heç bir sınaq dəstəkləmir** ([PubMed 7870505])."*

**Problem.** PMID 7870505 (Okawa/Kobayashi-type EEG study, 10 male students measured every 15 min for 9 h) **found** ultradian fluctuation: *"Spectral analysis indicated that the former fluctuated at a rate of 12 cycles per day (corresponding to basic rest-activity cycle) … thereby **supporting the multioscillator hypothesis of ultradian rhythm**."* Citing it for "no trial supports this" is a direct contradiction between claim and source. The *defensible* criticism is different: waking BRAC-like rhythms exist in EEG and self-report, but **no trial shows that scheduling work in 90-minute blocks improves learning or output**, and 12 cycles/day is ~120 min, not 90.

**Evidence:** https://pubmed.ncbi.nlm.nih.gov/7870505/

**Fix (both places):**
> *"Oyaqlıq zamanı ultradian dalğalanmalar (təxminən 2 saatlıq, günə ~12 dövr) EEG və subyektiv ölçülərdə qeydə alınıb ([PubMed 7870505](https://pubmed.ncbi.nlm.nih.gov/7870505/)). Amma 'iş blokunun 90 dəqiqə olmalıdır' qaydası bundan çıxarılmış ekstrapolyasiyadır: **90 dəqiqəlik blokların məhsuldarlığı və ya öyrənməni yaxşılaşdırdığını göstərən nəzarətli sınaq yoxdur**."* → Label: **Mif (qayda kimi), mexanizm kimi yox.**

---

### C5. Safety section omits the contraindications its own protocols create

The safety table (lines 94–103) covers caffeine, iron/B12/D, nootropic blends, stimulants, microdosing, ashwagandha, tDCS and a generic "talk to a doctor" line. It omits every one of the following, each of which attaches to something the report actively recommends:

| Recommended in report | Missing safety content | Source |
|---|---|---|
| **Kreatin** (ranking row 12, line 28; recommended for "yuxusuzluq zamanı") | No dose, no duration, no caution for **chronic kidney disease**; no note that creatine **raises serum creatinine and can be misread as renal impairment** on a routine panel; GI upset and water-weight gain. Recommending it for sleep deprivation rests on a single >20 g single-dose study whose own author advises against it (the report says so in line 84 but still puts it in the ranking table). | [ISSN position stand, Kreider et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28615996/) |
| **Qısa aclıq / fasting** (line 74) | No contraindications at all: type 1/type 2 diabetes on insulin or sulfonylureas (hypoglycaemia), eating-disorder history, pregnancy and breastfeeding, underweight, adolescents, medications that must be taken with food. The report's own cited meta-analysis authors caution that *people with health conditions, children, and those fasting for extended periods may still experience negative effects*. | [Bamberg & Moreau 2025, Psychol Bull 151(9):1147–69](https://pubmed.ncbi.nlm.nih.gov/41182703/) |
| **Soyuq məruz qalma** (line 76; only the dopamine claim is debunked) | No safety line whatsoever. Cold-water immersion carries the **cold-shock response** (gasp reflex, hyperventilation, drowning risk), **arrhythmia** in people with cardiac disease or long-QT, and is inadvisable in uncontrolled hypertension, pregnancy, Raynaud's and cold urticaria. Debunking the benefit without stating the hazard is the wrong half of the message. | [Tipton et al. 2017, Exp Physiol 102:1335–55 "Cold water immersion: kill or cure?"](https://pubmed.ncbi.nlm.nih.gov/28833689/) |
| **Dəmir** (lines 97, 227) | The report says "Analizsiz dəmir qəbul etməyin" — good — but omits the single most relevant confound for an Azerbaijani reader: **β-thalassemia trait has a carrier rate of 4–8.6% in Azerbaijan** and produces microcytosis that mimics iron deficiency. Iron given on a low MCV without ferritin is useless and risks overload. Also missing: hereditary hemochromatosis, and that accidental iron overdose is a leading cause of paediatric poisoning. | [Aliyeva et al. 2020, Ann Hum Genet 84:249–58](https://pubmed.ncbi.nlm.nih.gov/31755088/); [Mammadova et al. 2024, Hemoglobin 48:353–6](https://pubmed.ncbi.nlm.nih.gov/39523367/) |
| **Modafinil / stimulyatorlar** (lines 90, 99) | No drug-interaction content. The highest-impact omission: **modafinil induces CYP3A4 and reduces the efficacy of hormonal contraceptives** (EMA requires alternative contraception during and for two months after use). Also missing: stimulants + MAOIs (contraindicated), serotonergic combinations, pre-existing cardiovascular disease, and the fact that the report's own research notes flag this gap as unsourced. | [EMA modafinil review](https://www.ema.europa.eu/en/news/european-medicines-agency-recommends-restricting-use-modafinil) |
| **Kofein** (lines 82, 96) | EFSA limits are given, but not interactions: **CYP1A2 inhibitors (fluvoxamine, ciprofloxacin)** multiply caffeine exposure; also arrhythmia, anxiety disorders, and stacking with pre-workout/energy drinks. | [EFSA 2015 opinion](https://www.efsa.europa.eu/en/efsajournal/pub/4102) |
| **Gündəlik meditasiya** (protocol A, line 138) | The report cites Van Dam et al. on under-monitoring of adverse experiences (line 75) but gives no warning in the protocol that prescribes daily practice. | [Van Dam et al. 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC5758421) |
| **Exercise vs antidepressants** (line 72) | The exercise-vs-SSRI comparison (−0.62 vs −0.26) is presented in a way a reader can act on. There is no "do not stop a prescribed antidepressant without your doctor" line anywhere near it; the n-of-1 safety note is 160 lines away. | [Noetel et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10870815/) |

**Fix:** add the eight rows above to the safety table (lines 94–103), and move a one-line "resept dərmanını həkimsiz dayandırmayın" warning into §line 72.

---

## 2. MAJOR

### M1. Cross & Sheffield 2019 does not support the sentence it is attached to (line 111)

**Quote:** *"Yeni, daha yaxşı nəzarətli tədqiqatlar isə daha kiçik rəqəmlər verir, ona görə real həyatda ~0.3–0.5 gözləyin ([Cross & Sheffield 2019](https://pubmed.ncbi.nlm.nih.gov/30879403/))."*

**Problem.** Cross & Sheffield is a meta-analysis of **mental contrasting** (g = 0.28 at ≤4 weeks; MCII g = 0.28), not of implementation intentions, and its notable finding is that **adding implementation intentions did *not* further strengthen mental contrasting**. It cannot be cited as "newer, better-controlled studies of if–then plans give smaller numbers." A live, correct source for exactly the claim the report wants now exists: Keller, Bieleke, Wolff & Gollwitzer (2024), **642 independent tests**, d between **.27 and .66** depending on outcome, with larger effects for genuine if–then format, high motivation and rehearsed plans.

**Evidence:** https://doi.org/10.1080/10463283.2024.2334563 ; https://pubmed.ncbi.nlm.nih.gov/30879403/

**Fix:**
> *"Daha yeni və daha geniş sintezdə — 642 müstəqil test — effekt nəticə növünə görə **d = 0.27–0.66** arasında dəyişir; plan həqiqətən 'əgər–onda' formatında olanda, motivasiya yüksək olanda və plan təkrarlananda effekt daha böyükdür ([Keller et al. 2024](https://doi.org/10.1080/10463283.2024.2334563)). Ona görə real həyatda ~0.3–0.5 gözləyin."*

### M2. Pan & Rickard's publication-bias finding is dropped — the one that reverses the conclusion (line 36)

**Quote:** *"testləşdirmənin faydası yeni sual növlərinə yalnız müəyyən şərtlərdə keçir … Bu halda keçid d ≈ 0.40 olur ([Pan & Rickard 2018])."*

**Problem.** d = 0.40 is the **uncorrected overall** transfer effect (192 effect sizes, 122 experiments, N = 10,382). The abstract then says: *"In two assessments for publication bias using PET-PEESE and various selection methods … the **intercept predictions were substantially reduced, often indicating no positive transfer** when none of the aforementioned [moderators] …"*. For a report whose third organising principle is the replication crisis (line 13), silently using the pre-correction number for the single claim most likely to be inflated is inconsistent with its own stated method.

**Evidence:** https://pubmed.ncbi.nlm.nih.gov/29733621/

**Fix:** append — *"Düzəlişsiz ümumi keçid effekti d = 0.40-dır, amma dərc qərəzinə görə düzəliş ediləndə (PET-PEESE) bu rəqəm əhəmiyyətli dərəcədə kiçilir və bir sıra şərtlərdə **müsbət keçid ümumiyyətlə qalmır**. Keçid ən çox cavab formatı uyğun olanda və rəy veriləndə görünür ([Pan & Rickard 2018](https://pubmed.ncbi.nlm.nih.gov/29733621/))."*

### M3. Newbury's own publication-bias and power warnings are omitted — from the #1 ranked lever (lines 17, 68)

**Quote (ranking row 1):** *"Öyrənmədən əvvəlki yuxusuzluq yeni materialın yadda qalmasını orta-böyük ölçüdə pisləşdirir (g 0.621)."*

**Problem.** The source's abstract ends: *"**Egger's tests for funnel plot asymmetry suggested significant publication bias in both meta-analyses. Statistical power was very low in most of the analyzed studies.** Highly powered, preregistered replications are needed."* The report applies that scepticism to psychology findings in general (line 13) and to WOOP, growth mindset and extensive reading specifically, but not to the number it puts at rank #1.

**Evidence:** https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8893218/

**Fix (line 68):** append — *"Müəlliflər özləri xəbərdarlıq edir ki, hər iki meta-analizdə dərc qərəzinin əlamətləri var və daxil edilən tədqiqatların çoxunun statistik gücü çox aşağı idi; ona görə bu rəqəmlər yuxarı sərhəd kimi oxunmalıdır."*

### M4. Hofmann 2012 is cited in support of the anti-depletion case, while the paper itself reports evidence *for* depletion (line 107)

**Quote:** *"Daha praktik tapıntı gündəlik həyatdan gəlir. 205 yetkinin bir həftədə bildirdiyi 7,827 istəkdə … ([Hofmann et al. 2012](https://pubmed.ncbi.nlm.nih.gov/22149456/))."*

**Problem.** The companion paper on the same dataset (Hofmann, Vohs & Baumeister 2012, *Psych Sci*) concludes: *"we observed **support for a limited-resource model of self-control** … The frequency and recency of engaging in prior self-control **negatively predicted** people's success at resisting subsequent desires on the same day."* Placing this dataset inside a section headed by a "Mif" verdict on depletion, without noting that its authors read it the other way, is selective. The honest reading is that the *strong, laboratory, single-task* ego-depletion effect failed to replicate, while *daily-life* self-regulatory fatigue remains an open, confounded question.

**Evidence:** https://pubmed.ncbi.nlm.nih.gov/22547657/ ; https://pubmed.ncbi.nlm.nih.gov/22149456/

**Fix:** append after the Hofmann sentence — *"Qeyd: eyni məlumat dəsti üzərində aparılan başqa bir təhlildə müəlliflər 'məhdud resurs' modelinə dəstək gördülər: gün ərzində daha çox və daha yaxın vaxtda özünə nəzarət tətbiq etmiş insanlar sonrakı istəyə müqavimətdə daha az uğurlu idilər ([Hofmann, Vohs & Baumeister 2012](https://pubmed.ncbi.nlm.nih.gov/22547657/)). Təkzib olunan şey **laboratoriyadakı güclü, tək-tapşırıqlı 'ego depletion' effektidir**; gündəlik həyatdakı yorğunluq hələ açıq və qarışdırıcılarla dolu sualdır."*

### M5. Kornell & Bjork's percentages are misreported (line 42)

**Quote:** *"Rəssamların üslublarını öyrənən iştirakçıların **80%-dən çoxu** blok halında öyrənməni … effektiv saydı. Halbuki blok üsulu ilə həqiqətən daha yaxşı nəticə göstərənlər cəmi **15%** idi."*

**Problem.** The paper's own numbers: *"In Experiments 1a and 2 combined, **85%** of the participants did at least as well in the spaced condition … but **83%** of the participants rated the massed condition as equally effective as or more effective."* In Exp. 1a alone: *"**78%** of the participants did better with spaced … but **78%** … said that massing was as good as or better."* The report's "cəmi 15%" is not a figure in the paper; it appears to be 100 − 85 reported as "did better with massing", which is not the same quantity (85% did *at least as well* with spacing, so the massing-better group is ≤15%, not "15%").

**Evidence:** https://pubmed.ncbi.nlm.nih.gov/18578849/ (full text: https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/Kornell_Bjork_2008_PsychScience.pdf)

**Fix:**
> *"Rəssamların üslublarını öyrənən iştirakçıların **83%-i** blok (yığılmış) öyrənməni qarışıq öyrənmə qədər və ya ondan daha effektiv saydı, halbuki onların **85%-i** qarışıq şəraitdə ən azı eyni dərəcədə yaxşı nəticə göstərmişdi ([Kornell & Bjork 2008](https://pubmed.ncbi.nlm.nih.gov/18578849/))."*

### M6. Sala & Gobet's "g = 0.12" is the working-memory-training effect, not "far transfer in children" (line 92)

**Quote:** *"Uzaq transfer effekti uşaqlarda g = 0.12-dir ([Sala & Gobet 2017])."*

**Problem.** Table 1 of that paper gives **overall** effects by training type: chess 0.34 [0.24, 0.44], music 0.16 [0.09, 0.22], **working-memory training 0.12 [0.06, 0.18]**. 0.12 is the WM-training overall figure, not a general "far transfer in children" estimate; the paper's actual point is that **effect sizes shrink as design quality rises** (active controls), not that far transfer equals 0.12.

**Evidence:** https://pmc.ncbi.nlm.nih.gov/articles/PMC5724589

**Fix:**
> *"Üç meta-analizdə ümumi effektlər kiçikdir (şahmat 0.34, musiqi 0.16, işçi yaddaş məşqi 0.12) və **effekt ölçüsü eksperiment dizaynının keyfiyyəti artdıqca azalır**; aktiv nəzarət qrupu olan tədqiqatlarda uzaq transfer praktiki olaraq qalmır ([Sala & Gobet 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5724589))."*

### M7. Two figures could not be found in their cited sources

| Quote | Problem |
|---|---|
| Line 90: *"halbuki istifadəçilərin **~76%-i** dərmanın kömək etdiyinə inanır ([PMC5140739])"* | The Arria et al. 2017 paper (898 undergraduates) contains no "76%". It reports group prevalences (68.8% abstainers, 16.7% persisters…) and discusses the belief qualitatively. **Either source the 76% properly or delete it.** https://pmc.ncbi.nlm.nih.gov/articles/PMC5140739 |
| Line 90: *"Metilfenidatda hər tapşırıq **~50% uzun** çəkdi"* | Not present in the Science Advances full text. The paper reports that *"drugs first-order stochastically dominate PLC"* for time spent and number of moves, and that time under MPH is *"equivalent to an increase in difficulty (Sahni-k) of more than 4 points"* — no 50% figure. https://pmc.ncbi.nlm.nih.gov/articles/PMC10266726 |

**Fix (line 90):** replace with *"Metilfenidat qəbul edənlər hər tapşırığa daha çox vaxt və daha çox addım sərf etdilər; müəlliflərin ifadəsi ilə, sərf olunan vaxt tapşırığın çətinliyinin 4 baldan çox artmasına bərabər idi"*, and delete the "76%" clause or cite its true source.

### M8. Caffeine timing inside the report is self-contradictory (lines 96 vs 135)

**Quote (safety table, line 96):** *"yatmağa ən azı 6 saat qalmış dayandırın"*
**Quote (protocol A, line 135):** *"Kofeini **yalnız günün birinci yarısında** için"*

**Problem.** For a 23:00 bedtime the evidence-based cut-off is ~17:00, not noon. The protocol is roughly five hours stricter than the rule the report derives from Drake et al., and the stricter version is presented as "Güclü (EFSA; Drake)" — which neither source supports.

**Fix (line 135):** *"Son kofeini yatma saatından **ən azı 6 saat əvvəl** için (23:00-da yatırsınızsa, ~17:00); həssas insanlar üçün daha erkən | Orta (Drake, n = 12); EFSA həddləri: Güclü"*.

### M9. Ranking table row 12 recommends creatine for sleep deprivation on evidence the report itself disowns (lines 28, 84)

**Quote (line 28):** *"Kreatin | Yaddaş SMD 0.31 … | Orta | Vegetarianlara, yaşlılara, **yuxusuzluq zamanı**"*
**Quote (line 84):** *"Yuxusuzluq tədqiqatlarında 20 q-dan çox tək doza istifadə olunub, amma **tədqiqatın müəllifi özü bunu tövsiyə etməməyi bildirib**."*

**Problem.** The ranking table — the part readers act on — advertises an indication that the body text retracts 56 lines later. Remove it from the table.

**Fix (line 28, last cell):** *"Vegetarianlara və yaşlılara (66–76 yaş alt qrupunda effekt əhəmiyyətli idi); yuxusuzluq üçün tövsiyə olunmur — mövcud sübut 20 q-dan çox tək dozalara əsaslanır və tədqiqatın öz müəllifi bunu tövsiyə etmir"*.

### M10. Label calibration is asymmetric — four cases

| Location | Current label | Problem | Proposed |
|---|---|---|---|
| Line 178 (protocol D, "Səs") | *"Sükut, instrumental musiqi və ya **sabit fon səsi** … \| **Güclü** (oxu üçün)"* | Vasilev et al. 2018 found that **background noise, speech *and* music all reliably impair reading**; only the lyrics-vs-instrumental contrast supports the "instrumental is safe" half. Recommending "sabit fon səsi" contradicts the cited meta-analysis, and one Bayesian meta-analysis is not "Güclü". | *"Sükut və ya instrumental musiqi; başa düşdüyünüz dildə sözlü mahnı və danışıq yox. Fon səs-küyü də kiçik zərər verir. \| **Orta**"* ([Vasilev 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6139986)) |
| Line 134 (protocol A) | *"Çətin işdən əvvəl 10–20 dəqiqə orta intensivlikli hərəkət \| **Güclü**, effekt kiçik (g 0.1–0.33)"* | A Bayesian meta-analysis of 113 studies in young adults gives g = 0.13 after trim-and-fill. "Güclü" for an effect that small, on a 10–20-min dose nobody tested against the 45–60-min optimum, is generous. | *"\| **Orta** (g ≈ 0.13 gənclərdə; dozanın özü sınanmayıb)"* ([Garrett 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11358546)) |
| Line 210 (myths table) | *"'Ginkqo və **omeqa-3** sağlam insanın yaddaşını gücləndirir' \| … heç bir fayda tapmadı \| **Mif**"* | The report's own line 11 says omega-3 gives a weak signal **in people with low omega-3 status** — the same "deficiency correction" logic it makes its organising principle. Calling the whole claim a myth contradicts line 11 and the cited meta-analysis, which states *"In those with low n-3 PUFA status, supplementation improved short-term memory."* | Split the row. Ginkgo → **Mif**. Omega-3 → **Zəif/şərti**: *"Normal səviyyəli sağlam insanlarda fayda yoxdur; yalnız omeqa-3 səviyyəsi aşağı olanlarda qısamüddətli yaddaşda zəif siqnal var"* ([PubMed 26040902](https://pubmed.ncbi.nlm.nih.gov/26040902/)) |
| Line 205 (myths table) | *"'Soyuq vanna dopamini 250% artırır' \| … \| **Mif**"* | The 250% figure is **literally correct** (plasma dopamine +250% during 1 h at 14 °C). What is false is the cognitive inference. Labelling a true measurement "Mif" damages the report's own labelling discipline. | *"**Rəqəm doğru, nəticə yanlış**: plazma dopamini həqiqətən ~250% artır (14 °C-də 1 saat, gənc kişilər), amma plazma dopamini beyin dopamini deyil və koqnitiv fayda ölçülməyib"* ([Srámek et al. 2000](https://pubmed.ncbi.nlm.nih.gov/10751106/)) |

### M11. Norris & Ortega's "implicit" is mistranslated as "exposure" (line 50)

**Quote:** *"Açıq izahlı (eksplisit) təlim **implisit məruz qalmadan** daha böyük qazanc verir: d = 1.13-ə qarşı 0.54."*

**Problem.** Both arms of Norris & Ortega (2000) are **instruction**; the contrast is explicit vs **implicit instruction**, not instruction vs mere exposure. The mistranslation makes the finding look like a verdict on comprehensible input, which the report then (correctly, but on other grounds) delivers two sentences later. The measurement caveat the report does include (Shin 2010) only bites because both arms were tested with closed-response measures.

**Evidence:** https://doi.org/10.1111/0023-8333.00136

**Fix:** *"Açıq izahlı (eksplisit) təlim **implisit təlimdən** daha böyük qazanc verir: d = 1.13-ə qarşı 0.54. Hər iki qrup təlim alırdı — müqayisə 'təlim yoxdur' variantı ilə deyil."*

### M12. Saito & Plonsky 2019 does not say what the sentence claims (line 54)

**Quote:** *"Amma bu təlim əsasən **anlaşıqlılığı** yaxşılaşdırır; **aksent dəyişikliyə müqavimət göstərir** ([Saito & Plonsky 2019])."*

**Problem.** The cited meta-analysis concludes: *"instruction is most effective when it targets learners' **monitored production of specific segmental or suprasegmental features**. The efficacy of instruction remains relatively unclear when gains are measured globally via subjective, human judgments, especially at a spontaneous level."* That is a statement about **measurement type**, not about comprehensibility-versus-accent. The claim may well be true in the wider literature, but this source does not establish it.

**Evidence:** https://doi.org/10.1111/lang.12345

**Fix:** *"Amma effekt ölçmə üsulundan çox asılıdır: təlim ən çox **konkret səs və vurğu xüsusiyyətlərinin nəzarət altında tələffüzündə** işləyir; sərbəst danışıqda insan qiymətləndirməsi ilə ölçüləndə fayda qeyri-müəyyən qalır ([Saito & Plonsky 2019](https://doi.org/10.1111/lang.12345))."*

### M13. Prevagen: the cited press release does not support "ölkə miqyasında qadağa" (line 88)

**Quote:** *"Prevagen 2024-də yaddaşla bağlı **8 iddiasının hamısına görə ölkə miqyasında qadağa aldı** ([NY AG])."*

**Problem.** The May-2024 NY AG release describes the **jury verdict**, not an injunction, and says the office *"will seek a permanent injunction … when selling its product **in New York**."* It gives no count of eight claims and no nationwide scope. The research notes date a nationwide injunction to Dec 2024 from a different source, which is not the link used.

**Evidence:** https://ag.ny.gov/press-release/2024/attorney-general-james-wins-trial-against-quincy-bioscience-deceptive-and

**Fix:** *"Prevagen (Quincy Bioscience) 2024-cü ildə FTC və Nyu-York Baş Prokurorluğunun iddiası üzrə məhkəmədə uduzdu: münsiflər heyəti şirkətin yaddaşla bağlı iddialarını əsaslandıra bilmədiyini və bəzilərinin aldadıcı olduğunu müəyyən etdi ([NY AG, 2024](https://ag.ny.gov/press-release/2024/attorney-general-james-wins-trial-against-quincy-bioscience-deceptive-and)). Sonrakı məhkəmə qərarının dəqiq əhatəsi bu hesabatda təsdiqlənməyib."*

---

## 3. MINOR

| # | Location (quote) | Problem | Fix |
|---|---|---|---|
| m1 | Line 86: *"3,069 yaşlının 6 il izləndiyi GEM sınağında ginkqo heç bir koqnitiv sahədə plasebodan fərqlənmədi ([**Snitz et al. 2009**](https://pmc.ncbi.nlm.nih.gov/articles/PMC2823569))"* | The link is **DeKosky et al. 2008** (dementia *incidence*, HR 1.12). The *cognitive-domain* result is Snitz et al., JAMA 2009;302(24):2663–70. Wrong paper behind the right sentence. | Cite [Snitz et al. 2009, PMID 20040554](https://pubmed.ncbi.nlm.nih.gov/20040554/) for the cognitive-domain claim and keep DeKosky for the dementia-incidence claim. |
| m2 | Line 86: *"Çatışmazlığı olmayan insanlarda B12 koqnisiyaya ehtimal ki, təsir etmir ([2024 meta-analiz](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11628180/))"* | That meta-analysis (9 RCTs, SMD −0.03) did **not** stratify by deficiency; it studied participants *"who may have mild cognitive impairment."* The deficiency-stratified evidence is the source the report already uses at line 226. | Cite [PMID 22221769](https://pubmed.ncbi.nlm.nih.gov/22221769/) here, or reword: *"B12 əlavəsinin ümumi meta-analizi effekt tapmadı (SMD −0.03); çatışmazlıq olanlarda isə düzəliş kömək edir."* |
| m3 | Line 224: *"CPAP-ın koqnitiv faydası kiçikdir (**diqqət d 0.19**) ([PMC3738038])"* | Olaithe & Bucks 2013 is about **five executive-function subdomains** and reports *"small to medium improvements with CPAP"* — no attention d = 0.19. | Either source the 0.19 or reword: *"CPAP icra funksiyasının alt sahələrində kiçik-orta yaxşılaşma verir"*. |
| m4 | Line 109: *"Amma effektlərin çoxu müdaxilə bitəndə kiçildi"* | Understates: the megastudy reports that **only 8%** of interventions produced change still significant after the 4-week programme. | *"Amma müdaxilə bitdikdən sonra ölçülə bilən və əhəmiyyətli dəyişiklik yalnız müdaxilələrin **8%-ində** qaldı"* ([PMID 34880497](https://pubmed.ncbi.nlm.nih.gov/34880497/)) |
| m5 | Line 123: *"Emosiya üçün qurulan 'əgər–onda' planlarının effekti böyükdür, **d+ = 0.91**"* | 0.91 is vs **no-regulation** instructions (k = 21). Against a plain goal intention — the realistic comparison for a reader who already intends to calm down — it is **d+ = 0.53**. Quoting only the larger number inflates the practical claim. | *"…effekti böyükdür: heç bir tənzimləmə göstərişi olmayan qrupla müqayisədə d+ = 0.91, sadəcə məqsəd niyyəti ilə müqayisədə isə d+ = 0.53"* |
| m6 | Line 119: *"gənclərdə tədqiqatların 45%-i, yaşlılarda 83%-i bu 'sinxronluq effekti'ni tapıb"* | Correct, but the same review's first result is omitted: *">80% of the reviewed studies indicated **no main effect of chronotype** on cognitive function."* | Add: *"Həmin icmalda tədqiqatların 80%-dən çoxu xronotipin özünün koqnisiyaya əsas təsirini tapmadı."* |
| m7 | Line 52: *"Geniş oxu ən böyük effekti yetkinlərdə verir, d = 0.70 … Amma dərc qərəzi düzəldiləndə bir təxmin 0.55-dən 0.37-yə düşür"* | Two different estimands sit next to each other: 0.70 is Jeon & Day's adult subgroup; 0.55→0.37 is Hamada's own one-semester reading-comprehension estimate, not a correction of Jeon & Day. Readers will read it as 0.70 → 0.37. | *"…d = 0.70. Ayrıca bir təhlildə bir semestrlik proqramlar üçün təxmin seçim qərəzinə görə 0.55-dən 0.37-yə düşdü — bu, Jeon & Day rəqəminin düzəldilmiş versiyası deyil, müstəqil təxmindir."* |
| m8 | Line 88: *"Nikotin kəskin anda **diqqəti** kiçik həcmdə artırır (0.16–0.44)"* | 0.16–0.44 is the range across **six domains** (fine motor, alerting attention accuracy/RT, orienting RT, short-term episodic memory accuracy, working-memory RT), not an attention-specific range. | *"Nikotin kəskin anda altı sahədə kiçik effekt verir (motor, diqqət, qısamüddətli yaddaş; effekt ölçüsü 0.16–0.44)"* |
| m9 | Line 74 / line 86 implicit | Vitamin D is dismissed on VITAL, a trial in largely **replete** older adults — contradicting the report's own "deficiency correction" principle (line 11). VITAL also found a significant benefit in Black participants. | Add: *"VITAL iştirakçılarının çoxunda D vitamini səviyyəsi normal idi; ona görə bu nəticə **çatışmazlığın düzəldilməsi** sualına cavab vermir."* |
| m10 | Line 74: *"([Moreau & Bamberg 2025](https://www.apa.org/news/press/releases/...))"* | Author order is **Bamberg & Moreau**, and the link is a press release. The "uşaq və yeniyetmələrdə pisləşdi" claim rests on a small subgroup of a meta-analysis of *healthy adults*. | Cite [Psychol Bull 151(9):1147–69, PMID 41182703](https://pubmed.ncbi.nlm.nih.gov/41182703/) and soften to *"məlumat bazasının kiçik bir hissəsini təşkil edən uşaqlarda nəticə daha pis idi"*. |
| m11 | Line 76: *"Həftədə 4–7 dəfə sauna … (HR 0.34)"* | The comparator (1 session/week, not "no sauna") is not stated; 2,315 Finnish men, 20.7-y median follow-up. | Add *"(müqayisə qrupu: həftədə 1 dəfə sauna)"*. |
| m12 | Line 121: *"perfeksionizm zəif proqnozlaşdırıcıdır ([Steel 2007])"* | The abstract names neuroticism, rebelliousness and sensation seeking as the weak predictors; perfectionism is not in it. | Either source the perfectionism finding in the full text or replace with the three traits the abstract lists. |
| m13 | Lines 56, 166 | Duolingo: the only cited evidence (Jiang 2021, company-authored) reports reading at *Intermediate Low* and listening at *Novice High* after 5 units. The report's conclusion *"tətbiqlər A2 səviyyəsində anlamaya qədər yaxşı başlanğıc"* is a synthesis, not a finding. | Mark it **Sintez** in the protocol table, as other synthesised rows are. |
| m14 | Line 50: *"Kanadanın fransız dili immersiya proqramlarında … ([Comprehensible output](https://en.wikipedia.org/wiki/Comprehensible_output))"* | Wikipedia is the weakest source in the report and it carries a labelled evidence verdict (**Zəif**). | Cite Swain's primary work or a review, e.g. [Lyster & Saito 2010](https://doi.org/10.1017/S0272263109990520), or at minimum Swain (1985/2005) directly. |
| m15 | Line 203: *"'Flow 500% məhsuldarlıq verir' \| Rəyçili mənbəsi tapılmayıb; flow-un neyrokimyası mübahisəlidir ([Frontiers 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12827708/))"* | The cited 2025 Frontiers review is about **DMN–ECN connectivity in flow**; it says nothing about the 500% claim and does not characterise flow neurochemistry as disputed. | Keep the verdict, drop the citation or replace with a source that actually addresses the McKinsey 500% figure; cite the Frontiers review only for the connectivity statement. |

---

## 4. Spot-check table — 46 claims not covered by `fact_check.md`

Verified against the primary source unless noted. (V = verified, O = overstated/caveat dropped, W = wrong, U = unverifiable from the cited source.)

| # | Claim as written (line) | Source | Verdict |
|---|---|---|---|
| 1 | *"idman koqnisiyanı SMD 0.29 qədər yaxşılaşdırır"* (9, 72) | [28438770](https://pubmed.ncbi.nlm.nih.gov/28438770/) — "0.29; 95% CI 0.17–0.41"; 45–60 min, ≥moderate | **V** |
| 2 | *"3 illik MIND … fərq cəmi 0.035 … əhəmiyyətli deyildi"* (9) | [37466280](https://pubmed.ncbi.nlm.nih.gov/37466280/) — 0.205 vs 0.170, diff 0.035 | **V** |
| 3 | *"Eyni dərman işçi yaddaşı zəif olanda yaxşılaşdırdı, güclü olanda pisləşdirdi"* (11) | [21531388](https://pubmed.ncbi.nlm.nih.gov/21531388/) — inverted-U, baseline-dependent, "paradoxical consequences" | **V** (qualitative) |
| 4 | *"Dəmir müalicəsi … koqnitiv funksiyanı 'normallaşdırır'"* (11) | [17344500](https://pubmed.ncbi.nlm.nih.gov/17344500/) — ferritin improvement → "5–7-fold improvement in cognitive performance" | **V**, but "normallaşdırır" is looser than the paper |
| 5 | *"Omeqa-3 … yalnız səviyyəsi aşağı olanlarda zəif siqnal"* (11) | [26040902](https://pubmed.ncbi.nlm.nih.gov/26040902/) — "In those with low n-3 PUFA status, supplementation improved short-term memory" | **V** (contradicts the Mif row at line 210 — see M10) |
| 6 | *"48,000-dən çox şagird … 222 tədqiqat … g ≈ 0.50"* (36) | [33683913](https://pubmed.ncbi.nlm.nih.gov/33683913/) — 48,478 students, 222 studies, g = 0.499 | **V** |
| 7 | *"aralıqlı xatırlama … g = 0.74"* (36) | [10.1007/s10648-020-09572-8](https://doi.org/10.1007/s10648-020-09572-8) — spaced vs massed retrieval, g = 0.74, 29 studies | **V** |
| 8 | *"keçid d ≈ 0.40"* (36) | [29733621](https://pubmed.ncbi.nlm.nih.gov/29733621/) — d = 0.40 uncorrected; PET-PEESE "often indicating no positive transfer" | **O** (M2) |
| 9 | *"177 tələbənin 83.6%-i … yenidən oxuduğunu bildirdi"* (34) | [19358016](https://pubmed.ncbi.nlm.nih.gov/19358016/), full text Table 1: 83.6% | **V** |
| 10 | *"Qarışıq məşq … g = 0.42 … riyaziyyat 0.34 … sözlərdə −0.39"* (40) | [31556629](https://pubmed.ncbi.nlm.nih.gov/31556629/) — 0.42; paintings 0.67; maths 0.34; words −0.39 | **V** |
| 11 | *"generasiya d ≈ 0.40"* (40) | [17645161](https://pubmed.ncbi.nlm.nih.gov/17645161/) — ".40 … 445 effect sizes over 86 studies" | **V** |
| 12 | *"müstəqil meta-analiz … g = 0.37"* (40) | [PAR 10637927](https://par.nsf.gov/biblio/10637927) — pooled across all principles & media; multimedia principle among the largest | **W** (C3) |
| 13 | *"80%-dən çoxu … cəmi 15%"* (42) | [18578849](https://pubmed.ncbi.nlm.nih.gov/18578849/) — 83% / 85% (78%/78% in Exp 1a) | **W** (M5) |
| 14 | *"Rəy … d = 0.48 … effektlərin təxminən üçdə biri mənfidir"* (42) | [PMC6987456](https://pmc.ncbi.nlm.nih.gov/articles/PMC6987456) d = 0.48; Kluger & DeNisi 1996 "over ⅓ of the FIs decreased performance" (d = .41) | **V** |
| 15 | *"İşçi yaddaş … 4 vahid (3–5)"* (44) | [11515286](https://pubmed.ncbi.nlm.nih.gov/11515286/) — "averaging about four chunks"; 3–5 | **V** |
| 16 | *"12% … oyunlarda 26%, musiqidə 21%, idmanda 18%, təhsildə 4% … elitada ~1%"* (46) | [24986855](https://pubmed.ncbi.nlm.nih.gov/24986855/); [27217246](https://pubmed.ncbi.nlm.nih.gov/27217246/) — all match | **V** |
| 17 | *"öyrənmə üslubları … mif"* (44, 191) | [26162104](https://pubmed.ncbi.nlm.nih.gov/26162104/) — meshing hypothesis unsupported | **V** |
| 18 | *"d = 1.13-ə qarşı 0.54"* (50) | [10.1111/0023-8333.00136](https://doi.org/10.1111/0023-8333.00136) — explicit > implicit **instruction** | **V** figures / **W** framing (M11) |
| 19 | *"48 eksperimenti (N = 3,411)"* (52) | [10.1111/lang.12479](https://doi.org/10.1111/lang.12479) — 98 effect sizes, 48 experiments, N = 3,411; medium-to-large | **V**; *"lüğətdə daha möhkəm"* **U** (abstract lists "learning target" only as a moderator) |
| 20 | *"d = 0.70 … 0.55-dən 0.37-yə"* (52) | [Jeon & Day 2016]; [PMC7188915](https://pmc.ncbi.nlm.nih.gov/articles/PMC7188915) — 0.55 → 0.37 is Hamada's own estimate | **V** / conflated (m7) |
| 21 | *"prompt > recast"* (54) | [10.1017/S0272263109990520](https://doi.org/10.1017/S0272263109990520) — "effects were larger for prompts than recasts" | **V** |
| 22 | *"Tələffüz təlimi … d = 0.80–0.89"* (54) | [10.1093/applin/amu040](https://doi.org/10.1093/applin/amu040) — d = 0.89 within-group, 0.80 between-group | **V** (note: 0.89 is a within-group contrast) |
| 23 | *"anlaşıqlılıq … aksent müqavimət göstərir"* (54) | [10.1111/lang.12345](https://doi.org/10.1111/lang.12345) | **U/W** (M12) |
| 24 | *"narahatlıq … r = −0.36"* (58) | [10.1017/S0272263118000311](https://doi.org/10.1017/S0272263118000311) — r = −.36, 105 samples, N = 19,933 | **V** |
| 25 | *"İşçi yaddaşın əlaqəsi ρ = .255"* (58) | [24366687](https://pubmed.ncbi.nlm.nih.gov/24366687/) — ρ = .255 | **V** |
| 26 | *"152 tədqiqatda dərc qərəzi düzəldiləndən sonra heç bir üstünlük qalmadı"* (64, 214) | [29494195](https://pubmed.ncbi.nlm.nih.gov/29494195/) — 891 effects, 152 studies; also a small **bilingual disadvantage** for verbal fluency | **V** (omission noted) |
| 27 | *"4.7 il gec … 3.3 il gec … OR 0.89 (0.68–1.16)"* (64) | [PMC7089902](https://pmc.ncbi.nlm.nih.gov/articles/PMC7089902) — exact | **V**; 95% prediction interval −1.9 to 8.5 omitted |
| 28 | *"g = 0.621 … g = 0.277"* (17, 68) | [PMC8893218](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8893218/) — exact | **V**/**O** (M3) |
| 29 | *"KDT-İ … 19 dəqiqə … 26 dəqiqə"* (68) | [26054060](https://pubmed.ncbi.nlm.nih.gov/26054060/) — SOL 19.03 min, WASO 26.00 min, 20 studies, n = 1,162 | **V** |
| 30 | *"yuxu zamanı təmizlənmə … azaldı"* (70, 206) | [10.1038/s41593-024-01638-y](https://doi.org/10.1038/s41593-024-01638-y) — "brain clearance is markedly reduced, not increased, during sleep and anesthesia" (mice) | **V** |
| 31 | *"koordinasiya tələb edən idman … daha çox fayda"* (72) | [32231280](https://pubmed.ncbi.nlm.nih.gov/32231280/) — yes; also "less effective in female individuals" (omitted) | **V** |
| 32 | *"gənc yetkinlərdə g = 0.13"*; *"30 meta-analiz … SMD 0.33"* (72) | [PMC11358546](https://pmc.ncbi.nlm.nih.gov/articles/PMC11358546) g = 0.13; [39883421](https://pubmed.ncbi.nlm.nih.gov/39883421/) M SMD = 0.33 | **V** |
| 33 | *"gəzinti və qaçış −0.62, yoqa −0.55, güc −0.49 … KDT −0.55 … SSRI −0.26"* (72) | [PMC10870815](https://pmc.ncbi.nlm.nih.gov/articles/PMC10870815/) — exact; "only one study met the Cochrane criteria for low risk of bias" | **V** |
| 34 | *"koqnitiv azalma 28% sürətli"* (74) | [36469335](https://pubmed.ncbi.nlm.nih.gov/36469335/) — 28% faster global decline above Q1 | **V** |
| 35 | *"Səhər yeməyi … kiçik, ardıcıl yaddaş üstünlüyü"* (74) | [27184286](https://pubmed.ncbi.nlm.nih.gov/27184286/) — "small but robust advantage for memory" | **V** |
| 36 | *"ümumi g = 0.2, diqqət 0.18 … işçi yaddaşa təsiri yoxdur"* (75, 27) | [34350544](https://pubmed.ncbi.nlm.nih.gov/34350544/) | **W** (C1) |
| 37 | *"dövri ah çəkmə … mindfulness meditasiyasından çox yaxşılaşdırdı"* (75) | [36630953](https://pubmed.ncbi.nlm.nih.gov/36630953/) — yes, p < 0.05, 1 month | **V** |
| 38 | *"Təbiət … işçi yaddaşı və koqnitiv çevikliyi … yaxşılaşdırır"* (76) | [30130463](https://pubmed.ncbi.nlm.nih.gov/30130463/) — WM, cognitive flexibility, "to a less-reliable degree" attentional control | **V** |
| 39 | *"10 gənc kişinin 14 °C suda 1 saat … plazmada dopamin"* (76, 205) | [10751106](https://pubmed.ncbi.nlm.nih.gov/10751106/) — "plasma noradrenaline and dopamine … increased by 530% and by 250%"; 14 °C, 1 h head-out; n not stated as 10 in the abstract | **V** on the physiology; the **n = 10** is **U** |
| 40 | *"sauna … HR 0.34"* (76) | [27932366](https://pubmed.ncbi.nlm.nih.gov/27932366/) — 4–7×/wk vs 1×/wk, HR 0.34 (0.16–0.71) | **V** |
| 41 | *"Tənhalıq … HR 1.306, N = 608,561"* (76) | [39802418](https://pubmed.ncbi.nlm.nih.gov/39802418/) — exact | **V** |
| 42 | *"Yüksək riskli alt qrupda azalma 48% yavaş"* (78) | [37478886](https://pubmed.ncbi.nlm.nih.gov/37478886/) — prespecified sensitivity analysis in the ARIC cohort; primary analysis null (p = 0.96) | **V** |
| 43 | *"FINGER … 0.022"*; *"POINTER … 0.029 SD"* (78) | [25771249](https://pubmed.ncbi.nlm.nih.gov/25771249/); [40720610](https://pubmed.ncbi.nlm.nih.gov/40720610/) — 0.029 SD/yr (95% CI 0.008–0.050; P = .008) | **V** |
| 44 | *"Modafinilin … g = 0.10"* (90) | [31433334](https://pubmed.ncbi.nlm.nih.gov/31433334/) — g = 0.10 (0.05–0.15), 19 trials | **V** |
| 45 | *"metilfenidat … razılığını artırır"* (90) | [32193325](https://pubmed.ncbi.nlm.nih.gov/32193325/) — "boosts willingness to expend cognitive effort by altering the benefit-to-cost ratio" | **V** |
| 46 | *"SMD ≈ 0.29 … 66–76 yaşlılarda əhəmiyyətli"* (84) | [35984306](https://pubmed.ncbi.nlm.nih.gov/35984306/) — 0.29; older 0.88, younger (11–31) 0.03 ns | **V** |

Additional verified-without-issue (not tabled): Rae 2003 ([14561278](https://pubmed.ncbi.nlm.nih.gov/14561278/)), Benton & Donohoe 2011 ([21118604](https://pubmed.ncbi.nlm.nih.gov/21118604/)), iron d = 0.53 ([40945632](https://pubmed.ncbi.nlm.nih.gov/40945632/)), COSMOS 0.07 SD ([38244989](https://pubmed.ncbi.nlm.nih.gov/38244989/)), Bacopa ([24252493](https://pubmed.ncbi.nlm.nih.gov/24252493/)), Szigeti ([33648632](https://pubmed.ncbi.nlm.nih.gov/33648632/)), LSD-ADHD RCT ([40105807](https://pubmed.ncbi.nlm.nih.gov/40105807/)), Pinhas 2026 ([41314362](https://pubmed.ncbi.nlm.nih.gov/41314362/)), binaural 0.45 ([30073406](https://pubmed.ncbi.nlm.nih.gov/30073406/)) and its Bayesian replication ([33978805](https://pubmed.ncbi.nlm.nih.gov/33978805/)), neurofeedback ([PMC12224457](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12224457/)), TMR g = 0.29 ([PMC7144680](https://pmc.ncbi.nlm.nih.gov/articles/PMC7144680)), Galla & Duckworth .36/.15 ([PMC4731333](https://pmc.ncbi.nlm.nih.gov/articles/PMC4731333)), self-control heritability 60% ([30822436](https://pubmed.ncbi.nlm.nih.gov/30822436/)), Duckworth 2016 ([27158155](https://pubmed.ncbi.nlm.nih.gov/27158155/)), temptation bundling 51% ([25843979](https://pubmed.ncbi.nlm.nih.gov/25843979/)), WOOP g = 0.336 ([PMC8149892](https://pmc.ncbi.nlm.nih.gov/articles/PMC8149892)), Singh 2024 ([39685110](https://pubmed.ncbi.nlm.nih.gov/39685110/)), Buyalskaya ([PMC10151500](https://pmc.ncbi.nlm.nih.gov/articles/PMC10151500)), brain-drain non-replication ([36007374](https://pubmed.ncbi.nlm.nih.gov/36007374/)), Castelo 2025 ([39967678](https://pubmed.ncbi.nlm.nih.gov/39967678/)), Allcott 2020 ([10.1257/aer.20190658](https://doi.org/10.1257/aer.20190658)), Stothart ([26121498](https://pubmed.ncbi.nlm.nih.gov/26121498/)), Wiradhany 5/14 ([PMC5662702](https://pmc.ncbi.nlm.nih.gov/articles/PMC5662702)), Killingsworth 46.9% ([21071660](https://pubmed.ncbi.nlm.nih.gov/21071660/)), Biwer 24/6 ([36859717](https://pubmed.ncbi.nlm.nih.gov/36859717/)), Smits 2025 null ([PMC12292963](https://pmc.ncbi.nlm.nih.gov/articles/PMC12292963/)), Albulescu .36/.35/.16 ([PMC9432722](https://pmc.ncbi.nlm.nih.gov/articles/PMC9432722/)), Wiehler glutamate ([35961314](https://pubmed.ncbi.nlm.nih.gov/35961314/)), Rozental 0.34/0.55 ([30214421](https://pubmed.ncbi.nlm.nih.gov/30214421/)), Yeager +0.10 ([PMC6786290](https://pmc.ncbi.nlm.nih.gov/articles/PMC6786290)), Macnamara & Burgoyne d = 0.05 ([36326645](https://pubmed.ncbi.nlm.nih.gov/36326645/)), Aldao 2010 ([20015584](https://pubmed.ncbi.nlm.nih.gov/20015584/)), Lieberman 2007 ([17576282](https://pubmed.ncbi.nlm.nih.gov/17576282/)), supertaskers 2.5% ([20702865](https://pubmed.ncbi.nlm.nih.gov/20702865/)), Nielsen 1,011 ([23967180](https://pubmed.ncbi.nlm.nih.gov/23967180/)), Rock −0.52…−0.61 ([24168753](https://pubmed.ncbi.nlm.nih.gov/24168753/)), adult ADHD 2.58% ([PMC7916320](https://pmc.ncbi.nlm.nih.gov/articles/PMC7916320)), levothyroxine null ([35909574](https://pubmed.ncbi.nlm.nih.gov/35909574/)), B12 ([22221769](https://pubmed.ncbi.nlm.nih.gov/22221769/)), anticholinergics OR 1.49 ([PMC6593623](https://pmc.ncbi.nlm.nih.gov/articles/PMC6593623)), cannabis >72 h ([PMC6137521](https://pmc.ncbi.nlm.nih.gov/articles/PMC6137521)), Stavro 2013 ([22264351](https://pubmed.ncbi.nlm.nih.gov/22264351/)), Sanbonmatsu 2013 ([PMC3553130](https://pmc.ncbi.nlm.nih.gov/articles/PMC3553130)), Lichtenstein 32/41% ([PMC3664186](https://pmc.ncbi.nlm.nih.gov/articles/PMC3664186)), ACTIVE HR 0.75 ([41669119](https://pubmed.ncbi.nlm.nih.gov/41669119/)).

---

## 5. Link-support audit (18 sampled links)

| Link | Attached sentence | Supports? |
|---|---|---|
| [PMC2823569](https://pmc.ncbi.nlm.nih.gov/articles/PMC2823569) labelled "Snitz et al. 2009" (86, 210) | *"heç bir koqnitiv sahədə plasebodan fərqlənmədi"* | **No** — this is DeKosky 2008 (dementia incidence). m1 |
| [PMC11628180](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11628180/) (86) | *"Çatışmazlığı olmayan insanlarda B12 … təsir etmir"* | **Partly** — the meta did not stratify by deficiency. m2 |
| [PMC3738038](https://pmc.ncbi.nlm.nih.gov/articles/PMC3738038) (224) | *"CPAP-ın koqnitiv faydası kiçikdir (diqqət d 0.19)"* | **No** — executive-function subdomains, no attention d = 0.19. m3 |
| [PubMed 7870505](https://pubmed.ncbi.nlm.nih.gov/7870505/) (119, 201) | *"heç bir sınaq dəstəkləmir"* | **No — contradicts.** C4 |
| [PAR 10637927](https://par.nsf.gov/biblio/10637927) (40) | *"müstəqil meta-analiz isə cəmi g = 0.37"* | **No** — different estimand, not independent of Mayer. C3 |
| [30879403](https://pubmed.ncbi.nlm.nih.gov/30879403/) (111) | *"Yeni … tədqiqatlar daha kiçik rəqəmlər verir"* (if–then plans) | **No** — mental contrasting. M1 |
| [10.1111/lang.12345](https://doi.org/10.1111/lang.12345) (54) | *"aksent dəyişikliyə müqavimət göstərir"* | **No** — measurement-type finding. M12 |
| [NY AG 2024](https://ag.ny.gov/press-release/2024/attorney-general-james-wins-trial-against-quincy-bioscience-deceptive-and) (88) | *"8 iddiasının hamısına görə ölkə miqyasında qadağa"* | **No** — verdict, NY-scoped, no claim count. M13 |
| [PMC12827708](https://pmc.ncbi.nlm.nih.gov/articles/PMC12827708/) (203) | *"Flow 500% … Rəyçili mənbəsi tapılmayıb"* | **No** — DMN/ECN connectivity review. m15 |
| [PMC5140739](https://pmc.ncbi.nlm.nih.gov/articles/PMC5140739) (90) | *"istifadəçilərin ~76%-i … inanır"* | **No** — figure absent. M7 |
| [PMC10266726](https://pmc.ncbi.nlm.nih.gov/articles/PMC10266726) (90) | *"hər tapşırıq ~50% uzun çəkdi"* | **No** — figure absent. M7 |
| [34350544](https://pubmed.ncbi.nlm.nih.gov/34350544/) (75, 27) | mindfulness figures | **No — reversed.** C1 |
| [PMC6109107](https://pmc.ncbi.nlm.nih.gov/articles/PMC6109107) (90) | *"modafinil DÇHS-də plasebodan yaxşı deyil"* | **Partly — adults only.** C2 |
| [PMC5724589](https://pmc.ncbi.nlm.nih.gov/articles/PMC5724589) (92) | *"uşaqlarda g = 0.12"* | **No** — that is WM-training overall. M6 |
| [Wikipedia](https://en.wikipedia.org/wiki/Comprehensible_output) (50) | immersion-programme gaps | **Weak** — encyclopaedia source for a labelled verdict. m14 |
| [PMC8651966](https://pmc.ncbi.nlm.nih.gov/articles/PMC8651966) (38) | *"hər ~1,700 kart … +1 balla əlaqəli"* | **Partly** — the paper (Lu, Farhat & Beck Dallaghan, 2021, survey design) reports an Anki-use/Step 1 association; the "1,700 cards per point" quantity could not be located in the retrieved text. Verify or drop the number. |
| [36630953](https://pubmed.ncbi.nlm.nih.gov/36630953/) (75) | cyclic sighing > mindfulness | **Yes** |
| [PMC10870815](https://pmc.ncbi.nlm.nih.gov/articles/PMC10870815/) (72) | exercise/CBT/SSRI effect sizes | **Yes** |

---

## 6. Internal contradictions

1. **0.07 SD is "çox kiçik", 0.029 SD/yr is the headline lesson.** Line 86: *"multivitamin koqnisiyanı cəmi 0.07 SD yaxşılaşdırdı, bu çox kiçik effektdir."* Line 78 and line 258: U.S. POINTER's **0.029 SD/year** (≈0.06 SD over two years) becomes *"Burada əsas dərs … struktur və hesabatlılıq"* and *"Bunu ən yaxşı U.S. POINTER sınağı göstərir."* The same magnitude is dismissed in one place and made the report's concluding moral in another. Fix: either apply the "very small" verdict to POINTER too, or justify the asymmetry explicitly (e.g. hard-outcome relevance, duration), in one sentence.
2. **Omega-3**: line 11 says there is a signal in low-status individuals; line 210 labels the whole claim **Mif**. (M10)
3. **Vitamin D**: the report's organising principle is that correcting a deficiency works (lines 9, 11, 86 heading *"Çatışmazlığı düzəltmək gücləndirmə deyil, bərpadır"*), yet vitamin D is dismissed on a trial of largely replete people. (m9)
4. **Caffeine cut-off**: 6 h before bed (line 96) vs "only the first half of the day" (line 135). (M8)
5. **Creatine for sleep deprivation**: ranking table recommends it (line 28); body text disowns the evidence (line 84). (M9)
6. **Background noise**: §line 119 says noise harms reading and intermittent noise harms more; protocol D (line 178) recommends "sabit fon səsi" and labels it **Güclü**. (M10)
7. **Ego depletion**: labelled **Mif** (line 196) while the daily-life dataset cited in support reports evidence for a limited-resource account. (M4)
8. **SRS evidence grade**: line 38 grades spaced-repetition software *"[Orta, alət kimi]"*; protocol B step 1 and protocol C both grade SRS work **Güclü**. Make them consistent (Güclü for the *principle*, Orta for the *tool*).
9. **Stated method vs practice**: line 5 promises primary-source adjudication of conflicting numbers; C1–C4, M5, M6 show it was not applied uniformly.

---

## 7. Missing perspectives a sceptical expert will ask for

### 7.1 Counter-evidence and null trials that are absent

- **Exercise and cognition — the big nulls.** The report cites only positive aerobic-exercise results. It omits the two most-cited negative trials: **LIFE** ([Sink et al., *JAMA* 2015;314(8):781–90, PMID 26305648](https://pubmed.ncbi.nlm.nih.gov/26305648/); 1,635 sedentary older adults, 24-month structured physical activity vs health education — no improvement in global or domain cognitive outcomes) and **DAPA** ([Lamb et al., *BMJ* 2018;361:k1675, PMID 29769247](https://pubmed.ncbi.nlm.nih.gov/29769247/); 494 people with dementia, moderate-to-high intensity exercise — *"adjusted between group difference −1.4 (95% CI −2.6 to −0.2, P = 0.03)… **indicates greater cognitive impairment in the exercise group**"*). A ranking table that puts exercise at #6 with the grade **Güclü** must mention them. Suggested insertion at line 72: *"Əks tərəfdə iki böyük mənfi sınaq var: LIFE-də 1,635 hərəkətsiz yaşlıda 24 aylıq strukturlaşdırılmış fiziki aktivlik koqnitiv nəticələri yaxşılaşdırmadı, DAPA-da isə demensiyalı insanlarda məşq koqnisiyanı yaxşılaşdırmadı — hətta məşq qrupunda azalma bir qədər çox idi."*
- **Cognitive effects of sleep extension.** The ≥7 h recommendation is a **consensus statement**, not a trial. No sleep-extension RCT showing cognitive gain in habitually short sleepers is cited, and the report does not say one is missing.
- **Successive relearning outside the lab.** The 68%/26% figure comes from laboratory and one introductory-psychology course. No independent replication in another subject or country is cited.
- **Digital detox**: the report cites Castelo (positive) and Allcott (positive-small) but not the systematic reviews reporting **mixed/null** digital-detox effects; the research notes flag Radtke et al. 2022 as unverified and it never reaches the report.
- **Bilingualism in children** is omitted entirely; the children's literature (Gunnerud et al. 2020, *Psych Bull*, g ≈ .08 → ~0 after bias correction) would strengthen, not weaken, the report, and its absence makes the **Mif** label look like it was reached from one paper.

### 7.2 Populations not covered

- **Women specifically**: menstrual-cycle and perimenopausal cognitive change, pregnancy and postpartum (only caffeine is mentioned), and the fact that iron deficiency — the report's best-evidenced reversible cause — is overwhelmingly a problem of menstruating women and is only glanced at in line 227.
- **Shift workers**: a large occupational group in Azerbaijan (oil/gas, health care, transport) for whom every sleep recommendation in protocol A is inapplicable as written. No alternative is offered.
- **Adolescents and students under 18**, despite the report being largely a study-methods document.
- **People with chronic illness or polypharmacy**, beyond the single generic line 103.
- **Older adults in the practical protocols**: most of the multidomain evidence (FINGER, POINTER, ACTIVE, ACHIEVE, Erickson, creatine 66–76) comes from older adults, yet every protocol is written for a young healthy self-learner. The conclusion (line 258) admits this; the protocols do not.

### 7.3 Azerbaijan-specific applicability gaps

1. **β-thalassemia trait (4–8.6% carrier rate)** makes "microcytosis = iron deficiency" a dangerous shortcut here, and Azerbaijan runs **mandatory premarital hemoglobinopathy screening**, so many readers already have relevant results. The report's iron advice should name this. ([Ann Hum Genet 2020](https://pubmed.ncbi.nlm.nih.gov/31755088/); [Hemoglobin 2024](https://pubmed.ncbi.nlm.nih.gov/39523367/))
2. **Ramadan fasting** is never mentioned, in a majority-Muslim country, in a report that has a fasting paragraph and a caffeine-timing protocol. Ramadan reverses the entire daily schedule in protocol A for roughly a month a year and has its own literature on cognition, sleep and caffeine withdrawal.
3. **Service availability**: the report recommends polysomnography, adult ADHD assessment, PHQ-9/GAD-7, ferritin/B12/TSH panels and **CBT-I ("rəqəmsal versiyası da var")** without noting that digital CBT-I programmes are not available in Azerbaijani, that adult ADHD assessment capacity is limited, or what a reader should do when the recommended service does not exist locally. This is the single largest practical gap for the intended audience.
4. **Tooling language**: Anki decks, frequency lists and LLM voice partners are far better developed for English than for Azerbaijani-L1 learners; the protocol C frequency-order advice assumes a frequency list exists for the target language and is usable from Azerbaijani.
5. **Supplement regulation in Azerbaijan** is never described, although the report spends a whole paragraph on US DSHEA and the FDA. What applies locally — import channels, counterfeits, pharmacy sale of modafinil — is the part a local reader needs.

### 7.4 Methodological presentation

- **The ranking table (lines 15–30) mixes incommensurable quantities in one "Təsirin ölçüsü" column**: Hedges' g for attention lapses, SMD for cognition, HR for dementia, % for brain volume and days for habit formation. Line 13 concedes the ranking is a judgement, but the column itself still invites readers to compare −0.776 with 0.29 and 0.31. Fix: add the outcome measured to each cell, e.g. *"g −0.776 (**sadə diqqətdə boşluqlar**, tam yuxusuzluq)"*, *"SMD 0.29 (**50+ yaşda ümumi koqnisiya**)"*, *"SMD 0.31 (**yaddaş**, xəstələr daxil)"*.
- **No GRADE/certainty column**, although several cited sources supply one (Xu: moderate for memory, low for other domains; Noetel: low/very low; Cortese: variable). Adding the source's own certainty rating where it exists would cost one column and remove most of the label disputes in §M10.

---

## 8. Replacement URLs

### Required (404 / non-scholarly)

| Current | Status | Replacement |
|---|---|---|
| `https://addi.ehu.es/handle/10810/26594` (lines 64, 214) | **404** | **[https://pubmed.ncbi.nlm.nih.gov/29494195/](https://pubmed.ncbi.nlm.nih.gov/29494195/)** — Lehtonen et al., *Psychol Bull* 2018;144(4):394–425, DOI [10.1037/bul0000142](https://doi.org/10.1037/bul0000142). Verified live. |
| `https://psychiatry.arizona.edu/node/1960` (line 215) | **404** | No peer-reviewed source exists for the "wait 90 minutes" rule — which is itself the point. Replace with a sourced negative statement: *"Bu qaydanı yoxlayan nəzarətli sınaq yoxdur; iddia podkastdan yayılıb və rəyçili ədəbiyyatda kofein qəbulunun oyanışdan sonrakı optimal vaxtı barədə sınaq qeydə alınmayıb. Kofein üzrə ən geniş rəyçili mövqe sənədi də belə bir vaxt tövsiyəsi vermir ([Guest et al. 2021, J Int Soc Sports Nutr 18:1](https://pubmed.ncbi.nlm.nih.gov/33388079/))."* If a quotation from Grandner is wanted, the live republication is [Sleepopolis, "Controversy over the wait-to-caffeinate rule"](https://sleepopolis.com/news/controversy-over-wait-to-caffeinate-rule/) — mark it explicitly as a secondary source. |
| `https://www.ftc.gov/news-events/news/press-releases/2016/01/lumosity-pay-2-million-settle-ftc-deceptive-advertising-charges-its-brain-training-program` (lines 88, 194) | **404 from this environment** — note that `https://www.ftc.gov/` itself returns 404 here, so this is very likely a network-level block rather than a dead page. Verify from an unfiltered connection before changing it. | If a durable alternative is wanted, use the peer-reviewed news report: **Underwood E., "Brain game–maker Lumosity fined $2 million for false advertising", *Science*, 5 Jan 2016, DOI [10.1126/science.aae0179](https://doi.org/10.1126/science.aae0179)**; secondary confirmation: [NBC News, 5 Jan 2016](https://www.nbcnews.com/business/consumer/lumosity-pay-2m-settle-ftc-charges-over-brain-training-ads-n490571). |
| `https://scienceblog.com/cold-immersion-plasma-noradrenaline-dopamine-two-hour-claim/` (lines 76, 205) | Non-scholarly | **[Srámek et al., Eur J Appl Physiol 2000;81(5):436–42, PMID 10751106](https://pubmed.ncbi.nlm.nih.gov/10751106/)** — the actual source of the 250% figure. Add the safety reference [Tipton et al. 2017, PMID 28833689](https://pubmed.ncbi.nlm.nih.gov/28833689/). |
| `https://www.Gwern.net/doc/psychology/spaced-repetition/2018-bisra.pdf` (line 40) | Mirror PDF | **[Bisra et al., *Educ Psychol Rev* 2018;30:703–725, DOI 10.1007/s10648-018-9434-x](https://doi.org/10.1007/s10648-018-9434-x)** — verified live (HTTP 200). |
| `https://Www.Gwern.net/doc/statistics/prediction/2021-milkman.pdf` (line 109) | Mirror PDF | **[Milkman et al., *Nature* 2021;600:478–483, PMID 34880497](https://pubmed.ncbi.nlm.nih.gov/34880497/)**, DOI [10.1038/s41586-021-04128-4](https://doi.org/10.1038/s41586-021-04128-4). |

### Recommended upgrades (press release / news → primary)

| Current | Replacement |
|---|---|
| `sciencedaily.com/.../150709133044.htm` (line 117, Stothart) | [PMID 26121498](https://pubmed.ncbi.nlm.nih.gov/26121498/), DOI [10.1037/xhp0000100](https://doi.org/10.1037/xhp0000100) |
| `apa.org/news/press/releases/2025/11/...` (line 74, fasting) | [PMID 41182703](https://pubmed.ncbi.nlm.nih.gov/41182703/), DOI [10.1037/bul0000492](https://doi.org/10.1037/bul0000492) |
| `hrs.isr.umich.edu/bibcite/reference/18617` (line 76, loneliness) | [PMID 39802418](https://pubmed.ncbi.nlm.nih.gov/39802418/), DOI [10.1038/s44220-024-00328-9](https://doi.org/10.1038/s44220-024-00328-9) |
| `news.yorku.ca/2013/...` (line 44, Sana) | [Sana, Weston & Cepeda 2013, *Computers & Education* 62:24–31, DOI 10.1016/j.compedu.2012.10.003](https://doi.org/10.1016/j.compedu.2012.10.003) |
| `spectrum.ieee.org/brain-hackers-beware...` (lines 92, 102, tDCS) | [Horvath, Forte & Carter 2015, *Neuropsychologia* 66:213–36, PMID 25448853](https://pubmed.ncbi.nlm.nih.gov/25448853/) |
| `psychologicalscience.org/news/releases/self-control-may-not-be-a-limited-resource...` (line 107) | [Inzlicht & Schmeichel 2012, *Perspect Psychol Sci* 7(5):450–63, PMID 26168503](https://pubmed.ncbi.nlm.nih.gov/26168503/) |
| `news.gatech.edu/news/2018/07/16/...` (line 74, dehydration) | [Wittbrodt & Millard-Stafford 2018, *Med Sci Sports Exerc* 50(11):2360–8, PMID 29933347](https://pubmed.ncbi.nlm.nih.gov/29933347/) |
| `evidence.nihr.ac.uk/alert/...` (line 234, COVID ~6 IQ points) | [Hampshire et al. 2024, *N Engl J Med* 390:806–818, PMID 38416429](https://pubmed.ncbi.nlm.nih.gov/38416429/) |
| `psypost.org/...creatine-sleep-deprived...` (line 84) | Cite the trial itself, or delete the sleep-deprivation claim per M9. |
| `hopkinsmedicine.org/.../cognitive-speed-training...` (line 92) | [Rebok/ACTIVE 20-year, *Alzheimers Dement (N Y)* 2026;12(1):e70197, PMID 41669119](https://pubmed.ncbi.nlm.nih.gov/41669119/) — HR 0.75 (0.59–0.95) for speed training **with boosters**; no effect without boosters (HR 1.01) and no effect of memory or reasoning training. The report's "40%-ə qarşı 49%" is not in the primary paper; use the hazard ratios. |
| `bps.org.uk/research-digest/cure-procrastination-forgive-yourself` (line 121) | [Wohl, Pychyl & Bennett 2010, *Pers Individ Dif* 48(7):803–8, DOI 10.1016/j.paid.2010.01.029](https://doi.org/10.1016/j.paid.2010.01.029) |
| `livescience.com/...dopamine-fasting...` (line 115) | Keep Harvard Health; add Sepah's own writing if the quotation is load-bearing. |

### Transport note

`https://ldr.lps.library.cmu.edu/article/id/688/` and `.../article/688/galley/597/view` (line 58, van der Slik reanalysis and Hartshorne's reply) could not be reached from this environment (connection closed by the proxy, not an HTTP 404). Re-test from an unfiltered connection before replacing; the fallback is the *Language Development Research* DOI for that article.

---

## 9. What I did not check

- The 22 figure groups already covered by `fact_check.md`, and the FSI class-hour question it left open.
- Azerbaijani-language accuracy, style, and the legal paragraph on Azerbaijani controlled-substance law (lines 90, 99) — the report already self-flags that methylphenidate/modafinil scheduling could not be confirmed, and that remains open.
- The Azerbaijani↔Turkish intelligibility study (line 62) beyond confirming the report's own hedge; note that its sample is **Iranian** Azerbaijani speakers, whose Turkish-media exposure differs from Republic-of-Azerbaijan speakers, which weakens the "skip beginner materials" recommendation more than the report admits.
- Full-text reading of Kim & Webb 2022, Hou & Min 2025, Cheon et al. 2025, Tseng et al. 2024 and Jiang et al. 2021 — abstract-level only.
