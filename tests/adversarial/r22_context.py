"""page_context (v0.11): claims.json-dakı səhifə konteksti cədvəl başlığını daşıyır; əl ilə dəyişdirilmiş
kontekst köhnə sayılır. Judge LLM olduğundan məna hökmü saxta hökmle təqlid olunur, amma kontekstin
yaradılması və köhnəlmə yoxlaması deterministik sınanır. s* REJECT, t* PASS."""
import sys, os, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
sys.path.insert(0, ROOT + "/scripts")
import verify_report as V
import extract_claims as EC

OUTJ = HERE / "r22ctx_results.json"

PAGE = ("<html><head><title>Ticarət statistikası 2024</title></head><body>"
        "<h1>Azərbaycan ticarəti</h1>"
        "<p>2024-cü ildə Azərbaycanın ixracı və idxalı milyard ABŞ dolları ilə verilib.</p>"
        "<h2>Ölkələr üzrə ixrac və idxal</h2>"
        "<table><tr><th>Ölkə</th><th>İxrac</th><th>Idxal</th></tr>"
        "<tr><td>Azərbaycan</td><td>58 997,7</td><td>103,7</td></tr></table>"
        "<p>Sonrakı qeyd mətni.</p></body></html>")
U = A + page("/ctx22.html", html(PAGE))
F = [fact("İxrac", "58 997,7", U, "Azərbaycan 58 997,7 103,7", id="x",
          unit="mlrd ABŞ dolları", period="2024", country="AZ")]
GOOD = "{{y:2024}}-cü ildə ixrac {{fu:x}} olub."


def clone(d):
    return json.loads(json.dumps(d, ensure_ascii=False))


def tcase(name, body, findings, tamper_header=None, attr_over=None, note=""):
    src = ("# Hesabat\n\nTarix: 2026-12-01\n\n## Xülasə\n%s\n\n## Əsas rəqəmlər\n{{key_table}}\n\n" % body) \
        + HYP_SECTION + ANGLES_SECTION + CRITSEC
    fid = [f["id"] for f in findings][0]
    hyp = minimal_hypotheses(fid)
    findings = ensure_angle_findings(clone(findings))
    ang = minimal_angles(findings)
    out, errs = V.render_src(src, findings, COV, hyp, ang)
    assert not errs, errs
    # snapshotı əvvəlcədən arxivə sal ki, claims real iş axınındakı kimi kontekstlə yaransın
    snap_dir = HERE / "cases" / name / "research-data" / "pages"
    V.SNAP_DIR = snap_dir
    for f in findings:
        if isinstance(f, dict) and f.get("source_url"):
            V.fetch_snap(str(f["source_url"]), render=f.get("render") == "js")
    claims = {"claims": EC.extract_claims(src, findings, snap_dir=snap_dir)}
    ctx0 = claims["claims"][0]["evidence"][0]["page_context"]
    assert ctx0 is not None, (name, claims["claims"][0]["evidence"][0])
    assert ctx0["table_header_row"] == "Ölkə | İxrac | Idxal", (name, ctx0)
    assert ctx0["title"] == "Ticarət statistikası 2024", (name, ctx0)
    assert ctx0["heading"] == "Ölkələr üzrə ixrac və idxal", (name, ctx0)
    print("   page_context:", name, ctx0["table_header_row"], "|", ctx0["heading"])
    if tamper_header is not None:   # agent konteksti əl ilə dəyişir: judge aldanır, amma köhnəlmə tutmalıdır
        claims = copy.deepcopy(claims)
        claims["claims"][0]["evidence"][0]["page_context"]["table_header_row"] = tamper_header
    extra = {".src.md": src, ".hypotheses.json": hyp, ".angles.json": ang,
             ".claims.json": claims, ".attribution.json": minimal_attribution(claims, overrides=attr_over or {})}
    return run(name, out, clone(findings), cov=COV, crit=CRIT, extra=extra, note=note)


tcase("t_ctx_control_table", GOOD, F, note="control: correct column; claims carries header row context")
tcase("s_ctx_tampered_header", GOOD, F, tamper_header="Ölkə | Idxal | İxrac",
      note="WRONG: hand-edited page_context header must be stale")
tcase("s_ctx_wrong_column_judged", "{{y:2024}}-cü ildə idxal {{fu:x}} olub.", F,
      attr_over={"C1": {"verdict": "unsupported",
                        "reason": "Səhifə kontekstində 58 997,7 İxrac sütunundadır (başlıq sətri: Ölkə | İxrac | Idxal), cümlə idxal deyir."}},
      note="WRONG: export figure written as imports; judge (fake verdict) rejects via header context")

json.dump(RESULTS, open(OUTJ, "w"), ensure_ascii=False, indent=1)
