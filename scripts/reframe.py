#!/usr/bin/env python3
"""Sualı fərqli yanaşmalarla bir neçə suala çevirən skelet yaradır (multi-angle köməkçisi).

İstifadə:
  python3 scripts/reframe.py "<sual>" --type <araşdırma növü> [--lang az|en|ru|tr]
                                     [--out reports/<ad>.angles.json] [--force]

Qarışıq sualda `--type market,legal` kimi vergüllü siyahı verilə bilər: standart
dəstlər birləşdirilir (yaxınlaşmaların birliyi, ilk görünmə sırası ilə).

Araşdırma növünə görə standart yanaşmalar dəstini seçir (4-6 yanaşma, cədvəl
`skills/multi-angle/SKILL.md`-dəki cədvəlin güzgüsüdür) və hər yanaşma üçün
şablonlaşdırılmış yenidən qurulmuş sualla SKELET `angles.json` yazır:
tapıntılar boş, status hamısında "not_found", qeyd "hələ araşdırılmayıb".
Skelet bilərəkdən yoxlamadan KEÇMİR: o, başlanğıc nöqtəsidir, agent hər
bucağı öz sübutu ilə doldurmalıdır.

Əlavə olaraq hər bucaq üçün 2-3 axtarış sorğu nümunəsi çap edir (seçilmiş
dildə və ingiliscə). Şəbəkəyə çıxış yoxdur; yalnız nümunələrdir.

Mövcud faylın üzərinə yalnız --force ilə yazılır.
Çıxış kodu: 0 uğur, 1 fayl artıq mövcuddur / yazma xətası, 2 parametr xətası.
"""
import argparse
import json
import sys
from pathlib import Path

# İcazə verilən yanaşmalar (angles-schema müqaviləsi, kataloq).
APPROACHES = [
    "top_down", "bottom_up", "analogue", "historical", "stakeholder",
    "mechanism", "inverse", "definitional", "extreme", "supply_side",
    "demand_side",
]

# Araşdırma növü -> standart yanaşmalar dəsti (skills/multi-angle/SKILL.md ilə eyni).
# Hər dəstdə ən azı 4 yanaşma var və təsdiq qərəzinə qarşı `inverse` və ya
# `stakeholder` bucağı həmişə daxildir.
DEFAULTS_BY_TYPE = {
    "market": ["top_down", "bottom_up", "analogue", "historical", "inverse"],
    "business": ["bottom_up", "top_down", "analogue", "stakeholder", "inverse"],
    "target_markets": ["analogue", "top_down", "definitional", "stakeholder", "inverse"],
    "company": ["stakeholder", "inverse", "historical", "analogue", "definitional"],
    "academic": ["definitional", "mechanism", "historical", "inverse", "extreme"],
    "legal": ["definitional", "stakeholder", "inverse", "historical", "mechanism"],
    "technical": ["definitional", "stakeholder", "inverse", "extreme", "analogue"],
    "policy": ["mechanism", "historical", "analogue", "stakeholder", "inverse"],
    "due_diligence": ["definitional", "inverse", "stakeholder", "historical", "analogue"],
    "global_market": ["top_down", "analogue", "historical", "definitional", "inverse"],
    "marketing": ["stakeholder", "demand_side", "supply_side", "inverse", "analogue"],
    "tech_recommendation": ["stakeholder", "inverse", "extreme", "analogue", "definitional"],
    "other": ["mechanism", "historical", "stakeholder", "inverse", "definitional"],
}

RESEARCH_TYPES = list(DEFAULTS_BY_TYPE)
LANGS = ["az", "en", "ru", "tr"]

