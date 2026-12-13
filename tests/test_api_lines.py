"""Rəsmi API cavabları (World Bank, Eurostat JSON-stat, UN Comtrade) oxunaqlı sətirlərə çevrilir: rəqəm öz ölkəsi,
göstəricisi və dövrü ilə bir sətirdə durur; başqa ölkənin etiketi ilə birləşdirilmiş sitat səhifədə tapılmır."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "scripts"))
import verify_report as V

fx = lambda n: (ROOT / "fixtures" / "api" / n).read_text(encoding="utf-8")
wb = V.api_lines("https://api.worldbank.org/x", fx("wb.json"))
assert "Georgia (GEO) | GDP (current US$) [NY.GDP.MKTP.CD] | 2024 | 34189423333.141" in wb, wb
es = V.api_lines("https://ec.europa.eu/x", fx("eurostat.json"))
de24 = "| Current prices, million euro | Gross domestic product at market prices | Germany | 2024 | 4386940 (p)"
fr23 = "| Current prices, million euro | Gross domestic product at market prices | France | 2023 | 2833826.4"
assert de24 in es and fr23 in es, es
assert len(es.splitlines()) == 4 and "Annual" not in es   # freq ölçüsü sətrə yazılmır
ct = V.api_lines("https://comtradeapi.un.org/x", fx("comtrade.json"))
assert "UN Comtrade | reporterCode 268 | import | partner World | HS 0901 | 2024 | trade value US$ 39312775.478 | net weight kg 7276625.73" in ct, ct
# host-dan asılı deyil (güzgü/proxy), tanınmayan JSON boş qaytarır, pozuq JSON çökdürmür
assert V.api_lines("http://127.0.0.1/wb.json", fx("wb.json")) == wb
for bad in ('{"a": 1}', "[1, 2]", "not json", '{"class": "dataset", "id": ["x"], "value": {"0": 1}}', '[{"page": 1}, [{"value": "x"}]]'):
    assert V.api_lines("u", bad) == "", bad
# sitat yoxlaması: düz sətir keçir, rəqəm başqa ölkənin sətrindən götürülsə keçmir
page = es + "\n\n" + fx("eurostat.json")
assert V.quote_in_text("Germany | 2024 | 4386940 (p)", page)
assert not V.quote_in_text("Germany | 2024 | 2833826.4", page)    # Fransanın rəqəmi Almaniyanın etiketi ilə
assert not V.quote_in_text("France | 2024 | 4386940", page)
print("api_lines: OK")
