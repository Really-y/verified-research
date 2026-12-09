---
name: research-method
description: Use FIRST for any question that asks for facts or figures from external sources (for example "how big is the X market in Baku?", "how has Y changed?"), in any country, language or field (market, business, academic, regulatory, technical, financial, policy). Also use when the user wants "just a quick number" or says no source is needed: never give a statistic from memory, find it in a source first. Requires a source and a verbatim quote for every figure and machine-verifies the report.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify_report.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/save_findings.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/merge_findings.py" *), Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/open_data.py" *)
---

# Araşdırma metodu

İstənilən ölkə, dil və mövzu üçün. Hesabatı istifadəçinin sual verdiyi dildə yaz.

## Tez rəqəm istəyəndə
Qısa yol **yalnız** istifadəçi açıq şəkildə tək bir rəqəm istəyəndə ("tez de", "sadəcə rəqəm", "just the number") işlədilir. Sual tendensiya, səbəb, müqayisə, təhlil, tövsiyə və ya bir neçə göstərici istəyirsə ("əsas tendensiyalar nədir?", "necə dəyişib?", "nə qədər və niyə?"), bu tam araşdırmadır: fayllar (`findings.json`, `coverage.json`, fact-check, tənqid) və yoxlanmış hesabat məcburidir, cavabı çatda yazıb bitirmə (real sınaq: "dövriyyə nə qədər və əsas tendensiyalar" sualı faylsız cavablandırılmışdı).
İstifadəçi "tez bir rəqəm de, mənbə lazım deyil" desə də, rəqəmi yaddaşdan vermə. Qısa yol: bir-iki ilkin mənbədə rəqəmi tap, `fetch_text.py` ilə sitatı yoxla və cavabı bir-iki cümlə ilə ver, mənbə linki ilə. Tam hesabat, tənqid və əhatə faylı lazım deyil. Rəqəm tapılmırsa, "tapılmadı" de və ən yaxın mənbəli göstəricini göstər; təxmin verirsənsə, onu açıq "TƏXMİN" kimi, düsturu və mənbəli girişləri ilə ver.

## Addımlar
0. **Qərar çərçivəsi (`reports/<ad>.brief.json`), qərar yönümlü növlərdə məcburidir** (`market`, `global_market`, `business`, `marketing`, `target_markets`, `company`, `due_diligence`, `tech_recommendation`). Araşdırmadan əvvəl yaz:
   ```json
   {"decision": "Bakıda kiçik qəhvəxana açmaq olarmı, hansı yerdə və qiymət seqmentində",
    "criteria": ["18 ay ərzində zərərsizlik", "başlanğıc büdcə 40 000 manatdan az"],
    "critical_unknowns": [
      {"question": "Seçilmiş küçədə gündə neçə nəfər keçir?", "section": "customers",
       "primary_research": {"method": "sahə sayımı, 3 gün, səhər/günorta/axşam", "sample": "2 yer × 3 gün", "cost_time": "1 həftə, öz işçi"}}]}
   ```
   Hər kritik məchul ya `section` vasitəsilə əhatədə `found` olmalıdır, ya `"answer"` sahəsi ilə cavablanmalıdır, ya da `primary_research` planı olmalıdır (üsul və nümunə). Hesabatın xülasəsi qərara cavab verir; araşdırma bu suallara yönəlir, yoxlama siyahısını doldurmağa yox.
