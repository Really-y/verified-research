"""hook_verify.py: eyni hesabat üçün təkrar yoxlama debounce olunur; skriptlər yoxlama işə salmır."""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VERIFIED_RESEARCH_KB", str(Path(tempfile.mkdtemp()) / "kb.jsonl"))

import hook_verify as H
import verify_report as V

CALLS = []
ORIG_VERIFY = H.verify
FAIL = {"on": False}


def fake_verify(p, delay=1.0, out=None):
    CALLS.append(str(p))
    if FAIL["on"]:
        V.LAST_PROBLEMS[:] = ["SİTAT TAPILMADI: sınaq xətası"]
        out.write("✘ SİTAT TAPILMADI: sınaq xətası\nNəticə: 0/1 fakt təsdiqləndi, 1 problem. YOXLAMA UĞURSUZ\n")
        return 1
    V.LAST_PROBLEMS[:] = []
    out.write("  ✔ TƏSDİQLƏNDİ\n%sNəticə: 1/1 fakt təsdiqləndi, 0 problem.\nYOXLAMA KEÇDİ\nNƏ YOXLANIB: 1/1\n" % FAIL.get("warn", ""))
    return 0


def run_hook(event):
    old = sys.stdin
    out, err = io.StringIO(), io.StringIO()
    try:
        sys.stdin = io.StringIO(json.dumps(event))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = H.main()
    finally:
        sys.stdin = old
    return rc, out.getvalue(), err.getvalue()


def write_event(path):
    return {"tool_name": "Write", "tool_input": {"file_path": str(path)}}


