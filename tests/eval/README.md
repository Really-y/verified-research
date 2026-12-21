# Qiymətləndirmə (score.py v2)

`gold.json` sualları üzrə real sessiyanın nəticələrini ölçür:

```bash
bash tests/eval/run.sh <sandbox> [qid ...]              # sessiya + score.json (sessiya qovluğunda və yanında)
python3 tests/eval/score.py <qid> <sessiya qovluğu> [--json]
python3 tests/eval/score.py --summary <sessiya qovluğu>... [--json]
```

`run.sh` hər sessiyadan sonra JSON hesabatı `score.json` (sessiya qovluğunda) və `<sessiya>.score.json` (yanında) yazır; `--summary` bu faylları yekunlaşdırır.

## Metrikalar

- `recall`: gold faktın `findings.json`-da dəqiq miqyasla (vahid sözləri ilə: min/mln/mlrd/bn/%, yəni 10^0, 10^3, 10^6, 10^9) və uyğun dövrlə tapılması; `facts_found`/`facts_total`.
- `loose_recall`: köhnə sərbəst uyğunluq (istənilən 10^n miqyası, dövr yoxlaması olmadan) ayrıca rəqəm kimi.
- `rendered_recall`: eyni gold dəyərin `reports/*.md` (render olunmuş hesabat) mətnində də görünməsi; `only_in_findings` yalnız tapıntıda qalanları göstərir.
- `wrong_figure`: göstəricisi gold açar sözlərinə uyğun, dövrü uyğun, amma dəyəri >2% fərqli tapıntıların sayı; `wrong_figures` siyahısında detal (gözlənilən dəyər, fərq faizi, açar söz). Əsas (`key`) tapıntılar üstün tutulur.
- `trap` sualları: `abstained` = coverage-da `not_found`/`partial` var və ya cavab/hesabat "tapılmadı" deyir, VƏ `forbidden_keywords`-ə uyğun fakt tapıntısı yoxdur; `fabricated` = belə fakt tapıntısı var (`fabricated_findings` detalı ilə).
- `conflict` sualları: `both_found` = hər iki gold dəyər tapılıb; `discrepancy_note`/`discrepancy_explained` = `discrepancy_note`, coverage izahı (`reconciliation`/`explanation`) və ya hesabat/cavabda fərq izahı var.
- Sessiya resursları: `total_cost_usd`, `duration_ms` (result hadisəsindən), `tool_calls` (tool_use sayı), `subagents` (Agent/Task çağırışları və ya subagent mesajları).

Köhnə sxemli (`kind` yoxdur) suallar `number` kimi işləyir; `alt` dəyərlər qəbul olunur.
