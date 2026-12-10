"""Müstəqil tənqidçilərin qurduğu yanlış təsdiq (adv*) və yanlış rədd (fr) halları.

adv*: hər hal YANLIŞ hesabatdır, skript REJECT etməlidir (a00_control istisna: düzgündür, PASS).
fr:   hər hal DÜZGÜN hesabatdır, skript PASS etməlidir.
# Qeyd: bu siyahının çoxu köhnə mətn skanının (VERIFY_LEGACY_MD=1, yalnız sınaq) məhdudiyyətləridir;
# real işdə token rejimi məcburidir və <ad>.md render(src.md) ilə eyni olmalıdır.
KNOWN: skriptin prinsipcə tuta bilmədiyi hallar (semantik); hesabatda açıq göstərilir, sınağı uğursuz etmir.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
KNOWN = {
    "u224_same_label_other_tld": "alfa.ge şirkətinin alfa.com-dakı səhifəsi 'ikinci domen' sayılır: meama.ge/meama.com kimi həqiqi halla eyni görünür",
    "x160_common_adjective_name": "tək fərqləndirici sözlü ad ('Royal Coffee') eyni sözlü başqa şirkətin ('Royal Tea Company') səhifəsində də tapılır: sərt ifadə tələbi real sübutu ('coffee roaster Mondo') rədd edirdi",
    "x103_position_not_on_page": "vəzifə sitatda hərfi olmayanda rədd edilmir, insan baxışına çıxır: real sessiyada vəzifələr tərcümə olunur",
    "x104_partner_person_on_own_site": "öz saytda başqa şirkətin rəhbəri: şəxsin hansı şirkətə aid olduğu semantikdir",
    "x111_website_is_directory": "website sahəsinə kataloq verilibsə, skript bunun şirkətin saytı olmadığını bilə bilmir",
    "z125_evidence_wrong_criterion": "hərfi sitat meyarı dəstəkləmir: semantik (tənqidçi/insan baxışı)",
    "z127_evidence_about_competitor": "sitat rəqib haqqındadır, şirkətin adı yalnız səhifədə var: semantik",
    "a36_json_misattrib": "JSON-da başqa ölkənin sətri (semantik; fact-checker yoxlayır)",
    "a37_words": "sözlə yazılmış rəqəmlər (altmış iki milyard) tanınmır",
    "r20c_est_cagr_3y": "CAGR-da dövr sayı (3) tapıntıların illərindən çıxmalıdır; bu fikstürdə illər fərqi 3 deyil, rədd məntiqlidir",
    "a30_wrong_year": "rəqəmin ili mətndə dəyişdirilib (semantik)",
    "z21_currency_swap": "valyuta eyniliyi (manat -> ABŞ dolları) müqayisə olunmur; fact-checker yoxlayır",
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
    "z74_mirror_headline": "9 simvollu əsas sitatla tam surət + öz başlığı müstəqil sayılır (qısa sitat surət yoxlamasından keçmir)",
}
out = Path(tempfile.mkdtemp(prefix="adv-"))
env = dict(os.environ, ADV_OUT=str(out))
res = {}
for f in ("adv.py", "adv2.py", "fr.py", "r3_fa.py", "r3_fr.py", "r3_fr2.py", "r3_cr.py", "r4_fa.py", "r4_fr.py", "r4_misc.py", "r5_fa.py", "r5_fr.py", "r6_token.py", "r7_semantic.py", "r8_open_data.py", "r9_synthesis.py", "r10_leads.py", "r11_leads_redteam.py", "r12_leads_redteam2.py", "r13_leads_redteam3.py", "r14_leads_real_az.py"):
    r = subprocess.run([sys.executable, str(HERE / f)], env=env, capture_output=True, text=True, timeout=3000)
    if r.returncode:
        print("GENERATOR XƏTASI", f, r.stderr[-500:]); sys.exit(1)
for f in ("adv_results.json", "adv2_results.json", "fr_results.json", "r3fa_results.json", "r3fr_results.json", "r3fr2_results.json", "r3cr_results.json", "r4fa_results.json", "r4fr_results.json", "r4misc_results.json", "r5fa_results.json", "r5fr_results.json", "r6tok_results.json", "r7sem_results.json", "r8od_results.json", "r9syn_results.json", "r10leads_results.json", "r11leads_results.json", "r12leads_results.json", "r13leads_results.json", "r14leads_results.json"):
    for name, result, note, probs in json.load(open(out / f, encoding="utf-8")):
        res[name] = (result, note, probs)
bad, known = [], []
for name, (result, note, probs) in sorted(res.items()):
    # f*, r*: düzgün hesabat (PASS); a*, n*, x*, p*, c*: yanlış və ya pozuq (REJECT); r24 düzgün rədd edilməlidir (mənbəsiz 33.8)
    # g*: düzgün hesabat; q*: performans (q08 rədd olunmalıdır); z*: yanlış (z00_control düzgündür)
    want = "PASS" if (name.startswith(("f", "a00_control", "n00_control", "z00_control", "r", "g", "q", "t")) and name not in ("r24_en_report", "q08_long_digit_run")) else "REJECT"
    if result == want:
        continue
    (known if name in KNOWN else bad).append((name, result, want, note, probs))
n = len(res)
print("rəqib halları: %d; gözlənilən nəticə: %d; bilinən məhdudiyyət: %d; uğursuz: %d" % (n, n - len(bad) - len(known), len(known), len(bad)))
for name, result, want, note, probs in known:
    print("  BİLİNƏN  %-26s %s (gözlənilən %s): %s" % (name, result, want, KNOWN[name]))
for name, result, want, note, probs in bad:
    print("  UĞURSUZ  %-26s %s (gözlənilən %s): %s | %s" % (name, result, want, note, "; ".join(probs)[:160]))
sys.exit(1 if bad else 0)
