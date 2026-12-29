"""critique.json imzası (Fable memarlıq rəyi #7): "author": "critic" öz-özünə elan idi, hesabatın müəllifi
tənqidi özü yaza bilirdi. İndi hook critic subagentinin Write-ını imzalayır; imza yalnız tənqidçinin hissəsini
(fərziyyələr, əks mövqe, etirazların mətni/ciddiliyi) əhatə edir, müəllif response sahələrini doldura bilir."""
import json, os, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
d = Path(tempfile.mkdtemp())
os.environ["HOME"] = str(d)   # qəbz açarı müvəqqəti evdə
import verify_report as V  # noqa: E402
import hook_verify as H  # noqa: E402

cp = d / "reports" / "x.critique.json"
cp.parent.mkdir()
base = {"author": "critic",
        "assumptions": [{"text": "Tələb indiki tempdə artacaq", "weakest": True}],
        "counter_case": "Bazar artıq doymuş ola bilər, artım yalnız qiymətdən gəlir.",
        "objections": [{"text": "Güclü rəqib qiyməti sala bilər", "severity": "high"},
                       {"text": "Bazar həcmi tək mənbəyə söykənir", "severity": "medium"},
                       {"text": "Mövsümilik nəzərə alınmayıb", "severity": "low"}]}
write = lambda obj: cp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

# 1) imzasız fayl keçmir
write(base)
assert not V.critique_receipt_ok(cp)

# 2) hook: critic-in Write-ı imzalanır
ev = lambda agent: {"tool_name": "Write", "tool_input": {"file_path": str(cp)}, "agent_type": agent}
assert H.guard_factcheck(ev("deepsearch-harness:critic")) == 0
assert V.critique_receipt_ok(cp)

# 3) müəllif response sahələrini doldurur: imza qalır, hook qəbzi silmir
filled = json.loads(json.dumps(base))
for o, r in zip(filled["objections"], ("rejected", "accepted", "partially")):
    o["response"], o["response_note"] = r, "Hesabatda müvafiq bölmə dəyişdirildi və izah yazıldı"
write(filled)
assert H.guard_factcheck(ev("")) == 0
assert V.receipt_path(cp).exists() and V.critique_receipt_ok(cp)

# 4) etirazın ciddiliyini endirmək, etirazı silmək, əks mövqeyi dəyişmək imzanı pozur
for mutate in (lambda o: o["objections"][0].__setitem__("severity", "low"),
               lambda o: o["objections"].pop(0),
               lambda o: o.__setitem__("counter_case", "Bazar möhkəmdir, risk yoxdur, hər şey yaxşıdır."),
               lambda o: o["assumptions"][0].__setitem__("weakest", False)):
    bad = json.loads(json.dumps(filled)); mutate(bad); write(bad)
    assert not V.critique_receipt_ok(cp), bad
write(filled)
assert V.critique_receipt_ok(cp)

# 5) müəllif faylı sıfırdan "author": "critic" ilə yazsa imza yaranmır
cp.unlink(); V.receipt_path(cp).unlink()
write(filled)
H.guard_factcheck(ev(""))
assert not V.critique_receipt_ok(cp)

# 6) qəbz faylını birbaşa yazmaq bloklanır
rp = V.receipt_path(cp); rp.write_text("fake")
assert H.guard_factcheck({"tool_name": "Write", "tool_input": {"file_path": str(rp)}, "agent_type": ""}) == 2
assert not rp.exists()
print("critic imzası: OK")
