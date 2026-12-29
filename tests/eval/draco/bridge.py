#!/usr/bin/env python3
"""OpenAI formatlı /v1/chat/completions -> `claude -p` (alətsiz). Xərc iş üzrə sayılır; hədd keçəndə 402.
bridge.py PORT COST_FILE CAP_USD"""
import json, os, subprocess, sys, threading, time
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT, COST, CAP = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])
SEM, LOCK, S = threading.Semaphore(6), threading.Lock(), {"usd": 0.0, "calls": 0, "errors": 0}
DROP = ("CLAUDE_CODE_SYNC_PLUGINS", "CLAUDE_CODE_SYNC_SKILLS", "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD", "CLAUDE_ADDITIONAL_DIRECTORIES")
ENV = {k: v for k, v in os.environ.items() if k not in DROP}
DIR = os.path.dirname(os.path.abspath(COST)) + "/bridge-cwd"; os.makedirs(DIR, exist_ok=True)
def text(c): return c if isinstance(c, str) else "\n".join(p.get("text", "") for p in c or [])
def ask(msgs):
    sysm = "\n\n".join(text(m["content"]) for m in msgs if m["role"] in ("system", "developer")) or "You are a helpful assistant."
    rest = [m for m in msgs if m["role"] not in ("system", "developer")]
    prompt = text(rest[0]["content"]) if len(rest) == 1 else "\n\n".join("%s: %s" % (m["role"].upper(), text(m["content"])) for m in rest)
    if not prompt.strip(): prompt = "Proceed."
    for a in range(3):
        with SEM:
            r = subprocess.run(["claude", "-p", "--output-format", "json", "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
                                "--system-prompt", sysm] + (["--model", os.environ["BRIDGE_MODEL"]] if os.environ.get("BRIDGE_MODEL") else []), input=prompt, capture_output=True, text=True, env=ENV, cwd=DIR, timeout=900)
        try:
            j = json.loads(r.stdout); j = j[-1] if isinstance(j, list) else j
        except ValueError:
            j = {}
        with LOCK:
            S["usd"] += j.get("total_cost_usd") or 0; S["calls"] += 1; S["errors"] += bool(j.get("is_error", True)); json.dump(S, open(COST, "w"))
        if j.get("result") and not j.get("is_error"): return j["result"], j.get("usage") or {}
        time.sleep(3 * (a + 1))
    raise RuntimeError((r.stderr or r.stdout)[-300:])
CACHE = {}
def search(q):
    """SearXNG formatında cavab; axtarış Claude-un WebSearch aləti ilədir (o biri qollarla eyni axtarış)."""
    if q in CACHE: return CACHE[q]
    out = []
    for a in range(2):
        with SEM:
            r = subprocess.run(["claude", "-p", "--output-format", "stream-json", "--verbose", "--tools", "WebSearch", "--allowedTools", "WebSearch", "--setting-sources", "", "--strict-mcp-config",
                                "--no-session-persistence", "--model", "haiku", "--max-turns", "3", "--system-prompt", "Call WebSearch exactly once with the user's text as the query, then reply OK."],
                               input=q, capture_output=True, text=True, env=ENV, cwd=DIR, timeout=300)
        for line in r.stdout.splitlines():
            try: j = json.loads(line)
            except ValueError: continue
            if j.get("type") == "result":
                with LOCK: S["usd"] += j.get("total_cost_usd") or 0; S["searches"] = S.get("searches", 0) + 1; json.dump(S, open(COST, "w"))
            if j.get("type") == "user" and isinstance(j["message"]["content"], list):
                for c in j["message"]["content"]:
                    if c.get("type") != "tool_result": continue
                    s = text(c.get("content")); k = s.find("Links: [")
                    if k >= 0:
                        links, end = json.JSONDecoder().raw_decode(s[k + 7:]); body = s[k + 7 + end:].strip()[:1500]
                        out += [{"url": l["url"], "title": l.get("title", ""), "content": body} for l in links if l.get("url")]
        if out: break
    CACHE[q] = out; return out
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, o):
        b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/search"):
            q = parse_qs(urlparse(self.path).query).get("q", [""])[0]
            return self.out(200, {"query": q, "results": search(q) if S["usd"] < CAP else []})
        self.out(200, {"object": "list", "data": [{"id": "claude", "object": "model"}]})
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if S["usd"] >= CAP: return self.out(402, {"error": {"message": "budget cap reached", "type": "budget"}})
        try: t, u = ask(q["messages"])
        except Exception as e: return self.out(500, {"error": {"message": str(e)[:300]}})
        use = {"prompt_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0), "completion_tokens": u.get("output_tokens") or 0}
        use["total_tokens"] = sum(use.values()); base = {"id": "c", "created": int(time.time()), "model": q.get("model", "claude")}
        if q.get("stream"):
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for ch in ({"index": 0, "delta": {"role": "assistant", "content": t}, "finish_reason": None}, {"index": 0, "delta": {}, "finish_reason": "stop"}):
                self.wfile.write(("data: " + json.dumps(dict(base, object="chat.completion.chunk", choices=[ch])) + "\n\n").encode())
            self.wfile.write(("data: " + json.dumps(dict(base, object="chat.completion.chunk", choices=[], usage=use)) + "\n\ndata: [DONE]\n\n").encode())
        else: self.out(200, dict(base, object="chat.completion", choices=[{"index": 0, "message": {"role": "assistant", "content": t}, "finish_reason": "stop"}], usage=use))
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
