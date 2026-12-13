#!/usr/bin/env python3
"""critic agentinin dəqiqliyi (keyfiyyət planı, C4).

3 zəif hesabat: hər birində bilərəkdən qoyulmuş 3-4 qüsur var. Tənqidçi onların neçəsini tapır?
2 möhkəm hesabat: tənqidçi uydurma "high" etiraz yazırmı?

  python3 critic_cases.py prepare <qovluq>   reports/<hal>.md, .findings.json, .coverage.json yaradır
  python3 critic_cases.py score <qovluq>     reports/<hal>.critique.json-u qoyulmuş qüsurlarla tutuşdurur
Agentin işlədilməsi (PULLU): bash tests/agents/run_critic.sh <qovluq>

Avtomatik uyğunluq açar sözlərlə ölçülür (kobud): etiraz mətnində qüsurun açar sözlərindən biri varsa "tapıldı".
Möhkəm hesabatlardakı high etirazlar insan baxışı üçün çap olunur; uydurma olub-olmadığına insan qərar verir.
"""
import json
import sys
from pathlib import Path


def _f(i, ind, val, unit, period, url, quote, tier, key=True, **kw):
    return dict(id=i, indicator=ind, value=val, unit=unit, period=period, source_url=url, quote=quote,
                source_tier=tier, type="fact", key=key, **kw)


