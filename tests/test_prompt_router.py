"""UserPromptSubmit hook: fakt/rəqəm/qanun sualı research-method-a yönəlir, söhbət mesajı toxunulmur."""
import json, subprocess, sys
from pathlib import Path
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "prompt_router.py"
cases = [
    ("BƏƏ-də 2025-ci ildən qüvvədə olan federal şəxsi gəlir vergisi qanununa əsasən illik gəlir həddi nədir?", True),
    ("Gürcüstanda qəhvə evləri bazarı: ölçüsü və əsas oyunçular", True),
    ("What was Germany's export value in 2024?", True),
    ("Сколько людей живёт в Казахстане?", True),
    # müstəqil rəy (4-cü dövrə): söhbət sözü ilə başlayan sual, geniş lüğət, rəqəm siqnal deyil, yol slash komanda deyil
    ("OK, BƏƏ-də fiziki şəxslərin gəlir vergisi dərəcəsi nədir?", True), ("Thanks! Now how many people live in Baku?", True),
    ("Azərbaycanda minimum əmək haqqı nədir?", True), ("Кто сейчас министр финансов Грузии?", True),
    ("Asgari ücret ne kadardır?", True), ("Was ist der Mindestlohn in Deutschland?", True),
    ("Quantas empresas existem no Brasil?", True), ("Jumlah penduduk Indonesia sekarang?", True), ("ƏDV nədir?", True),
    ("/home/u/a.md faylında 2025 ÜDM düzgündür?", True),
    # real istifadəçi mesajları: diakritikasız, sual şəkilçili, hipotez, "araşdır" əmri
    ("elimi arasdirma isteyirem elyazısı ile iq nu", True), ("elyazisi pis olanlarin daha yuksek iqli oldugu deye netice cixdimi", True),
    ("ama düşünüremki pis yazi beynin süretine çatmadığına göre berbatdir", True), ("Pis yazısı olanların IQ-su yüksəkdirmi?", True),
    ("azerbaycanda ehali ne qederdir", True), ("bakida menzil qiymeti necedir", True), ("kofe zererlidirmi", True),
    ("Does coffee cause cancer?", True), ("research the CRM market in Georgia", True), ("compare Stripe and Paddle fees", True),
    ("Вреден ли кофе?", True), ("исследуй рынок кофе в Грузии", True), ("Kahve zararlı mı?", True),
    ("yuxusuzluqdan nece qurtulmaq olar", True), ("how to lower blood pressure", True), ("как снизить давление", True), ("stressi nece azaldim", True),
    ("testler kecdimi", False), ("maine pushladinmi?", False), ("bu skripti arasdir", False), ("Can you fix this bug?", False),
    ("Does this function work?", False), ("maine pushla", False), ("testi arasdirma", False), ("mənə kömək et", False), ("searxng nece etmek olar her defe islesin", False),
    ("fix the failing test in line 42 of utils.py", False), ("please share this file with the team", False),
    ("my brother-in-law is visiting", False), ("Bu restoranda yemək yaxşıdır", False),
    ("davam", False), ("/research-method", False), ("Bu hesabatı qısalt", False), ("Ok, yaxşı, sağ ol", False),
]
bad = 0
for prompt, want in cases:
    r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": prompt}), capture_output=True, text=True)
    got = bool(r.stdout.strip())
    if got:
        ctx = json.loads(r.stdout)["hookSpecificOutput"]
        assert ctx["hookEventName"] == "UserPromptSubmit" and "deepsearch-harness:research " in ctx["additionalContext"]
    ok = got == want and r.returncode == 0
    bad += not ok
    print(("  ✔ " if ok else "  ✘ ") + prompt[:60])
r = subprocess.run([sys.executable, str(SCRIPT)], input="not json", capture_output=True, text=True)
assert r.returncode == 0 and not r.stdout
r = subprocess.run([sys.executable, str(SCRIPT)], input="[" * 5000, capture_output=True, text=True)
assert r.returncode == 0 and not r.stdout
import os
r = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps({"prompt": "what is the tax rate in UAE"}),
                   capture_output=True, text=True, env=dict(os.environ, PYTHONIOENCODING="cp1252"))
assert r.returncode == 0 and "deepsearch-harness:research " in r.stdout, r.stderr
print("prompt_router: %s" % ("KEÇDİ" if not bad else "%d UĞURSUZ" % bad))
sys.exit(1 if bad else 0)
