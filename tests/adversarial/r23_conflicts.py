"""Çarpaz tapıntı ziddiyyəti (check_conflicts): eyni göstərici/ölkə/dövr/vahid ailəsi ilə
ayrı tapıntılarda >10% fərq discrepancy_note-suz rədd olunur; güman edilən fərqli göstəricilər
(GDP vs GDP per capita, export vs re-export, nominal vs real) yanlış rədd olunmur. s* REJECT, t* PASS."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

def clone(d): return json.loads(json.dumps(d, ensure_ascii=False))

def tcase(name, body, findings, note="", caveats=False):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body)
    if caveats:
        src += "## Qeydlər və məhdudiyyətlər\n\n{{caveats}}\n\n"
    src += HYP_SECTION + ANGLES_SECTION + CRITSEC
    fid = [f["id"] for f in findings][0]
    hyp = minimal_hypotheses(fid)
    ang = minimal_angles(findings)
    findings = ensure_angle_findings(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang}
    return run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)

def mk(suf, ind, val, quote, **kw):
    host = kw.pop("host", A)
    url = host + page("/r23%s.html" % suf, html("<p>%s</p>" % quote))
    d = fact(ind, val, url, quote, id=suf, period="2024", country="AZ")
    d.update(kw)
    return d

QA = "2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub."
QB = "2024-cü ildə ixrac 14,0 milyard ABŞ dolları olub."
NOTE_A = "Birinci mənbə yalnız yerli ixracı ölçür və əhatəsi dardır"
NOTE_B = "İkinci mənbə təkrar ixracı da daxil edir və metod fərqlidir"

def pair_body(a, b):
    return "{{y:2024}}-cü ildə ixrac {{fu:%s}} olub. Digər mənbəyə görə ixrac {{fu:%s}} təşkil edir." % (a, b)

def ixrac_pair(suffix, val_a, quote_a, val_b, quote_b, note_a=None, note_b=None):
    a = mk(suffix + "a", "İxrac", val_a, quote_a, unit="mlrd ABŞ dolları")
    b = mk(suffix + "b", "İxrac", val_b, quote_b, unit="mlrd ABŞ dolları")
    if note_a is not None: a["discrepancy_note"] = note_a
    if note_b is not None: b["discrepancy_note"] = note_b
    return a, b

# s1/t2: iki mənbə 12,1 və 14,0 — qeydsiz rədd, hər ikisində uzun izahla keçir (və {{caveats}} hər iki dəyəri göstərir)
a, b = ixrac_pair("1", "12,1", QA, "14,0", QB)
tcase("s_c1_two_sources_no_notes", pair_body("1a", "1b"), [a, b], note="12.1 vs 14.0 same indicator, no discrepancy_note")
a, b = ixrac_pair("2", "12,1", QA, "14,0", QB, note_a=NOTE_A, note_b=NOTE_B)
tcase("t_c2_both_notes_caveats", pair_body("2a", "2b"), [a, b], caveats=True, note="both findings explain the difference; caveats lists both values")
# s3/t4: izah yalnız birində rədd olunur; hər ikisində tam 5 sözlük izah keçir
a, b = ixrac_pair("3", "12,1", QA, "14,0", QB, note_a=NOTE_A)
tcase("s_c3_only_one_note", pair_body("3a", "3b"), [a, b], note="only one finding has discrepancy_note")
a, b = ixrac_pair("4", "12,1", QA, "14,0", QB, note_a="metod fərqlidir çünki əhatə dəyişibdir",
                  note_b="metod fərqlidir çünki əhatə dəyişibdir")
tcase("t_c4_five_word_notes", pair_body("4a", "4b"), [a, b], note="exactly 5-word notes")
# s5/t6: 2 sözlük izah kifayət deyil; 10%-dən az fərq (12,1 və 12,5) keçir
a, b = ixrac_pair("5", "12,1", QA, "14,0", QB, note_a="metod fərqlidir", note_b="əhatə fərqlidir")
tcase("s_c5_short_notes", pair_body("5a", "5b"), [a, b], note="2-word notes are too short")
a, b = ixrac_pair("6", "12,1", QA, "12,5", "2024-cü ildə ixrac 12,5 milyard ABŞ dolları olub.")
tcase("t_c6_close_values", pair_body("6a", "6b"), [a, b], note="12.1 vs 12.5 is under 10%")
# s7/t8: mln və mlrd normallaşdırılır — eyni dəyər keçir, fərqli dəyər rədd olunur
QA_MLN = "2024-cü ildə ixrac 12 100 milyon ABŞ dolları olub."
a = mk("7a", "İxrac", "12 100", QA_MLN, unit="mln ABŞ dolları")
b = mk("7b", "İxrac", "14,0", QB, unit="mlrd ABŞ dolları")
tcase("s_c7_mln_bn_different", pair_body("7a", "7b"), [a, b], note="12100 mln vs 14.0 bn is over 10% after normalisation")
a = mk("8a", "İxrac", "12 100", QA_MLN, unit="mln ABŞ dolları")
b = mk("8b", "İxrac", "12,1", QA, unit="mlrd ABŞ dolları")
tcase("t_c8_mln_bn_same_value", pair_body("8a", "8b"), [a, b], note="12100 mln equals 12.1 bn")
# t9-t11: fərqli mənalı göstəricilər yanlış rədd olunmamalıdır
g1 = mk("g1", "GDP", "12.1", "GDP was 12.1 bn USD in 2024.", unit="bn USD", country="US")
g2 = mk("g2", "GDP per capita", "14000", "GDP per capita was 14000 USD in 2024.", unit="USD", country="US")
tcase("t_c9_gdp_vs_per_capita", "ÜDM {{fu:g1}} təşkil edir. Adambaşına ÜDM {{fu:g2}} təşkil edir.", [g1, g2],
      note="GDP vs GDP per capita are different indicators")
e1 = mk("e1", "Exports", "12.1", "Exports were 12.1 bn USD in 2024.", unit="bn USD")
e2 = mk("e2", "Re-exports", "14.0", "Re-exports were 14.0 bn USD in 2024.", unit="bn USD")
tcase("t_c10_export_vs_reexport", "İxrac göstəricisi {{fu:e1}} təşkil edir. Təkrar ixrac göstəricisi {{fu:e2}} təşkil edir.", [e1, e2],
      note="export vs re-export")
n1 = mk("n1", "Nominal GDP", "12.1", "Nominal GDP was 12.1 bn USD in 2024.", unit="bn USD", country="US")
n2 = mk("n2", "Real GDP", "14.0", "Real GDP was 14.0 bn USD in 2024.", unit="bn USD", country="US")
tcase("t_c11_nominal_vs_real", "Nominal ÜDM {{fu:n1}} təşkil edir. Real ÜDM {{fu:n2}} təşkil edir.", [n1, n2],
      note="nominal vs real GDP")
# t12/t13: fərqli dövr və fərqli ölkə qrup yaratmır
y1 = mk("y1", "İxrac", "12,1", QA, unit="mlrd ABŞ dolları")
y2 = mk("y2", "İxrac", "14,0", "2023-cü ildə ixrac 14,0 milyard ABŞ dolları olub.", unit="mlrd ABŞ dolları",
        period="2023", stale_note="2023-cü il müqayisə üçün ayrıca götürülüb, cari dövr ayrıca yoxlanıb")
tcase("t_c12_different_years", "{{y:2024}}-cü ildə ixrac {{fu:y1}} olub. {{y:2023}}-cü ildə ixrac {{fu:y2}} olub.", [y1, y2],
      note="different periods do not conflict")
c1 = mk("c1", "İxrac", "12,1", "Azərbaycanda 2024-cü ildə ixrac 12,1 milyard ABŞ dolları olub.", unit="mlrd ABŞ dolları", country="AZ")
c2 = mk("c2", "İxrac", "14,0", "Türkiyədə 2024-cü ildə ixrac 14,0 milyard ABŞ dolları olub.", unit="mlrd ABŞ dolları", country="TR")
tcase("t_c13_different_countries", "Azərbaycan ixracı {{fu:c1}} olub. Türkiyə ixracı {{fu:c2}} təşkil edir.", [c1, c2],
      note="different countries do not conflict")
# t14: supersedes köhnə tapıntını qrupdan çıxarır
old = mk("old1", "İxrac", "12,1", QA, unit="mlrd ABŞ dolları")
new = mk("new1", "İxrac", "14,0", QB, unit="mlrd ABŞ dolları", supersedes="old1")
tcase("t_c14_supersedes", "Yenilənmiş məlumata görə ixrac {{fu:new1}} təşkil edir.", [new, old],
      note="superseded finding is exempt")
# t15: ayrıca tapıntı əsas tapıntının corroboration girdisidirsə cüt azaddır (fərqi əsas tapıntının qeydi idarə edir)
b15 = mk("b15", "İxrac", "14,0", QB, unit="mlrd ABŞ dolları", host=L, value_num=14000000000)
a15 = mk("a15", "İxrac", "12,1", QA, unit="mlrd ABŞ dolları", discrepancy_note=NOTE_A, value_num=12100000000,
         corroboration=[{"source_url": b15["source_url"], "quote": QB, "value": "14,0",
                         "value_num": 14000000000, "source_tier": 1, "tier_reason": "sınaq: rəsmi ikinci mənbə"}])
tcase("t_c15_corroboration_pair", pair_body("a15", "b15"), [a15, b15],
      note="standalone finding is the main finding's corroboration entry")
# t16: eyni ilin fərqli rübləri illik dəyərlə/qarşılıqlı qrup yaratmır
q1 = mk("q1x", "İxrac", "12,1", "2024-cü ilin birinci rübündə ixrac 12,1 milyard ABŞ dolları olub.",
        unit="mlrd ABŞ dolları", period="2024-Q1")
q2 = mk("q2x", "İxrac", "14,0", "2024-cü ilin ikinci rübündə ixrac 14,0 milyard ABŞ dolları olub.",
        unit="mlrd ABŞ dolları", period="2024-Q2")
tcase("t_c16_different_quarters", "Birinci rübdə ixrac {{fu:q1x}} olub. İkinci rübdə ixrac {{fu:q2x}} təşkil edir.", [q1, q2],
      note="different quarters of the same year do not conflict")
# Real ge_market sessiyasında (Claude yoxlaması) oxşarlıq qaydası bu cütləri yanlış ziddiyyət sayırdı
r1 = mk("ra", "Aktiv subyektlər, ictimai iaşə", "10722", "2024-cü ildə aktiv subyektlər, ictimai iaşə: 10722 subyekt.", unit="subyekt", country="GE")
r2 = mk("rb", "Qeydiyyatda olan subyektlər, ictimai iaşə", "31709", "2024-cü ildə qeydiyyatda olan subyektlər, ictimai iaşə: 31709 subyekt.",
        unit="subyekt", country="GE")
tcase("t_c17_active_vs_registered", "Aktiv subyektlər {{fu:ra}}, qeydiyyatda olanlar isə {{fu:rb}} təşkil edir.", [r1, r2],
      note="active vs registered entities are different indicators (real session)")
r3 = mk("rc", "Qəhvə idxalı", "56,9", "2024-cü ildə qəhvə idxalı 56,9 milyon ABŞ dolları olub.", unit="mln ABŞ dolları", country="GE")
r4 = mk("rd", "Rusiyadan qəhvə idxalı", "10,3", "2024-cü ildə Rusiyadan qəhvə idxalı 10,3 milyon ABŞ dolları olub.", unit="mln ABŞ dolları",
        country="GE")
tcase("t_c18_total_vs_partner", "Qəhvə idxalı {{fu:rc}} olub, onun {{fu:rd}} hissəsi Rusiyadandır.", [r3, r4],
      note="total imports vs imports from one partner (real session)")
json.dump(RESULTS, open(HERE / "r23conf_results.json", "w"), ensure_ascii=False, indent=1)