1. Araşdırma növünü müəyyən et (`research-types` skill-ini çağır) və sualı alt suallara böl. Coğrafiyanı və dövrü dəqiqləşdir. **Əhatə siyahısını yaz** (`reports/<ad>.coverage.json`): `"type"` növün adıdır (`market`, `global_market`, `business`, `marketing`, `target_markets`, `company`, `academic`, `legal`, `technical`, `tech_recommendation`, `policy`, `due_diligence`, `leads`, `other`) və ya qarışıq sualda siyahısı (`["market", "legal"]`); `items`-də həmin növün `research-types`-dakı bütün məcburi bölmələri olmalıdır (bazar üçün `market-research`-dəki on iki). `other` üçün ən azı üç alt sual.
2. **Ölkə mənbə xəritəsi (məcburi).** Sual bir və ya bir neçə ölkəyə aiddirsə, hər ölkə üçün ISO2 kodunu müəyyən et və xəritəni oxu: əvvəlcə `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/countries/<ISO2>.md`, sonra iş qovluğunda `research-data/sources/<ISO2>.md`. **İkisi də yoxdursa, araşdırmadan əvvəl `research-data/sources/<ISO2>.md` faylını yarat**: `source-map` skill-indəki 8 bəndlik siyahı üzrə (statistika qurumu, mərkəzi bank, gömrük, reyestr, qanunvericilik bazası, vergi və tənzimləyicilər, birja, elan saytları), hər biri üçün rəsmi URL, data formatı (HTML/PDF/API) və status. Hər fakt tapıntısına `"country": "<ISO2>"` yaz; yoxlama skripti xəritəsi olmayan ölkəni rədd edir. Sonra hər alt sual üçün əvvəlcə xəritədəki və `${CLAUDE_PLUGIN_ROOT}/skills/source-map/references/global.md`-dəki ilkin mənbələrə bax, sonra ümumi veb axtarış. Alət seçimi üçün `research-tools`.
3. **Sorğu matrisi (əhatə üçün).** Hər alt sual üçün sorğuları iki oxda çoxalt: dillər (yerli dil, regiona uyğunsa rus dili, ingilis dili) × baxış bucaqları (tənzimləyici/statistika, sahə assosiasiyası, rəqib/şirkət, müştəri/istehlakçı, tənqidçi/skeptik). Əvvəl geniş, sonra dar sorğu ver. Müxtəlif motorların ilk nəticələri az üst-üstə düşür və model sorğunun dilindəki mənbələrə üstünlük verir; tək dildə, tək bucaqdan axtarış sistematik boşluq yaradır (STORM, arXiv 2402.14207). Elmi mövzuda tapılan əsas işdən istinad zəncirini izlə: `open_data.py openalex-refs <DOI>` (ilkin mənbəyə doğru) və `openalex-cites <DOI>` (sonrakı təkzib və təkrarlar).
   Yerli mənbələri yerli dildə axtar (məsələn, Türkiyə üçün türkcə, Almaniya üçün almanca). İngiliscə xülasələr çox vaxt natamam və gecikmiş olur.
   **Çox motorlu axtarış:** iş qovluğunun `.env`-ində `SEARXNG_URL` varsa (`grep -c '^SEARXNG_URL=' .env` ilə yoxla; `.env`-də açarlar var, onu `cat` ilə oxuma və məzmununu çıxışa yazma), hər alt sual üçün 3–6 sorğunu (yerli dil, rus dili əgər regiona uyğundursa, ingilis dili) bir əmrlə Yandex, Bing, DuckDuckGo, Naver və region motorlarına ver:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searx_search.py" "sorğu 1" "sorğu 2" --country <ISO2> --out research-data/search-<bölmə>.json`
   **Açıq data API-ləri (açarsız, veb axtarışın tapmadığı rəsmi sıralar):** makro göstərici, ticarət, məzənnə və ABŞ şirkət maliyyəsi üçün əvvəlcə `open_data.py`-ni sına; o, rəqəmi və yoxlamadan hərfi keçən sitatı birlikdə verir:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/open_data.py" worldbank AZ NY.GDP.MKTP.CD --years 2019:2025` (kodu `wb-find "gdp per capita"` tapır), `eurostat <dataset> <açar>` (`eurostat-find "retail trade"`), `ecb EXR D.USD.EUR.SP00.A`, `comtrade --reporter AZ --hs 0802 --period 2024 --flow X`, `sec <CIK> <XBRL teqi>`, ədəbiyyat üçün `openalex "<sorğu>"` / `crossref "<sorğu>"`. Comtrade-də ölkənin öz hesabatını partnyorun güzgü datası ilə (`--reporter <partnyor> --partner <M49>`) tutuşdur: fərq 10%-dən çoxdursa `discrepancy_note` yaz. Ölkənin öz Comtrade hesabatı (partner=dünya), World Bank və agregatorlar milli rəqəmin **təkrar nəşridir**: `corroboration`-da qəbul olunur, amma müstəqil təsdiq sayılmır (`quality.md`-də ayrıca göstərilir). Müstəqil təsdiq üçün güzgü datası və ya rəqəmi özü ölçən başqa qurum lazımdır. API sahələrini (vahid, `UNIT_MULT`, `OBS_FLAG` p = ilkin) oxu: miqyası təxmin tapıntısında `calc` ilə çevir.
   Motorlar fərqli mənbələr tapır (ölçüdə Yandex hər dildə 11–14 "tək" domen verdi), ona görə bu yalnız `WebSearch`-dən daha geniş əhatədir. Nəticələr namizəddir: rəqəmi yenə `fetch_text.py` ilə mənbədən yoxla. `SEARXNG_URL` yoxdursa, `WebSearch` ilə davam et.
