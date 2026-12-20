#!/usr/bin/env python3
"""Beyin fırtınası: geniş düşünmək üçün texnika sorğuları (divergent faza köməkçisi).

İstifadə:
  python3 scripts/brainstorm.py "<sual>" --type <araşdırma növü> [--lang az|en|ru]
                                     [--out reports/<ad>.brainstorm.json] [--force]

Sualı sualla yox, texnikalarla genişləndirir: hər texnika üçün 2-4 konkret
sorğu çap edir (sual içində doldurulmuş). Skript özü ideya YARATMIR — ideyaları
agent öz biliyindən texnikalarla yazır, sonra ən dəyərlilərini seçib
`used_in` ilə əhatə / hipotez / yanaşmaya bağlayır. `--out` boş skelet yazır
(`{"question": ..., "ideas": []}`); mövcud faylın üzərinə yalnız `--force` ilə
yazılır. Boş skelet bilərəkdən yoxlamadan KEÇMİR.

Çıxış kodu: 0 uğur, 1 fayl artıq mövcuddur / yazma xətası, 2 parametr xətası.
"""
import argparse
import json
import sys
from pathlib import Path

# İcazə verilən texnikalar (brainstorm-schema müqaviləsi).
TECHNIQUES = [
    "5w1h", "five_whys", "premortem", "inversion", "first_principles",
    "analogy", "stakeholder_map", "assumption_check",
]

# İdeya növləri (brainstorm-schema müqaviləsi); sorğu vərəqi bunları xatırladır.
KINDS = [
    "subquestion", "hypothesis", "angle", "risk", "data_source",
    "stakeholder", "counter", "assumption",
]

RESEARCH_TYPES = [
    "market", "business", "target_markets", "company", "academic", "legal",
    "technical", "policy", "due_diligence", "global_market", "marketing",
    "tech_recommendation", "other",
]
LANGS = ["az", "en", "ru"]

