"""Sınaq köməkçisi: attribution-judge-in təsdiq faylını təqlid edir (claims + supported hökmlər + qəbz).
İstifadə: make_attribution.py reports/<ad>.src.md"""
import json, sys
from pathlib import Path

p = Path(sys.argv[1])
if p.suffix != ".md" or ".src." not in p.name:
    sys.exit("İstifadə: make_attribution.py reports/<ad>.src.md")
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
import extract_claims as EC
try:
    src_text = p.read_text(encoding="utf-8")
    findings = json.loads(p.with_name(p.name[:-len(".src.md")] + ".findings.json").read_text(encoding="utf-8"))
except (OSError, ValueError) as e:
    sys.exit("make_attribution: %s" % e)
import verify_report as _V0
claims = EC.extract_claims(src_text, findings if isinstance(findings, list) else [],
                           snap_dir=_V0.snap_dir_for(p))
p.with_name(p.name[:-len(".src.md")] + ".claims.json").write_text(
    json.dumps({"claims": claims}, ensure_ascii=False, indent=1), encoding="utf-8")
verdicts = [{"cid": c["cid"], "sentence": c["sentence"], "findings": list(c["findings"]),
             "verdict": "supported",
             "reason": "Sitat cümlədəki rəqəmi həmin göstərici, dövr və vahidlə dəstəkləyir."}
            for c in claims]
apath = p.with_name(p.name[:-len(".src.md")] + ".attribution.json")
apath.write_text(json.dumps({"author": "attribution-judge", "verdicts": verdicts}, ensure_ascii=False),
                 encoding="utf-8")
import verify_report  # noqa: E402
verify_report.attribution_receipt(apath)   # hook-un attribution-judge qəbzini təqlid edir
