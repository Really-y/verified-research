"""Müstəqil təsdiq: əsas mənbəyə istinad, origin və səhifə surəti.
s* yanlış (REJECT), t* düzgün (PASS)."""
import sys, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

# unit: xəritə yükləyicisi
orgs = V.load_source_org_map().get("stat.gov.az", [])
assert any("Dövlət Statistika Komitəsi" in x for x in orgs), orgs

S1 = "2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 milyard manat təşkil etmişdir."
P_M = page("/ind_main.html", html("<h1>Rəsmi statistika</h1><p>%s</p>" % S1))
U = A + P_M
link = "[DSK](%s)" % U
base = "2025-ci ildə dövriyyə 57,4 mlrd manat olub. "
row = [["Dövriyyə", "57,4 mlrd manat", link]]


def main_f(**kw):
    d = fact("Dövriyyə", "57,4", U, S1, period="2025", value_num=57.4,
             source_tier=5, tier_reason=None, **kw)
    return d


def corr(path, quote, value="57,4", value_num=57.4, body=None, **kw):
    p = page(path, html(body or ("<p>%s</p>" % quote)))
    d = {"source_url": L + p, "quote": quote, "value": value, "value_num": value_num,
         "source_tier": 3, "tier_reason": "müstəqil xəbər saytı"}
    d.update(kw)
    return d


def S(name, f, note):
    run(name, md(base, row), [f], note=note)


# --- REJECT: əsas quruma istinad
az_q = "Dövlət Statistika Komitəsinin məlumatına görə, dövriyyə 57,4 milyard manat olub"
S("s80_attr_az", main_f(source_org="Dövlət Statistika Komitəsi",
    corroboration=[corr("/ind_az.html", az_q)]), "az news attributes figure to main org")

S("s81_attr_origin", main_f(source_org="Dövlət Statistika Komitəsi",
    corroboration=[corr("/ind_origin.html", "Xüsusi tədqiqatda dövriyyə 57,4 milyard manat müəyyən edilib",
                        origin="Dövlət Statistika Komitəsi")]),
  "corroboration declares origin of main org")

en_q = "According to the State Statistics Committee, retail turnover was 57.4 billion manat."
S("s82_attr_en", main_f(source_org=["Dövlət Statistika Komitəsi", "State Statistics Committee"],
    corroboration=[corr("/ind_en.html", en_q, value="57.4")]),
  "en news attributes figure to main org")

ru_q = "По данным Госкомстата, оборот составил 57,4 млрд манатов."
S("s83_attr_ru", main_f(source_org=["Госкомстат", "Dövlət Statistika Komitəsi"],
    corroboration=[corr("/ind_ru.html", ru_q)]),
  "ru news attributes figure to main org")

# --- REJECT: tam surət + öz başlığı
MIR_BODY = ("<p>%s</p><p>%s</p><p>%s</p><p>%s</p><p>%s</p><p>%s</p>" % (
    S1,
    "2025-ci ildə pərakəndə ticarət dövriyyəsində artım müşahidə olunub və bölgələr üzrə göstəricilər fərqlənir. "
    "Rəsmi hesablamalara əsasən ticarət şəbəkəsinin genişlənməsi davam edir.",
    "Onlayn satışın payı 12,5 faiz olub və əvvəlki illə müqayisədə yüksəlib. "
    "İstehlak bazarında qiymət dəyişmələri ayrıca hesabatda izah edilir.",
    "The unemployment rate was 7.1 percent and the employment rate was 93 percent. "
    "Regional trade statistics are published monthly with a short methodological note.",
    "Filial şəbəkəsində 12 345 işçi çalışır və pərakəndə satış mərkəzlərinin sayı artır. "
    "Dövriyyənin əsas hissəsi paytaxt və böyük şəhərlərin payına düşür.",
    "Bazar 57,4 mlrd həcmində qiymətləndirilir. Розничный оборот 57,4 млрд манатов. "
    "Bu göstərici ilkin statistik məlumatlara əsaslanır və rüblük yenilənir."))
P_MIR = page("/ind_mir_main.html", html(MIR_BODY))
P_MIR2 = page("/ind_mir_copy.html", html(
    "<h1>Azərbaycanda pərakəndə satış dövriyyəsi 57,4 milyard manata çatıb</h1>" + MIR_BODY))
mir_f = fact("Dövriyyə", "57,4", A + P_MIR, "57,4 mlrd", period="2025", value_num=57.4,
             source_tier=5, tier_reason=None,
             corroboration=[{"source_url": L + P_MIR2,
                             "quote": "Azərbaycanda pərakəndə satış dövriyyəsi 57,4 milyard manata çatıb",
                             "value": "57,4", "value_num": 57.4, "source_tier": 3,
                             "tier_reason": "şirkətin öz açıqlaması"}])
