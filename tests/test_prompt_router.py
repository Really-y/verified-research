"""UserPromptSubmit hook: fakt/rəqəm/qanun sualı research-method-a yönəlir, söhbət mesajı toxunulmur."""
import json, subprocess, sys
from pathlib import Path
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "prompt_router.py"
cases = [
    ("BƏƏ-də 2025-ci ildən qüvvədə olan federal şəxsi gəlir vergisi qanununa əsasən illik gəlir həddi nədir?", True),
    ("Gürcüstanda qəhvə evləri bazarı: ölçüsü və əsas oyunçular", True),
    ("What was Germany's export value in 2024?", True),
    ("Сколько людей живёт в Казахстане?", True),
    ("davam", False), ("/research-method", False), ("Bu hesabatı qısalt", False), ("Ok, yaxşı, sağ ol", False),
]
bad = 0
for prompt, want in cases:
    r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": prompt}), capture_output=True, text=True)
    got = bool(r.stdout.strip())
    if got:
        ctx = json.loads(r.stdout)["hookSpecificOutput"]
        assert ctx["hookEventName"] == "UserPromptSubmit" and "research-method" in ctx["additionalContext"]
    ok = got == want and r.returncode == 0
    bad += not ok
    print(("  ✔ " if ok else "  ✘ ") + prompt[:60])
r = subprocess.run([sys.executable, str(SCRIPT)], input="not json", capture_output=True, text=True)
assert r.returncode == 0 and not r.stdout
print("prompt_router: %s" % ("KEÇDİ" if not bad else "%d UĞURSUZ" % bad))
sys.exit(1 if bad else 0)