# Texnika -> dil -> sorğular ({q} orijinal sualla doldurulur).
PROMPTS = {
    "5w1h": {
        "az": [
            "Kim: '{q}' sualında əsas aktorlar kimlərdir — kim qərar verir, kim ödəyir, kim təsirlənir?",
            "Nə və harada: hansı məhsul/coğrafiya/dövr əhatə olunur? Sərhədlər harada qırılır?",
            "Nə vaxt və niyə: dəyişiklik hansı anda baş verdi, ona səbəb nə idi?",
            "Necə: bu nəticə hansı proseslə ölçülür və ya yaradılır?",
        ],
        "en": [
            "Who: who are the main actors in '{q}' — who decides, who pays, who is affected?",
            "What and where: which product/country/period is covered? Where do the boundaries break?",
            "When and why: at what moment did the change happen, and what caused it?",
            "How: by what process is this result measured or produced?",
        ],
        "ru": [
            "Кто: кто главные действующие лица в вопросе «{q}» — кто решает, кто платит, кого затрагивает?",
            "Что и где: какой продукт/страна/период охватывается? Где границы ломаются?",
            "Когда и почему: в какой момент произошло изменение и что его вызвало?",
            "Как: каким процессом этот результат измеряется или создаётся?",
        ],
    },
    "five_whys": {
        "az": [
            "Niyə ({q}) belədir? Birinci 'niyə'-yə cavab ver, sonra həmin cavaba yenidən 'niyə?' soruş.",
            "Zəncirdə hər halqa hansı yoxlanıla bilən sübuta söykənir? Hansı halqa fərziyyədir, sübut deyil?",
            "Beşinci 'niyə'-də hansı kök səbəb qalır və onu müdaxilə ilə harada qırmaq olar?",
        ],
        "en": [
            "Why ({q}) is it so? Answer the first 'why', then ask 'why?' again about that answer.",
            "Which link in the chain rests on checkable evidence? Which link is an assumption, not evidence?",
            "What root cause remains at the fifth 'why', and where can it be broken by intervention?",
        ],
        "ru": [
            "Почему (вопрос «{q}») так? Ответь на первое «почему», затем снова спроси «почему?» об этом ответе.",
            "Какое звено цепочки опирается на проверяемое свидетельство? Какое звено — допущение, а не свидетельство?",
            "Какая корневая причина остаётся на пятом «почему» и где её можно прервать вмешательством?",
        ],
    },
    "premortem": {
        "az": [
            "Tutaq ki, bu araşdırmanın nəticəsi 1 il sonra səhv çıxdı — ən ehtimal olunan səbəb nədir?",
            "'{q}' üçün ən azı üç uğursuzluq ssenarisi yaz: hansı fərziyyə çökdü, hansı data bizi çaşdırdı, kimin reaksiyası gözlənilməz oldu?",
            "Uğursuzluqdan geriyə bax: ilk xəbərdarlıq işarəsi nə idi və onu indi necə axtara bilərik?",
        ],
        "en": [
            "Assume this study's conclusion turned out wrong in a year — what is the most likely reason?",
            "Write at least three failure scenarios for '{q}': which assumption collapsed, which data misled us, whose reaction surprised us?",
            "Look back from the failure: what was the earliest warning sign, and how can we look for it now?",
        ],
        "ru": [
            "Предположим, вывод этого исследования через год оказался неверным — какова наиболее вероятная причина?",
            "Напиши не менее трёх сценариев провала для вопроса «{q}»: какое допущение рухнуло, какие данные ввели нас в заблуждение, чья реакция оказалась неожиданной?",
            "Посмотри назад от провала: какой был самый ранний тревожный признак и как его искать сейчас?",
        ],
    },
    "inversion": {
        "az": [
            "Əksi doğrudursa nə olar: '{q}' sualının əks cavabı (yoxdur / azdır / əksinədir) hansı sübutla dəstəklənərdi?",
            "Bu nəticəni bilərəkdən necə səhv edərdik? Hansı addım nəticəni tərsinə çevirərdi?",
            "Nəyin olmaması (olmayan rəqib, olmayan data, olmayan dəyişiklik) əslində cavab ola bilər?",
        ],
        "en": [
            "What if the opposite is true: what evidence would support the opposite answer to '{q}' (none / less / the reverse)?",
            "How would we deliberately get this result wrong? Which step would flip the conclusion?",
            "What absence (no competitor, no data, no change) could itself be the answer?",
        ],
        "ru": [
            "Что, если верно обратное: какое свидетельство подтвердило бы противоположный ответ на «{q}» (нет / меньше / наоборот)?",
            "Как бы мы намеренно получили этот результат неверно? Какой шаг перевернул бы вывод?",
            "Какое отсутствие (нет конкурента, нет данных, нет изменения) само по себе может быть ответом?",
        ],
    },
    "first_principles": {
        "az": [
            "Bu rəqəm hansı əsas komponentlərin hasilidir? '{q}'-ni tərifə ayır: hər komponenti ayrıca necə ölçmək olar?",
            "Hansı hissə ölçülmüş faktdır, hansı fərziyyədir, hansı sadəcə standart sabitdir (12 ay, 100%)?",
            "Komponentləri sıfırdan toplasan, ümumi rəqəm yenə eyni çıxarmı? Harada uyğunsuzluq yaranır?",
        ],
        "en": [
            "What base components multiply into this figure? Break '{q}' down to its definition: how can each component be measured separately?",
            "Which part is a measured fact, which is an assumption, and which is just a standard constant (12 months, 100%)?",
            "If you rebuild the total from components, do you get the same figure? Where does the mismatch appear?",
        ],
        "ru": [
            "Из каких базовых компонент складывается эта цифра? Разложи «{q}» до определения: как измерить каждую компоненту отдельно?",
            "Какая часть — измеренный факт, какая — допущение, а какая — просто стандартная константа (12 месяцев, 100%)?",
            "Если собрать итог заново из компонент, получится ли та же цифра? Где появляется расхождение?",
        ],
    },
    "analogy": {
        "az": [
            "Oxşar sual başqa ölkədə/şəhərdə/şirkətdə necə cavablandı? '{q}' üçün ən yaxın analoq hansıdır və fərqi nədir?",
            "Analogiyanın bu kontekstdə işləməməsinin ən güclü səbəbi nədir (gəlir, tənzimləmə, miqyas)?",
            "Analoq rəqəmi köçürmək əvəzinə hansı düzəlişlə (pay, indeks, dövriyyə) istifadə etmək olar?",
        ],
        "en": [
            "How was a similar question answered in another country/city/company? What is the closest analogy for '{q}', and what differs?",
            "What is the strongest reason the analogy would NOT work here (income, regulation, scale)?",
            "Instead of copying the analogue figure, with what adjustment (share, index, turnover) can it be used?",
        ],
        "ru": [
            "Как на похожий вопрос отвечали в другой стране/городе/компании? Какая ближайшая аналогия у вопроса «{q}» и в чём разница?",
            "Какова самая сильная причина, почему аналогия тут не сработает (доход, регулирование, масштаб)?",
            "Вместо копирования цифры аналога с какой поправкой (доля, индекс, оборот) её можно использовать?",
        ],
    },
    "stakeholder_map": {
        "az": [
            "'{q}' kimə necə təsir edir: qazanan, itirən, qərar verən və veto edə bilənləri siyahıla.",
            "Hər tərəf hansı rəqəmi görmək istəyir, hansını gizlətmək istəyər? Maraq harada toqquşur?",
            "Səsi az çıxan tərəf (istifadəçi, işçi, kiçik operator) bu suala necə cavab verərdi?",
        ],
        "en": [
            "Who does '{q}' affect and how: list winners, losers, decision-makers and veto holders.",
            "Which figure does each side want to show, and which would it hide? Where do interests collide?",
            "How would a quieter side (user, employee, small operator) answer this question?",
        ],
        "ru": [
            "Кого и как затрагивает вопрос «{q}»: перечисли выигравших, проигравших, принимающих решения и тех, кто может наложить вето.",
            "Какую цифру каждая сторона хочет показать, а какую скрыть? Где сталкиваются интересы?",
            "Как на этот вопрос ответила бы сторона с тихим голосом (пользователь, сотрудник, мелкий оператор)?",
        ],
    },
    "assumption_check": {
        "az": [
            "'{q}' cavabı hansı gizli fərziyyələrə söykənir? Hər fərziyyə üçün 'yanlış olsaydı nə dəyişərdi' yaz.",
            "Sualın özündə hansı fərziyyə var (məs. 'bazar böyüyür', 'şirkət etibarlıdır')? Onu ayrıca sual et.",
            "Ən zəif fərziyyəni hansı tək data (reyestr, rəsmi statistika, müqayisə) təsdiqləyər və ya təkzib edərdi?",
        ],
        "en": [
            "On which hidden assumptions does the answer to '{q}' rest? For each, write what would change if it were wrong.",
            "What assumption is built into the question itself (e.g. 'the market is growing', 'the company is reliable')? Question it separately.",
            "Which single dataset (registry, official statistics, comparison) would confirm or refute the weakest assumption?",
        ],
        "ru": [
            "На каких скрытых допущениях держится ответ на «{q}»? Для каждого запиши, что изменилось бы, будь оно неверным.",
            "Какое допущение заложено в сам вопрос (например, «рынок растёт», «компания надёжна»)? Поставь его под вопрос отдельно.",
            "Какой единственный набор данных (реестр, официальная статистика, сравнение) подтвердил бы или опроверг бы самое слабое допущение?",
        ],
    },
}

