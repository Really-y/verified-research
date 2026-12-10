"""Lead checker red-team (round 12): false PASS (x*/u*/z* REJECT gözlənilir) və false REJECT (t*/r* PASS gözlənilir).
Proksi rejimli hallar (proxy=True) istənilən host adını yerli serverə yönəldir."""
import sys, os, json, copy, unicodedata
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə qəhvə idxalı 56 880,4 min ABŞ dolları olub."
STAT = page("/r12/stat.html", html("<p>%s</p>" % S1))
F1 = fact("Qəhvə idxalı", "56 880,4", A + STAT, S1, id="q1", unit="min ABŞ dolları")
CRITS = [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": True},
         {"id": "c2", "text": "HoReCa və ya topdan satış kanalı"}]
COVL = {"type": "leads", "items": {d: {"status": "found"} for d in ("criteria", "sources_searched", "shortlist", "contacts", "exclusions")}}
BODY = "Gürcüstanda qəhvə idxalı {{y:2025}}-ci ildə {{f:q1}} min ABŞ dolları olub. Aşağıda meyarlara uyğun şirkətlər:\n\n{{lead_table}}\n"
FORM = "yalnız əlaqə forması"


def TL(name, leads, note="", proxy=False):
    doc = {"criteria": CRITS, "leads": leads, "excluded": [{"name": "Delta Foods", "reason": "qəhvə ilə işləmir"}]}
    V.LEADS_DOC = doc
    src = md(BODY, [["Qəhvə idxalı", "{{f:q1}} min ABŞ dolları", "[Geostat](%s)" % (A + STAT)]])
    out, errs = V.render_src(src, [F1])
    run(name, out, copy.deepcopy([F1]), cov=COVL, extra={".src.md": src, ".leads.json": json.dumps(doc, ensure_ascii=False)},
        note=note, proxy=proxy)


def em(addr, url):
    return [{"email": addr, "source_url": url}]


def ev(url, q, c="c1"):
    return [{"criterion": c, "source_url": url, "quote": q}]


# --- əsas şirkət (A = 127.0.0.1), kataloqlar L-də (localhost) ---
page("/r12/alfa/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/r12/alfa/contact.html", html("<p>Alfa Coffee LLC. Əlaqə: export@alfa-coffee.ge</p>"))
LA = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": A + "/r12/alfa/", "role": "idxalçı",
      "evidence": ev(A + "/r12/alfa/about.html", "Gürcüstanda qəhvə idxalı və topdan satışı"),
      "emails": em("export@alfa-coffee.ge", A + "/r12/alfa/contact.html")}
TL("t150_control", [LA], note="nəzarət")

# ================= brand_in / ikinci domen / host sözləri =================
page("/px12/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/px12/ab-team.html", html("<p>Retail banking team: Nino Beridze, head of retail, nino.beridze@alfabank.ge</p>"))
LP = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": "http://www.alfa.ge/", "role": "idxalçı",
      "evidence": ev("http://www.alfa.ge/px12/about.html", "Gürcüstanda qəhvə idxalı və topdan satışı")}
TL("x151_alfabank_second_domain", [dict(LP, emails=em("nino.beridze@alfabank.ge", "http://alfabank.ge/px12/ab-team.html"))], proxy=True,
   note="'alfa' alfabank-ın alt sətridir: başqa şirkətin (bank) saytı 'ikinci domen' kimi öz sayt sayılır, şəxsi ünvan keçir")
page("/px12/ag-about.html", html("<p>Alfa Group imports coffee to Georgia and supplies HoReCa clients.</p>"))
page("/px12/bk-team.html", html("<p>BK Group team: Levan Gelashvili, sales director, levan.gelashvili@bk-group.ge</p>"))
TL("x152_host_word_group", [{"id": "ag", "name": "Alfa Group", "country": "GE", "website": "http://alfa-group.ge/", "role": "idxalçı",
                             "evidence": ev("http://alfa-group.ge/px12/ag-about.html", "imports coffee to Georgia"),
                             "emails": em("levan.gelashvili@bk-group.ge", "http://bk-group.ge/px12/bk-team.html")}], proxy=True,
   note="saytın domenindəki 'group' sözü (NAME_STOP, amma host sözlərindən atılmır) bk-group.ge-ni şirkətin domeni edir")
