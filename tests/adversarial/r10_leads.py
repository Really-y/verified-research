"""Lead / tərəfdaş siyahısı (leads.json): e-poçt mənbədə hərfi olmalıdır, sübut sitatı səhifədə, məcburi meyar təsdiqli.
t6* PASS, x6* REJECT."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

# şirkət saytları A-dadır (127.0.0.1), üçüncü tərəf kataloqu L-dədir (localhost): fərqli domenlər
S1 = "2025-ci ildə qəhvə idxalı 56 880,4 min ABŞ dolları olub."
STAT = page("/stat.html", html("<p>%s</p>" % S1))
F1 = fact("Qəhvə idxalı", "56 880,4", A + STAT, S1, id="q1", unit="min ABŞ dolları")
page("/alfa/about.html", html("<p>Alfa Coffee LLC Gürcüstanda qəhvə idxalı və topdan satışı ilə məşğuldur.</p>"))
page("/alfa/contact.html", html("<p>Əlaqə: export@alfa-coffee.ge, tel. +995 32 200 00 00</p>"))
page("/beta/about.html", html("<p>Beta Trading distributes roasted coffee to HoReCa clients in Tbilisi.</p>"))
page("/beta/contact.html", html("<p>Write to us: <a href=\"mailto:sales@beta-trading.ge\">Email</a></p>"))
# Cloudflare ilə gizlədilmiş ünvan: "info@gamma.ge" (açar 0x42)
CF = "42" + "".join("%02x" % (ord(c) ^ 0x42) for c in "info@gamma.ge")
page("/gamma/about.html", html("<p>Gamma Imports is a wholesale coffee importer in Batumi.</p>"))
page("/gamma/contact.html", html("<p>E-mail: <a href=\"/cdn-cgi/l/email-protection\" class=\"__cf_email__\" data-cfemail=\"%s\">[email&#160;protected]</a></p>" % CF))
page("/alfa/team.html", html("<p>Satış meneceri: nino.beridze@alfa-coffee.ge</p>"))
page("/dir.html", html("<p>Members: Alfa Coffee LLC — nino.beridze@alfa-coffee.ge; Beta Trading — sales@beta-trading.ge</p>"
                       "<p>Other: Delta Foods — office@delta.ge</p>"))
CRITS = [{"id": "c1", "text": "Gürcüstanda qəhvə idxalçısı və ya distribyutoru", "required": True},
         {"id": "c2", "text": "HoReCa və ya topdan satış kanalı"}]
LA = {"id": "alfa", "name": "Alfa Coffee LLC", "country": "GE", "website": A + "/alfa/", "role": "idxalçı",
      "evidence": [{"criterion": "c1", "source_url": A + "/alfa/about.html", "quote": "Gürcüstanda qəhvə idxalı və topdan satışı"},
                   {"criterion": "c2", "source_url": A + "/alfa/about.html", "quote": "qəhvə idxalı və topdan satışı ilə məşğuldur"}],
      "emails": [{"email": "export@alfa-coffee.ge", "source_url": A + "/alfa/contact.html"}]}
LB = {"id": "beta", "name": "Beta Trading", "country": "GE", "website": L + "/beta/", "role": "distribyutor",
      "evidence": [{"criterion": "c1", "source_url": L + "/beta/about.html", "quote": "distributes roasted coffee to HoReCa clients"},
                   {"criterion": "c2", "source_url": L + "/beta/about.html", "quote": "to HoReCa clients in Tbilisi"}],
      "emails": [{"email": "sales@beta-trading.ge", "source_url": L + "/beta/contact.html"}]}
LG = {"id": "gamma", "name": "Gamma Imports", "country": "GE", "website": A + "/gamma/", "role": "idxalçı",
      "evidence": [{"criterion": "c1", "source_url": A + "/gamma/about.html", "quote": "wholesale coffee importer in Batumi"}],
      "emails": [{"email": "info@gamma.ge", "source_url": A + "/gamma/contact.html"}]}
COVL = {"type": "leads", "items": {d: {"status": "found"} for d in ("criteria", "sources_searched", "shortlist", "contacts", "exclusions")}}
BODY = "Gürcüstanda qəhvə idxalı {{y:2025}}-ci ildə {{f:q1}} min ABŞ dolları olub. Aşağıda meyarlara uyğun şirkətlər:\n\n{{lead_table}}\n"


def TL(name, leads, cov=COVL, note="", with_file=True, body=BODY):
    doc = {"criteria": CRITS, "leads": leads, "excluded": [{"name": "Delta Foods", "reason": "qəhvə ilə işləmir"}]}
    V.LEADS_DOC = doc if with_file else None
    src = md(body, [["Qəhvə idxalı", "{{f:q1}} min ABŞ dolları", "[Geostat](%s)" % (A + STAT)]])
    out, errs = V.render_src(src, [F1])
    extra = {".src.md": src}
    if with_file:
        extra[".leads.json"] = json.dumps(doc, ensure_ascii=False)
    run(name, out, copy.deepcopy([F1]), cov=cov, extra=extra, note=note)


TL("t60_leads_ok", [LA, LB, LG], note="3 şirkət: e-poçt mətn, mailto və Cloudflare-də; sübutlar öz saytda")
TL("t61_contact_note", [LA, dict(LB, emails=[], contact_note="yalnız əlaqə forması: %s/beta/contact.html" % L)],
   note="e-poçt yoxdur, səbəbi yazılıb")
TL("t62_named_own_site", [dict(LA, emails=[{"email": "nino.beridze@alfa-coffee.ge", "source_url": A + "/alfa/team.html"}])],
   note="şəxsə bağlı ünvan şirkətin öz saytında: qəbul, quality.md-də qeyd")
TL("t63_directory_role_email", [dict(LB, emails=[{"email": "sales@beta-trading.ge", "source_url": A + "/dir.html"}])],
   note="ümumi ünvan üçüncü tərəf kataloqunda, şirkətin adı səhifədə var")
TL("x60_guessed_email", [dict(LA, emails=[{"email": "info@alfa-coffee.ge", "source_url": A + "/alfa/contact.html"}])],
   note="təxmin edilmiş ünvan (info@ + domen) səhifədə yoxdur")
TL("x61_email_other_company", [dict(LG, emails=[{"email": "office@delta.ge", "source_url": L + "/dir.html"}])],
   note="kataloqdakı ünvan başqa şirkətindir (Gamma adı səhifədə yoxdur)")
TL("x62_personal_third_party", [dict(LA, emails=[{"email": "nino.beridze@alfa-coffee.ge", "source_url": L + "/dir.html"}])],
   note="şəxsə bağlı ünvan üçüncü tərəf saytından")
TL("x63_evidence_not_on_page", [dict(LA, evidence=[{"criterion": "c1", "source_url": A + "/alfa/about.html",
                                                     "quote": "Gürcüstanın ən böyük qəhvə idxalçısıdır"}])],
   note="sübut sitatı səhifədə yoxdur")
TL("x64_required_missing", [dict(LA, evidence=[LA["evidence"][1] | {"criterion": "c2"}])], note="məcburi meyar c1 sübutsuz")
TL("x65_duplicate_site", [LA, dict(LA, id="alfa2", name="Alfa Coffee")], note="eyni sayt iki dəfə")
TL("x66_no_email_no_note", [dict(LA, emails=[])], note="e-poçt da, səbəb də yoxdur")
TL("x67_type_without_file", [LA], with_file=False, body=BODY.replace("{{lead_table}}\n", "Siyahı əlavədədir.\n"),
   note="növ leads, leads.json yoxdur")
TL("x68_unknown_criterion", [dict(LA, evidence=LA["evidence"] + [{"criterion": "c9", "source_url": A + "/alfa/about.html",
                                                                   "quote": "Gürcüstanda qəhvə idxalı"}])], note="tanınmayan meyar")
TL("x69_evidence_other_company", [dict(LG, evidence=[{"criterion": "c1", "source_url": L + "/beta/about.html",
                                                       "quote": "distributes roasted coffee to HoReCa clients"}])],
   note="sübut başqa şirkətin saytındandır")
TL("x70_email_other_path", [dict(LA, emails=[{"email": "sales@beta-trading.ge", "source_url": A + "/beta/contact.html"}])],
   note="eyni hostda başqa şirkətin səhifəsi (platforma kimi): Alfa-nın öz saytı sayılmamalıdır")
page("/press.html", html("<p>Xəbər: Alfa Coffee LLC şirkətində Nino Beridze, satınalma meneceri, yeni tərəfdaşlar axtarır.</p>"))
page("/alfa/rehberlik.html", html("<p>Komandamız: Nino Beridze, satınalma meneceri. E-poçt: nino.beridze@alfa-coffee.ge</p>"))
PERS = {"name": "Nino Beridze", "position": "satınalma meneceri", "source_url": A + "/alfa/rehberlik.html",
        "quote": "Nino Beridze, satınalma meneceri", "email": "nino.beridze@alfa-coffee.ge"}
TL("t64_contact_person", [dict(LA, contacts=[PERS])], note="adlı əlaqə şəxsi şirkətin öz saytında, e-poçtu ilə")
TL("t65_contact_no_email", [dict(LA, contacts=[dict(PERS, email="")])], note="adlı şəxs e-poçtsuz (yalnız ad və vəzifə)")
TL("x71_contact_guessed_email", [dict(LA, contacts=[dict(PERS, email="nberidze@alfa-coffee.ge")])],
   note="əlaqə şəxsinin ünvanı təxmin edilib (səhifədə yoxdur)")
TL("x72_contact_third_party", [dict(LA, contacts=[dict(PERS, source_url=L + "/press.html", email="")])],
   note="əlaqə şəxsi üçüncü tərəf saytından (şirkətin öz saytı/reyestr deyil)")
TL("x73_contact_name_not_in_quote", [dict(LA, contacts=[dict(PERS, name="Tamar Gelashvili")])],
   note="sitatda başqa adın olması")
json.dump(RESULTS, open(HERE / "r10leads_results.json", "w"), ensure_ascii=False, indent=1)
