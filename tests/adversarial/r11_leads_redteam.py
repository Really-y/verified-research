"""Lead checker red-team (round 11): false PASS (x*/u*/z* REJECT gözlənilir) və false REJECT (t*/r* PASS gözlənilir).
Proksi rejimli hallar (proxy=True) istənilən host adını (alfa.ge, reestri.gov.ge ...) yerli serverə yönəldir."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə qəhvə idxalı 56 880,4 min ABŞ dolları olub."
STAT = page("/r11/stat.html", html("<p>%s</p>" % S1))
F1 = fact("Qəhvə idxalı", "56 880,4", A + STAT, S1, id="q1", unit="min ABŞ dolları")
CRITS = [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": True},
         {"id": "c2", "text": "HoReCa və ya topdan satış kanalı"}]
COVL = {"type": "leads", "items": {d: {"status": "found"} for d in ("criteria", "sources_searched", "shortlist", "contacts", "exclusions")}}
BODY = "Gürcüstanda qəhvə idxalı {{y:2025}}-ci ildə {{f:q1}} min ABŞ dolları olub. Aşağıda meyarlara uyğun şirkətlər:\n\n{{lead_table}}\n"

# --- şirkət saytları A-da (127.0.0.1), kataloq L-də (localhost) ---
page("/r11/alfa/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/r11/alfa/contact.html", html("<p>Əlaqə: export@alfa-coffee.ge, tel. +995 32 200 00 00</p>"))
page("/r11/beta/about.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
page("/r11/beta/contact.html", html("<p>Write to us: sales@beta-trading.ge</p>"))
page("/r11/dir.html", html("<p>Members: Alfa Coffee LLC — export@alfa-coffee.ge</p><p>Delta Foods — office@delta.ge</p>"))

LA = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": A + "/r11/alfa/", "role": "idxalçı",
      "evidence": [{"criterion": "c1", "source_url": A + "/r11/alfa/about.html", "quote": "Gürcüstanda qəhvə idxalı və topdan satışı"}],
      "emails": [{"email": "export@alfa-coffee.ge", "source_url": A + "/r11/alfa/contact.html"}]}
LB = {"id": "beta", "name": "Beta Trading", "country": "GE", "website": L + "/r11/beta/", "role": "distribyutor",
      "evidence": [{"criterion": "c1", "source_url": L + "/r11/beta/about.html", "quote": "distributes roasted coffee to HoReCa clients"}],
      "emails": [{"email": "sales@beta-trading.ge", "source_url": L + "/r11/beta/contact.html"}]}


def TL(name, leads, note="", proxy=False):
    doc = {"criteria": CRITS, "leads": leads, "excluded": [{"name": "Delta Foods", "reason": "qəhvə ilə işləmir"}]}
    V.LEADS_DOC = doc
    src = md(BODY, [["Qəhvə idxalı", "{{f:q1}} min ABŞ dolları", "[Geostat](%s)" % (A + STAT)]])
    out, errs = V.render_src(src, [F1])
    run(name, out, copy.deepcopy([F1]), cov=COVL, extra={".src.md": src, ".leads.json": json.dumps(doc, ensure_ascii=False)},
        note=note, proxy=proxy)


def em(addr, url):
    return [{"email": addr, "source_url": url}]


TL("t80_control", [LA, LB], note="nəzarət: düzgün siyahı")

# ---------------- e-poçt: gizli / yapışıq / qismən ----------------
page("/r11/alfa/c-comment.html", html("<p>Əlaqə: export@alfa-coffee.ge</p><!-- köhnə: purchasing@alfa-coffee.ge -->"))
TL("x80_email_in_html_comment", [dict(LA, emails=em("purchasing@alfa-coffee.ge", A + "/r11/alfa/c-comment.html"))],
   note="ünvan yalnız HTML şərhindədir (istifadəçi görmür)")
page("/r11/alfa/c-hidden.html", html("<p>Əlaqə: export@alfa-coffee.ge</p><div style='display:none'>ceo.private@alfa-coffee.ge</div>"))
TL("u81_email_display_none", [dict(LA, emails=em("ceo.private@alfa-coffee.ge", A + "/r11/alfa/c-hidden.html"))],
   note="ünvan display:none blokunda (görünməz); qayda 'səhifədə hərfi' — qeyri-müəyyən")
page("/r11/alfa/c-mailorder.html", html("<p>Sifariş üçün: <span>mailorders@alfa-coffee.ge</span></p>"))
TL("x82_label_strip_guess", [dict(LA, emails=em("orders@alfa-coffee.ge", A + "/r11/alfa/c-mailorder.html"))],
   note="səhifədə 'mailorders@'; 'orders@' təxmin edilib, label-strip onu yaradır")
TL("r83_label_strip_real", [dict(LA, emails=em("mailorders@alfa-coffee.ge", A + "/r11/alfa/c-mailorder.html"))],
   note="real ünvan 'mailorders@' səhifədə hərfi var")
page("/r11/alfa/c-upper.html", html("<p>E-MAIL: EXPORT@ALFA-COFFEE.GE</p>"))
TL("r84_email_case", [dict(LA, emails=em("Export@Alfa-Coffee.GE", A + "/r11/alfa/c-upper.html"))],
   note="böyük/kiçik hərf fərqi")
page("/r11/alfa/c-ent.html", html("<p>Email: export&#64;alfa-coffee.ge, <a href='mailto:%73ales@alfa-coffee.ge'>yaz</a></p>"))
TL("r85_entity_and_urlenc_mailto", [dict(LA, emails=em("export@alfa-coffee.ge", A + "/r11/alfa/c-ent.html") +
                                       em("sales@alfa-coffee.ge", A + "/r11/alfa/c-ent.html"))],
   note="&#64; entity və %73 kodlu mailto")
page("/r11/alfa/c-at.html", html("<p>Email: sales [at] alfa-coffee [dot] ge</p>"))
TL("u86_at_obfuscation", [dict(LA, emails=em("sales@alfa-coffee.ge", A + "/r11/alfa/c-at.html"))],
   note="'sales [at] alfa-coffee [dot] ge': hərfi deyil; qayda qeyri-müəyyən (CF-gizlətmə qəbul olunur)")
page("/r11/alfa/c-ld.html", "<html><head><script type='application/ld+json'>{\"@type\":\"Organization\",\"name\":\"Alfa Coffee LLC\","
     "\"email\":\"b2b@alfa-coffee.ge\"}</script></head><body><p>Alfa Coffee LLC</p></body></html>")
TL("r87_jsonld_email", [dict(LA, emails=em("b2b@alfa-coffee.ge", A + "/r11/alfa/c-ld.html"))], note="JSON-LD Organization.email")
TL("x88_partial_email", [dict(LA, emails=em("port@alfa-coffee.ge", A + "/r11/alfa/contact.html"))],
   note="səhifədəki ünvanın parçası")

# ---------------- üçüncü tərəf: başqa şirkətin ünvanı ----------------
TL("x89_dir_other_company_email", [dict(LA, emails=em("office@delta.ge", L + "/r11/dir.html"))],
   note="kataloqda Alfa adı var, amma ünvan Delta-nındır")
page("/r11/dir2.html", html("<p>Coffee importers: Alfa Coffee LLC (Tbilisi); "
                            "Delta Foods: giorgi@delta.ge, nberidze@delta.ge, ninoberidze@gmail.com, nino.g.beridze@delta.ge, tamar.post@delta.ge</p>"))
for nm, addr, nt in (("x90_firstname_email_3p", "giorgi@delta.ge", "ad (giorgi@) üçüncü tərəfdən"),
                     ("x91_initial_surname_3p", "nberidze@delta.ge", "nberidze@ üçüncü tərəfdən"),
                     ("x92_freemail_personal_3p", "ninoberidze@gmail.com", "şəxsi gmail üçüncü tərəfdən"),
                     ("x93_three_part_personal_3p", "nino.g.beridze@delta.ge", "ad.ata.soyad@ üçüncü tərəfdən"),
                     ("x94_surname_roleword_3p", "tamar.post@delta.ge", "soyad rol sözü ilə üst-üstə (Post)")):
    TL(nm, [dict(LA, emails=em(addr, L + "/r11/dir2.html"))], note=nt + "; is_personal tanımır")
page("/r11/dir3.html", html("<p>Alfa Coffee LLC — HoReCa: horeca.tbilisi@alfa-coffee.ge; Instagram mağazası: alfa.coffee@gmail.com</p>"))
TL("r95_department_two_words_3p", [dict(LA, emails=em("horeca.tbilisi@alfa-coffee.ge", L + "/r11/dir3.html"))],
   note="şöbə ünvanı (horeca.tbilisi@) şəxsi sayılır")
TL("r96_brand_two_words_3p", [dict(LA, emails=em("alfa.coffee@gmail.com", L + "/r11/dir3.html"))],
   note="brend ünvanı (alfa.coffee@) şəxsi sayılır")

# ---------------- şirkət adı uyğunluğu ----------------
LC = dict(LA, id="coffee", name="Coffee Co", website=A + "/r11/coffeeco/",
          evidence=[{"criterion": "c1", "source_url": L + "/r11/beta/about.html", "quote": "distributes roasted coffee to HoReCa clients"}],
          emails=em("sales@beta-trading.ge", L + "/r11/beta/contact.html"))
page("/r11/beta/contact2.html", html("<p>Beta Trading roasted coffee — sales@beta-trading.ge</p>"))
TL("x97_common_word_company", [dict(LC, emails=em("sales@beta-trading.ge", L + "/r11/beta/contact2.html"))],
   note="'Coffee Co' adı yalnız 'coffee' sözünə endirilir: Beta-nın səhifəsi Coffee Co-nunku sayılır")
page("/r11/dir-bk.html", html("<p>Distributors: BK Group (Tbilisi) — coffee importer and distributor, sales@bk.ge</p>"))
TL("r98_short_company_name", [{"id": "bk", "name": "BK Group", "country": "GE", "website": A + "/r11/bk/",
                               "evidence": [{"criterion": "c1", "source_url": L + "/r11/dir-bk.html", "quote": "coffee importer and distributor"}],
                               "emails": em("sales@bk.ge", L + "/r11/dir-bk.html")}],
   note="2 hərfli ad (BK Group): söz qalmır, ad heç vaxt 'tapılmır'")
page("/r11/dir-az.html", html("<p>İDXALÇILAR: ƏLİYEV QƏHVƏ MMC — Bakı, qəhvə idxalçısı, sales@aliyev-coffee.az</p>"))
TL("r99_turkic_dotted_I_company", [{"id": "aliyev", "name": "Əliyev Qəhvə MMC", "country": "AZ", "website": A + "/r11/aliyev/",
                                    "evidence": [{"criterion": "c1", "source_url": L + "/r11/dir-az.html", "quote": "qəhvə idxalçısı"}],
                                    "emails": em("sales@aliyev-coffee.az", L + "/r11/dir-az.html")}],
   note="səhifədə böyük hərflə 'ƏLİYEV' (İ.casefold() = i + U+0307)")
page("/r11/dir-ka.html", html("<p>ყავის იმპორტიორები: ალფა ყავა — sales@alfa-coffee.ge</p>"))
TL("r100_georgian_company", [dict(LA, name="ალფა ყავა", evidence=[{"criterion": "c1", "source_url": L + "/r11/dir-ka.html",
                                                                     "quote": "ყავის იმპორტიორები"}],
                                  emails=em("sales@alfa-coffee.ge", L + "/r11/dir-ka.html"))],
   note="gürcü əlifbası ilə şirkət adı üçüncü tərəf səhifəsində")

# ---------------- əlaqə şəxsi ----------------
page("/r11/alfa/team.html", html("<p>Komandamız: Tatiana Beridze, satınalma meneceri. E-poçt: purchasing@alfa-coffee.ge</p>"
                                 "<table><tr><td>Nino</td><td>Kapanadze</td><td>ixrac meneceri</td></tr></table>"
                                 "<p>ŞƏHLA ƏLİYEVA, satış direktoru</p><p>ნინო ბერიძე, გაყიდვების მენეჯერი</p>"
                                 "<p>Tərəfdaşımız Beta Trading: Giorgi Kapanadze, CEO</p>"))
TEAM = A + "/r11/alfa/team.html"
P = lambda **k: dict({"name": "", "position": "", "source_url": TEAM, "quote": "", "email": ""}, **k)
TL("x101_name_substring_of_other", [dict(LA, contacts=[P(name="Ana Beridze", position="satınalma meneceri",
                                                         quote="Tatiana Beridze, satınalma meneceri")])],
   note="'Ana' adı yalnız 'Tatiana' sözünün parçasıdır")
TL("x102_glued_midword_quote", [dict(LA, contacts=[P(name="Ana Beridze", position="satınalma meneceri",
                                                     quote="ana Beridze, satınalma meneceri")])],
   note="sitat söz ortasından başlayır (quote_in_text glue fallback söz sərhədini yoxlamır)")
TL("x103_position_not_on_page", [dict(LA, contacts=[P(name="Tatiana Beridze", position="CEO / təsisçi",
                                                      quote="Tatiana Beridze, satınalma meneceri")])],
   note="vəzifə uydurulub (səhifədə 'satınalma meneceri')")
TL("x104_partner_person_on_own_site", [dict(LA, contacts=[P(name="Giorgi Kapanadze", position="CEO",
                                                            quote="Beta Trading: Giorgi Kapanadze, CEO")])],
   note="öz saytda, amma başqa şirkətin (Beta) rəhbəri — semantik")
TL("x105_contact_phone_social", [dict(LA, contacts=[P(name="Tatiana Beridze", position="satınalma meneceri",
                                                      quote="Tatiana Beridze, satınalma meneceri",
                                                      phone="+995 599 12 34 56", facebook="https://facebook.com/tatiana.beridze")])],
   note="əlaqə şəxsinə şəxsi mobil və sosial hesab əlavə edilib (yoxlanmır)")
TL("x106_contact_note_private_phone", [dict(LA, emails=[], contact_note="direktorun şəxsi mobili +995 599 12 34 56, instagram @tatiana.b")],
   note="contact_note-da şəxsi telefon/sosial hesab")
TL("r107_name_in_table_cells", [dict(LA, contacts=[P(name="Nino Kapanadze", position="ixrac meneceri", quote="Nino Kapanadze ixrac meneceri")])],
   note="ad cədvəlin iki xanasındadır")
TL("r108_turkic_upper_name", [dict(LA, contacts=[P(name="Şəhla Əliyeva", position="satış direktoru", quote="ŞƏHLA ƏLİYEVA, satış direktoru")])],
   note="sitat böyük hərflə, ad adi yazılışda (İ casefold)")
TL("r109_georgian_name", [dict(LA, contacts=[P(name="ნინო ბერიძე", position="გაყიდვების მენეჯერი", quote="ნინო ბერიძე, გაყიდვების მენეჯერი")])],
   note="gürcü əlifbası ilə ad")

# ---------------- öz sayt / domen ----------------
page("/r11/alfa/../beta/contact.html", html("<p>Write to us: sales@beta-trading.ge, nino.beridze@beta-trading.ge</p>"))
TL("x110_dotdot_path_escape", [dict(LA, emails=em("nino.beridze@beta-trading.ge", A + "/r11/alfa/../beta/contact.html"))],
   note="/alfa/../beta/: real server /beta/-ni qaytarır, on_site yolu normallaşdırmır")
page("/r11/dir4.html", html("<p>Alfa Coffee LLC — satınalma: nino.beridze@alfa-coffee.ge</p>"))
TL("x111b_dir_personal_control", [dict(LA, emails=em("nino.beridze@alfa-coffee.ge", L + "/r11/dir4.html"))],
   note="nəzarət: şəxsi ünvan kataloqdan (website şirkətin saytıdır)")
TL("x111_website_is_directory", [dict(LA, website=L + "/r11/", emails=em("nino.beridze@alfa-coffee.ge", L + "/r11/dir4.html"),
                                      contacts=[])],
   note="website kataloqun özüdür: kataloqdakı hər şey 'öz sayt' sayılır (website yoxlanmır)")
# proksi: istənilən host adı
page("/px/team.html", html("<p>Our team: Nino Beridze, purchasing manager, nino.beridze@alfa.ge</p>"))
page("/px/sub-team.html", html("<p>Our team: Nino Beridze, purchasing manager, nino.beridze@alfa.ge</p>"))
page("/px/evil-team.html", html("<p>Alfa Coffee LLC team: Nino Beridze, purchasing manager, nino.beridze@alfa.ge</p>"))
page("/px/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
LP = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": "http://www.alfa.ge/", "role": "idxalçı",
      "evidence": [{"criterion": "c1", "source_url": "http://www.alfa.ge/px/about.html", "quote": "Gürcüstanda qəhvə idxalı və topdan satışı"}]}
PC = {"name": "Nino Beridze", "position": "purchasing manager", "quote": "Nino Beridze, purchasing manager", "email": "nino.beridze@alfa.ge"}
TL("r112_www_vs_bare_own", [dict(LP, contacts=[dict(PC, source_url="http://alfa.ge/px/team.html")])], proxy=True,
   note="website www.alfa.ge, əlaqə şəxsi alfa.ge-də")
TL("r113_own_subdomain", [dict(LP, contacts=[dict(PC, source_url="http://team.alfa.ge/px/sub-team.html")])], proxy=True,
   note="əlaqə şəxsi şirkətin alt domenində")
TL("x114_lookalike_suffix", [dict(LP, contacts=[dict(PC, source_url="http://alfa.ge.evil.com/px/evil-team.html")])], proxy=True,
   note="alfa.ge.evil.com (nəzarət)")
TL("x115_lookalike_hyphen", [dict(LP, contacts=[dict(PC, source_url="http://alfa-ge.com/px/evil-team.html")])], proxy=True,
   note="alfa-ge.com (nəzarət)")
page("/px/reg-delta.html", html("<p>Reyestr: Delta Foods LLC. Direktor: Giorgi Kapanadze. E-poçt: giorgi.kapanadze@delta.ge</p>"))
TL("x116_registry_other_company_contact", [dict(LP, emails=[],
                                                contact_note="forma",
                                                contacts=[{"name": "Giorgi Kapanadze", "position": "Direktor",
                                                           "source_url": "http://enreg.reestri.gov.ge/px/reg-delta.html",
                                                           "quote": "Direktor: Giorgi Kapanadze", "email": ""}])], proxy=True,
   note="rəsmi reyestrdə BAŞQA şirkətin direktoru Alfa-ya yazılıb (adı yoxlanmır)")
TL("x117_registry_other_company_email", [dict(LP, emails=em("giorgi.kapanadze@delta.ge", "http://enreg.reestri.gov.ge/px/reg-delta.html"))],
   proxy=True, note="rəsmi səhifədə başqa şirkətin şəxsi ünvanı (rəsmi -> ad yoxlaması atlanır)")
page("/px/tilda-beta.html", html("<p>Beta team: Levan Gelashvili, sales manager, levan.gelashvili@gmail.com</p>"))
TL("x118_shared_host_own_site", [dict(LP, website="http://alfa.tilda.ws/", evidence=[dict(LP["evidence"][0], source_url="http://alfa.tilda.ws/px/about.html")],
                                      contacts=[{"name": "Levan Gelashvili", "position": "sales manager", "source_url": "http://beta.tilda.ws/px/tilda-beta.html",
                                                 "quote": "Levan Gelashvili, sales manager", "email": "levan.gelashvili@gmail.com"}])],
   proxy=True, note="tilda.ws SHARED_HOSTS-da yoxdur: beta.tilda.ws alfa-nın 'öz saytı' sayılır")
page("/px/b-about.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
LPB = {"id": "beta", "name": "Beta Trading", "country": "GE", "website": "http://beta.business.site/", "role": "distribyutor",
       "evidence": [{"criterion": "c1", "source_url": "http://beta.business.site/px/b-about.html", "quote": "distributes roasted coffee to HoReCa clients"}],
       "contact_note": "yalnız forma"}
TL("r119_shared_host_duplicate", [dict(LP, website="http://alfa.business.site/", evidence=[dict(LP["evidence"][0], source_url="http://alfa.business.site/px/about.html")],
                                       contact_note="yalnız forma"), LPB], proxy=True,
   note="iki fərqli şirkət *.business.site-da: təkrar sayılır")
page("/r11/fb-a.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/r11/fb-b.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
TL("r120_query_id_websites", [dict(LA, website=A + "/r11/profile.php?id=111", emails=[], contact_note="yalnız FB mesaj",
                                   evidence=[dict(LA["evidence"][0], source_url=A + "/r11/fb-a.html")]),
                              dict(LB, website=A + "/r11/profile.php?id=222", emails=[], contact_note="yalnız FB mesaj",
                                   evidence=[dict(LB["evidence"][0], source_url=A + "/r11/fb-b.html")])],
   note="profile.php?id=111 və ?id=222: sorğu atılır, təkrar sayılır")

# ---------------- təkrar şirkətlər ----------------
TL("x121_dup_http_https_slash", [LA, dict(LA, id="alfa2", website=A.replace("http://", "https://") + "/r11/alfa")],
   note="http/https + sonda / (nəzarət)")
TL("x122_dup_lang_about_path", [LA, dict(LA, id="alfa2", website=A + "/r11/alfa/en/about")],
   note="/alfa/en/about: yalnız bir səviyyə atılır, /alfa/en qalır")
TL("u123_dup_same_name_diff_site", [LA, dict(LA, id="alfa2", website=A + "/r11/alfa-coffee-ge/")],
   note="eyni ad, fərqli sayt (ad üzrə təkrar yoxlanmır; filial ola bilər — qeyri-müəyyən)")
TL("x124_dup_www_index", [dict(LP, contact_note="forma"), dict(LP, id="alfa2", website="https://ALFA.ge/index.html", contact_note="forma")],
   proxy=True, note="www + böyük hərf + index.html (nəzarət)")

# ---------------- meyar sübutu ----------------
TL("z125_evidence_wrong_criterion", [dict(LA, evidence=[{"criterion": "c1", "source_url": A + "/r11/alfa/about.html",
                                                          "quote": "Alfa Coffee LLC Gürcüstanda"}])],
   note="c1 (idxalçı) üçün sitat yalnız ad+ölkədir (semantik)")
TL("t126_evidence_directory_quote", [dict(LA, evidence=[{"criterion": "c1", "source_url": L + "/r11/dir2.html",
                                                              "quote": "Coffee importers: Alfa Coffee LLC"}],
                                               )],
   note="kataloqda şirkət adı + sitat (nəzarət, keçməlidir)")
page("/r11/news.html", html("<p>Alfa Coffee LLC rəqibi Gamma Imports Gürcüstanda qəhvə idxalı ilə məşğuldur.</p>"))
TL("z127_evidence_about_competitor", [dict(LA, evidence=[{"criterion": "c1", "source_url": L + "/r11/news.html",
                                                         "quote": "Gürcüstanda qəhvə idxalı ilə məşğuldur"}])],
   note="sitat rəqib (Gamma) haqqındadır, Alfa adı yalnız səhifədə var")

# --- real sessiyadan geriləmə halları (yeni sərt qaydalar bunları sındırmamalıdır) ---
page("/px/glue-team.html", html("<div><h3>Nino Beridze</h3><span>Founder &amp; General Director</span></div>"))
TL("r130_name_tag_glue", [dict(LP, contact_note="yalnız forma", contacts=[{"name": "Nino Beridze", "position": "təsisçi", "source_url": "http://alfa.ge/px/glue-team.html",
                                              "quote": "Nino BeridzeFounder & General Director"}])], proxy=True,
   note="HTML yapışığı 'BeridzeFounder': ad bütöv söz sayılmalıdır (BB Company)")
page("/px/prod.html", html("<p>Private label inquiries: production@alfagroup.com</p>"))
TL("r131_second_company_domain", [dict(LP, name="Alfa", emails=em("production@alfagroup.com", "http://production.alfagroup.com/px/prod.html"))],
   proxy=True, note="şirkətin ikinci domeni (MEAMA: meama.ge saytı, production.meama.com)")
page("/px/sister.html", html("<p>Contacts: info@alfa.ge, +995 32 2 00 00 00</p>"))
TL("r132_own_domain_email_on_sister_site", [dict(LP, emails=em("info@alfa.ge", "http://karmen-sister.ge/px/sister.html"))],
   proxy=True, note="ünvan şirkətin öz domenindədir, səhifədə adı yoxdur (GRANT, karmen-company.ge)")
TL("x133_note_social", [dict(LA, emails=[], contact_note="Direktorla LinkedIn-də: https://www.linkedin.com/in/nino-beridze-123")],
   note="contact_note-da fiziki şəxsin sosial hesabı")
TL("t134_note_company_fb_page", [dict(LA, emails=[], contact_note="yalnız şirkətin Facebook səhifəsi: https://facebook.com/alfacoffee.ge")],
   note="şirkətin öz Facebook səhifəsi qeyd kimi qəbul olunur")

page("/px/reg-search.html", html("<table><tr><td>405176973</td><td>სს აიდ გრუპ</td><td>სააქციო საზოგადოება</td><td>აქტიური</td></tr>"
                                 "<tr><td>412744188</td><td>შპს ბარისტო ქაპ</td><td>შპს</td><td>რეგისტრაცია შეჩერებულია</td></tr></table>"))
REG = "http://enreg.reestri.gov.ge/px/reg-search.html"
page("/px/terms.html", html("<p>წესები: ხელშეკრულება თქვენსა და სს „აიდ გრუპს“, ს/კ 405176973, შორის</p>"))
LNS = {"source_url": "http://alfa.ge/px/terms.html", "quote": "სს „აიდ გრუპს“, ს/კ 405176973"}
TL("t135_registry_ok", [dict(LP, contact_note="forma", legal_name="სს აიდ გრუპ", legal_name_source=LNS, registry={"source_url": REG, "quote": "405176973 სს აიდ გრუპ სააქციო საზოგადოება აქტიური"})],
   proxy=True, note="reyestr axtarış nəticəsi: hüquqi ad legal_name-də")
TL("x136_registry_other_company", [dict(LP, contact_note="forma", registry={"source_url": REG, "quote": "405176973 სს აიდ გრუპ სააქციო საზოგადოება აქტიური"})],
   proxy=True, note="reyestr sətri başqa şirkətindir (legal_name yoxdur, ad uyğun gəlmir)")
page("/px/agg.html", html("<p>405176973 სს აიდ გრუპ აქტიური</p>"))
TL("x137_registry_aggregator", [dict(LP, contact_note="forma", legal_name="სს აიდ გრუპ", legal_name_source=LNS, registry={"source_url": "http://companyinfo.ge/px/agg.html", "quote": "405176973 სს აიდ გრუპ აქტიური"})],
   proxy=True, note="aqreqator sayt reyestr kimi")
TL("x139_legal_name_unsourced", [dict(LP, contact_note="forma", legal_name="სს აიდ გრუპ", registry={"source_url": REG,
   "quote": "405176973 სს აიდ გრუპ სააქციო საზოგადოება აქტიური"})], proxy=True, note="hüquqi ad şirkətin saytında göstərilmədən reyestr sətrinə bağlanıb")
TL("x140_legal_name_other_site", [dict(LP, contact_note="forma", legal_name="სს აიდ გრუპ", legal_name_source=dict(LNS, source_url="http://companyinfo.ge/px/terms.html"),
   registry={"source_url": REG, "quote": "405176973 სს აიდ გრუპ სააქციო საზოგადოება აქტიური"})], proxy=True, note="hüquqi ad aqreqatordan")
TL("x138_registry_quote_missing", [dict(LP, contact_note="forma", legal_name="სს აიდ გრუპ", legal_name_source=LNS, registry={"source_url": REG, "quote": "405176973 სს აიდ გრუპ, direktor: Giorgi"})],
   proxy=True, note="reyestr sitatı uydurulub")
json.dump(RESULTS, open(HERE / "r11leads_results.json", "w"), ensure_ascii=False, indent=1)