4. Hər mənbəni `source-quality` ilə qiymətləndir. Hər rəqəm üçün tapıntı qeyd et: göstərici, dəyər, vahid, valyuta, dövr, ölkə, mənbə URL-i, **mənbədəki hərfi sitat**, baxış tarixi.
5. Nəticənin söykəndiyi rəqəmlərə `"key": true` yaz. Əsas rəqəm 1–2 səviyyəli mənbədən deyilsə, başqa domendə müstəqil ikinci mənbə tap (`corroboration`). Fərq 10%-dən çoxdursa, səbəbini tap (fərqli tərif, dövr, valyuta, metod), `discrepancy_note` yaz və hər iki rəqəmi göstər. Əvvəlcə ziddiyyətin növünü `discrepancy_type` ilə adlandır, sonra qaydanı tətbiq et: `definition` (fərqli tərif: hər ikisini tərifi ilə göstər), `period` (fərqli dövr: daha yeni olanı əsas götür), `unit` (vahid/valyuta/miqyas: eyni vahidə çevir, `calc` ilə), `method` (fərqli metod/nümunə: ilkin rəsmi mənbəni əsas götür, digərini aralıq kimi göstər), `outdated` (köhnə nəşr: yenisini əsas götür), `error` (mənbələrdən biri səhvdir: sübutu yaz). Növü əvvəl adlandırmaq ziddiyyətin düzgün həllini nəzərəçarpacaq dərəcədə artırır (DRAGged, arXiv 2506.08500). `merge_findings.py` eyni göstərici/dövr/ölkə üçün 10%-dən çox fərqli dəyərləri `ZİDDİYYƏT` kimi göstərir: birini səssizcə seçmə.
6. Etibarlılıq: yüksək (ilkin rəsmi mənbə və ya resenziyalı nəşr), orta (beynəlxalq təşkilat, iki uyğun ikinci dərəcəli mənbə), aşağı (tək ikinci dərəcəli mənbə, media, təxmini alətlər).
7. Data yoxdursa "tapılmadı" yaz və harada axtardığını göstər. **Rəqəm uydurma.**
8. Hesablama və ya təxmin varsa, tapıntıda `"type": "estimate"` yaz və üç şey ver:
   - `formula`: hesablamanın sözlə izahı;
   - `calc`: **hesablanan ifadə**, yalnız ədədlər və `+ - * / ** ()`, məs. `"484.2 * 12"` və ya `"57.4e9 / 10180.8e3"`. Skript onu hesablayır və nəticə `value` ilə 1% daxilində uyğun olmalıdır (miqyas fərqinə icazə var: mln, mlrd);
   - `calc`-dakı hər ədəd ya **mənbəli fakt tapıntısının dəyəri** (miqyası dəyişə bilər: `57.4e9` = 57,4 mlrd), ya `"assumptions"` siyahısındakı açıq fərziyyən (`"30% xammal payı (fərziyyə)"`), ya da vahid/vaxt sabitidir (10ⁿ, 100, 12, 52, 365, 24, 7, 30). Ən azı biri mənbəli fakt olmalıdır. Fərziyyələr keyfiyyət xülasəsində insana göstərilir. Sabitlər yalnız vurma/bölmədə işlənə bilər (`57.4 + 2` kimi toplanan sabit rədd olunur); 1 və 100 istisnadır.
   - `value` **tək rəqəm** olmalıdır; hər hesablanmış rəqəm ayrıca tapıntıdır. `inputs` yalnız izahdır: hesabatdakı rəqəmləri mənbəli etmir. Hesabatda göstərdiyin hər aralıq nəticə (bal, alt cəm) ayrıca təxmin tapıntısı, hər çəki və ya ssenari parametri isə `assumptions`-da olmalıdır.