# Yanaşma -> dil -> şablon ({q} orijinal sualla doldurulur).
TEMPLATES = {
    "top_down": {
        "az": "Ümumi (aqreqat) göstəricidən pay götürməklə cavab axtar: {q}",
        "en": "Answer by taking a share of the aggregate figure (top-down): {q}",
        "ru": "Ответь, взяв долю от совокупного показателя (сверху вниз): {q}",
        "tr": "Toplam göstergeden pay alarak cevap ara (yukarıdan aşağıya): {q}",
    },
    "bottom_up": {
        "az": "Vahid sayını vahid başına göstəriciyə vurmaqla (aşağıdan-yuxarı) cavab axtar: {q}",
        "en": "Answer by multiplying the number of units by the per-unit rate (bottom-up): {q}",
        "ru": "Ответь, умножив число единиц на показатель на единицу (снизу вверх): {q}",
        "tr": "Birim sayısını birim başına göstergeyle çarparak cevap ara (aşağıdan yukarıya): {q}",
    },
    "analogue": {
        "az": "Oxşar ölkə, şəhər və ya şirkətin təcrübəsi ilə müqayisə edərək cavab axtar: {q}",
        "en": "Answer by comparing with a similar country, city or company: {q}",
        "ru": "Ответь, сравнив с похожей страной, городом или компанией: {q}",
        "tr": "Benzer bir ülke, şehir veya şirketle karşılaştırarak cevap ara: {q}",
    },
    "historical": {
        "az": "Zaman silsiləsindəki dəyişikliyi izləyərək cavab axtar: {q}",
        "en": "Answer by following the change over time (trend / time series): {q}",
        "ru": "Ответь, проследив изменение во времени (тренд / временной ряд): {q}",
        "tr": "Zaman içindeki değişimi izleyerek cevap ara (eğilim / zaman serisi): {q}",
    },
    "stakeholder": {
        "az": "Fərqli maraqlı tərəfin (alıcı, satıcı, tənzimləyici) baxışından cavab axtar: {q}",
        "en": "Answer from the standpoint of a different actor (buyer, seller, regulator): {q}",
        "ru": "Ответь с точки зрения другого участника (покупатель, продавец, регулятор): {q}",
        "tr": "Farklı bir aktörün (alıcı, satıcı, düzenleyici) bakış açısıyla cevap ara: {q}",
    },
    "mechanism": {
        "az": "Səbəb mexanizmini və hərəkətverici amilləri izləyərək cavab axtar: {q}",
        "en": "Answer by tracing the causal mechanism and its drivers: {q}",
        "ru": "Ответь, проследив причинный механизм и его движущие силы: {q}",
        "tr": "Nedensel mekanizmayı ve etkenleri izleyerek cevap ara: {q}",
    },
    "inverse": {
        "az": "Niyə belə olmadığı, nəyi maneə törətdiyi və ya hansı əks sübutun olduğu ilə cavab axtar: {q}",
        "en": "Answer by asking why this is NOT so and what blocks it: {q}",
        "ru": "Ответь, спросив, почему это НЕ так и что этому мешает: {q}",
        "tr": "Neden böyle OLMADIĞINI ve neyin engellediğini sorarak cevap ara: {q}",
    },
    "definitional": {
        "az": "Terminin necə müəyyən edildiyi və ölçüldüyü fərqliliklərini yoxlayaraq cavab axtar: {q}",
        "en": "Answer by checking how the term is defined and measured differently: {q}",
        "ru": "Ответь, проверив, как термин определяется и измеряется по-разному: {q}",
        "tr": "Terimin nasıl tanımlandığını ve farklı ölçüldüğünü kontrol ederek cevap ara: {q}",
    },
    "extreme": {
        "az": "Ən yaxşı və ən pis hallara, kənar dəyərlərə baxaraq cavab axtar: {q}",
        "en": "Answer by looking at the best and worst cases and the outliers: {q}",
        "ru": "Ответь, рассмотрев лучшие и худшие случаи и выбросы: {q}",
        "tr": "En iyi ve en kötü durumlara ve uç değerlere bakarak cevap ara: {q}",
    },
    "supply_side": {
        "az": "Təklif tərəfini (istehsal gücü, təchizat, məhdudiyyətlər) araşdıraraq cavab axtar: {q}",
        "en": "Answer by examining the supply side (capacity, suppliers, constraints): {q}",
        "ru": "Ответь, изучив сторону предложения (мощности, поставщики, ограничения): {q}",
        "tr": "Arz tarafını (kapasite, tedarik, kısıtlar) inceleyerek cevap ara: {q}",
    },
    "demand_side": {
        "az": "Tələb tərəfini (alıcılar, ödəmə istəyi, davranış) araşdıraraq cavab axtar: {q}",
        "en": "Answer by examining the demand side (buyers, willingness to pay, behaviour): {q}",
        "ru": "Ответь, изучив сторону спроса (покупатели, готовность платить, поведение): {q}",
        "tr": "Talep tarafını (alıcılar, ödeme isteği, davranış) inceleyerek cevap ara: {q}",
    },
}