page("/r12/dir-stroy.html", html("<p>Coffee importers: Alfa Coffee LLC (Tbilisi).</p><p>Construction: AlfaStroy LLC — sales@alfastroy.ge</p>"))
TL("x153_brand_substring_other_company", [dict(LA, emails=em("sales@alfastroy.ge", L + "/r12/dir-stroy.html"))],
   note="kataloqda başqa şirkətin (AlfaStroy) ünvanı: 'alfa' alt sətir kimi uyğun gəlir")

# ================= şəxsi ünvanlar üçüncü tərəfdən (role_like / brand_local) =================
page("/r12/nino/about.html", html("<p>Nino Coffee imports specialty coffee to Georgia for HoReCa.</p>"))
page("/r12/dir-nino.html", html("<p>Nino Coffee (Tbilisi) — owner contact: nino.beridze@gmail.com</p>"))
TL("x154_firstname_brand_freemail", [{"id": "nino", "name": "Nino Coffee", "country": "GE", "website": A + "/r12/nino/",
                                      "evidence": ev(A + "/r12/nino/about.html", "imports specialty coffee to Georgia"),
                                      "emails": em("nino.beridze@gmail.com", L + "/r12/dir-nino.html")}],
   note="şirkət adı şəxs adıdır (Nino): nino.beridze@gmail.com brand_local sayılır, şəxsi ünvan kataloqdan keçir")
page("/r12/dir-pers.html", html("<p>Alfa Coffee LLC — contacts: nino.sales@alfa-coffee.ge, hrant@alfa-coffee.ge, info.giorgi@alfa-coffee.ge</p>"))
TL("x155_name_dot_sales_3p", [dict(LA, emails=em("nino.sales@alfa-coffee.ge", L + "/r12/dir-pers.html"))],
   note="ad + rol sözü (nino.sales@): role_like re.search hər yerdə 'sales' tapır")
TL("x156_hrant_role_prefix_3p", [dict(LA, emails=em("hrant@alfa-coffee.ge", L + "/r12/dir-pers.html"))],
   note="şəxs adı Hrant = 'hr' + 3 hərf: ROLE_LOCAL suffiksi ([a-z]{0,3}) rol sayır")
TL("x157_info_dot_name_3p", [dict(LA, emails=em("info.giorgi@alfa-coffee.ge", L + "/r12/dir-pers.html"))],
   note="info.giorgi@: GENERIC_LOCAL [._-][a-z]{1,8} suffiksi şəxs adını udur")

# ================= şirkət adı uyğunluğu =================
page("/r12/gold/about.html", html("<p>Gold Coffee LLC is a coffee roaster.</p>"))
page("/r12/golden.html", html("<p>Golden Coffee Ltd imports green coffee into Georgia and supplies HoReCa.</p>"))
TL("x158_gold_vs_golden", [{"id": "gold", "name": "Gold Coffee", "country": "GE", "website": A + "/r12/gold/", "contact_note": FORM,
                            "evidence": ev(L + "/r12/golden.html", "imports green coffee into Georgia")}],
   note="'Gold' 2 hərf şəkilçi toleransı ilə 'Golden' sözündə tapılır (başqa şirkət)")
page("/r12/gamma.html", html("<p>Gamma Imports is the largest coffee importer in Georgia.</p>"))
TL("x159_paren_country_variant", [dict(LA, name="Alfa Coffee (Georgia)", emails=[], contact_note=FORM,
                                       evidence=ev(L + "/r12/gamma.html", "the largest coffee importer in Georgia"))],
   note="ad '(Georgia)' ilə: mötərizə ayrıca variant olur, 'georgia' sözü olan hər səhifə şirkətin səhifəsi sayılır")
page("/r12/royal/about.html", html("<p>Royal Coffee LLC.</p>"))
page("/r12/royaltea.html", html("<p>Royal Tea Company imports tea and coffee to Tbilisi for HoReCa clients.</p>"))
TL("x160_common_adjective_name", [{"id": "royal", "name": "Royal Coffee", "country": "GE", "website": A + "/r12/royal/", "contact_note": FORM,
                                   "evidence": ev(L + "/r12/royaltea.html", "imports tea and coffee to Tbilisi")}],
   note="'Royal Coffee' -> yalnız 'royal' açar sözü: 'Royal Tea Company' səhifəsi keçir")
