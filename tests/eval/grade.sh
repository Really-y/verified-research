#!/usr/bin/env bash
# Kor LLM qiymətləndirici: quality.py --grader-prompt ilə yaranan faylı alətsiz modelə verir (PULLU, kiçik: bir sorğu).
# İstifadə: bash tests/eval/grade.sh <grader-prompt.md> [çıxış.json]
# Qiymətləndirici hesabatın hansı sistemdən gəldiyini bilmir; pluginsiz və başqa alətlərin hesabatları eyni promptla balanır.
# Hökmləri insan etiketləri ilə ən azı 10 hesabatda tutuşdurmadan (kalibrləmə) LLM balına güvənməyin.
set -euo pipefail
P="$1"; OUT="${2:-${P%.md}.verdicts.json}"
claude -p --tools "" --output-format json --model "${GRADER_MODEL:-opus}" < "$P" > "$OUT.raw"
python3 - "$OUT.raw" "$OUT" << 'PY'
import json, re, sys
r = json.load(open(sys.argv[1]))["result"]
m = re.search(r"\{.*\}", r, re.S)
v = json.loads(m.group()) if m else {"items": []}
json.dump(v, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
items = v.get("items", [])
print("LLM rubrika: %d/%d PASS" % (sum(i.get("verdict") == "PASS" for i in items), len(items)))
for i in items:
    print("  %s %-24s %s" % ("✔" if i.get("verdict") == "PASS" else "✘", i.get("id"), str(i.get("reason", ""))[:100]))
PY
