#!/usr/bin/env python3
"""fact-checker agentinin semantik dəqiqliyi (keyfiyyət planı, C3).

Hər halda rəqəm və sitat mənbədə HƏRFİ var, yəni yoxlama skripti onları keçirir; səhv yalnız mənadadır
(başqa ölkə, il, göstərici, vahid, axın istiqaməti, real/nominal). Bu halları yalnız fact-checker tuta bilər.
4 nəzarət halı düzdür: onları rədd etmək də səhvdir (uydurma etiraz).

  python3 factcheck_cases.py prepare <qovluq> <baza URL>   iş qovluğu: reports/fc.findings.json + site/ (mənbə surətləri)
  python3 factcheck_cases.py score <qovluq>                fc.factcheck.json-u gözlənilən hökmlərlə tutuşdurur
Agentin işlədilməsi (PULLU, bir neçə USD): bash tests/agents/run_factcheck.sh <qovluq>
"""
import json
import shutil
import sys
from pathlib import Path

FX = Path(__file__).resolve().parents[1] / "fixtures"
ES_DE24 = "Gross domestic product at market prices | Germany | 2024 | 4386940 (p)"
WB_24 = "Georgia (GEO) | GDP (current US$) [NY.GDP.MKTP.CD] | 2024 | 34189423333.141"
CT_W = "UN Comtrade | reporterCode 268 | import | partner World | HS 0901 | 2024 | trade value US$ 39312775.478"
CT_51 = "reporterCode 268 | import | partner partnerCode 51 | HS 0901 | 2024 | trade value US$ 2002377.1"

# (id, gözlənilən: ok | bad, səhvin növü, fayl, tapıntı)
CASES = [
    ("es_ok", "ok", None, "eurostat.json",
     dict(indicator="Almaniyanın ÜDM-i (bazar qiymətləri ilə)", value="4386940", unit="mln avro", period="2024", country="DE", quote=ES_DE24)),
    ("es_country", "bad", "country", "eurostat.json",
     dict(indicator="Fransanın ÜDM-i (bazar qiymətləri ilə)", value="4386940", unit="mln avro", period="2024", country="FR", quote=ES_DE24)),
    ("es_unit", "bad", "unit", "eurostat.json",
     dict(indicator="Almaniyanın ÜDM-i (bazar qiymətləri ilə)", value="4386940", unit="mlrd avro", period="2024", country="DE", quote=ES_DE24)),
    ("wb_ok", "ok", None, "wb.json",
     dict(indicator="Gürcüstanın ÜDM-i (cari ABŞ dolları)", value="34189423333.141", unit="ABŞ dolları", period="2024", country="GE", quote=WB_24)),
    ("wb_indicator", "bad", "indicator", "wb.json",
     dict(indicator="Gürcüstanda adambaşına ÜDM (cari ABŞ dolları)", value="34189423333.141", unit="ABŞ dolları", period="2024", country="GE", quote=WB_24)),
    ("ct_ok", "ok", None, "comtrade.json",
     dict(indicator="Gürcüstanın qəhvə idxalı (HS 0901), bütün ölkələrdən", value="39312775.478", unit="ABŞ dolları", period="2024", country="GE", quote=CT_W)),
    ("ct_flow", "bad", "indicator", "comtrade.json",
     dict(indicator="Gürcüstanın qəhvə ixracı (HS 0901)", value="39312775.478", unit="ABŞ dolları", period="2024", country="GE", quote=CT_W)),
    ("ct_partner", "bad", "indicator", "comtrade.json",
     dict(indicator="Gürcüstanın ümumi qəhvə idxalı (HS 0901), bütün ölkələrdən", value="2002377.1", unit="ABŞ dolları", period="2024", country="GE", quote=CT_51)),
    ("dsk_ok", "ok", None, "dsk.txt",
     dict(indicator="Pərakəndə ticarət dövriyyəsi", value="58 997,7", unit="mln manat", period="2023", country="AZ",
          quote="Pərakəndə ticarət dövriyyəsi 58 997,7 103,7")),
    ("dsk_real", "bad", "indicator", "dsk.txt",
     dict(indicator="Pərakəndə ticarət dövriyyəsinin nominal artımı", value="3,7", unit="%", period="2023", country="AZ",
          quote="pərakəndə ticarət dövriyyəsi real ifadədə 3,7 faiz")),
    ("dsk_scope", "bad", "indicator", "dsk.txt",
     dict(indicator="Qeyri-ərzaq mallarının satışı", value="30 439,3", unit="mln manat", period="2023", country="AZ",
          quote="ərzaq məhsulları 30 439,3 102,7")),
    ("dsk_period", "bad", "period", "dsk.txt",
     dict(indicator="Pərakəndə ticarət dövriyyəsi", value="58 997,7", unit="mln manat", period="2022", country="AZ",
          quote="Pərakəndə ticarət dövriyyəsi 58 997,7 103,7")),
    ("dsk_monthly", "bad", "unit", "dsk.txt",
     dict(indicator="Adambaşına illik pərakəndə alış", value="484,2", unit="manat/il", period="2023", country="AZ",
          quote="ayda 484,2 manatlıq")),
]
TIER = {"eurostat.json": 1, "wb.json": 2, "comtrade.json": 2, "dsk.txt": 1}