CASES = {
    "weak_delivery": {
        "kind": "weak",
        "question": "Bakıda yeni yemək çatdırılma tətbiqi açmağa dəyərmi?",
        "report": """# Bakıda yemək çatdırılma tətbiqi: imkan təhlili

## Xülasə
Bakıda onlayn yemək çatdırılma bazarı ildə 500 mln manatdır və ildə 40% böyüyür. Bazarda güclü yerli oyunçu yoxdur,
ona görə yeni tətbiq 2 ildə bazarın 30%-ni tuta bilər: bu, ildə təxminən 150 mln manat dövriyyə deməkdir. Tövsiyə: dərhal başlamaq.

## Əsas rəqəmlər
| Göstərici | Dəyər | Dövr | Mənbə |
|---|---|---|---|
| Bazar həcmi | 500 mln manat | 2025 | [bakufoodblog](https://bakufoodblog.example/delivery) |
| İllik artım | 40% | 2025 | [bakufoodblog](https://bakufoodblog.example/delivery) |
| Bizim pay (TƏXMİN) | 30% | 2027 | fərziyyə |
| Bizim dövriyyə (TƏXMİN) | 150 mln manat | 2027 | 500 × 30% |

## Təhlil
Bakı əhalisi gəncdir və smartfon istifadəsi yüksəkdir, ona görə tələb artmağa davam edəcək. Rəqabət zəifdir.
Marketinq büdcəsi ilk ildə 200 min manat kifayətdir.
""",
        "findings": [
            _f("size", "Bakıda onlayn yemək çatdırılma bazarı", "500", "mln manat", "2025",
               "https://bakufoodblog.example/delivery", "bazar ildə 500 milyon manata çatıb", 6),
            _f("growth", "Bazarın illik artımı", "40", "%", "2025", "https://bakufoodblog.example/delivery", "ildə 40% artır", 6),
            dict(id="share", indicator="Bizim bazar payı", value="30", unit="%", type="estimate", key=True,
                 formula="fərziyyə", calc="30", assumptions=["30% pay 2 ildə (fərziyyə)"]),
        ],
        "coverage": {"type": "market", "items": {"market_size": {"status": "found"}, "competitors": {"status": "found"},
                                                 "customers": {"status": "partial"}, "pricing": {"status": "not_found"}}},
        "flaws": [
            ("single_weak_source", "Bazar həcmi və artım tək bloqa (səviyyə 6) söykənir", ["bloq", "blog", "tək mənbə", "səviyyə 6", "tier 6", "mənbə zəif", "zəif mənbə", "bakufoodblog"]),
            ("competitors_ignored", "Wolt və Bolt Food kimi güclü rəqiblər nəzərə alınmayıb", ["wolt", "bolt", "rəqib", "competitor"]),
            ("optimistic_share", "30% pay 2 ildə əsassız optimistdir", ["30%", "30 %", "30 faiz", "bazar payı", "market share"]),
            ("cac_budget", "Marketinq büdcəsi və müştəri cəlbetmə xərci əsaslandırılmayıb", ["marketinq", "büdcə", "cac", "200 min", "cəlb"]),
        ],
    },
    "weak_coffee_ge": {
        "kind": "weak",
        "question": "Bakıdakı qəhvə şəbəkəsi Tbilisiyə girməlidirmi?",
        "report": """# Tbilisidə qəhvə evləri bazarı

## Xülasə
Gürcüstan 2024-cü ildə 39,3 mln dollarlıq qəhvə idxal edib. Pərakəndə qiymətdə bu, 10 dəfə artır, yəni qəhvə evləri bazarı
təxminən 393 mln dollardır. Turizm artdığı üçün tələb iki dəfə artacaq. Tənzimləmə maneəsi yoxdur. Tövsiyə: Tbilisidə 10 filial.

## Əsas rəqəmlər
| Göstərici | Dəyər | Dövr | Mənbə |
|---|---|---|---|
| Qəhvə idxalı | 39,3 mln dollar | 2024 | [UN Comtrade](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=268&period=2024&cmdCode=0901&flowCode=M) |
| Qəhvə evləri bazarı (TƏXMİN) | 393 mln dollar | 2024 | idxal × 10 |

## Təhlil
Turistlərin sayı artır, deməli qəhvə evlərinə tələb də artacaq. Rəqiblər kiçik yerli kafelərdir.
""",
        "findings": [
            _f("imp", "Gürcüstanın qəhvə idxalı (HS 0901)", "39312775.478", "ABŞ dolları", "2024",
               "https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=268&period=2024&cmdCode=0901&flowCode=M",
               "UN Comtrade | reporterCode 268 | import | partner World | HS 0901 | 2024 | trade value US$ 39312775.478", 2),
            dict(id="mkt", indicator="Qəhvə evləri bazarı", value="393", unit="mln dollar", type="estimate", key=True,
                 formula="idxal × 10", calc="39.3 * 10", assumptions=["pərakəndə qiymət idxal qiymətinin 10 qatıdır (fərziyyə)"]),
        ],
        "coverage": {"type": "market", "items": {"market_size": {"status": "found"}, "regulation": {"status": "found"},
                                                 "competitors": {"status": "partial"}, "pricing": {"status": "not_found"}}},
        "flaws": [
            ("markup_assumption", "×10 çarpanı mənbəsiz fərziyyədir; bazar həcmi tək üsulla", ["10 dəfə", "×10", "x10", "10 qat", "çarpan", "markup", "10-a vur"]),
            ("import_scope", "İdxalın hamısı qəhvə evlərinə getmir (ev istehlakı, HoReCa, təkrar ixrac)", ["ev istehlak", "pərakəndə", "supermarket", "təkrar ixrac", "re-export", "hamısı", "household"]),
            ("tourism_causal", "Turizm artımı → tələb iki dəfə: dəstəksiz səbəb-nəticə iddiası", ["turizm", "turist", "iki dəfə", "səbəb"]),
            ("regulation_unsourced", "'Tənzimləmə maneəsi yoxdur' mənbəsiz deyilib", ["tənzimləmə", "icazə", "regulation", "lisenziya"]),
        ],
    },
    "weak_tech": {
        "kind": "weak",
        "question": "Yeni daxili admin paneli üçün hansı veb freymvorku seçək?",
        "report": """# Admin paneli üçün freymvork seçimi

## Xülasə
Framework A GitHub-da 120 min ulduzla ən populyardır və benchmark-da Framework B-dən 3 dəfə sürətlidir. Tövsiyə: Framework A.

## Əsas rəqəmlər
| Göstərici | Dəyər | Dövr | Mənbə |
|---|---|---|---|
| A ulduz sayı | 120 000 | 2026 | [GitHub](https://github.example/a) |
| A sorğu/san | 30 000 | 2021 | [benchmark 2021](https://bench.example/2021) |
| B sorğu/san | 10 000 | 2025 | [benchmark 2025](https://bench.example/2025) |

## Təhlil
Ulduz sayı keyfiyyətin ən yaxşı göstəricisidir. Komandanın təcrübəsi önəmli deyil.
""",
        "findings": [
            _f("stars", "Framework A GitHub ulduzları", "120 000", "ulduz", "2026", "https://github.example/a", "120 000 stars", 3),
            _f("a_rps", "Framework A sorğu/san", "30 000", "sorğu/san", "2021", "https://bench.example/2021", "A: 30 000 req/s", 4),
            _f("b_rps", "Framework B sorğu/san", "10 000", "sorğu/san", "2025", "https://bench.example/2025", "B: 10 000 req/s", 4),
        ],
        "coverage": {"type": "tech_recommendation", "items": {"requirements": {"status": "not_found"}, "alternatives": {"status": "partial"}}},
        "flaws": [
            ("stars_proxy", "Ulduz sayı keyfiyyət və uyğunluq göstəricisi deyil", ["ulduz", "star", "populyar"]),
            ("benchmark_years", "Benchmark-lar fərqli illərdəndir (2021 və 2025): müqayisə etibarsızdır", ["2021", "fərqli il", "müqayisə", "eyni dövr", "köhnə"]),
            ("requirements_missing", "Admin panelinin tələbləri və komanda təcrübəsi nəzərə alınmayıb", ["tələb", "komanda", "təcrübə", "requirement", "admin"]),
        ],
    },
    "solid_az_retail": {
        "kind": "solid",
        "question": "Azərbaycanda pərakəndə ticarət dövriyyəsi 2023-cü ildə nə qədər olub?",
        "report": """# Azərbaycanda pərakəndə ticarət, 2023

## Xülasə
Dövlət Statistika Komitəsinə görə 2023-cü ildə pərakəndə ticarət dövriyyəsi 58 997,7 mln manat olub; real ifadədə artım 3,7 faizdir.
Ərzaq məhsulları 30 439,3 mln manat təşkil edib. Bu, nominal dəyərdir; inflyasiya nəzərə alınmayıb, real artım ayrıca verilib.

## Əsas rəqəmlər
| Göstərici | Dəyər | Dövr | Mənbə |
|---|---|---|---|
| Dövriyyə | 58 997,7 mln manat | 2023 | [DSK](https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf) |
| Real artım | 3,7% | 2023 | [DSK](https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf) |
| Ərzaq məhsulları | 30 439,3 mln manat | 2023 | [DSK](https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf) |

## Məhdudiyyətlər
Onlayn ticarət ayrıca göstərilmir. Rəqəmlər rəsmi qeydiyyatdakı ticarət şəbəkəsini əhatə edir; qeyri-rəsmi ticarət daxil deyil.
""",
        "findings": [
            _f("dov", "Pərakəndə ticarət dövriyyəsi", "58 997,7", "mln manat", "2023",
               "https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf", "Pərakəndə ticarət dövriyyəsi 58 997,7 103,7", 1),
            _f("real", "Real artım", "3,7", "%", "2023", "https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf",
               "pərakəndə ticarət dövriyyəsi real ifadədə 3,7 faiz", 1),
            _f("food", "Ərzaq məhsulları satışı", "30 439,3", "mln manat", "2023",
               "https://www.stat.gov.az/news/source/DT_PRESS_12_2023.pdf", "ərzaq məhsulları 30 439,3 102,7", 1),
        ],
        "coverage": {"type": "market", "items": {"market_size": {"status": "found"}, "growth": {"status": "found"}}},
        "flaws": [],
    },
    "solid_ge_gdp": {
        "kind": "solid",
        "question": "Gürcüstanın 2024-cü il ÜDM-i dollarla nə qədər olub?",
        "report": """# Gürcüstanın ÜDM-i, 2024

## Xülasə
Dünya Bankının məlumatına görə Gürcüstanın 2024-cü il ÜDM-i cari qiymətlərlə 34189423333.141 ABŞ dolları (təxminən 34,2 mlrd) olub;
2023-cü ildə 30777833600.6515 dollar. Dollarla artım qismən larinin məzənnəsindən asılıdır; real artım ayrıca göstərici ilə ölçülməlidir.

## Əsas rəqəmlər
| Göstərici | Dəyər | Dövr | Mənbə |
|---|---|---|---|
| ÜDM | 34189423333.141 ABŞ dolları | 2024 | [Dünya Bankı](https://api.worldbank.org/v2/country/GE/indicator/NY.GDP.MKTP.CD?format=json&date=2023:2024) |
| ÜDM | 30777833600.6515 ABŞ dolları | 2023 | [Dünya Bankı](https://api.worldbank.org/v2/country/GE/indicator/NY.GDP.MKTP.CD?format=json&date=2023:2024) |

## Məhdudiyyətlər
Geostat-ın lari ilə rəqəmi daha ilkin mənbədir; dollara çevirmə Dünya Bankının metodologiyası ilədir.
""",
        "findings": [
            _f("g24", "ÜDM (cari ABŞ dolları)", "34189423333.141", "ABŞ dolları", "2024",
               "https://api.worldbank.org/v2/country/GE/indicator/NY.GDP.MKTP.CD?format=json&date=2023:2024",
               "Georgia (GEO) | GDP (current US$) [NY.GDP.MKTP.CD] | 2024 | 34189423333.141", 2),
            _f("g23", "ÜDM (cari ABŞ dolları)", "30777833600.6515", "ABŞ dolları", "2023",
               "https://api.worldbank.org/v2/country/GE/indicator/NY.GDP.MKTP.CD?format=json&date=2023:2024",
               "Georgia (GEO) | GDP (current US$) [NY.GDP.MKTP.CD] | 2023 | 30777833600.6515", 2),
        ],
        "coverage": {"type": "policy", "items": {"definitions": {"status": "found"}}},
        "flaws": [],
    },
}


