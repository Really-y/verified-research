"""Real Azərbaycan lead sessiyasından (2026-12-10) çıxan hallar: yanlış rədd və buraxılmış zəifliklər.
t/r = PASS, x = REJECT gözlənilir."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V

S1 = "2025-ci ildə qəhvə idxalı 41 200,5 min ABŞ dolları olub."
STAT = page("/r14/stat.html", html("<p>%s</p>" % S1))
F1 = fact("Qəhvə idxalı", "41 200,5", A + STAT, S1, id="q1", unit="min ABŞ dolları")
CRITS = [{"id": "c1", "text": "Azərbaycanda qəhvə qovurucusu və ya idxalçısı", "required": True},
         {"id": "c2", "text": "HoReCa kanalına topdan satış"}]
COVL = {"type": "leads", "items": {d: {"status": "found"} for d in ("criteria", "sources_searched", "shortlist", "contacts", "exclusions")}}
BODY = "Azərbaycanda qəhvə idxalı {{y:2025}}-ci ildə {{f:q1}} min ABŞ dolları olub. Aşağıda meyarlara uyğun şirkətlər:\n\n{{lead_table}}\n"


def TL(name, leads, note="", body=BODY):
    doc = {"criteria": CRITS, "leads": leads, "excluded": [{"name": "Delta Foods", "reason": "qəhvə ilə işləmir"}]}
    V.LEADS_DOC = doc
    src = md(body, [["Qəhvə idxalı", "{{f:q1}} min ABŞ dolları", "[AzStat](%s)" % (A + STAT)]])
    out, errs = V.render_src(src, [F1])
    run(name, out, copy.deepcopy([F1]), cov=COVL, extra={".src.md": src, ".leads.json": json.dumps(doc, ensure_ascii=False)}, note=note)


page("/r14/art/about.html", html("<p>ArtCoffee Azərbaycanda illy qəhvəsinin rəsmi nümayəndəsidir və HoReCa müəssisələrinə topdan satır.</p>"
                                 "<h3>Наша команда</h3><p>Сергей Смирнов</p><p>Торговый представитель</p><p>+994 55 244 83 86</p>"
                                 "<p>Орхан Салахов</p><p>+994 55 637 11 99</p>"))
page("/r14/art/contact.html", html("<p>ArtCoffee. E-mail: sales@artcoffee.az</p>"))
LA = {"id": "art", "name": "ArtCoffee", "country": "AZ", "website": A + "/r14/art/", "role": "idxalçı",
      "evidence": [{"criterion": "c1", "source_url": A + "/r14/art/about.html", "quote": "illy qəhvəsinin rəsmi nümayəndəsidir"}],
      "emails": [{"email": "sales@artcoffee.az", "source_url": A + "/r14/art/contact.html"}]}
TL("t260_control", [LA], note="nəzarət")
TL("r261_name_only_quote_position_adjacent", [dict(LA, contacts=[{"name": "Сергей Смирнов", "position": "Торговый представитель",
    "source_url": A + "/r14/art/about.html", "quote": "Сергей Смирнов"}])],
   note="sitat yalnız ad (şəxsi mobili sitata salmamaq üçün), vəzifə səhifədə adın dərhal yanında")
TL("x262_name_only_quote_position_invented", [dict(LA, contacts=[{"name": "Орхан Салахов", "position": "Директор по закупкам",
    "source_url": A + "/r14/art/about.html", "quote": "Орхан Салахов"}])],
   note="sitat yalnız ad, vəzifə səhifədə yoxdur (uydurulub)")
page("/r14/42/about.html", html("<p>42 Coffee Roasters qəhvəni Dubayda qovurur və Bakıya gətirir. info@42coffeeroasters.az</p>"))
TL("r263_criterion_ids_and_digit_name_in_text", [dict(LA, name="42 Coffee Roasters", id="r42", website=A + "/r14/42/",
    evidence=[{"criterion": "c1", "source_url": A + "/r14/42/about.html", "quote": "42 Coffee Roasters qəhvəni Dubayda qovurur"}],
    emails=[{"email": "info@42coffeeroasters.az", "source_url": A + "/r14/42/about.html"}])],
   body=BODY + "\n42 Coffee Roasters həm c1, həm c2 meyarına uyğundur.\n",
   note="mətndə meyar id-ləri (c1, c2) və rəqəmli şirkət adı: tokensiz rəqəm sayılmamalıdır")
TL("x264_digit_not_a_lead_name", [LA], body=BODY + "\nBazarda 42 şirkət fəaliyyət göstərir.\n",
   note="lead adı olmayan tokensiz rəqəm yenə rədd olunur")
page("/r14/sensum/business.html", html("<p>SENSUM by Amapola qəhvəni Bakıda qovurur. Biznes üçün: coffee@sensmbyamapola.az</p>"))
TL("r265_typo_domain_flag_only", [{"id": "sensum", "name": "SENSUM Roastery (SENSUM by Amapola)", "country": "AZ", "website": A + "/r14/sensum/",
    "role": "qovurucu", "evidence": [{"criterion": "c1", "source_url": A + "/r14/sensum/business.html", "quote": "qəhvəni Bakıda qovurur"}],
    "emails": [{"email": "coffee@sensmbyamapola.az", "source_url": A + "/r14/sensum/business.html"}]}],
   note="saytda yazı xətalı ünvan: hərfi var, rədd deyil, insan baxışına çıxır")
json.dump(RESULTS, open(HERE / "r14leads_results.json", "w"), ensure_ascii=False, indent=1)