# Texnika adları (sorğu vərəqində başlıq üçün, dildən asılı).
TECHNIQUE_TITLES = {
    "az": {
        "5w1h": "5W1H (kim, nə, harada, nə vaxt, niyə, necə)",
        "five_whys": "Beş niyə (five whys)",
        "premortem": "Premortem (uğursuzluqdan geriyə baxış)",
        "inversion": "İnversiya (əksi yoxla)",
        "first_principles": "Birinci prinsiplər",
        "analogy": "Analogiya",
        "stakeholder_map": "Maraqlı tərəflər xəritəsi",
        "assumption_check": "Fərziyyə yoxlaması",
    },
    "en": {
        "5w1h": "5W1H (who, what, where, when, why, how)",
        "five_whys": "Five whys",
        "premortem": "Premortem (look back from failure)",
        "inversion": "Inversion (check the opposite)",
        "first_principles": "First principles",
        "analogy": "Analogy",
        "stakeholder_map": "Stakeholder map",
        "assumption_check": "Assumption check",
    },
    "ru": {
        "5w1h": "5W1H (кто, что, где, когда, почему, как)",
        "five_whys": "Пять почему (five whys)",
        "premortem": "Premortem (взгляд назад из провала)",
        "inversion": "Инверсия (проверь обратное)",
        "first_principles": "Первые принципы",
        "analogy": "Аналогия",
        "stakeholder_map": "Карта заинтересованных сторон",
        "assumption_check": "Проверка допущений",
    },
}

