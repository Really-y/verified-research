"""open_data.py: API cavabından çıxarılan `quote` yoxlama skriptindən keçməlidir (t4* PASS), saxtalaşdırılmış dəyər keçməməlidir (x4* REJECT).
API cavabları tests/fixtures/open_data/-dadır; həmin mətn lokal serverdən verilir (şəbəkəsiz)."""
import sys, os, json, io, contextlib, argparse
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import open_data as OD

FX = ROOT + "/tests/fixtures/open_data/"


def extract(fn, fixture, ctype, **kw):
    """open_data funksiyasını fixture mətni ilə işlədir; tapıntıların URL-i lokal səhifəyə dəyişdirilir."""
    text = open(FX + fixture, encoding="utf-8").read()
    path = "/od_" + fixture
    page(path, text, ctype)
    OD.get = lambda url: (None if "Reporters.json" in url else text)
    a = argparse.Namespace(json=True, n=20, years=None, last=5, flow="M", partner="0", live=False, **kw)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(a)
    out = json.loads(buf.getvalue()) if rc == 0 else []
    for f in out:
        f["source_url"] = A + path
        f["accessed"] = "2026-12-01"
        f.pop("note", None)
    return out


def case(name, findings, note, mutate=None):
    if not findings:
        RESULTS.append((name, "CRASH", note, ["open_data heç bir sətir qaytarmadı"]))
        print("CRASH   %-26s %s" % (name, note))
        return
    f = dict(findings[0], id="x1", key=True, indicator=findings[0]["indicator"] or "Göstərici", unit=findings[0]["unit"] or "vahid",
             stale_note="sınaq", tier_reason=findings[0]["tier_reason"])
    if not f.get("country"):
        f.pop("country", None)
    if mutate:
        mutate(f)
    body = "{{y:%s}} dövrü üçün dəyər {{f:x1}}." % f["period"][:4]
    src = md(body, [["Dəyər", "{{f:x1}}", "[mənbə](%s)" % f["source_url"]]])
    import verify_report as V
    out, errs = V.render_src(src, [f])
    run(name, out, [f], extra={".src.md": src}, note=note)


wb = extract(OD.worldbank, "wb.json", "application/json", args=["AZ", "NY.GDP.MKTP.CD"])
case("t41_od_worldbank", wb, "World Bank JSON: göstərici+ölkə+il+dəyər sitatı")
es = extract(OD.eurostat, "eurostat.csv", "text/csv", args=["nama_10_gdp", "A.CP_MEUR.B1GQ.DE"])
case("t42_od_eurostat", es, "Eurostat SDMX-CSV sətri")
ec = extract(OD.ecb, "ecb.csv", "text/csv", args=["EXR", "D.USD.EUR.SP00.A"])
case("t43_od_ecb", ec, "ECB məzənnə CSV sətri")
ct = extract(OD.comtrade, "comtrade.json", "application/json", reporter="31", hs="0802", period="2023")
case("t44_od_comtrade", ct, "Comtrade preview JSON (period..primaryValue)")
se = extract(OD.sec, "sec.json", "application/json", args=["320193", "RevenueFromContractWithCustomerExcludingAssessedTax"])
case("t45_od_sec", se, "SEC XBRL start/end/val")


def bump(f):
    f["value"] = f["value"][:-1] + ("1" if f["value"][-1] != "1" else "2")
case("x41_od_worldbank_value_edit", wb, "dəyərin son rəqəmi dəyişdirilib", mutate=bump)
case("x42_od_eurostat_wrong_year", es, "dövr sitatdakı ildən fərqli", mutate=lambda f: f.update(period="2019"))
case("x43_od_csv_other_row_value", es, "başqa sətrin dəyəri (sitatda yoxdur)", mutate=lambda f: f.update(value="4010630.0"))
case("x44_od_csv_partial_field", es, "sahənin bir hissəsi (4254930)", mutate=lambda f: f.update(value="4254930"))
json.dump(RESULTS, open(HERE / "r8od_results.json", "w"), ensure_ascii=False, indent=1)
# XML: dəyər atributda və ya yanaşı elementlərdə (mərkəzi bank lentləri)
XML = ('<?xml version="1.0" encoding="UTF-8"?><CurrencyRates Name="Daily Exchange Rates" Date="01.12.2026">'
       '<Currency ISOCode="USD"><Nominal>1</Nominal><Value>87,4500</Value></Currency>'
       '<Valute ID="R01235"><CharCode>USD</CharCode><Name>Доллар США</Name><Value>82,3692</Value><VunitRate>82,3692</VunitRate></Valute>'
       '</CurrencyRates>')
