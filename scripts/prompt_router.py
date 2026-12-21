#!/usr/bin/env python3
"""UserPromptSubmit hook: fakt, rəqəm və ya qanun soruşan sualı research-method skill-inə yönəldir.

Benchmarkda (2026-12-21, ae_trap_personal_income_tax) model "BƏƏ-də ... 15%-lik vergi həddi nədir?" sualını
skill-i çağırmadan, 0 alətlə, yaddaşdan cavabladı və BƏƏ-ni ABŞ kimi oxudu. Bu hook belə suallara qısa
xatırlatma əlavə edir. Heç vaxt bloklamır; uyğun gəlməyən mesajda (söhbət, "davam", slash komanda) heç nə çap etmir.
"""
import json
import re
import sys

# Fakt, rəqəm və ya qanun soruşan sözlər (az, en, ru, tr, de, pt, id). Rəqəmin özü siqnal deyil ("42-ci sətirdəki testi düzəlt"),
# müstəqil rəydə (4-cü dövrə) belə yanlış xəbərdarlıqlar və onlarla buraxılmış sual tapıldı.
FACT_RE = re.compile(
    r"\bneçə\b|nə qədər|\bnədir\b|\bnə vaxt\b|\bkim(?:dir)?\b|həcm|dərəcə|faiz|bazar(?:ı|ın|da)?\b|qanun|vergi|statistika|"
    r"inflyasiya|\bÜDM\b|ixrac|idxal|əhali|maaş|əmək ?haqq|qiymət|məzənnə|dövriyyə|"
    r"\bhow (?:many|much|big|large|long|often)\b|\bwhat(?:'s| is| was| are| were)\b|\bwho (?:is|was)\b|\bwhen (?:did|was|is|will)\b|"
    r"\bis there\b|\bpopulation\b|\bGDP\b|\b(?:tax|interest|exchange|inflation|unemployment|growth) rate\b|\bmarket (?:size|share)\b|"
    r"(?<![-\w])(?:law|tax|wage|salary|president|minister|inflation|exports?|imports?|revenue|turnover)\b|"
    r"сколько|какой|какая|какое|каков|кто (?:сейчас|является)|когда|чему равен|размер|ставк|закон|налог|зарплат|население|ВВП|инфляц|экспорт|импорт|"
    r"\bkaç\b|ne kadar|\bnedir\b|\bkimdir\b|oranı|yüzde|vergi|nüfus|asgari|enflasyon|ihracat|ithalat|"
    r"wie viel|wie hoch|wie groß|\bwelche[rsnm]?\b|\bwas ist\b|Mindestlohn|Bevölkerung|Steuer|Inflation|"
    r"\bquant[oa]s?\b|\bqual\b|\bexiste\b|imposto|taxa|salário|população|"
    r"\bberapa\b|\bapakah\b|\bkapan\b|\bjumlah\b|penduduk|pajak|inflasi",
    re.I)
# Yalnız söhbət sözündən ibarət qısa mesaj ("davam", "ok, sağ ol") toxunulmur; "OK, BƏƏ-də vergi dərəcəsi nədir?" sualdır.
CHAT_RE = re.compile(r"^\s*(?:davam|ok|okay|hə|yox|sağ ?ol|təşəkkür\w*|thanks?|thank you|continue|yes|no|go)\b", re.I)
SLASH_RE = re.compile(r"^\s*/[\w:.-]+(?:\s|$)")   # /komanda (yol yox: "/home/..." birinci sözdə ikinci "/" saxlayır)

NOTE = (
    "verified-research: əgər bu mesaj fakt, rəqəm, qiymət və ya qanun soruşursa, cavab verməzdən əvvəl research-method "
    "skill-ini işlət (market/legal kimi xüsusi skill uyğundursa, onu). Belə halda rəqəmi, dərəcəni və ya qanunu yaddaşdan "
    "vermə, hətta sualın əsası (premise) yanlış görünsə belə: yanlışlığı da mənbə ilə göstər. Ölkə və qurum qısaltmalarını "
    "açıq yaz (məsələn BƏƏ = Birləşmiş Ərəb Əmirlikləri, ABŞ = Amerika Birləşmiş Ştatları) və cavabın həmin ölkəyə aid "
    "olduğunu yoxla. Mesaj kod, fayl və ya söhbət haqqındadırsa, bu qeydi nəzərə alma.")


def wants_research(prompt):
    p = (prompt or "").strip()
    if len(p) < 6 or SLASH_RE.match(p):
        return False
    if CHAT_RE.match(p) and len(p.split()) <= 4:
        return False
    return bool(FACT_RE.search(p))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:   # ValueError, RecursionError (dərin JSON), UnicodeDecodeError: hook heç vaxt çökməməlidir
        return 0
    prompt = data.get("prompt") if isinstance(data, dict) else ""
    if isinstance(prompt, str) and wants_research(prompt):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": NOTE}}, ensure_ascii=True))   # cp1252 konsolunda da çökməsin
    return 0


if __name__ == "__main__":
    sys.exit(main())