run("s84_mirror_headline", md(base, row), [mir_f], note="full mirror with own headline, short main quote")

# --- PASS: başqa quruma istinad, uzaq qeyd, müstəqil ölçmə, ümumi bir cümlə
S("t80_other_org_attr", main_f(source_org="Dövlət Statistika Komitəsi",
    corroboration=[corr("/ind_imf.html",
        "Beynəlxalq Valyuta Fondunun məlumatına görə, dövriyyə 57,4 milyard manat olub")]),
  "attribution to a different organisation (IMF) is fine")

far_body = ("<p>Dövlət Statistika Komitəsinin məlumatına görə ölkədə ümumi iqtisadi vəziyyət sabitdir. "
            + "Əlavə izahat mətni burada davam edir və heç bir rəqəm göstərmir. " * 12
            + "Müstəqil hesablamada dövriyyə 57,4 milyard manat olub.</p>")
S("t81_org_far", main_f(source_org="Dövlət Statistika Komitəsi",
    corroboration=[corr("/ind_far.html", "Müstəqil hesablamada dövriyyə 57,4 milyard manat olub",
                        body=far_body)]),
  "main org attribution far (>400 chars) from the number does not trigger")

S("t82_own_figure", main_f(source_org="Dövlət Statistika Komitəsi",
    corroboration=[corr("/ind_cbar.html",
        "Mərkəzi Bankın hesablamalarına görə dövriyyə 57,1 milyard manat olub",
        value="57,1", value_num=57.1)]),
  "different organisation's own figure (Central Bank) is independent")

SHARED = "Hesabatda vurğulanır ki, bu sahə iqtisadiyyatın mühüm hissəsidir və davamlı inkişaf edir. "
MAIN_ART = (S1 + " " + SHARED +
    "Rəsmi sənəddə göstərilir ki, aparılan uçot işləri müntəzəm qaydada həyata keçirilir və nəticələr bölgələr üzrə ayrıca təqdim olunur. " * 4 +
    "Ekspertlər göstəricinin strukturu barədə əlavə izahat verir, lakin yekun rəqəm dəyişməz qalır. " * 3)
CORR_ART = (SHARED +
    "Dövriyyə 57,4 milyard manat olub və bu rəqəm müstəqil hesablama ilə təsdiqlənir. "
    "Jurnalistlərin apardığı təhlil fərqli mənbələri müqayisə edir, cədvəllər və qrafiklər hazırlayır, oxuculara qısa icmal təqdim edir. " * 4 +
    "Məqalədə mağaza sayı, məşğulluq və regional bölgü barədə əlavə kontekst verilir. " * 3)
P_ART_M = page("/ind_art_main.html", html("<p>%s</p>" % MAIN_ART))
P_ART_C = page("/ind_art_corr.html", html("<p>%s</p>" % CORR_ART))
art_f = fact("Dövriyyə", "57,4", A + P_ART_M, S1, period="2025", value_num=57.4,
             source_tier=5, tier_reason=None, source_org="Dövlət Statistika Komitəsi",
             corroboration=[{"source_url": L + P_ART_C,
                             "quote": "Dövriyyə 57,4 milyard manat olub",
                             "value": "57,4", "value_num": 57.4, "source_tier": 3,
                             "tier_reason": "müstəqil xəbər saytı"}])
run("t83_shared_sentence", md(base, [["Dövriyyə", "57,4 mlrd manat", "[m](%s)" % (A + P_ART_M)]]),
    [art_f], note="two different articles sharing one sentence are not mirrors")

# yoxlayıcının əlavə halları: başqa komitə (ümumi sözlər üst-üstə düşür), tam ad, abbreviatura
SO = "Dövlət Statistika Komitəsi"
S("t84_other_committee_az", main_f(source_org=SO, corroboration=[corr("/ind_c1.html", "Dövlət Gömrük Komitəsinin məlumatına görə, dövriyyə 57,4 milyard manat olub")]),
  "different state committee shares generic words only")
S("t85_other_committee_en", main_f(source_org=["State Statistics Committee"], corroboration=[corr("/ind_c2.html", "According to the State Customs Committee, turnover was 57.4 billion manat.", value="57.4")]),
  "different committee (en)")
S("s85_full_name", main_f(source_org=SO, corroboration=[corr("/ind_c4.html", "Azərbaycan Respublikasının Dövlət Statistika Komitəsinin verdiyi məlumata görə dövriyyə 57,4 milyard manat olub")]),
  "full official name of main org")
S("s86_abbr", main_f(source_org=SO, corroboration=[corr("/ind_c5.html", "DSK-nın məlumatına görə dövriyyə 57,4 milyard manat olub")]),
  "abbreviation of main org")

json.dump(RESULTS, open(HERE / "r9ind_results.json", "w"), ensure_ascii=False, indent=1)
