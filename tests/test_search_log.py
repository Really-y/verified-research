"""Axtarış jurnalı: searx_search yazması, sid ardıcıllığı, 'off', summary/doyma və əlavə tokeni."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import search_log as SL  # noqa: E402
import searx_search as X  # noqa: E402
import verify_report as V  # noqa: E402


def _reset_cwd(td):
    os.chdir(str(td))
    os.environ.pop(SL.LOG_ENV, None)


with tempfile.TemporaryDirectory() as td0:
    td = Path(td0)
    _reset_cwd(td)
    orig = (X.query_engine, X.resolve_base, X.resolve_rustxng, X.time.sleep)
    try:
        calls = []

        def fake_query_engine(base, q, engine, lang=None, timeout=40):
            calls.append((q, engine, lang))
            return ([{"url": "https://example.az/%d" % len(calls), "title": "t",
                      "content": "c", "engines": [engine]}], [])

        X.query_engine = fake_query_engine
        X.resolve_base = lambda: "http://offline"
        X.resolve_rustxng = lambda: None
        X.time.sleep = lambda s: None
        outfile = td / "out.json"
        outs = []
        for i, (q, lang, rnd) in enumerate([("bazar həcmi", "az", 1), ("market size", "en", 2)]):
            buf_o, buf_e = io.StringIO(), io.StringIO()
            sys.argv = ["searx_search.py", q, "--engines", "bing", "--lang", lang,
                        "--out", str(outfile), "--delay", "0", "--round", str(rnd)]
            with contextlib.redirect_stdout(buf_o), contextlib.redirect_stderr(buf_e):
                rc = X.main()
            assert rc in (None, 0), rc
            outs.append(buf_o.getvalue() + buf_e.getvalue())
        assert "S1" in outs[0] and "S2" in outs[1], outs
        logfile = td / "research-data" / "search-log.jsonl"
        assert logfile.exists(), "default log yaradılmadı"
        entries = [json.loads(l) for l in logfile.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert [e["sid"] for e in entries] == ["S1", "S2"], entries
        assert entries[0]["query"] == "bazar həcmi" and entries[0]["lang"] == "az", entries[0]
        assert entries[1]["query"] == "market size" and entries[1]["lang"] == "en", entries[1]
        assert entries[0]["engines"] == ["bing"] and entries[0]["n_results"] == 1, entries[0]
        assert entries[0]["top_urls"] and entries[0]["round"] == 1 and entries[1]["round"] == 2
        assert entries[0]["ts"], "ts boşdur"
        print("searx_search log append + sid: OK")

        # --lang verilməyəndə dil təyini işləyir
        sys.argv = ["searx_search.py", "Pərakəndə ticarət", "--engines", "bing",
                    "--out", str(outfile), "--delay", "0"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            X.main()
        entries = [json.loads(l) for l in logfile.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert entries[-1]["sid"] == "S3" and entries[-1]["lang"] == "az", entries[-1]
        print("language detection + sid sequence: OK")

        # env ilə yol dəyişir
        envlog = td / "custom" / "log.jsonl"
        os.environ[SL.LOG_ENV] = str(envlog)
        sys.argv = ["searx_search.py", "custom query", "--engines", "bing",
                    "--out", str(outfile), "--delay", "0"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            X.main()
        centries = [json.loads(l) for l in envlog.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert len(centries) == 1 and centries[0]["sid"] == "S1", centries
        os.environ.pop(SL.LOG_ENV, None)
        print("VERIFIED_RESEARCH_SEARCH_LOG override: OK")

        # 'off' yazmır
        offdir = td / "off"
        offdir.mkdir()
        _reset_cwd(offdir)
        os.environ[SL.LOG_ENV] = "off"
        sys.argv = ["searx_search.py", "söndürülmüş", "--engines", "bing",
                    "--out", str(outfile), "--delay", "0"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            X.main()
        assert not (offdir / "research-data" / "search-log.jsonl").exists(), "off halında jurnal yazıldı"
        assert SL.append_search("q", "az", ["bing"], ["https://a"]) is None
        os.environ.pop(SL.LOG_ENV, None)
        print("search log off: OK")
    finally:
        X.query_engine, X.resolve_base, X.resolve_rustxng, X.time.sleep = orig
        os.environ.pop(SL.LOG_ENV, None)

with tempfile.TemporaryDirectory() as td0:
    td = Path(td0)
    _reset_cwd(td)

    # top_urls yalnız ilk 10, bir sətir bir JSON
    urls = ["https://e%d.example/x" % i for i in range(14)]
    sid = SL.append_search(["q1"], "az", ["bing"], urls, n_results=14, round_no=1)
    assert sid == "S1"
    lines = (td / "research-data" / "search-log.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    e = json.loads(lines[0])
    assert len(e["top_urls"]) == 10 and e["n_results"] == 14 and e["sid"] == "S1", e
    print("top_urls first 10 + one json line: OK")

    # Doyma: son 2 raundda yeni domen 0-1
    logp = td / "sat.jsonl"
    for q, rnd, us in [("q1", 1, ["https://a.com/1", "https://x.com/1"]),
                       ("q2", 2, ["https://b.com/1"]),
                       ("q3", 3, ["https://a.com/2"]),
                       ("q3", 4, ["https://b.com/2"])]:
        SL.append_search(q, "az", ["bing"], us, round_no=rnd, path=logp)
    buf = subprocess.run([sys.executable, str(ROOT / "scripts" / "search_log.py"),
                          "summary", "--log", str(logp)], capture_output=True, text=True)
    assert buf.returncode == 0, buf.stderr
    out = buf.stdout
    assert "Raund 1: 2 yeni domen, 1 yeni sorğu" in out, out
    assert "Raund 3: 0 yeni domen, 1 yeni sorğu" in out, out
    assert "Raund 4: 0 yeni domen, 0 yeni sorğu" in out, out
    assert "DOYMA: son 2 raundda yeni domen sayı 0–1" in out, out
    print("summary saturation: OK")

    # Doyma yoxdur: son 2 raunddan birində >1 yeni domen
    logp2 = td / "nosat.jsonl"
    for q, rnd, us in [("q1", 1, ["https://a.com/1"]),
                       ("q2", 2, ["https://b.com/1", "https://c.com/1"]),
                       ("q3", 3, ["https://d.com/1"])]:
        SL.append_search(q, "az", ["bing"], us, round_no=rnd, path=logp2)
    buf2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "search_log.py"),
                           "summary", "--log", str(logp2)], capture_output=True, text=True)
    assert buf2.returncode == 0, buf2.stderr
    assert "DOYMA YOXDUR" in buf2.stdout, buf2.stdout
    # tək raund da doyma deyil
    logp3 = td / "one.jsonl"
    SL.append_search("q1", "az", ["bing"], ["https://a.com/1"], round_no=1, path=logp3)
    buf3 = subprocess.run([sys.executable, str(ROOT / "scripts" / "search_log.py"),
                           "summary", "--log", str(logp3)], capture_output=True, text=True)
    assert "DOYMA YOXDUR" in buf3.stdout, buf3.stdout
    # jurnal yoxdursa aydın xəta
    buf4 = subprocess.run([sys.executable, str(ROOT / "scripts" / "search_log.py"),
                           "summary", "--log", str(td / "yoxdur.jsonl")], capture_output=True, text=True)
    assert buf4.returncode == 1 and "tapılmadı" in buf4.stderr.lower(), (buf4.returncode, buf4.stderr)
    print("summary non-saturation + missing log: OK")

    # search_appendix: say, dillər, motorlar, unikal URL, raund cədvəli, təkrarsız sorğular
    appendix = SL.search_appendix(SL.read_log(logp))
    assert "Axtarış sayı: 4" in appendix, appendix
    assert "Dillər: az" in appendix and "Motorlar: bing" in appendix, appendix
    assert "Unikal URL-lər: 5" in appendix, appendix
    assert "| 1 | 2 | 1 |" in appendix and "| 4 | 0 | 0 |" in appendix, appendix
    assert appendix.count("- q3") == 1, appendix
    src_out, errs = V.render_src("# H\n\n{{search_appendix}}\n", [], None, None, None, log_path=logp)
    assert not errs and "### Axtarış əlavəsi (PRISMA-S)" in src_out and "- q1" in src_out, (errs, src_out)
    bad, errs2 = V.render_src("{{search_appendix}} əlavə\n", [], None, None, None, log_path=logp)
    assert errs2, "token ayrıca sətirdə olmayanda xəta gözlənilirdi"
    print("search_appendix token: OK")

    # dil təyini
    assert SL.detect_language("Pərakəndə ticarət") == "az"
    assert SL.detect_language("рынок") == "ru"
    assert SL.detect_language("market size") == "en"
    assert SL.detect_language("ბაზარი") == "ka"
    print("detect_language: OK")

print("search log tests: OK")

# --- Claude əlavəsi: daxili WebSearch də PostToolUse hook-u ilə jurnala düşür (SearXNG məcburi deyil);
#     iş qovluğu olmayan layihədə heç nə yazılmır.
import subprocess as _sp, tempfile as _tf, json as _js, os as _os
from pathlib import Path as _P
_hook = _P(__file__).resolve().parent.parent / "scripts" / "hook_verify.py"
_env = {k: v for k, v in _os.environ.items() if k != "VERIFIED_RESEARCH_SEARCH_LOG"}
_ws = _P(_tf.mkdtemp()); (_ws / "research-data").mkdir()
_ev = {"tool_name": "WebSearch", "cwd": str(_ws), "tool_input": {"query": "pərakəndə ticarət dövriyyəsi 2025"},
       "tool_response": {"results": [{"url": "https://stat.gov.az/a"}]}}
_r = _sp.run([sys.executable, str(_hook)], input=_js.dumps(_ev), capture_output=True, text=True, env=_env)
assert _r.returncode == 0 and "S1" in _r.stdout, (_r.returncode, _r.stdout, _r.stderr)
_line = _js.loads((_ws / "research-data" / "search-log.jsonl").read_text(encoding="utf-8").splitlines()[0])
assert _line["engines"] == ["websearch"] and _line["lang"] == "az" and _line["top_urls"] == ["https://stat.gov.az/a"], _line
_other = _P(_tf.mkdtemp())
_ev["cwd"] = str(_other)
_r = _sp.run([sys.executable, str(_hook)], input=_js.dumps(_ev), capture_output=True, text=True, env=_env)
assert _r.returncode == 0 and _r.stdout == "" and not any(_other.iterdir()), "iş qovluğu olmayan layihəyə yazılmamalıdır"
print("WebSearch hook jurnalı: OK")
