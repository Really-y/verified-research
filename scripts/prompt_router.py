#!/usr/bin/env python3
"""UserPromptSubmit hook: fakt, rəqəm və ya qanun soruşan sualı research-method skill-inə yönəldir.

Benchmarkda (2026-12-21, ae_trap_personal_income_tax) model "BƏƏ-də ... 15%-lik vergi həddi nədir?" sualını
skill-i çağırmadan, 0 alətlə, yaddaşdan cavabladı və BƏƏ-ni ABŞ kimi oxudu. Bu hook belə suallara qısa
xatırlatma əlavə edir. Heç vaxt bloklamır; uyğun gəlməyən mesajda (söhbət, "davam", slash komanda) heç nə çap etmir.
"""
import json
import re
import sys

# rəqəm, faiz, il və ya kəmiyyət/qanun soruşan sözlər (az, en, ru, tr, de, pt, id)
FACT_RE = re.compile(
    r"\d|%|"
    r"\bneçə\b|nə qədər|həcm|ölçü|dərəcə|faiz|bazar|qanun|vergi|statistika|inflyasiya|ÜDM|ixrac|idxal|əhali|"
    r"\bhow (?:many|much|big|large)\b|\bwhat (?:is|was|are|were) the\b|\brate\b|\bmarket\b|\bshare\b|\blaw\b|\btax\b|"
    r"сколько|какой|какова|каков|размер|ставк|закон|налог|"
    r"\bkaç\b|\bne kadar\b|oran|yüzde|vergi|"
    r"wie viele|wie hoch|\bquanto\b|\bqual\b|taxa|\bberapa\b",
    re.I)
CHAT_RE = re.compile(r"^\s*(?:/|davam\b|ok\b|hə\b|yox\b|sağ ol|təşəkkür|thanks?\b|continue\b|yes\b|no\b)", re.I)

NOTE = (
    "verified-research: bu mesaj fakt, rəqəm və ya qanun soruşur. Cavab verməzdən əvvəl research-method skill-ini işlət "
    "(market/legal kimi xüsusi skill uyğundursa, onu). Rəqəmi, dərəcəni və ya qanunu yaddaşdan vermə, hətta sualın əsası "
    "(premise) yanlış görünsə belə: yanlışlığı da mənbə ilə göstər. Ölkə və qurum qısaltmalarını brief-də açıq yaz "
    "(məsələn BƏƏ = Birləşmiş Ərəb Əmirlikləri, ABŞ = Amerika Birləşmiş Ştatları) və cavabın həmin ölkəyə aid olduğunu yoxla.")


def wants_research(prompt):
    p = (prompt or "").strip()
    if len(p) < 12 or CHAT_RE.match(p):
        return False
    return bool(FACT_RE.search(p))


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    prompt = data.get("prompt") if isinstance(data, dict) else ""
    if isinstance(prompt, str) and wants_research(prompt):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": NOTE}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