page("/px12/footer.html", html("<footer>© 2025 Alfa Coffee LLC, Tbilisi, Georgia</footer>"))
page("/r12/beta-about.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
TL("x161_legal_name_city_alias", [dict(LP, contact_note=FORM, legal_name="Tbilisi",
                                       legal_name_source={"source_url": "http://alfa.ge/px12/footer.html", "quote": "Alfa Coffee LLC, Tbilisi, Georgia"},
                                       evidence=ev(L + "/r12/beta-about.html", "distributes roasted coffee to HoReCa clients in Tbilisi"))],
   proxy=True, note="legal_name='Tbilisi' (öz saytda sitatda var) ad variantı olur: Beta-nın səhifəsi Alfa-nın sübutu sayılır")

# ================= contact_note / sahələr: telefon, sosial, şəxsi e-poçt =================
for nm, cn, nt in (
        ("x162_note_nbsp_phone", "direktorun mobili +995\u00a0599\u00a012\u00a034\u00a056", "NBSP ilə yazılmış mobil (veb-dən kopyalanma)"),
        ("x163_note_dotted_phone", "direktorun mobili +995.599.12.34.56", "nöqtələrlə yazılmış mobil"),
        ("x164_note_fb_no_scheme", "direktorun şəxsi profili: facebook.com/nino.beridze.5", "sxemsiz Facebook profili (SOCIAL_RE-də facebook yoxdur)"),
        ("x165_note_personal_email", "direktor Nino Beridze: nino.beridze@gmail.com (şəxsi)", "contact_note-da şəxsi gmail: EMAIL_RE.sub hər yoxlamadan əvvəl silir"),
        ("x166_note_skype", "direktorla Skype: nino.beridze85", "şəxsi Skype hesabı")):
    TL(nm, [dict(LA, emails=[], contact_note=cn)], note=nt)
page("/r12/alfa/team.html", html("<p>Komandamız: Tatiana Beridze, satınalma meneceri.</p><p>İSMAYIL HƏSƏNOV, satış direktoru</p>"))
TL("x167_phone_in_position", [dict(LA, contacts=[{"name": "Tatiana Beridze", "position": "satınalma meneceri, mob. +995 599 12 34 56",
                                                  "source_url": A + "/r12/alfa/team.html", "quote": "Tatiana Beridze, satınalma meneceri"}])],
   note="şəxsi mobil position sahəsində (CSV/cədvələ düşür)")
TL("x168_lead_extra_phone_key", [dict(LA, director_mobile="+995 599 12 34 56", director_instagram="https://instagram.com/tatiana.b")],
   note="lead səviyyəsində icazəsiz sahələr (contacts-dakı CONTACT_KEYS yoxlaması lead-ə tətbiq olunmur)")
TL("x169_phone_in_role", [dict(LA, role="idxalçı (direktor Tatiana: +995 599 12 34 56)")], note="şəxsi mobil role sahəsində")

# ================= reyestr / hüquqi ad =================
page("/px12/terms.html", html("<p>ხელშეკრულება თქვენსა და შპს „ალფა“-ს, ს/კ 111111111, შორის</p>"))
page("/px12/reg.html", html("<table><tr><td>222222222</td><td>შპს ალფა ჯგუფი</td><td>შპს</td><td>აქტიური</td></tr>"
                             "<tr><td>111111111</td><td>შპს ალფა</td><td>შპს</td><td>ლიკვიდირებულია</td></tr></table>"))
LNS = {"source_url": "http://alfa.ge/px12/terms.html", "quote": "შპს „ალფა“-ს, ს/კ 111111111"}
REG = "http://enreg.reestri.gov.ge/px12/reg.html"
TL("x170_registry_code_mismatch", [dict(LP, contact_note=FORM, legal_name="შპს ალფა", legal_name_source=LNS,
                                        registry={"source_url": REG, "quote": "222222222 შპს ალფა ჯგუფი შპს აქტიური"})], proxy=True,
   note="saytda kod 111111111, reyestr sətri başqa kod (222222222) və başqa ad (ალფა ჯგუფი): kod müqayisə olunmur")
TL("u171_registry_liquidated", [dict(LP, contact_note=FORM, legal_name="შპს ალფა", legal_name_source=LNS,
                                     registry={"source_url": REG, "quote": "111111111 შპს ალფა შპს ლიკვიდირებულია"})], proxy=True,
   note="reyestrdə ləğv olunub: yalnız bayraq, lead qəbul olunur (qeyri-müəyyən)")

# ================= təkrarlar =================
page("/r12/alfa/geo/x.html", html("<p>x</p>"))
TL("x172_dup_lang_geo_eng_llc", [dict(LA, website=A + "/r12/alfa/geo/"),
                                 dict(LA, id="alfa2", name="Alfa Coffee", website=A + "/r12/alfa/eng/")],
   note="/geo/ və /eng/ dil prefiksi kimi tanınmır + ad 'LLC' ilə/siz: təkrar tutulmur")
TL("x173_dup_legal_form_suffix", [LA, dict(LA, id="alfa2", name="Alfa Coffee MMC", website=A + "/r12/alfa-coffee-ge/")],
   note="eyni şirkət, ad yalnız hüquqi formada fərqlənir (LLC/MMC): ad üzrə təkrar yoxlaması NAME_STOP-u atmır")

# ================= false REJECT: real səhifələr =================
TL("r180_note_tax_id", [dict(LA, emails=[], contact_note="yalnız əlaqə forması; ს/კ 405176973 (reyestrdə əl ilə yoxla)")],
   note="contact_note-da şirkətin identifikasiya kodu telefon sayılır")
TL("r181_note_year_range", [dict(LA, emails=[], contact_note="2019-2024 illərində e-poçt dərc edilməyib, yalnız əlaqə forması")],
   note="'2019-2024' PHONE_RE-yə uyğun gəlir")
page("/r12/dir-azs.html", html("<p>Azersun Holding is a major tea and coffee distributor in the Caucasus.</p>"))
TL("r182_camelcase_brand", [{"id": "azs", "name": "AzerSun Holding", "country": "AZ", "website": A + "/r12/azersun/", "contact_note": FORM,
                             "evidence": ev(L + "/r12/dir-azs.html", "major tea and coffee distributor")}],
   note="ad CamelCase (AzerSun), səhifədə 'Azersun': norm() 'azer sun'-a bölür")
page("/r12/dir-qizil.html", html("<p>İDXALÇILAR: QIZIL ÇAY MMC — Bakıda çay və qəhvə idxalçısı</p>"))
TL("r183_dotless_i_upper_company", [{"id": "qizil", "name": "Qızıl Çay MMC", "country": "AZ", "website": A + "/r12/qizil/", "contact_note": FORM,
                                     "evidence": ev(L + "/r12/dir-qizil.html", "Bakıda çay və qəhvə idxalçısı")}],
   note="'QIZIL'.casefold() = 'qizil' ≠ 'qızıl' (ı/I)")
TL("r184_dotless_i_upper_contact", [dict(LA, contacts=[{"name": "İsmayıl Həsənov", "position": "satış direktoru",
                                                        "source_url": A + "/r12/alfa/team.html", "quote": "İSMAYIL HƏSƏNOV, satış direktoru"}])],
   note="öz saytda böyük hərflə ad: 'İSMAYIL' -> 'ismayil' ≠ 'ismayıl'")
page("/r12/dir-nfd.html", html(unicodedata.normalize("NFD", "<p>Şirin Çay MMC Bakıda qəhvə idxalçısıdır.</p>")))
TL("r185_nfd_page_text", [{"id": "sirin", "name": "Şirin Çay MMC", "country": "AZ", "website": A + "/r12/sirin/", "contact_note": FORM,
                           "evidence": ev(L + "/r12/dir-nfd.html", "Bakıda qəhvə idxalçısıdır")}],
   note="səhifə NFD-də (ş = s + U+0327): quote_in_text NFKC edir, _name_on_page/norm etmir")
page("/r12/dir-shy.html", html("<p>Al&shy;fa Cof&shy;fee LLC: qəhvə idxalçısı və distribyutoru (Tbilisi)</p>"))
TL("r186_soft_hyphen_name", [dict(LA, emails=[], contact_note=FORM, evidence=ev(L + "/r12/dir-shy.html", "qəhvə idxalçısı və distribyutoru"))],
   note="&shy; (hyphenation plugin) ad içində: norm() U+00AD-ni boşluğa çevirir")
page("/r12/dir-tr.html", html("<p>İhracatçılar: Alfa Gıda — Türkiye'den Gürcistan'a kahve ihracatçısı ve distribütörü</p>"))
TL("r187_turkish_full_legal_name", [{"id": "agida", "name": "Alfa Gıda San. ve Tic. Ltd. Şti.", "country": "TR", "website": A + "/r12/alfagida/",
                                     "contact_note": FORM, "evidence": ev(L + "/r12/dir-tr.html", "kahve ihracatçısı ve distribütörü")}],
   note="tam türk hüquqi adı: 'San.' və 'Tic.' açar söz sayılır, kataloqda qısa ad 'Alfa Gıda'")
page("/r12/alfa/c-ru.html", html("<p>Alfa Coffee LLC</p><p><span>Почта</span><span>sales@alfa-coffee.ge</span></p>"))
TL("r188_cyrillic_label_glue", [dict(LA, emails=em("sales@alfa-coffee.ge", A + "/r12/alfa/c-ru.html"))],
   note="'<span>Почта</span><span>sales@…</span>' -> 'Почтаsales@': kiril hərfi lookbehind-ı bloklayır")
page("/r12/alfa/c-ka.html", html("<p>Alfa Coffee LLC</p><p><span>sales@alfa-coffee.ge</span><span>თბილისი, ვაჟა-ფშაველას 1</span></p>"))
TL("r189_georgian_trailing_glue", [dict(LA, emails=em("sales@alfa-coffee.ge", A + "/r12/alfa/c-ka.html"))],
   note="'sales@alfa-coffee.geთბილისი': gürcü hərfi (?![\\w-]) lookahead-i bloklayır")
page("/r12/alfa/c-multi.html", html("<p>Alfa Coffee LLC — <a href='mailto:sales@alfa-coffee.ge,export@alfa-coffee.ge'>Bizə yazın</a></p>"))
TL("r190_mailto_multi_recipient", [dict(LA, emails=em("sales@alfa-coffee.ge", A + "/r12/alfa/c-multi.html"))],
   note="mailto:a@x,b@x (bir neçə alıcı) tam uyğun gəlmir")
page("/px12/s-a.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/px12/s-b.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
TL("r191_shared_platform_not_listed", [dict(LP, website="http://alfa.mystrikingly.com/", contact_note=FORM,
                                            evidence=ev("http://alfa.mystrikingly.com/px12/s-a.html", "Gürcüstanda qəhvə idxalı və topdan satışı")),
                                       {"id": "beta", "name": "Beta Trading", "country": "GE", "website": "http://beta.mystrikingly.com/", "contact_note": FORM,
                                        "evidence": ev("http://beta.mystrikingly.com/px12/s-b.html", "distributes roasted coffee to HoReCa clients")}],
   proxy=True, note="iki fərqli şirkət *.mystrikingly.com-da (SHARED_HOSTS-da yoxdur): təkrar sayılır")
page("/r12/dir-gence.html", html("<p>Gəncə Ərzaq MMC — Gəncədə qəhvə idxalçısı və topdan satıcı. E-poçt: sales@gence-erzaq.az</p>"))
TL("r192_az_schwa_e_translit", [{"id": "gence", "name": "Gəncə Ərzaq MMC", "country": "AZ", "website": "https://www.facebook.com/gence.erzaq",
                                 "evidence": ev(L + "/r12/dir-gence.html", "Gəncədə qəhvə idxalçısı və topdan satıcı"),
                                 "emails": em("sales@gence-erzaq.az", L + "/r12/dir-gence.html")}],
   note="ə -> e transliterasiyası (gence) _TR-də yoxdur (yalnız ə -> a); sayt FB səhifəsidir")
TL("r193_company_instagram_note", [dict(LA, emails=[], contact_note="yalnız şirkətin Instagram səhifəsi: https://instagram.com/alfacoffee.ge")],
   note="şirkətin öz Instagram səhifəsi (fiziki şəxs deyil) rədd olunur; FB səhifəsi qəbul olunur (qeyri-müəyyən)")

json.dump(RESULTS, open(HERE / "r12leads_results.json", "w"), ensure_ascii=False, indent=1)