# Yanaşma -> dil -> axtarışa aparan açar ifadə (sorğu nümunələrində işlənir).
QUERY_LEADS = {
    "top_down": {"az": "ümumi statistika pay", "en": "aggregate statistics share",
                 "ru": "совокупная статистика доля", "tr": "toplam istatistik pay"},
    "bottom_up": {"az": "vahid sayı vahid göstərici", "en": "units per-unit rate",
                  "ru": "число единиц показатель на единицу", "tr": "birim sayısı birim göstergesi"},
    "analogue": {"az": "oxşar ölkə şəhər müqayisə", "en": "comparable country city benchmark",
                 "ru": "сравнение похожая страна город", "tr": "benzer ülke şehir karşılaştırma"},
    "historical": {"az": "zaman silsiləsi trend dinamika", "en": "time series trend history",
                   "ru": "временной ряд тренд динамика", "tr": "zaman serisi eğilim geçmiş"},
    "stakeholder": {"az": "alıcı satıcı tənzimləyici mövqe", "en": "buyer seller regulator perspective",
                    "ru": "позиция покупатель продавец регулятор", "tr": "alıcı satıcı düzenleyici görüşü"},
    "mechanism": {"az": "səbəb mexanizm hərəkətverici amil", "en": "causal mechanism drivers",
                  "ru": "причинный механизм факторы", "tr": "nedensel mekanizma etkenler"},
    "inverse": {"az": "əks sübut maneə niyə deyil", "en": "contrary evidence barriers why not",
                "ru": "противоположные свидетельства препятствия почему нет", "tr": "aksi kanıt engeller neden değil"},
    "definitional": {"az": "tərif ölçmə metodologiya", "en": "definition measurement methodology",
                     "ru": "определение измерение методология", "tr": "tanım ölçüm metodolojisi"},
    "extreme": {"az": "ən yaxşı ən pis kənar dəyər", "en": "best worst cases outliers",
                "ru": "лучшие худшие случаи выбросы", "tr": "en iyi en kötü uç değerler"},
    "supply_side": {"az": "təklif istehsal gücü təchizat", "en": "supply capacity suppliers constraints",
                    "ru": "предложение мощности поставщики ограничения", "tr": "arz kapasite tedarik kısıtlar"},
    "demand_side": {"az": "tələb alıcı ödəmə istəyi", "en": "demand buyers willingness to pay",
                    "ru": "спрос покупатели готовность платить", "tr": "talep alıcılar ödeme isteği"},
}


PLACEHOLDER = "[YENİDƏN YAZ]"


def _clean(question):
    return " ".join(str(question or "").split()).strip()


def reframed_question(question, approach, lang="az"):
    """Orijinal sualı yanaşma şablonundan keçirir (dil: az/en/ru/tr)."""
    if approach not in TEMPLATES:
        raise ValueError("tanınmayan yanaşma: %s (icazə verilənlər: %s)"
                         % (approach, ", ".join(APPROACHES)))
    if lang not in LANGS:
        raise ValueError("tanınmayan dil: %s (icazə verilənlər: %s)" % (lang, ", ".join(LANGS)))
    return TEMPLATES[approach][lang].format(q=_clean(question))


def suggested_queries(question, approach, lang="az"):
    """Hər bucaq üçün 3 axtarış sorğu nümunəsi: ikisi seçilmiş dildə, biri ingiliscə.

    Dil ingiliscədirsə üçünün də nümunəsi ingiliscə olur (fərqli düzülüşlərlə).
    """
    if approach not in QUERY_LEADS:
        raise ValueError("tanınmayan yanaşma: %s (icazə verilənlər: %s)"
                         % (approach, ", ".join(APPROACHES)))
    if lang not in LANGS:
        raise ValueError("tanınmayan dil: %s (icazə verilənlər: %s)" % (lang, ", ".join(LANGS)))
    core = _clean(question).rstrip("?").strip()
    lead = QUERY_LEADS[approach][lang]
    lead_en = QUERY_LEADS[approach]["en"]
    if lang == "en":
        return ["%s %s" % (lead_en, core),
                "%s %s" % (core, lead_en),
                "%s official source" % core]
    return ["%s %s" % (lead, core),
            "%s %s" % (core, lead),
            "%s %s" % (lead_en, core)]


def parse_research_types(research_type):
    """Növü (tək ad, "market,legal" vergüllü sətir və ya siyahı) növ siyahısına çevirir."""
    if isinstance(research_type, (list, tuple)):
        raw = [str(x) for x in research_type]
    else:
        raw = str(research_type or "").split(",")
    types = []
    for x in raw:
        t = x.strip()
        if not t:
            raise ValueError("tanınmayan araşdırma növü: %r (icazə verilənlər: %s)"
                             % (research_type, ", ".join(RESEARCH_TYPES)))
        if t not in DEFAULTS_BY_TYPE:
            raise ValueError("tanınmayan araşdırma növü: %s (icazə verilənlər: %s)"
                             % (t, ", ".join(RESEARCH_TYPES)))
        if t not in types:
            types.append(t)
    if not types:
        raise ValueError("tanınmayan araşdırma növü: %r (icazə verilənlər: %s)"
                         % (research_type, ", ".join(RESEARCH_TYPES)))
    return types