XP = page("/rates.xml", XML, "application/xml; charset=utf-8")
import verify_report as V
def xcase(name, value, quote, note, period="2026"):
    f = {"id": "x1", "indicator": "Rəsmi məzənnə", "value": value, "unit": "som", "period": period, "source_url": A + XP,
         "quote": quote, "accessed": "2026-12-01", "type": "fact", "source_tier": 1, "tier_reason": "mərkəzi bank", "key": True, "stale_note": "sınaq"}
    src = md("{{y:2026}} məzənnə {{f:x1}} som.", [["Məzənnə", "{{f:x1}}", "[mənbə](%s)" % f["source_url"]]])
    run(name, V.render_src(src, [f])[0], [f], extra={".src.md": src}, note=note)
xcase("t46_od_xml_attr", "87,4500", "Name: Daily Exchange Rates Date: 01.12.2026 ISOCode: USD 1 87,4500", "XML atributu (valyuta kodu) mətndə görünür")
xcase("t47_od_xml_elements", "82,3692", "Доллар США 82,3692", "yanaşı XML elementləri ayrı ədəddir")
xcase("x47_od_xml_glued", "82,369282", "Доллар США 82,369282", "iki elementin yapışığı dəyər deyil")
json.dump(RESULTS, open(HERE / "r8od_results.json", "w"), ensure_ascii=False, indent=1)

# tənqidçi (2-ci dövrə): mənfi CSV dəyəri, minlik vergülü olan dırnaqsız sətir
NEG = "DATAFLOW,LAST UPDATE,freq,unit,na_item,geo,TIME_PERIOD,OBS_VALUE,OBS_FLAG\nESTAT:NAMA_10_GDP(1.0),07/12/26 11:00:00,A,CLV_PCH_PRE,B1GQ,DE,2020,-4.0,,\n"
NP = page("/neg.csv", NEG, "text/csv")
def ccase(name, value, quote, note, url=None):
    f = {"id": "x1", "indicator": "ÜDM-in real dəyişməsi", "value": value, "unit": "%", "period": "2020", "source_url": url or A + NP,
         "quote": quote, "accessed": "2026-12-01", "type": "fact", "source_tier": 1, "tier_reason": "Eurostat, Avropa İttifaqının rəsmi statistika qurumu", "key": True, "stale_note": "sınaq"}
    src = md("{{y:2020}} dəyişmə {{f:x1}}%.", [["Dəyişmə", "{{f:x1}}%", "[mənbə](%s)" % f["source_url"]]])
    run(name, V.render_src(src, [f])[0], [f], extra={".src.md": src}, note=note)
ccase("t48_od_csv_negative", "-4.0", "ESTAT:NAMA_10_GDP(1.0),07/12/26 11:00:00,A,CLV_PCH_PRE,B1GQ,DE,2020,-4.0,,", "mənfi dəyər CSV sahəsində")
ccase("x48_od_csv_signflip", "4.0", "ESTAT:NAMA_10_GDP(1.0),07/12/26 11:00:00,A,CLV_PCH_PRE,B1GQ,DE,2020,-4.0,,", "işarə atılıb")
TH = page("/th.csv", "Exports,USD,thousand,2020,1,234,567\n", "text/csv")
ccase("x49_od_csv_thousands_tail", "234", "Exports,USD,thousand,2020,1,234,567", "dırnaqsız minlik vergülü: 234 ayrıca sahə deyil", url=A + TH)
json.dump(RESULTS, open(HERE / "r8od_results.json", "w"), ensure_ascii=False, indent=1)
