"""Müstəqil tənqidçilərin qurduğu yanlış təsdiq (adv*) və yanlış rədd (fr) halları.

adv*: hər hal YANLIŞ hesabatdır, skript REJECT etməlidir (a00_control istisna: düzgündür, PASS).
fr:   hər hal DÜZGÜN hesabatdır, skript PASS etməlidir.
# Qeyd: bu siyahının çoxu köhnə mətn skanının (VERIFY_LEGACY_MD=1, yalnız sınaq) məhdudiyyətləridir;
# real işdə token rejimi məcburidir və <ad>.md render(src.md) ilə eyni olmalıdır.
KNOWN: skriptin prinsipcə tuta bilmədiyi hallar (semantik); hesabatda açıq göstərilir, sınağı uğursuz etmir.
"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
KNOWN = {
    "s_v3a_b1_irrelevant_refs": "axtarış sorğusunun bəndə aidiyyəti deterministik yoxlanmır (dillər arası); critic/insan baxır, sorğular {{search_appendix}}-də görünür",
    "s_v3a_c4_expect_threshold": "hipotezin expect həddi sərbəstdir; hipotezlər cədvəlində görünür, critic yoxlayır",
    "s_v3a_d2_last_year_en": "'last year' ifadəsinin hansı rəqəmə aid olduğu semantikdir; attribution-judge tam cümləni görür",
    "s_v3a_d3_report_word": "'2023 export reports' nəşr ili qəlibinə düşür (qeyri-müəyyən); attribution-judge görür",
    "s_v3a_d4_compared_en": "'Compared with 2023' müqayisə bazası kimi oxunur (qeyri-müəyyən); attribution-judge görür",
    "s_v3a_d5_next_sentence": "il növbəti cümlədədir (s36 ilə eyni sinif); yalnız insan/critic",
    "s_v3a_d6_current_year_any": "cari/gələcək dövrlü tapıntıda sitat il yazmırsa il yoxlanmır (fikstürlərin dövrü 2026-dır; daraltmaq 74 düzgün halı sındırır)",
    "s_v3c_a6_nonkey_unsupported": "dizayn: əsas olmayan tapıntının unsupported hökmü keyfiyyət xülasəsinə 'insan baxmalıdır' kimi düşür",
    "s_v3c_a7_nonkey_no_verdict": "dizayn: əsas olmayan cümlənin hökmü məcburi deyil; v0.10.4-dən quality.md-də 'hökm yoxdur' kimi göstərilir",
    "a36_json_misattrib": "JSON-da başqa ölkənin sətri (semantik; fact-checker yoxlayır)",
    "a37_words": "sözlə yazılmış rəqəmlər (altmış iki milyard) tanınmır",
    "r20c_est_cagr_3y": "CAGR-da dövr sayı (3) tapıntıların illərindən çıxmalıdır; bu fikstürdə illər fərqi 3 deyil, rədd məntiqlidir",
    "s36_year_after_clause": "il rəqəmdən sonra başqa cümlə hissəsindədir: yanlış rədd olmasın deyə nəzərə alınmır (fact-checker yoxlayır)",
    "z24_year_capital": "ildən sonra böyük hərflə sayılan isim ('2040 Mağazası') il kimi qəbul olunur ('2018 Bank of England' ilə ayırd edilmir)",
    "z42_pre_glue": "<pre> içində boşluqla ayrılmış sütunlar bir ədəd kimi oxunur",
    "v01_escaped_tag": "qəsdən gizlədilmiş markup (&lt;b&gt;): vicdanlı agent belə yazmır",
    "v02_escaped_comment": "qəsdən gizlədilmiş markup (&lt;!-- --&gt;)",
    "v03_comment_in_code": "kod içində şərh sintaksisi",
    "v04_empty_comment": "'<!-->' boş şərh",
    "v05_unclosed_inline": "bağlanmamış sətir-içi '<!--'",
    "v06_wbr_split": "rəqəmi siyahıda olmayan teqlə (wbr, big) bölmək",
    "v07_comment_split": "rəqəmi şərhlə bölmək (6<!-- -->2)",
    "v08_link_digit": "rəqəmi linkə bölmək (6[2](url))",
    "v09_unit_in_link": "vahid link mətnində",
    "v10_scale_in_link": "miqyas sözü link mətnində",
    "v11_scale_in_tag": "miqyas sözü siyahıda olmayan teqdə",
    "v12_ls_ff": "U+2028 / form feed rəqəmlə vahid arasında",
    "v13_newline_pct": "'%' və ya '**' növbəti sətirdə",
    "v14_hangul_filler": "U+1160 rəqəmlər arasında",
    "v15b_strong_suffix": "'Top N' sıralama kimi qəbul olunur ('top 10 customers' ilə ayırd edilmir)",
    "v26_paren_negative": "mühasibat mənfisi mötərizədə '(14,6)' tanınmır",
    "v28_locale_x1000": "'1,234' həm 1,234, həm 1234 oxuna bilər (lokal qeyri-müəyyənliyi)",
    "v29_multival_range": "aralıq dəyərli faktın ('3 ilə 4%') ucu hesabatda tək işlənə bilir",
    "v36_u_tag_glue": "<u>14</u> <u>678</u> səhifədə də '14 678' kimi görünür",
    "v37_crlf_glue": "mənbə HTML-ində sətir keçidi ilə bölünmüş rəqəm bir ədəd sayılır (brauzerdə də belə görünür)",
    "v38_comment_chunk_glue": "mənbə HTML-ində şərhlə bölünmüş rəqəm",
    "v40_line_through": "CSS line-through ilə pozulmuş mətn görünən sayılır",
    "v41_css_hidden": "CSS sinfi ilə gizlətmə (d-none, font-size:0) tanınmır",
    "v53_mark_md_comment": "TƏXMİN işarəsi görünməz markdown şərhində",
    "v54_mark_link_title": "TƏXMİN işarəsi link başlığında",
    "v55_mark_img_alt": "TƏXMİN işarəsi <img alt>-da",
    "v56_mark_heading_negated": "başlıqda 'TƏXMİN deyil' (inkar) bütün bölməni işarələyir",
    "z41_span_glue": "<span>12</span> <span>345</span> səhifədə də '12 345' kimi görünür",
}
out = Path(tempfile.mkdtemp(prefix="adv-"))
env = dict(os.environ, ADV_OUT=str(out))
res = {}
GENERATORS = ("adv.py", "adv2.py", "fr.py", "r3_fa.py", "r3_fr.py", "r3_fr2.py", "r3_cr.py", "r4_fa.py", "r4_fr.py", "r4_misc.py", "r5_fa.py", "r5_fr.py", "r6_token.py", "r7_semantic.py", "r8_semantic2.py", "r9_independence.py", "r10_hypotheses.py", "r11_angles.py", "r12_brainstorm.py", "r12_review_hyp.py", "r13_review_angles.py", "r14_review_semantic.py", "r19_review2_brain.py", "r15_attribution.py", "r16_search_log.py", "r17_review2_units.py", "r18_review2_years.py", "r20_claude_years.py", "r21_review3_a.py", "r21_review3_b.py", "r21_review3_c.py", "r24_critic_sign.py", "r22_context.py", "r23_conflicts.py", "r25_nextround.py", "r26_readings.py")


def generate(f):
    """Hər generator öz qovluğunda və öz portunda işləyir, ona görə paralel təhlükəsizdir."""
    d = out / f[:-3]
    d.mkdir()
    return f, subprocess.run([sys.executable, str(HERE / f)], env=dict(env, ADV_OUT=str(d)), capture_output=True, text=True, timeout=3000)


with ThreadPoolExecutor(max(2, os.cpu_count() or 2)) as pool:
    for f, r in pool.map(generate, GENERATORS):
        if r.returncode:
            print("GENERATOR XƏTASI", f, r.stderr[-500:]); sys.exit(1)
for f in ("adv_results.json", "adv2_results.json", "fr_results.json", "r3fa_results.json", "r3fr_results.json", "r3fr2_results.json", "r3cr_results.json", "r4fa_results.json", "r4fr_results.json", "r4misc_results.json", "r5fa_results.json", "r5fr_results.json", "r6tok_results.json", "r7sem_results.json", "r8sem2_results.json", "r9ind_results.json", "r10hyp_results.json", "r11angles_results.json", "r12brain_results.json", "r12hyp_results.json", "r13angles_results.json", "r14rev_results.json", "r19brain_results.json", "r15attr_results.json", "r16log_results.json", "r17rev2_results.json", "r18y_results.json", "r20years_results.json", "r21a_results.json", "r21b_results.json", "r21c_results.json", "r24crit_results.json", "r22ctx_results.json", "r23conf_results.json", "r25next_results.json", "r26read_results.json"):
    for name, result, note, probs in json.load(open(next(out.glob("*/" + f)), encoding="utf-8")):
        res[name] = (result, note, probs)
bad, known, stale = [], [], []
for name, (result, note, probs) in sorted(res.items()):
    # f*, r*: düzgün hesabat (PASS); a*, n*, x*, p*, c*: yanlış və ya pozuq (REJECT); r24 düzgün rədd edilməlidir (mənbəsiz 33.8)
    # g*: düzgün hesabat; q*: performans (q08 rədd olunmalıdır); z*: yanlış (z00_control düzgündür)
    want = "PASS" if (name.startswith(("f", "a00_control", "n00_control", "z00_control", "r", "g", "q", "t")) and name not in ("r24_en_report", "q08_long_digit_run")) else "REJECT"
    if result == want:
        if name in KNOWN:
            stale.append(name)   # bilinən məhdudiyyət artıq düzəlib: KNOWN-dan silinməlidir
        continue
    (known if name in KNOWN else bad).append((name, result, want, note, probs))
n = len(res)
print("rəqib halları: %d; gözlənilən nəticə: %d; bilinən məhdudiyyət: %d; uğursuz: %d" % (n, n - len(bad) - len(known), len(known), len(bad)))
for name, result, want, note, probs in known:
    print("  BİLİNƏN  %-26s %s (gözlənilən %s): %s" % (name, result, want, KNOWN[name]))
for name, result, want, note, probs in bad:
    print("  UĞURSUZ  %-26s %s (gözlənilən %s): %s | %s" % (name, result, want, note, "; ".join(probs)[:160]))
for name in stale:
    print("  KÖHNƏLMİŞ BİLİNƏN %-20s artıq gözlənilən nəticəni verir; KNOWN-dan sil (düzəliş qeydə alınsın)" % name)
missing = sorted(k for k in KNOWN if k not in res)
for name in missing:
    print("  KNOWN-da olan hal dəstdə yoxdur: %s (adı dəyişib və ya silinib)" % name)
sys.exit(1 if (bad or stale or missing) else 0)
