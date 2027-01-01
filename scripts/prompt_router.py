#!/usr/bin/env python3
"""UserPromptSubmit hook: fakt, rəqəm və ya qanun soruşan sualı research skill-inə yönəldir.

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
# İnsanlar tələsik və diakritikasız yazır ("elyazisi pis olanlarin iqsu yuksekdirmi"): real sessiyanın 20 sualından 16-sı buraxılırdı.
# Bu siqnallar zəifdir (sual şəkilçisi, köməkçi feil, "araşdır"), ona görə kod/repo mesajında sayılmır.
FOLD = str.maketrans("əıöüşçğâîûİ", "eiouscgaiui")
WEAK_RE = re.compile(
    r"\barasdir|\btedqiq|\bmuqayise|\bnece ?(?:dir|deyis|faiz)|\bne ?qeder|\bqiymet|\bderece|\behali|\bstatistik|\bhansi\w*|\bniye\b|"
    r"\w{3,} ?(?:mi|mu)(?:dir|dur)?\b(?:\s*\?|\s*$)|\b(?:dusunurem\w*|mence|menim fikrimce)\b|"
    r"\bhaqqinda\b.*\b(?:melumat|de|danis|yaz)\w*|\btell me about\b|^\s*(?:is|are|does|do|can|did|was|were)\s+\w+\s+\w+|"
    r"\bresearch\b|\bstud(?:y|ies)\b|\bevidence\b|\bcompare\b|\binvestigate\b|\bstatistic|"
    r"(?:^|[.!?,]\s*)(?:does|do|did|is|are|was|were|can|has|have|why|which|how)\b[^?]*\?|"
    r"исследу|сравни|безработиц|правда ли|почему|\w\s+ли\s+\w|"
    r"\bnece\s+(?:\w+\s+){0,4}\w+(?:maq|mek|im|ag|ek|ir|ur)\b|\bne\s+ed(?:im|ek)\b|\bhow (?:to|do i|can i)\b|\bnasil\b|\bwie kann\b|как (?:снизить|уменьшить|увеличить|избавиться|повысить|вылечить)|"
    r"\barastir|\bkarsilastir|\bneden\b|\bhangi")
FACT_FOLDED_RE = re.compile(FACT_RE.pattern.translate(FOLD), re.I)   # eyni lüğət, diakritikasız yazı üçün
CODE_RE = re.compile(
    r"\b(?:searx\w*|tests?i?|testler\w*|commit\w*|push\w*|pull|merge\w*|branch\w*|repo\w*|kod\w*|code|skript\w*|script\w*|funksiya\w*|functions?|"
    r"variable|deploy\w*|readme|fayl\w*|files?|bugs?|hook\w*|plugin\w*|skill\w*|prompt\w*|sessiya\w*|main\w{0,3}|server\w*|docker|refactor|lint|build)\b|"
    r"\w\.(?:py|js|ts|tsx|md|json|sh|rs|go|css|html)\b")
# Yalnız söhbət sözündən ibarət qısa mesaj ("davam", "ok, sağ ol") toxunulmur; "OK, BƏƏ-də vergi dərəcəsi nədir?" sualdır.
CHAT_RE = re.compile(r"^\s*(?:davam|ok|okay|hə|yox|sağ ?ol|təşəkkür\w*|thanks?|thank you|continue|yes|no|go)\b", re.I)
SLASH_RE = re.compile(r"^\s*/[\w:.-]+(?:\s|$)")   # /komanda (yol yox: "/home/..." birinci sözdə ikinci "/" saxlayır)

NOTE = (
    "deepsearch-harness: əgər bu mesaj fakt, rəqəm, qiymət və ya qanun soruşursa, cavab verməzdən əvvəl deepsearch-harness:research "
    "skill-ini işlət (audit səviyyəsi açıq istənilibsə, research-method). Belə halda rəqəmi, dərəcəni və ya qanunu yaddaşdan "
    "vermə, hətta sualın əsası (premise) yanlış görünsə belə: yanlışlığı da mənbə ilə göstər. Ölkə və qurum qısaltmalarını "
    "açıq yaz (məsələn BƏƏ = Birləşmiş Ərəb Əmirlikləri, ABŞ = Amerika Birləşmiş Ştatları) və cavabın həmin ölkəyə aid "
    "olduğunu yoxla. Sual \"necə edim\" tiplidirsə, sualda adı çəkilən üsulla məhdudlaşma: istənilən nəticəyə aparan başqa növ yolları da "
    "(altda yatan səbəb, dərman, qida əlavəsi, cihaz, mütəxəssis, alət, heç nə etməmək) ayrıca axtar, işləməyəni də səbəbi ilə göstər. Mesaj kod, fayl və ya söhbət haqqındadırsa, bu qeydi nəzərə alma.")


def wants_research(prompt):
    p = (prompt or "").strip()
    if len(p) < 6 or SLASH_RE.match(p):
        return False
    if CHAT_RE.match(p) and len(p.split()) <= 4:
        return False
    if FACT_RE.search(p):
        return True
    f = p.translate(FOLD).lower().replace("\u0307", "")
    return bool(WEAK_RE.search(f) or FACT_FOLDED_RE.search(f)) and not CODE_RE.search(f)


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