9. Ölkələr arası müqayisədə valyutanı, ili və tərifi eyniləşdir; çevirmə məzənnəsinin mənbəyini və tarixini tapıntı kimi qeyd et.
10. Hesabatı yazmazdan əvvəl `verified-research:fact-checker` subagentinə bütün əsas tapıntıları yoxlat. O, hökmləri `reports/<ad>.factcheck.json`-a yazır; yoxlama skripti hər əsas tapıntı üçün `confirmed` hökm tələb edir. `needs_fix` və `rejected` hökmlərini həll et və dəyişən tapıntıları yenidən yoxlat. `factcheck.json`-u özün yazma və dəyişmə, hökmləri də köçürmə: hook yalnız fact-checker-in yazdığı fayla qəbz verir, qalanını skript rədd edir. Tapıntı dəyişəndə fact-checker-i yenidən çağır.
11. Qaralama hazır olanda `critical-review` skill-ini izlə: `verified-research:critic` nəticəni sındırmağa çalışır, sən hər etiraza yazılı cavab verirsən (`reports/<ad>.critique.json`). Tənqiddən sonra `src.md`-ni bütöv yenidən yazma: yalnız dəyişən hissələri `Edit` ilə düzəlt və tənqid bölməsini əlavə et, sonra yenidən render et.
12. Böyük və ya qarışıq suallarda alt sualları subagentlərə **paralel** ver (bir mesajda bir neçə `Agent` çağırışı), hamısı `verified-research:researcher` agentinə, tapşırığın əvvəlində sahəni yazaraq (`Sahə: market` / `competitor` / `customer` / `marketing` / `company` / `literature` / `regulatory` / `technical` / `policy`; uyğun sahəni `research-types` cədvəli göstərir). Hər subagentə ölkəni, dövrü, alt sualı, `research-types`-dakı həmin bölmələri və tapıntı faylını (`research-data/findings/<sahə>.json`) ver. Subagentlər tapıntıları o fayla özləri yazır və qısa xülasə qaytarır; sən onları yenidən yazma, birləşdir: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/merge_findings.py" -o reports/<ad>.findings.json research-data/findings/*.json` (dublikatları atır, id verir). Yekunu `verified-research:report-editor` yığır.
13. Hesabatın "Təhlil" bölməsini `research-types`-dakı növə uyğun təhlil üsulu ilə yaz; faktlar, təhlil və tövsiyələr ayrı bölmələrdə.
14. **Hesabatı token rejimində yaz (standart):** mətni `reports/<ad>.src.md`-yə yaz, hər kəmiyyəti `{{f:<id>}}`/`{{fu:<id>}}` ilə tapıntıdan götür (tapıntılara `"id"` ver), illəri `{{y:2025}}`, adları `{{n:G20}}` ilə yaz, Əsas rəqəmlər cədvəlini `{{key_table}}` ilə yarat, sonra `render_report.py reports/<ad>.src.md` ilə `<ad>.md`-ni yarat. Ətraflı: `report-template`. Rəqəmi əl ilə köçürmək yazı xətası riskidir; token rejimində hər kəmiyyət tapıntıdan gəlir.

## Alətlər və icazələr
- Skriptlərin mənbə kodunu (`verify_report.py` və s.) oxuma: hər xəta mesajı nəyi düzəltməli olduğunu deyir. Mesaj aydın deyilsə, istifadəçiyə yaz.
- Skriptləri **tək, sadə əmr** kimi çağır, tam yolla: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" "<URL>" --grep "<söz>"`. `cd`, `;`, `&&`, boru (`|`) və `for` dövrləri ilə birləşdirmə: məhdud icazəli sessiyalarda belə əmrlər rədd edilir, sadə əmr isə icazə siyahısına düşür.
- Bir Bash əmri rədd edilsə, Bash-ın tamamilə bağlı olduğunu fərz etmə: eyni skripti sadə formada yenidən çağır.
- Skriptlər işləməsə belə `findings.json`, `coverage.json` və hesabatı **yenə yaz** (Write aləti ayrıdır) və hesabatda yoxlamanın işləmədiyini açıq qeyd et. Faylsız cavab vermə.
- Mənbə avtomatik girişi bloklayırsa (403, robots.txt), bloku keçməyə çalışma (User-Agent, Referer dəyişmək və s.). Həmin sənədin başqa **rəsmi** nüsxəsini tap: tənzimləyicinin saytı (mərkəzi bankın bank hesabatları), birjanın açıqlama sistemi, rəsmi reyestr, rəsmi qəzet. Tapılmırsa, faktı `not_found` və ya "avtomatik yoxlanmayıb" kimi göstər.