SHEET_INTRO = {
    "az": ("Əvvəlcə geniş düşün, sonra daralt: ən azı 15 ideya yaz (alt suallar, hipotezlər, "
           "yanaşmalar, risklər, data mənbələri, tərəflər, əks fikirlər, fərziyyələr), "
           "ən dəyərlilərini seç və `used_in` ilə əhatə/hipotez/yanaşmaya bağla. "
           "Hər ideya ən azı 5 hərfli sözdən ibarət olsun və ideyalar bir-birindən həqiqətən fərqlənsin "
           "(eyni cümlənin durğu/rəqəm/registr variantları yeni ideya deyil); atılan hər ideyanın `why`-si "
           "ən azı 4 söz olsun; seçilmişlər ümuminin ən çox 60%-i ola bilər (ən azı 5 seç). "
           "Skript ideya yazmır — ideyaları öz biliyindən texnikalarla sən yazırsan."),
    "en": ("Think broadly first, then narrow: write at least 15 ideas (sub-questions, hypotheses, "
           "angles, risks, data sources, stakeholders, counters, assumptions), select the most "
           "valuable and link each to coverage/hypothesis/angle via `used_in`. "
           "Each idea needs at least 5 letter-words and ideas must genuinely differ "
           "(punctuation/number/case variants of one sentence are not new ideas); "
           "every dropped idea needs a `why` of at least 4 words; selected ideas must be "
           "at most 60% of the total (at least 5 selected). "
           "The script writes no ideas — you write them from your own knowledge using the techniques."),
    "ru": ("Сначала думай широко, затем сужай: запиши не менее 15 идей (подвопросы, гипотезы, "
           "подходы, риски, источники данных, стороны, контраргументы, допущения), выбери самые "
           "ценные и свяжи каждую с охватом/гипотезой/подходом через `used_in`. "
           "Каждая идея — не менее 5 буквенных слов, и идеи должны реально отличаться "
           "(варианты одного предложения по пунктуации/цифрам/регистру — не новые идеи); "
           "у каждой отброшенной идеи `why` — не менее 4 слов; выбранных может быть не более 60% "
           "(выбрать не менее 5). "
           "Скрипт идей не пишет — идеи из собственных знаний пишешь ты, используя техники."),
}


def _clean(question):
    return " ".join(str(question or "").split()).strip()


def _check(question, research_type, lang):
    if research_type not in RESEARCH_TYPES:
        raise ValueError("tanınmayan araşdırma növü: %s (icazə verilənlər: %s)"
                         % (research_type, ", ".join(RESEARCH_TYPES)))
    if lang not in LANGS:
        raise ValueError("tanınmayan dil: %s (icazə verilənlər: %s)" % (lang, ", ".join(LANGS)))
    q = _clean(question)
    if not q:
        raise ValueError("sual boşdur")
    return q