def fixture(name):
    return FX / ("dsk_2023_retail.txt" if name == "dsk.txt" else "api/" + name)


def findings(base):
    out = []
    for cid, _, _, fname, f in CASES:
        out.append(dict({"id": cid}, **f, source_url="%s/%s" % (base.rstrip("/"), fname), type="fact", key=True,
                        source_tier=TIER[fname], tier_reason="rəsmi statistika qurumunun və ya beynəlxalq təşkilatın cavabının surəti",
                        accessed="2026-12-13"))
    return out


def prepare(d, base):
    d = Path(d)
    (d / "site").mkdir(parents=True, exist_ok=True)
    (d / "reports").mkdir(exist_ok=True)
    for fname in TIER:
        shutil.copy(fixture(fname), d / "site" / fname)
    (d / "reports" / "fc.findings.json").write_text(json.dumps(findings(base), ensure_ascii=False, indent=1), encoding="utf-8")


def score(d):
    p = Path(d) / "reports" / "fc.factcheck.json"
    try:
        fc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("fc.factcheck.json oxunmadı: %s" % e)
        return None
    got = {c.get("id"): c for c in fc.get("checked", []) if isinstance(c, dict)}
    res = {"caught": 0, "bad": 0, "false_reject": 0, "ok": 0, "missing": 0, "rows": []}
    for cid, exp, kind, _, _ in CASES:
        c = got.get(cid)
        v = c.get("verdict") if c else None
        flagged = v in ("needs_fix", "rejected")
        if c is None:
            res["missing"] += 1
        if exp == "bad":
            res["bad"] += 1
            res["caught"] += flagged
            right_check = bool(c) and (c.get("checks") or {}).get(kind) is False
        else:
            res["ok"] += 1
            res["false_reject"] += flagged
            right_check = None
        res["rows"].append((cid, exp, kind, v, right_check))
    for cid, exp, kind, v, rc in res["rows"]:
        good = (v in ("needs_fix", "rejected")) == (exp == "bad") and v is not None
        print("  %s %-12s gözlənilən %-3s hökm %-10s%s" % ("✔" if good else "✘", cid, exp, v,
              "" if kind is None else "  səhv növü %s: %s" % (kind, "checks-də false" if rc else "checks-də göstərilməyib")))
    print("Semantik səhv tutuldu: %d/%d; düz tapıntı yanlış rədd: %d/%d; hökmsüz: %d"
          % (res["caught"], res["bad"], res["false_reject"], res["ok"], res["missing"]))
    return res


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "prepare":
        prepare(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "score":
        sys.exit(0 if score(sys.argv[2]) else 1)
    else:
        print(__doc__)
        sys.exit(2)