def bash_event(cwd, command):
    return {"tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}}


H.verify = fake_verify
with tempfile.TemporaryDirectory() as td:
    ws = Path(td)
    rep = ws / "reports"
    rep.mkdir()
    (ws / "research-data").mkdir()
    report = rep / "debate.md"
    report.write_text("# Hesabat\n", encoding="utf-8")
    (rep / "debate.findings.json").write_text('[{"indicator":"X","value":"1"}]', encoding="utf-8")
    (rep / "debate.coverage.json").write_text('{"type":"other","items":{}}', encoding="utf-8")

    # 1) Eyni halda ikinci çağırış yoxlamanı təkrarlamır, əvvəlki nəticəni additionalContext kimi qaytarır
    rc, out, _ = run_hook(write_event(report))
    assert rc == 0 and len(CALLS) == 1, (rc, CALLS)
    rc, out, _ = run_hook(write_event(report))
    assert rc == 0 and len(CALLS) == 1, ("debounce işləmədi", rc, CALLS)
    payload = json.loads(out)["hookSpecificOutput"]
    assert "YOXLAMA KEÇDİ" in payload["additionalContext"], payload

    # 2) Yan fayl dəyişəndə yenidən yoxlanılır
    (rep / "debate.coverage.json").write_text('{"type":"other","items":{"x":{}}}', encoding="utf-8")
    rc, out, _ = run_hook(write_event(report))
    assert rc == 0 and len(CALLS) == 2, ("yan fayl dəyişikliyi yoxlama işə salmadı", CALLS)
    run_hook(write_event(report))
    assert len(CALLS) == 2, CALLS

    # 3) .md və .src.md dəyişiklikləri də hash-а daxildir
    report.write_text("# Hesabat yeniləndi\n", encoding="utf-8")
    run_hook(write_event(report))
    assert len(CALLS) == 3, CALLS
    (rep / "debate.src.md").write_text("# Mənbə\n", encoding="utf-8")
    run_hook(write_event(report))
    assert len(CALLS) == 4, CALLS
    (rep / "debate.src.md").write_text("# Mənbə dəyişdi\n", encoding="utf-8")
    run_hook(write_event(report))
    assert len(CALLS) == 5, CALLS

    # 4) Uğursuz nəticə də saxlanılır: təkrar çağırış cəhdi artırmır, problemi yenə kod 2 ilə göstərir
    FAIL["on"] = True
    bad = rep / "bad.md"
    bad.write_text("# Pis hesabat\n", encoding="utf-8")
    (rep / "bad.findings.json").write_text("[]", encoding="utf-8")
    rc, out, err = run_hook(write_event(bad))
    assert rc == 2 and len(CALLS) == 6 and "SİTAT TAPILMADI" in err, (rc, err, CALLS)
    rc, out, err = run_hook(write_event(bad))
    # keşlənmiş uğursuz nəticə yenə bloklayıcıdır (kod 2, stderr), amma yoxlama yenidən işləmir və cəhd sayılmır
    assert rc == 2 and len(CALLS) == 6, ("uğursuz nəticə keşlənmədi", rc, CALLS)
    assert "SİTAT TAPILMADI" in err and "dəyişməyib" in err, err
    assert (rep / ".bad.attempts").read_text().startswith("1 "), (rep / ".bad.attempts").read_text()
    FAIL["on"] = False
    for f in rep.glob("*bad*"):   # növbəti bölmə yalnız öz hesabatını yoxlasın (uğursuz bad.md hər Bash-da bloklayardı)
        f.unlink()

    # 5) plugin skriptləri (api_data, merge_findings, ...) Bash-dan yoxlama işə salmır
    bashmd = rep / "bash.md"
    bashmd.write_text("# Bash hesabatı\n", encoding="utf-8")
    (rep / "bash.findings.json").write_text("[]", encoding="utf-8")
    before = len(CALLS)
    for cmd in (
        "python3 %s/api_data.py world --indicator X --country AZ --period 2024" % (ROOT / "scripts"),
        "python3 %s/merge_findings.py -o reports/bash.findings.json x.json" % (ROOT / "scripts"),
        "python3 %s/snowball.py 10.1000/x" % (ROOT / "scripts"),
        "python3 %s/brainstorm.py sual --type market" % (ROOT / "scripts"),
    ):
        rc, out, err = run_hook(bash_event(ws, cmd))
        assert rc == 0 and len(CALLS) == before, ("skript yoxlama işə saldı", cmd, rc, err, CALLS)

    # 6) render_report.py və verify_report.py yenə də istisnadır (yoxlama işə salır)
    rc, out, err = run_hook(bash_event(ws, "python3 %s/render_report.py reports/bash.src.md" % (ROOT / "scripts")))
    assert rc == 0 and len(CALLS) == before + 1, ("render_report istisna deyil", rc, err, CALLS)
    # verify_report üçün ayrıca hesabat: eyni hash-la debounce olunmasın
    other = rep / "verify.md"
    other.write_text("# Verify hesabatı\n", encoding="utf-8")
    (rep / "verify.findings.json").write_text("[]", encoding="utf-8")
    before = len(CALLS)
    rc, out, err = run_hook(bash_event(ws, "python3 %s/verify_report.py reports/verify.md" % (ROOT / "scripts")))
    assert rc == 0 and len(CALLS) == before + 1, ("verify_report istisna deyil", rc, err, CALLS)

    # 7) axtarış jurnalı dəyişəndə (yeni axtarış, searched_refs üçün) keş etibarsızdır
    before = len(CALLS)
    run_hook(write_event(other))
    assert len(CALLS) == before, CALLS          # heç nə dəyişməyib: keş
    logp = ws / "research-data" / "search-log.jsonl"
    logp.parent.mkdir(parents=True, exist_ok=True)
    logp.write_text('{"sid": "S1", "query": "x", "lang": "az"}\n', encoding="utf-8")
    run_hook(write_event(other))
    assert len(CALLS) == before + 1, ("search-log dəyişikliyi keşi yeniləmədi", CALLS)
    # imza qəbzi dəyişəndə də
    (rep / ".verify.factcheck.json.receipt").write_text("x", encoding="utf-8")
    run_hook(write_event(other))
    assert len(CALLS) == before + 2, ("qəbz dəyişikliyi keşi yeniləmədi", CALLS)

    # 8) keçən hesabatın bloklamayan siqnalı ilk yoxlamada agentə çatır; siqnal yoxdursa hook susur
    before = len(CALLS)
    other.write_text("# Verify hesabatı 2\n", encoding="utf-8")
    assert run_hook(write_event(other)) == (0, "", "") and len(CALLS) == before + 1
    FAIL["warn"] = "  ⚠ İTMİŞ FAKT: X\n"
    other.write_text("# Verify hesabatı 3\n", encoding="utf-8")
    rc, out, err = run_hook(write_event(other))
    ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert rc == 0 and len(CALLS) == before + 2 and "İTMİŞ FAKT" in ctx and "NƏ YOXLANIB" in ctx and "✔" not in ctx, (rc, out, err)

H.verify = ORIG_VERIFY
print("hook debounce: OK")
