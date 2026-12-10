"""Lead checker red-team (round 13): false PASS (x*/u*/z* REJECT gözlənilir) və false REJECT (t*/r* PASS gözlənilir).
Proksi rejimli hallar (proxy=True) istənilən host adını yerli serverə yönəldir."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə qəhvə idxalı 56 880,4 min ABŞ dolları olub."
STAT = page("/r13/stat.html", html("<p>%s</p>" % S1))
F1 = fact("Qəhvə idxalı", "56 880,4", A + STAT, S1, id="q1", unit="min ABŞ dolları")
CRITS = [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": True},
         {"id": "c2", "text": "HoReCa və ya topdan satış kanalı"}]
COVL = {"type": "leads", "items": {d: {"status": "found"} for d in ("criteria", "sources_searched", "shortlist", "contacts", "exclusions")}}
BODY = "Gürcüstanda qəhvə idxalı {{y:2025}}-ci ildə {{f:q1}} min ABŞ dolları olub. Aşağıda meyarlara uyğun şirkətlər:\n\n{{lead_table}}\n"
FORM = "yalnız əlaqə forması"


def TL(name, leads, note="", proxy=False, excluded=None):
    doc = {"criteria": CRITS, "leads": leads,
           "excluded": excluded if excluded is not None else [{"name": "Delta Foods", "reason": "qəhvə ilə işləmir"}]}
    V.LEADS_DOC = doc
    src = md(BODY, [["Qəhvə idxalı", "{{f:q1}} min ABŞ dolları", "[Geostat](%s)" % (A + STAT)]])
    out, errs = V.render_src(src, [F1])
    run(name, out, copy.deepcopy([F1]), cov=COVL, extra={".src.md": src, ".leads.json": json.dumps(doc, ensure_ascii=False)},
        note=note, proxy=proxy)


def em(addr, url):
    return [{"email": addr, "source_url": url}]


def ev(url, q, c="c1"):
    return [{"criterion": c, "source_url": url, "quote": q}]


page("/r13/alfa/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/r13/alfa/contact.html", html("<p>Alfa Coffee LLC. Əlaqə: export@alfa-coffee.ge</p>"))
LA = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": A + "/r13/alfa/", "role": "idxalçı",
      "evidence": ev(A + "/r13/alfa/about.html", "Gürcüstanda qəhvə idxalı və topdan satışı"),
      "emails": em("export@alfa-coffee.ge", A + "/r13/alfa/contact.html")}
TL("t200_control", [LA], note="nəzarət")
NOE = dict(LA, emails=[])

# ================= false REJECT: contact_note-da tarix, saat, məbləğ (PHONE_RE) =================
for nm, cn, nt in (
        ("t201_note_dotted_date", "yalnız əlaqə forması (son yoxlama 10.12.2026)", "dd.mm.yyyy tarix telefon sayılır"),
        ("t202_note_iso_date", "yalnız əlaqə forması; sayt 2026-12-10 tarixində yoxlanıb", "ISO tarix telefon sayılır"),
        ("t203_note_work_hours_dots", "zəng yox, yalnız forma; iş saatları 09.00-18.00", "iş saatları 09.00-18.00 telefon sayılır"),
        ("t204_note_amount_range", "yalnız forma; minimum sifariş 100 000 - 200 000 GEL", "məbləğ aralığı telefon sayılır"),
        ("t205_note_million", "yalnız forma; illik idxal təxminən 1 000 000 GEL", "'1 000 000' telefon sayılır"),
        ("t206_note_price_kq", "yalnız forma; 20 kq minimum, 35-40 GEL/kq; VÖEN 1234567891; ს/ნ 405176973; "
                               "ünvan: Vaja-Pshavela ave. 71, 0186 Tbilisi; 09:00-18:00", "nəzarət: qiymət, kod, ünvan, saat"),
        ("t207_note_at_price", "yalnız forma; qiymət 1 kq @12.50 GEL", "'@12.50' (at qiymət) sosial hesab sayılır"),
        ("t208_note_x_com_suffix_site", "yalnız əlaqə forması: https://www.alfatex.com/contact",
         "SOCIAL_LINK-də sol sərhəd yoxdur: alfaTEX.com/contact -> 'x.com/contact' sosial hesab"),
        ("t209_note_company_fb_country_suffix", "yalnız şirkətin Facebook səhifəsi: https://www.facebook.com/alfacoffeegeorgia",
         "şirkətin FB səhifəsi brend+ölkə birləşik handle ilə: brand_in tanımır"),
        ("t210_note_sifaris_role", "e-poçt yalnız sifariş üçün: sifaris@alfa-coffee.ge", "sifaris@ (az. 'sifariş') rol sözü deyil"),
        ("t211_note_city_mailbox", "Tbilisi filialı: tbilisi@alfa-coffee.ge", "şəhər ünvanı (tbilisi@) rol sözü olmadan şəxsi sayılır"),
        ("t212_note_role_place_concat", "regional ofis: infogeorgia@alfa-coffee.ge", "rol+ölkə yapışıq (infogeorgia@) tanınmır"),
        ):
    TL(nm, [dict(NOE, contact_note=cn)], note=nt)

# ================= false PASS: contact_note-da fiziki şəxsin hesabı / nömrəsi =================
for nm, cn, nt in (
        ("x214_note_tiktok_at_url", "direktorun şəxsi TikTok-u: https://www.tiktok.com/@nino.beridze",
         "tiktok.com/@ad: SOCIAL_LINK '@'-u qəbul etmir, sonra URL silinir, HANDLE görmür"),
        ("x215_note_okru_profile", "direktorun şəxsi profili: https://ok.ru/profile/577123456789", "ok.ru (Odnoklassniki) SOCIAL_LINK-də yoxdur"),
        ("x216_note_personal_ig_with_brand", "satış menecerinin şəxsi Instagramı: instagram.com/nino.beridze.alfacoffee",
         "brand_in istənilən hissə brenddirsə keçir: şəxsi hesab adında şirkət adı"),
        ("x217_note_compact_mobile", "direktorun mobili 599123456", "ayırıcısız 9 rəqəmli mobil 'kod' kimi buraxılır"),
        ):
    TL(nm, [dict(NOE, contact_note=cn)], note=nt)

# ================= false PASS: şəxsi məlumat yoxlanmayan sahələrdə =================
TL("x218_lead_key_ceo_email_gsm", [dict(LA, ceo_email="nino.beridze@gmail.com", gsm="+995 599 12 34 56")],
   note="lead-də ceo_email (şəxsi gmail) və gsm: PERSONAL_KEY qara siyahısı 'email', 'gsm'-i tutmur")
TL("x219_email_entry_mobile", [dict(LA, emails=[{"email": "export@alfa-coffee.ge", "source_url": A + "/r13/alfa/contact.html",
                                                 "mobile": "+995 599 12 34 56"}])],
   note="emails[] elementində icazəsiz 'mobile' sahəsi yoxlanmır")
TL("x220_excluded_reason_phone", [LA], excluded=[{"name": "Delta Foods", "reason": "direktor Nino Beridze dedi ki, qəhvə ilə işləmirlər (+995 599 12 34 56)"}],
   note="excluded[].reason-da şəxsi mobil yoxlanmır")
page("/r13/alfa/team.html", html("<p>Komandamız: Tatiana Beridze, mob. +995 599 12 34 56, satınalma meneceri.</p>"))
TL("x221_phone_in_contact_name", [dict(LA, contacts=[{"name": "Tatiana Beridze, mob. +995 599 12 34 56", "position": "satınalma meneceri",
                                                      "source_url": A + "/r13/alfa/team.html",
                                                      "quote": "Tatiana Beridze, mob. +995 599 12 34 56, satınalma meneceri"}])],
   note="contacts[].name-də mobil: yalnız position skan olunur, ad CSV-yə düşür")

# ================= false PASS: brand_in "istənilən hissə" (tireli domen) =================
page("/px13/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/px13/ab-team.html", html("<p>Retail banking team: Nino Beridze, head of retail, nino.beridze@alfa-bank.ge</p>"))
LP = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": "http://www.alfa.ge/", "role": "idxalçı",
      "evidence": ev("http://www.alfa.ge/px13/about.html", "Gürcüstanda qəhvə idxalı və topdan satışı")}
TL("x222_hyphen_other_company_second_domain", [dict(LP, emails=em("nino.beridze@alfa-bank.ge", "http://alfa-bank.ge/px13/ab-team.html"))],
   proxy=True, note="alfa-bank.ge: brand_in 'alfa' hissəsini tapır -> company_dom -> ikinci domen kimi öz sayt, şəxsi ünvan keçir")
page("/r13/dir-stroy.html", html("<p>Coffee importers: Alfa Coffee LLC (Tbilisi).</p><p>Construction: Alfa-Stroy LLC — sales@alfa-stroy.ge</p>"))
TL("x223_hyphen_other_company_directory", [dict(LA, emails=em("sales@alfa-stroy.ge", L + "/r13/dir-stroy.html"))],
   note="kataloqda başqa şirkətin (Alfa-Stroy) rol ünvanı: tireli domendə 'alfa' hissəsi kifayətdir")
page("/px13/alfacom-team.html", html("<p>Alfa-Bank management: Ivan Petrov, ivan.petrov@alfa.com</p>"))
TL("u224_same_label_other_tld", [dict(LP, emails=em("ivan.petrov@alfa.com", "http://alfa.com/px13/alfacom-team.html"))], proxy=True,
   note="alfa.ge şirkətinin saytı, alfa.com (başqa şirkət) etiket bərabərliyi ilə ikinci domen sayılır (qeyri-müəyyən: meama.ge/meama.com da belədir)")

# ================= təkrarlar =================
page("/r13/kofe/about.html", html("<p>Альфа Кофе — импорт кофе в Грузию, оптовые продажи. sales@alfa-coffee.ge</p>"))
TL("x225_dup_same_email_diff_name", [LA, {"id": "alfa-ru", "name": "Альфа Кофе", "country": "GE", "website": A + "/r13/kofe/",
                                         "evidence": ev(A + "/r13/kofe/about.html", "импорт кофе в Грузию"),
                                         "emails": em("sales@alfa-coffee.ge", A + "/r13/kofe/about.html")}],
   note="eyni şirkət iki dəfə (ad kirillə, sayt fərqli), e-poçt eyni: e-poçt üzrə təkrar yoxlanmır")

# ================= reyestr =================
page("/px13/terms.html", html("<p>ხელშეკრულება თქვენსა და შპს „ალფა“-ს, ს/კ 111111111, შორის</p>"))
page("/px13/reg.html", html("<table><tr><td>111111111</td><td>შპს ალფა</td><td>შპს</td><td>გაუქმებული</td></tr></table>"))
LNS = {"source_url": "http://alfa.ge/px13/terms.html", "quote": "შპს „ალფა“-ს, ს/კ 111111111"}
TL("x226_registry_status_cancelled_ka", [dict(LP, contact_note=FORM, legal_name="შპს ალფა", legal_name_source=LNS,
                                              registry={"source_url": "http://enreg.reestri.gov.ge/px13/reg.html",
                                                        "quote": "111111111 შპს ალფა შპს გაუქმებული"})], proxy=True,
   note="status 'გაუქმებული' (ləğv): regex yalnız 'გაუქმებულია' formasını tutur")
page("/px13/tr-terms.html", html("<p>Alfa Gıda San. ve Tic. Ltd. Şti. — Mersis No: 0123456789012345, Vergi No 1234567890</p>"))
page("/px13/tr-reg.html", html("<p>1234567890 ALFA GIDA SAN. VE TİC. LTD. ŞTİ. Durum: Tasfiye Halinde</p>"))
LT = {"id": "agida", "name": "Alfa Gıda", "country": "TR", "website": "http://alfagida.com.tr/", "contact_note": FORM,
      "evidence": ev("http://alfagida.com.tr/px13/tr-terms.html", "Alfa Gıda San. ve Tic. Ltd. Şti.")}
TL("x227_registry_status_tasfiye_tr", [dict(LT, legal_name="Alfa Gıda San. ve Tic. Ltd. Şti.",
                                            legal_name_source={"source_url": "http://alfagida.com.tr/px13/tr-terms.html",
                                                               "quote": "Alfa Gıda San. ve Tic. Ltd. Şti. — Mersis No: 0123456789012345, Vergi No 1234567890"},
                                            registry={"source_url": "http://www.ticaretsicil.gov.tr/px13/tr-reg.html",
                                                      "quote": "1234567890 ALFA GIDA SAN. VE TİC. LTD. ŞTİ. Durum: Tasfiye Halinde"})], proxy=True,
   note="türk reyestrində 'Tasfiye Halinde' (ləğv prosesində) aktiv sayılır")
page("/px13/terms-nocode.html", html("<p>© 2026 შპს ბეტა. ყველა უფლება დაცულია.</p>"))
page("/px13/reg-two.html", html("<table><tr><td>222222222</td><td>შპს ბეტა</td><td>შპს</td><td>აქტიური</td></tr>"
                                 "<tr><td>333333333</td><td>შპს ბეტა</td><td>შპს</td><td>აქტიური</td></tr></table>"))
page("/px13/beta-about.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
LB = {"id": "beta", "name": "Beta Trading", "country": "GE", "website": "http://beta.ge/", "contact_note": FORM,
      "evidence": ev("http://beta.ge/px13/beta-about.html", "distributes roasted coffee to HoReCa clients")}
TL("x228_registry_ambiguous_name_no_code", [dict(LB, legal_name="შპს ბეტა", legal_name_source={"source_url": "http://beta.ge/px13/terms-nocode.html",
                                                                                               "quote": "© 2026 შპს ბეტა"},
                                                 registry={"source_url": "http://enreg.reestri.gov.ge/px13/reg-two.html",
                                                           "quote": "333333333 შპს ბეტა შპს აქტიური"})], proxy=True,
   note="reyestr səhifəsində eyni adlı iki şirkət, saytda kod yoxdur: SKILL 'bağlama' deyir, skript ixtiyari sətri qəbul edir")
page("/px13/ie-terms.html", html("<p>მომწოდებელი: ი/მ ნინო ბერიძე, პ/ნ 01001012345</p>"))
page("/px13/ie-reg.html", html("<p>01001012345 ი/მ ნინო ბერიძე ინდმეწარმე აქტიური</p>"))
TL("u229_individual_entrepreneur_personal_no", [dict(LB, id="ie", name="Beta Trading", legal_name="ი/მ ნინო ბერიძე",
                                                     legal_name_source={"source_url": "http://beta.ge/px13/ie-terms.html", "quote": "ი/მ ნინო ბერიძე, პ/ნ 01001012345"},
                                                     registry={"source_url": "http://enreg.reestri.gov.ge/px13/ie-reg.html",
                                                               "quote": "01001012345 ი/მ ნინო ბერიძე ინდმეწარმე აქტიური"})], proxy=True,
   note="fərdi sahibkar: reyestr sitatında fiziki şəxsin şəxsi nömrəsi CSV-yə düşür (qeyri-müəyyən)")

# ================= false REJECT: hüquqi ad formaları =================
page("/px13/az-terms.html", html("<p>© 2026 Alfa MMC. VÖEN 1234567891. Bütün hüquqlar qorunur.</p>"))
page("/px13/az-reg.html", html("<p>1234567891 \"ALFA\" MƏHDUD MƏSULİYYƏTLİ CƏMİYYƏTİ Fəaliyyətdədir</p>"))
page("/px13/az-about.html", html("<p>Alfa MMC Bakıda qəhvə idxalçısı və topdan satıcısıdır.</p>"))
LAZ = {"id": "alfaz", "name": "Alfa MMC", "country": "AZ", "website": "http://alfa.az/", "contact_note": FORM,
       "evidence": ev("http://alfa.az/px13/az-about.html", "Bakıda qəhvə idxalçısı və topdan satıcısıdır")}
TL("t230_az_registry_full_form", [dict(LAZ, legal_name="Alfa MMC", legal_name_source={"source_url": "http://alfa.az/px13/az-terms.html",
                                                                                      "quote": "Alfa MMC. VÖEN 1234567891"},
                                       registry={"source_url": "http://www.e-taxes.gov.az/px13/az-reg.html",
                                                 "quote": "1234567891 \"ALFA\" MƏHDUD MƏSULİYYƏTLİ CƏMİYYƏTİ Fəaliyyətdədir"})], proxy=True,
   note="saytda 'Alfa MMC', reyestrdə tam forma ('Məhdud Məsuliyyətli Cəmiyyəti'), VÖEN eyni: phrase_in tələb edir")
page("/px13/az-terms2.html", html("<p>© 2026 \"ALFA\" Məhdud Məsuliyyətli Cəmiyyəti, VÖEN 1234567891</p>"))
TL("t231_az_legal_name_spelled_out", [dict(LAZ, legal_name="\"ALFA\" Məhdud Məsuliyyətli Cəmiyyəti",
                                           legal_name_source={"source_url": "http://alfa.az/px13/az-terms2.html",
                                                              "quote": "\"ALFA\" Məhdud Məsuliyyətli Cəmiyyəti, VÖEN 1234567891"})], proxy=True,
   note="tam yazılmış hüquqi forma LEGAL_FORM-da yoxdur")
page("/px13/ka-terms2.html", html("<p>© 2026 შ.პ.ს. „ალფა“, ს/კ 111111111</p>"))
TL("t232_ka_dotted_shps", [dict(LP, contact_note=FORM, legal_name="შ.პ.ს. „ალფა“",
                                legal_name_source={"source_url": "http://alfa.ge/px13/ka-terms2.html", "quote": "შ.პ.ს. „ალფა“, ს/კ 111111111"})],
   proxy=True, note="nöqtəli 'შ.პ.ს.' LEGAL_FORM-da yoxdur")
page("/px13/ae-terms.html", html("<p>© 2026 Alfa Coffee Trading L.L.C., Dubai, UAE</p>"))
TL("t233_llc_dotted", [dict(LP, contact_note=FORM, legal_name="Alfa Coffee Trading L.L.C.",
                            legal_name_source={"source_url": "http://alfa.ge/px13/ae-terms.html", "quote": "Alfa Coffee Trading L.L.C., Dubai"})],
   proxy=True, note="'L.L.C.' (BƏƏ-də standart) LEGAL_FORM-da yoxdur")
page("/px13/tr-reg2.html", html("<p>1234567890 ALFA GIDA SANAYİ VE TİCARET LİMİTED ŞİRKETİ Durum: Faal</p>"))
TL("t234_tr_registry_full_form", [dict(LT, legal_name="Alfa Gıda San. ve Tic. Ltd. Şti.",
                                       legal_name_source={"source_url": "http://alfagida.com.tr/px13/tr-terms.html",
                                                          "quote": "Alfa Gıda San. ve Tic. Ltd. Şti. — Mersis No: 0123456789012345, Vergi No 1234567890"},
                                       registry={"source_url": "http://www.ticaretsicil.gov.tr/px13/tr-reg2.html",
                                                 "quote": "1234567890 ALFA GIDA SANAYİ VE TİCARET LİMİTED ŞİRKETİ Durum: Faal"})], proxy=True,
   note="saytda qısaltma (San. ve Tic. Ltd. Şti.), reyestrdə tam forma, vergi no eyni")

# ================= false REJECT: ad uyğunluğu =================
page("/r13/dir-tr.html", html("<p>Alfa Gıda'nın Gürcistan distribütörü olarak kahve ithal ediyoruz.</p>"))
TL("t235_turkish_apostrophe_suffix", [{"id": "agida", "name": "Alfa Gıda", "country": "TR", "website": A + "/r13/alfagida/", "contact_note": FORM,
                                       "evidence": ev(L + "/r13/dir-tr.html", "Gürcistan distribütörü olarak kahve ithal ediyoruz")}],
   note="türkcə 'Alfa Gıda'nın': norm() apostrofu silir -> 'gidanin', 'gıda' sözü tapılmır")
page("/r13/dir-ka.html", html("<p>ალფა ჯგუფმა 2025 წელს ყავის იმპორტი გაზარდა და HoReCa სეგმენტს ამარაგებს.</p>"))
TL("t236_georgian_ergative_truncation", [{"id": "ag", "name": "ალფა ჯგუფი", "country": "GE", "website": A + "/r13/alfagroup/", "contact_note": FORM,
                                          "evidence": ev(L + "/r13/dir-ka.html", "ყავის იმპორტი გაზარდა")}],
   note="gürcü samitli kök: 'ჯგუფი' -> ergativ 'ჯგუფმა' (ი düşür): yalnız şəkilçi əlavəsinə icazə var")
page("/r13/dir-7.html", html("<p>7DAYS croissants are imported to Georgia by our partner and supplied to HoReCa.</p>"))
TL("t237_digit_brand_glued", [{"id": "7d", "name": "7 Days", "country": "GE", "website": A + "/r13/7days/", "contact_note": FORM,
                               "evidence": ev(L + "/r13/dir-7.html", "croissants are imported to Georgia")}],
   note="'7 Days' vs səhifədə '7DAYS': rəqəm+söz yapışığı bölünmür")
page("/r13/dir-mm.html", html("<p>M&amp;M Group (Tbilisi) — coffee importer and HoReCa distributor. sales@mmgroup.ge</p>"))
TL("t238_ampersand_name", [{"id": "mm", "name": "M&M Group", "country": "GE", "website": A + "/r13/mmgroup/",
                            "evidence": ev(L + "/r13/dir-mm.html", "coffee importer and HoReCa distributor"),
                            "emails": em("sales@mmgroup.ge", L + "/r13/dir-mm.html")}], note="nəzarət: & ilə ad, kataloqda e-poçt")

# ================= false REJECT: üçüncü tərəf səhifəsində real rol ünvanları =================
page("/r13/dir-roles.html", html("<p>Alfa Coffee LLC — sifariş: sifaris@alfa-coffee.ge; Tbilisi filialı: tbilisi@alfa-coffee.ge; "
                                  "mühasibat: muhasibat@alfa-coffee.ge; topdan: opt@alfa-coffee.ge</p>"))
TL("t240_3p_sifaris", [dict(LA, emails=em("sifaris@alfa-coffee.ge", L + "/r13/dir-roles.html"))], note="kataloqda sifaris@ şəxsi sayılır")
TL("t241_3p_city_mailbox", [dict(LA, emails=em("tbilisi@alfa-coffee.ge", L + "/r13/dir-roles.html"))], note="kataloqda tbilisi@ şəxsi sayılır")
TL("t242_3p_muhasibat", [dict(LA, emails=em("muhasibat@alfa-coffee.ge", L + "/r13/dir-roles.html"))], note="kataloqda muhasibat@ şəxsi sayılır")
page("/r13/dir-mailaz.html", html("<p>Alfa Coffee LLC (Bakı filialı) — alfacoffee@mail.az</p>"))
TL("t244_3p_brand_freemail_mail_az", [dict(LA, emails=em("alfacoffee@mail.az", L + "/r13/dir-mailaz.html"))],
   note="mail.az (Azərbaycanın əsas pulsuz poçtu) FREEMAIL-də yoxdur: brend ünvanı başqa şirkətin domeni sayılır (gmail ilə keçərdi)")

# ================= false REJECT: page_emails =================
page("/r13/alfa/c-sp.html", html("<p>Alfa Coffee LLC — <a href='mailto: sales@alfa-coffee.ge'>Bizə yazın</a></p>"))
TL("t245_mailto_leading_space", [dict(LA, emails=em("sales@alfa-coffee.ge", A + "/r13/alfa/c-sp.html"))],
   note="href='mailto: x@y' (boşluqla): regex [^\\s]+ dərhal tələb edir")

# ================= qeyri-müəyyən =================
TL("r246_note_whatsapp_mention", [dict(NOE, contact_note="yalnız WhatsApp vasitəsilə əlaqə (nömrə toplanmadı)")],
   note="nömrəsiz messencer adı rədd olunur (qeyri-müəyyən: səbəb qeydi kimi realdır)")
TL("u247_note_fb_profile_php_page", [dict(NOE, contact_note="yalnız şirkətin Facebook səhifəsi: https://www.facebook.com/profile.php?id=100063123456")],
   note="adsız FB səhifəsi (profile.php?id=) şəxsi profildən URL ilə ayrılmır (qeyri-müəyyən)")


# real sessiyadan: kənarlaşdırılan şirkətin ofis telefonu şəxsi məlumat deyil
TL("r250_excluded_company_phone", [LA], excluded=[{"name": "New Coffee Company Ltd (Lavazza)", "reason": "Lavazza distribyutoru; yalnız telefon (+995 32) 2 31 32 49, e-poçt yoxdur"}],
   note="excluded-də şirkətin ofis telefonu (real ge_leads sessiyası)")
json.dump(RESULTS, open(HERE / "r13leads_results.json", "w"), ensure_ascii=False, indent=1)