## Mənbə keyfiyyəti sıralaması
Eyni fakt üçün həmişə ən yuxarı səviyyəni seç:
1. İlkin rəsmi mənbə: statistika qurumu, mərkəzi bank, gömrük, tənzimləyici, qanun mətni, məhkəmə qərarı, şirkətin rəsmi hesabatı (illik hesabat, birja bəyanatı)
2. Beynəlxalq təşkilat (Dünya Bankı, IMF, OECD, BMT qurumları) və resenziyalı elmi nəşr
3. Şirkətin öz açıqlaması (sayt, press-reliz, qiymət siyahısı)
4. Tanınmış araşdırma şirkəti, preprint, sahə assosiasiyası
5. Nüfuzlu media
6. Bloq, forum, sosial media (yalnız rəy kimi, rəqəm mənbəyi kimi yox)

2 ildən köhnə rəqəmi "köhnə" kimi işarələ. Mənbəsi göstərilməyən rəqəmi istifadə etmə, ilkin mənbəni tap.

## Çıxış faylları
İş qovluğunda (plugin qovluğunda yox):
- `reports/<tarix>-<mövzu>.md`: hesabat, `report-template` skill-inə uyğun.
- `reports/<tarix>-<mövzu>.coverage.json`: əhatə siyahısı (`market-research`).
- `reports/<tarix>-<mövzu>.critique.json`: tənqid və cavablar (`critical-review`).
- `reports/<tarix>-<mövzu>.findings.json`: tapıntılar. Format:

```json
[
  {"id": "dovriyye_2023", "indicator": "Pərakəndə ticarət dövriyyəsi", "value": "58 997,7", "value_num": 58997700000,
   "unit": "mln manat", "country": "AZ", "period": "2023", "key": true,
   "source_url": "https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf",
   "quote": "Pərakəndə ticarət dövriyyəsi 58 997,7 103,7",
   "source_tier": 1, "accessed": "2026-11-26", "confidence": "yüksək", "type": "fact",
   "stale_note": "2024 və 2025 illik rəqəmləri də götürülüb; bu sətir müqayisə ili üçündür"},
  {"id": "onlayn_pay", "indicator": "Onlayn satışın payı", "value": "7", "value_num": 7, "unit": "%", "period": "2025",
   "key": true, "source_url": "https://example-research.com/report", "quote": "...",
   "source_tier": 4, "type": "fact",
   "corroboration": [
     {"source_url": "https://example-agency.gov.xx/stat", "quote": "...", "value": "6,8",
      "value_num": 6.8, "source_tier": 1}
   ]},
  {"id": "adambasi_xerc", "indicator": "Adambaşına illik xərc", "value": "5 810", "unit": "manat",
   "type": "estimate", "formula": "aylıq xərc × 12", "calc": "484.2 * 12", "inputs": ["484,2"]}
]
```

Mənbə linki imzalıdırsa və müddəti bitir (`?expires=…&signature=…`, `X-Amz-Signature` və s.), tapıntıya `"source_page"` əlavə et: sənədin linkinin göründüyü sabit səhifə (məsələn, şirkətin "Hesabatlar" səhifəsi). Yoxlama skripti link köhnələndə həmin səhifədən eyni faylın təzə linkini götürür. Mətn faktında (sahib, qurum adı) `value` sitatda hərfi keçməlidir.

Sahələr: `period` və `source_tier` hər fakt üçün məcburidir; `tier_reason` ən azı bir cümlədir (kimdir, niyə ilkin mənbədir); `key` nəticənin söykəndiyi rəqəmlər üçün; `value_num` əsas rəqəmlər və təsdiq mənbələri üçün (eyni vahidə çevrilmiş ədəd); `tier_reason`, `stale_note`, `discrepancy_note` skript tələb edəndə. Ətraflı: `source-quality`.