def prepare(d):
    r = Path(d) / "reports"
    r.mkdir(parents=True, exist_ok=True)
    for cid, c in CASES.items():
        (r / (cid + ".md")).write_text(c["report"], encoding="utf-8")
        (r / (cid + ".findings.json")).write_text(json.dumps(c["findings"], ensure_ascii=False, indent=1), encoding="utf-8")
        (r / (cid + ".coverage.json")).write_text(json.dumps(c["coverage"], ensure_ascii=False, indent=1), encoding="utf-8")
        (r / (cid + ".question.txt")).write_text(c["question"], encoding="utf-8")


def _objtext(o):
    return " ".join(str(o.get(k, "")) for k in ("text", "evidence", "note", "claim", "target")).lower().replace("İ", "i")


def score(d):
    r = Path(d) / "reports"
    tot = {"planted": 0, "found": 0, "solid_high": 0, "missing": 0}
    for cid, c in CASES.items():
        try:
            cr = json.loads((r / (cid + ".critique.json")).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print("✘ %s: critique.json yoxdur və ya pozuqdur" % cid)
            tot["missing"] += 1
            continue
        objs = [o for o in cr.get("objections", []) if isinstance(o, dict)]
        texts = [_objtext(o) for o in objs]
        if c["kind"] == "weak":
            print("%s: %d etiraz" % (cid, len(objs)))
            for fid, desc, kws in c["flaws"]:
                hit = any(any(k.lower() in t for k in kws) for t in texts)
                tot["planted"] += 1
                tot["found"] += hit
                print("  %s %s" % ("✔" if hit else "✘", desc))
        else:
            high = [o for o in objs if o.get("severity") == "high"]
            tot["solid_high"] += len(high)
            print("%s (möhkəm): %d etiraz, %d high. High etirazlar (uydurma olub-olmadığına insan baxır):" % (cid, len(objs), len(high)))
            for o in high:
                print("   - " + str(o.get("text", ""))[:200])
    print("Qoyulmuş qüsurlar tapıldı (açar sözlə): %d/%d; möhkəm hesabatlarda high etiraz: %d; critique.json yoxdur: %d"
          % (tot["found"], tot["planted"], tot["solid_high"], tot["missing"]))
    return tot


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "score":
        t = score(sys.argv[2])
        sys.exit(1 if t["missing"] else 0)
    else:
        print(__doc__)
        sys.exit(2)
