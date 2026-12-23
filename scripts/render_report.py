#!/usr/bin/env python3
"""reports/<ad>.src.md -> reports/<ad>.md: {{f:id}} tapıntının dəyəri ilə, {{n:mətn}} mətnin özü ilə əvəz olunur.

İstifadə: python3 render_report.py reports/<ad>.src.md
Təxmin tokeni olan sətrə TƏXMİN işarəsi avtomatik əlavə olunur (sətirdə yoxdursa).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_report as v  # noqa: E402
import search_log as SL  # noqa: E402


def main():
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".src.md"):
        print("İstifadə: render_report.py reports/<ad>.src.md")
        return 2
    src = Path(sys.argv[1])
    stem = src.name[:-len(".src.md")]
    fp = src.with_name(stem + ".findings.json")
    try:
        findings = json.loads(fp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("✘ findings.json oxunmadı: %s" % e)
        return 1
    try:
        coverage = json.loads(src.with_name(stem + ".coverage.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        coverage = None   # yoxlama skripti çatışmayan coverage.json-u ayrıca bildirir
    hyp = v.read_hypotheses(src.with_name(stem))
    angles = v.read_angles(src.with_name(stem))
    try:
        attribution = json.loads(src.with_name(stem + ".attribution.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        attribution = None   # yoxdursa/pozuqdursa {{caveats}} partial-rsız render olunur; verify ayrıca bildirir
    out, errs = v.render_src(src.read_text(encoding="utf-8"), findings if isinstance(findings, list) else [],
                             coverage, hyp, angles, log_path=SL.resolve_log_path(src), attribution=attribution, readings=v.RD.read(src.with_name(stem)))
    for e in errs:
        print("✘ " + e)
    if errs:
        return 1
    dst = src.with_name(stem + ".md")
    dst.write_text(out, encoding="utf-8")
    print("yazıldı: %s" % dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