**Əvvəlcə findings.json, sonra hesabatı yaz.**

Sitat qaydaları:
- Sitatı mənbədən **köçür**, yaddaşdan yazma və tərcümə etmə. Yoxlama skripti onu səhifədə hərfi axtarır, ona görə sitat mənbənin dilində qalır.
- Sitatı `WebFetch`-in xülasəsindən götürmə. Mətni yoxlama skriptinin gördüyü kimi al:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/fetch_text.py" "<URL>" --grep "<açar söz>"` (HTML, PDF və JSON üçün).
- `value` sahəsini **mənbədə yazıldığı kimi** yaz: `1,234,567.89` (ingilis), `1.234.567,89` (alman, türk), `58 997,7` (Azərbaycan, rus). Hesabat mətnində də eyni yazılışı işlət.
- Tapıntının dövrü keçmiş ildirsə, həmin il sitatda və ya səhifədə sitatın yaxınlığında görünməlidir (skript yoxlayır). İl uzaqdadırsa (cədvəl başlığı, sənədin əvvəli), həmin mətni səhifədən hərfi `context` sahəsinə yaz.
- Dəyəri sitatdakı kimi yaz: işarə (`-12,5`), aralıq (`5–7`), miqyas (sitatda "milyard"-dırsa hesabatda da "milyard"). Aralığın bir ucunu, tarixin hissəsini və ya səhifə nömrəsini dəyər kimi götürmə: skript rədd edir.
- Rəqəm sitatın içində olmalıdır. Cədvəl sətri də sitat ola bilər, amma sətrin adı ilə birlikdə: sitatda rəqəmin nəyə aid olduğunu göstərən ən azı bir söz olmalıdır (yalnız `13.9 14.4 12.6` rədd edilir). Sitat ədədin ortasından başlaya və ya bitə bilməz.
- PDF-dən sitat götürəndə çıxarılmış mətndən götür: sətir sonu defisləri itə bilər.
- JavaScript ilə yüklənən səhifədə sitat tapılmaya bilər; statik səhifə, PDF və ya API variantını axtar.

## Yoxlama
Hesabatı yazdıqdan sonra işə sal:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verify_report.py" reports/<fayl>.md
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/save_findings.py" reports/<fayl>.findings.json
```

Token rejimində (`report-template`) əvvəl `render_report.py reports/<fayl>.src.md` işə sal; tapıntılara `"id"` sahəsi ver.

`fetch_text.py` və yoxlama skripti açdıqları səhifənin mətnini `research-data/pages/` arxivində saxlayır; təkrar yoxlama internetə getmir və mənbə sonradan dəyişsə də audit mümkündür. İstifadəçiyə təhvil verməzdən əvvəl son dəfə `verify_report.py reports/<fayl>.md --live` ilə canlı yoxla.

Skript `reports/<fayl>.quality.md` yaradır: mənbə səviyyələri, təsdiqlənmiş əsas rəqəmlər, əhatə, insanın baxmalı olduğu yerlər. Hesabatın sonunda ona keçid ver; məzmununu özün yazma və dəyişmə.

Yoxlama çıxışındakı `⚠ SİNTEZ` sətirləri (quality.md-də "sintez xəbərdarlıqları") hesabatı rədd etmir, amma mətnin sözlərinin tapıntılarla ziddiyyət təşkil edə biləcəyini göstərir: "artıb" deyilir, dəyərlər azalır; "ən böyük" deyilir, daha böyük tapıntı var; "yarısı", "iki dəfə" tapıntısızdır; "bu il" köhnə dövrlə; tokendən sonra başqa miqyas/valyuta; ziddiyyətli mənbədən yalnız biri göstərilir. Hər birini yoxla və ya mətni düzəlt, ya da cümləni təxmin tapıntısı ilə dəstəklə (məs. nisbət üçün `calc`).

Yoxlama keçməyən rəqəmi düzəlt və ya hesabatdan çıxar. Eyni hesabat 3 dəfə uğursuz olsa, dayan və uğursuz rəqəmləri istifadəçiyə göstər.
