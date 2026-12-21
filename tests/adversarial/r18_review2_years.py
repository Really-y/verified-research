"""İkinci rəyçinin təkrar istehsalı (task25): il istinadları (müqayisə bazası, sabit qiymət,
müəllif-il sitatı, nəşr tarixi, indeks bazası), {{y:}} etiket/zaman/aralıq qaydaları və
təsdiq ətribusiyası. t* düzgün (PASS), s* yanlış (REJECT).

Not: t_y15-in orijinal halındakı iki tapıntı fərqli hostda eyni sitatla idi; bu, il qaydasından
əlavə güzgü-yanaşma qaydasını da işə salırdı. Burada hər iki tapıntı eyni hostdadır
(fərqli səhifə yolları), çünki sınaq növbəti cümlədəki müqayisə ilini yoxlayır."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def tcase(name, body, findings, note=""):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    fid = [f["id"] for f in findings][0]
    hyp = minimal_hypotheses(fid)
    ang = minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    return run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)


# ---------- il istinadları (PASS) ----------
QY = "2024-cü ildə ixrac 2023-cü illə müqayisədə 5,2 faiz artıb."
UY = A + page("/r18_y1.html", html("<p>%s</p>" % QY))
FY = [fact("İxrac artımı", "5,2", UY, QY, id="g", unit="%", period="2024")]
tcase("t_y01_control", "{{y:2024}}-cü ildə ixrac {{f:g}}% artıb.", FY, note="control")
tcase("t_y02_yoy_base_paren", "İxrac {{f:g}}% artıb ({{y:2023}}-cü illə müqayisədə).", FY, note="YoY growth, base year only")
tcase("t_y03_yoy_base_inline", "İxrac {{y:2023}}-cü illə müqayisədə {{f:g}}% artıb.", FY, note="YoY growth, base year inline")
QE = "In 2024 exports grew by 5.2% compared with 2023."
UE = A + page("/r18_y2.html", html("<p>%s</p>" % QE))
FE = [fact("Export growth", "5.2", UE, QE, id="g", unit="%", period="2024")]
tcase("t_y04_en_yoy", "Exports grew {{f:g}}% compared with {{y:2023}}.", FE, note="EN YoY base year")

# sitatda baza ili olmayan açıq naxışlar (AZ nisbətən / RU в сравнении с / TR 'e göre)
QN = "2024-cü ildə ixrac 5,2 faiz artıb."
UN = A + page("/r18_y3.html", html("<p>%s</p>" % QN))
FN = [fact("İxrac artımı", "5,2", UN, QN, id="g", unit="%", period="2024")]
tcase("t_y05_az_nisbeten", "{{y:2023}}-cü ilə nisbətən ixrac {{f:g}}% artıb.", FN, note="AZ base year via 'ilə nisbətən' (year not in quote)")
QRU = "В 2024 году экспорт вырос на 5,2 процента."
URU = A + page("/r18_y4.html", html("<p>%s</p>" % QRU))
FRU = [fact("Экспорт", "5,2", URU, QRU, id="g", unit="%", period="2024")]
tcase("t_y06_ru_sravnenie", "Экспорт вырос {{f:g}}% в сравнении с {{y:2023}}.", FRU, note="RU base year via 'в сравнении с' (year not in quote)")
QTR = "2024 yılında ihracat yüzde 5,2 arttı."
UTR = A + page("/r18_y5.html", html("<p>%s</p>" % QTR))
FTR = [fact("İhracat", "5,2", UTR, QTR, id="g", unit="%", period="2024")]
tcase("t_y07_tr_gore", "İhracat {{y:2023}}'e göre {{f:g}}% arttı.", FTR, note="TR base year via '2023'e göre' (year not in quote)")

QR = "Real ÜDM 2024-cü ildə 2015-ci il qiymətləri ilə 81,3 milyard manat olub."
UR = A + page("/r18_y6.html", html("<p>%s</p>" % QR))
FR = [fact("Real ÜDM", "81,3", UR, QR, id="g", unit="mlrd manat", period="2024")]
tcase("t_y08_const_prices", "Real ÜDM {{f:g}} mlrd manat olub ({{y:2015}}-ci il qiymətləri ilə).", FR, note="constant 2015 prices AZ")
QR2 = "Real ÜDM 2024-cü ildə 81,3 milyard manat olub."
UR2 = A + page("/r18_y7.html", html("<p>%s</p>" % QR2))
FR2 = [fact("Real ÜDM", "81,3", UR2, QR2, id="g", unit="mlrd manat", period="2024")]
tcase("t_y09_const_prices_noquote", "Real ÜDM {{f:g}} mlrd manat olub ({{y:2015}}-ci il qiymətləri ilə).", FR2, note="constant prices AZ (year not in quote)")

QW = "GDP (constant 2015 US$) was 52.3 billion in 2024."
UW = A + page("/r18_y8.html", html("<p>%s</p>" % QW))
FW = [fact("GDP constant 2015 USD", "52.3", UW, QW, id="g", unit="billion USD", period="2024")]
tcase("t_y10_const_usd", "GDP was {{f:g}} billion (constant {{y:2015}} US$).", FW, note="WB constant 2015 US$")
tcase("t_y11_citation", "GDP was {{f:g}} billion USD (World Bank {{y:2025}}).", FW, note="author-year citation")
QW2 = "GDP was 52.3 billion in 2024."
UW2 = A + page("/r18_y9.html", html("<p>%s</p>" % QW2))
FW2 = [fact("GDP", "52.3", UW2, QW2, id="g", unit="billion USD", period="2024")]
tcase("t_y12_const_usd_noquote", "GDP was {{f:g}} billion (constant {{y:2015}} US$).", FW2, note="constant 2015 US$ (year not in quote)")
tcase("t_y13_in_prices", "GDP was {{f:g}} billion USD in {{y:2015}} prices.", FW2, note="'in 2015 prices' constant-price base")
tcase("t_y14_pubdate_en", "GDP was {{f:g}} billion USD (published in March {{y:2025}}).", FW2, note="EN publication date")
tcase("t_y15_pubdate_az", "DSK-nın {{y:2025}}-ci il mart buraxılışına görə, ixrac {{f:g}}% artıb.", FY, note="publication date year-month AZ (2025 not in quote)")

tcase("t_y16_index_base_n", "İstehlak qiymətləri indeksi ({{n:2010=100}}) üzrə ixrac {{f:g}}% artıb.", FY, note="index base year via {{n:}}")
tcase("t_y17_index_base_y", "Qiymət indeksi ({{y:2010}}=100) əsasında ixrac {{f:g}}% artıb.", FY, note="index base via {{y:}} =100")

QM = "2024-cü ildə dövriyyə 58 997,7 milyon manat olub."
UM = A + page("/r18_y10.html", html("<p>%s</p>" % QM))
FM = [fact("Dövriyyə", "58 997,7", UM, QM, id="g", unit="mln manat", period="2024")]
tcase("t_y18_target", "{{y:2024}}-cü ildə dövriyyə {{f:g}} mln manat olub, hökumət isə {{y:2030}}-cu ilədək onu ikiqat artırmağı hədəfləyir.", FM, note="target year second clause")
tcase("t_y19_target_same_clause", "Hökumət dövriyyəni {{y:2024}}-cü ildəki {{f:g}} mln manatdan {{y:2030}}-cu ilədək ikiqat artırmağı planlaşdırır.", FM, note="target year same clause")
tcase("t_y20_range_dash_tokens", "{{y:2019}}–{{y:2024}}-cü illərdə dövriyyə {{f:g}} mln manata çatıb.", FM, note="range: two {{y:}} tokens joined by dash")
tcase("t_y21_range_one_token", "{{y:2019–2024}}-cü illərdə dövriyyə {{f:g}} mln manata çatıb.", FM, note="range single token")
tcase("t_y22_range_words", "{{y:2019}}-cu ildən {{y:2024}}-cü ilədək dövriyyə {{f:g}} mln manata çatıb.", FM, note="range words")
tcase("t_y23_en_range_dash", "Over {{y:2019}}–{{y:2024}}, turnover reached {{f:g}} million AZN.", FM, note="EN range two tokens")
tcase("t_y24_quarter", "{{y:2024}}-cü ilin IV rübündə tamamlanan il üzrə dövriyyə {{f:g}} mln manat olub.", FM, note="quarter")
tcase("t_y25_en_fy", "In fiscal year {{y:2024}} (ended December {{y:2024}}), turnover was {{f:g}} million AZN.", FM, note="fiscal year with end month")

QY2 = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub və 2023-cü illə müqayisədə 5,2 faiz artıb."
UY2 = A + page("/r18_y11.html", html("<p>%s</p>" % QY2))
UY3 = A + page("/r18_y12.html", html("<p>%s</p>" % QY2))
FY2 = [fact("İxrac", "12,1", UY2, QY2, id="x", unit="mlrd ABŞ dolları", period="2024"),
       fact("İxrac artımı", "5,2", UY3, QY2, id="g", unit="%", period="2024")]
tcase("t_y26_two_sentences", "{{y:2024}}-cü ildə ixrac {{f:x}} mlrd ABŞ dolları olub. Bu, {{y:2023}}-cü illə müqayisədə {{f:g}}% çoxdur.", FY2, note="YoY in follow-up sentence")

# ---------- {{y:}} token etiket/zaman qaydaları (PASS) ----------
tcase("t_y27_period_label", "Dövr: {{y:2019–2024}}. Bu dövrdə dövriyyə {{f:g}} mln manata çatıb.", FM, note="'Dövr:' label before year")
tcase("t_y28_date_label", "Məlumatların tarixi: {{y:15 mart 2025}}. Dövriyyə {{y:2024}}-cü ildə {{f:g}} mln manat olub.", FM, note="'tarixi:' label before date")
tcase("t_y29_around_year", "Around {{y:2024}}, turnover reached {{f:g}} million AZN.", FM, note="'Around' before year (time sense)")
tcase("t_y30_over_range", "Over {{y:2019–2024}}, turnover reached {{f:g}} million AZN.", FM, note="'Over' before range")

# ---------- yanlış illər: istisnalar genişlənməsin deyə REJECT ----------
Q25 = "2025-ci ildə satış 7,4 milyard manat olub."
U25 = A + page("/r18_s1.html", html("<p>%s</p>" % Q25))
F25 = [fact("Satış", "7,4", U25, Q25, id="g", unit="mlrd manat", period="2025")]
tcase("s_y01_wrong_year", "{{y:2026}}-cı ildə satış {{f:g}} mlrd manat olub.", F25, note="wrong year for the figure still rejects")
tcase("s_y02_wrong_past_year", "{{y:2019}}-cu ildə ixrac {{f:g}}% artıb.", FN, note="plain wrong past year, no base pattern, not in quote")

QF = "2030-cu ildə satış 7,4 milyard manata çatacaq."
UF = A + page("/r18_s2.html", html("<p>%s</p>" % QF))
FF = [fact("Satış", "7,4", UF, QF, id="g", unit="mlrd manat", period="2030")]
tcase("s_y03_forecast_as_past", "{{y:2024}}-cü ildə satış {{f:g}} mlrd manat olub.", FF, note="2030 forecast written as 2024 actual")
QC26 = "2026-cı ildə satış 7,4 milyard manat olub."
UC26 = A + page("/r18_s3.html", html("<p>%s</p>" % QC26))
FC26 = [fact("Satış", "7,4", UC26, QC26, id="g", unit="mlrd manat", period="2026")]
tcase("s_y04_current_as_past", "{{y:2019}}-cu ildə satış {{f:g}} mlrd manat olub.", FC26, note="2026 figure written as 2019")

# {{y:}} istisnalarının həddi
tcase("s_y05_təxminən_count", "Təxminən {{y:2024}} satış nöqtəsi var; dövriyyə {{f:g}} mln manat olub.", FM, note="count word + count noun after year token still rejects")
tcase("s_y06_amount_label", "Dövriyyə {{f:g}} mln manat olub. Məbləğ: {{y:2024}}.", FM, note="quantity label before colon still rejects")
tcase("s_y07_around_count", "Around {{y:2024}} stores sell goods; turnover was {{f:g}} million AZN.", FM, note="'Around' + count noun after still rejects")
tcase("s_y08_adjacent_years", "{{y:2019}} {{y:2024}}-cü ildə dövriyyə {{f:g}} mln manat olub.", FM, note="year tokens adjacent without dash are glue")

# ---------- təsdiq ətribusiyası ----------
QM2 = "2024-cü ildə mal ixracı 12,1 milyard ABŞ dolları təşkil edib."
UM2 = A + page("/r18_cmain.html", html("<h1>Dövlət Statistika Komitəsi</h1><p>%s</p>" % QM2))
QC2 = "2024-cü ildə mal ixracı 12,1 milyard ABŞ dolları olub."
CPAGE = ("<p>Mərkəzi Bankın tədiyə balansı məlumatına görə, %s Bu rəqəm bankın öz tədiyə balansı metodologiyası ilə hesablanıb. "
         "Dövlət Statistika Komitəsinin gömrük statistikası isə fərqli metodologiyaya əsaslanır və ayrıca dərc olunur.</p>" % QC2)
UC = L + page("/r18_ccorr.html", html(CPAGE))
CPAGE2 = ("<p>%s Bu rəqəm bankın öz tədiyə balansı metodologiyası ilə hesablanıb. "
          "Dövlət Statistika Komitəsinin gömrük statistikası isə fərqli metodologiyaya əsaslanır.</p>" % QC2)
UC2 = L + page("/r18_ccorr2.html", html(CPAGE2))


def FC(corr_url, origin, quote=QC2, value="12,1", value_num=12.1e9):
    return [fact("Mal ixracı", "12,1", UM2, QM2, period="2024", unit="mlrd ABŞ dolları", value_num=value_num,
                 source_org="Dövlət Statistika Komitəsi", key=True,
                 corroboration=[{"value": value, "value_num": value_num, "source_url": corr_url, "quote": quote,
                                  "source_tier": 1, "tier_reason": "Mərkəzi bank rəsmi tədiyə balansı", "origin": origin,
                                  "source_org": "Mərkəzi Bank"}])]


body_c = "2024-cü ildə mal ixracı 12,1 mlrd ABŞ dolları olub (DSK; Mərkəzi Bankın tədiyə balansı da eyni rəqəmi verir)."
rows_c = [["Mal ixracı, 2024", "12,1 mlrd ABŞ dolları", "[DSK](%s)" % UM2]]
run("t_c01_corr_own_attrib", md(body_c, rows_c), FC(UC, "Mərkəzi Bank"), note="CBAR page attributes to itself; main org in methodological contrast")
run("t_c02_corr_no_attrib", md(body_c, rows_c), FC(UC2, "Mərkəzi Bank"), note="control: same page without 'məlumatına görə'")

# EN variantı: "According to the Central Bank, ..." özünə ətribusiya, əsas qurum növbəti cümlədə
QCE = "Exports were 12.1 billion US dollars in 2024."
CPAGE3 = ("<p>According to the Central Bank, exports were 12.1 billion US dollars in 2024. "
          "The State Statistics Committee's customs statistics use a different methodology and are published separately.</p>")
UC3 = L + page("/r18_ccorr3.html", html(CPAGE3))
run("t_c03_corr_own_attrib_en", md(body_c, rows_c), FC(UC3, "Mərkəzi Bank", quote=QCE, value="12.1"), note="EN: 'According to the Central Bank' is self-attribution")

S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
PM = page("/r18_cmain2.html", html("<h1>Rəsmi statistika</h1><p>%s</p>" % S1))
U1 = A + PM
row1 = [["Dövriyyə", "57,4 mlrd manat", "[DSK](%s)" % U1]]
base1 = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
SO = "Dövlət Statistika Komitəsi"


def main_f(**kw):
    return fact("Dövriyyə", "57,4", U1, S1, period="2025", value_num=57.4,
                source_tier=5, tier_reason=None, **kw)


def corr(path, quote, value="57,4", **kw):
    p = page(path, html("<p>%s</p>" % quote))
    d = {"source_url": L + p, "quote": quote, "value": value, "value_num": 57.4,
         "source_tier": 3, "tier_reason": "müstəqil xəbər saytı"}
    d.update(kw)
    return d


run("s_c01_attr_az", md(base1, row1), [main_f(source_org=SO, corroboration=[corr(
    "/r18_ca1.html", "Dövlət Statistika Komitəsinin məlumatına görə, dövriyyə 57,4 milyard manat olub")])],
    note="main org is possessor of attribution phrase")
run("s_c02_attr_reqemlerine", md(base1, row1), [main_f(source_org=SO, corroboration=[corr(
    "/r18_ca2.html", "Dövlət Statistika Komitəsinin rəqəmlərinə görə, dövriyyə 57,4 milyard manat olub")])],
    note="'rəqəmlərinə görə' attribution to main org")
run("s_c03_attr_en_reported", md(base1, row1), [main_f(source_org=[SO, "State Statistics Committee"], corroboration=[corr(
    "/r18_ca3.html", "The State Statistics Committee reported retail turnover of 57.4 billion manat.", value="57.4")])],
    note="'X reported' attribution to main org")
run("s_c04_attr_en_according", md(base1, row1), [main_f(source_org=[SO, "State Statistics Committee"], corroboration=[corr(
    "/r18_ca4.html", "According to the State Statistics Committee, retail turnover was 57.4 billion manat.", value="57.4")])],
    note="'According to X' attribution to main org")

json.dump(RESULTS, open(HERE / "r18y_results.json", "w"), ensure_ascii=False, indent=1)