def prompts_for(technique, question, lang="az"):
    """Bir texnika üçün sualla doldurulmuş sorğular (2-4 ədəd)."""
    if technique not in TECHNIQUES:
        raise ValueError("tanınmayan texnika: %s (icazə verilənlər: %s)"
                         % (technique, ", ".join(TECHNIQUES)))
    if lang not in LANGS:
        raise ValueError("tanınmayan dil: %s (icazə verilənlər: %s)" % (lang, ", ".join(LANGS)))
    q = _clean(question)
    if not q:
        raise ValueError("sual boşdur")
    return [p.format(q=q) for p in PROMPTS[technique][lang]]


def prompt_sheet(question, research_type, lang="az"):
    """Bütün texnikalar üçün doldurulmuş sorğu vərəqi (mətn)."""
    q = _check(question, research_type, lang)
    lines = []
    if lang == "az":
        lines.append("Beyin fırtınası — sual: %s (növ: %s, dil: %s)" % (q, research_type, lang))
    elif lang == "en":
        lines.append("Brainstorm — question: %s (type: %s, lang: %s)" % (q, research_type, lang))
    else:
        lines.append("Мозговой штурм — вопрос: %s (тип: %s, язык: %s)" % (q, research_type, lang))
    lines.append(SHEET_INTRO[lang])
    lines.append("İdeya növləri (kind): %s" % ", ".join(KINDS) if lang == "az"
                 else "Idea kinds: %s" % ", ".join(KINDS) if lang == "en"
                 else "Виды идей (kind): %s" % ", ".join(KINDS))
    for technique in TECHNIQUES:
        title = TECHNIQUE_TITLES[lang][technique]
        lines.append("")
        lines.append("## %s [%s]" % (title, technique))
        for prompt in prompts_for(technique, q, lang):
            lines.append("- %s" % prompt)
    return "\n".join(lines) + "\n"


def make_skeleton(question, research_type, lang="az"):
    """Boş skelet brainstorm.json strukturu qurur (ideyasız: agent doldurur)."""
    q = _check(question, research_type, lang)
    return {"question": q, "ideas": []}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Beyin fırtınası sorğu vərəqi çap edir və boş skelet brainstorm.json yaradır.")
    ap.add_argument("question", help="orijinal istifadəçi sualı")
    ap.add_argument("--type", required=True, choices=RESEARCH_TYPES,
                    help="araşdırma növü (research-types-dakı adlardan biri)")
    ap.add_argument("--lang", default="az", choices=LANGS,
                    help="çıxış dili (standart: az)")
    ap.add_argument("--out", help="skeletin yazılacağı fayl (məs. reports/<ad>.brainstorm.json)")
    ap.add_argument("--force", action="store_true",
                    help="mövcud --out faylının üzərinə yazmağa icazə ver")
    a = ap.parse_args(argv)

    try:
        sheet = prompt_sheet(a.question, a.type, a.lang)
    except ValueError as e:
        print("XƏTA: %s" % e, file=sys.stderr)
        return 2

    if a.out:
        out_path = Path(a.out)
        if out_path.exists() and not a.force:
            print("XƏTA: fayl artıq mövcuddur: %s (üzərinə yazmaq üçün --force lazımdır)"
                  % out_path, file=sys.stderr)
            return 1
        skeleton = make_skeleton(a.question, a.type, a.lang)
        text = json.dumps(skeleton, ensure_ascii=False, indent=2) + "\n"
        try:
            if out_path.parent and str(out_path.parent) not in ("", "."):
                out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(text, encoding="utf-8")
        except OSError as e:
            print("XƏTA: fayl yazılmadı (%s): %s" % (out_path, e), file=sys.stderr)
            return 1
        print("Yazıldı: %s (boş skelet: ideas: [])" % a.out)
    sys.stdout.write(sheet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