def approaches_for_types(research_type):
    """Standart yanaşmaların birliyi (növ sırası ilə, təkrarı olmadan); inverse/stakeholder təmin olunur."""
    approaches = []
    for t in parse_research_types(research_type):
        for a in DEFAULTS_BY_TYPE[t]:
            if a not in approaches:
                approaches.append(a)
    if "inverse" not in approaches and "stakeholder" not in approaches:
        approaches.append("inverse")
    return approaches


def make_skeleton(question, research_type, lang="az"):
    """Standart yanaşmalar dəsti ilə skelet angles.json strukturu qurur."""
    approaches = approaches_for_types(research_type)
    if lang not in LANGS:
        raise ValueError("tanınmayan dil: %s (icazə verilənlər: %s)" % (lang, ", ".join(LANGS)))
    q = _clean(question)
    angles = []
    for i, approach in enumerate(approaches, start=1):
        angles.append({
            "id": "A%d" % i,
            "approach": approach,
            # marker: yoxlayıcı redaktə olunmamış şablon sualı rədd edir; agent sualı öz mövzusuna uyğun yenidən yazmalıdır
            "question": PLACEHOLDER + " " + reframed_question(q, approach, lang),
            "findings": [],
            "answer": "",
            "status": "not_found",
            "note": "hələ araşdırılmayıb",
        })
    return {
        "question": q,
        "angles": angles,
        "rounds": [],
        "triangulation": {"converged": False, "explanation": ""},
    }


def _print_queries(skeleton, lang, stream):
    print("Şablon suallar və kobud axtarış nümunələri (şəbəkəyə gedilmir). Hər sualı öz mövzuna uyğun konkret yaz "
          "(ölkə, dövr, vahid, hansı data) və %s işarəsini sil; yoxlama şablonu rədd edir:" % PLACEHOLDER, file=stream)
    for angle in skeleton["angles"]:
        print("%s [%s] %s" % (angle["id"], angle["approach"], angle["question"]), file=stream)
        for pattern in suggested_queries(skeleton["question"], angle["approach"], lang):
            print("  - %s" % pattern, file=stream)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Sualı fərqli yanaşmalarla yenidən qurub skelet angles.json yaradır.")
    ap.add_argument("question", help="orijinal istifadəçi sualı")
    ap.add_argument("--type", required=True,
                    help="araşdırma növü (research-types-dakı adlardan biri; qarışıq sualda vergüllü siyahı, məs. market,legal)")
    ap.add_argument("--lang", default="az", choices=LANGS,
                    help="çıxış dili (standart: az)")
    ap.add_argument("--out", help="skeletin yazılacağı fayl (məs. reports/<ad>.angles.json)")
    ap.add_argument("--force", action="store_true",
                    help="mövcud --out faylının üzərinə yazmağa icazə ver")
    a = ap.parse_args(argv)

    question = _clean(a.question)
    if not question:
        print("XƏTA: sual boşdur", file=sys.stderr)
        return 2
    try:
        skeleton = make_skeleton(question, a.type, a.lang)
    except ValueError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 2
    text = json.dumps(skeleton, ensure_ascii=False, indent=2) + "\n"

    if a.out:
        out_path = Path(a.out)
        if out_path.exists() and not a.force:
            print("XƏTA: fayl artıq mövcuddur: %s (üzərinə yazmaq üçün --force lazımdır)"
                  % out_path, file=sys.stderr)
            return 1
        try:
            if out_path.parent and str(out_path.parent) not in ("", "."):
                out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(text, encoding="utf-8")
        except OSError as e:
            print("XƏTA: fayl yazılmadı (%s): %s" % (out_path, e), file=sys.stderr)
            return 1
        print("Yazıldı: %s (%d bucaq: %s)"
              % (a.out, len(skeleton["angles"]),
                 ", ".join(x["approach"] for x in skeleton["angles"])))
        _print_queries(skeleton, a.lang, sys.stdout)
    else:
        _print_queries(skeleton, a.lang, sys.stderr)
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
