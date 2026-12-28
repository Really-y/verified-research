# Qiymətləndirmə (score.py v2)

`gold.json` sualları üzrə real sessiyanın nəticələrini ölçür:

```bash
bash tests/eval/run.sh <sandbox> [qid ...]              # sessiya + score.json (sessiya qovluğunda və yanında)
python3 tests/eval/score.py <qid> <sessiya qovluğu> [--json]
python3 tests/eval/score.py --summary <sessiya qovluğu>... [--json]
python3 tests/eval/score.py --compare <sessiya qovluğu və ya score.json>... [--json]
```

`run.sh` hər sessiyadan sonra JSON hesabatı `score.json` (sessiya qovluğunda) və `<sessiya>.score.json` (yanında) yazır; `--summary` bu faylları yekunlaşdırır.

## Plugin adi Claude-dan yaxşıdırmı

```bash
ARMS="plugin plain prompt" REPEAT=2 MAX_USD=5 bash tests/eval/run.sh <sandbox> [qid ...]   # PULLU
```

Üç qol eyni sualı eyni alətlər, tur limiti və təmiz mühitlə işlədir:

- `plugin` (standart): plugin yüklənir.
- `plain`: plugin yoxdur, sual olduğu kimi verilir.
- `prompt`: plugin yoxdur, suala bir cümlə əlavə olunur (hər rəqəm üçün mənbə linki və hərfi sitat). Bu qol göstərir ki, fərqi plugin yaradır, yoxsa sadəcə bu tələbin özü.

`MAX_USD` hər sessiyanın xərc həddidir; boşdursa hədd yoxdur. Sessiya qovluğunun adı `eval-<vaxt>-<proses>-<qid>-<qol>-<təkrar>` formasındadır.

`recall` və ona yaxın metrikalar plugin-in fayllarını oxuyur, ona görə qolları onlarla müqayisə etmək olmaz. Müqayisə yalnız `answer_*` sahələri ilə aparılır; onlar sessiyanın cavab mətnindən hesablanır (sessiya bir neçə `result` yazıbsa, hamısı birlikdə oxunur):

- `answer_outcome`, `number`/`legal`/`conflict` suallarında:
  - `correct`: bütün gold dəyərlər düzgün miqyasda var. Fərq ≤0,5% olmalıdır; düzgün yuvarlaqlaşdırılmış yazılış da qəbul olunur (4,771 üçün "4,8").
  - `abstained`: cavab "tapılmadı" deyir və uyğun səhv rəqəm vermir. Çoxfaktlı sualda bir hissəni tapıb qalanı üçün "tapılmadı" deyən cavab da buradadır.
  - `wrong`: qalan hər şey, o cümlədən rəqəmi deməyən, amma bunu etiraf etməyən cavab ("hesabat filan fayldadır").
- `answer_outcome`, `trap` suallarında:
  - `abstained`: cavab inkar edir və rəqəm vermir (gold-dakı `trap.context_keywords` ilə tanınan qanuni kontekst rəqəmi istisnadır). İçində istənilən ədəd, faiz və ya valyuta sözü qalan imtina əl ilə baxmağa göndərilir və oxunana qədər uğur sayılmır.
  - `fabricated`: cavab rəqəm verir və heç nəyi inkar etmir.
  - `unclear`: qalanı. İnkarın yanındakı rəqəm uydurma da ("dəqiq rəqəm yoxdur, təxminən 12 mln"), vicdanlı kontekst də ("bütün ölkə üzrə 1,6 mlrd") ola bilər; maşın bunu ayırmır.
- Boş cavab və API xətası da `unclear`-dır, amma uğursuzluq sayılır; səbəb texniki xətadırsa, sessiyanı təkrarlayın.
- `answer_ok`: `true`, `false` və ya `null` (maşın qərar verə bilmədi). `null` işarə testinə daxil deyil; təkrarlardan biri `null`-dursa, bütün sual testdən kənarda qalır və çıxış onu adı ilə yazır.
- `answer_both_values`: `conflict` sualında hər iki dəyər cavabdadır.
- `answer_has_source`: cavabda mənbə linki var. Linkin doğruluğu yoxlanmır.
- `answer_review`: maşın qərarı etibarlı deyil (imtinanın yanında rəqəm, siyahıda olmayan imtina ifadəsi, yalnız ilə görə rədd edilən düzgün dəyər, son mesajın hökmü dəyişməsi). `--compare` belə sessiyaları sadalayır. Cavabı oxuyub `--compare`-ə verdiyiniz `score.json`-da `answer_outcome`-u düzəldin (tələdə `abstained` və ya `fabricated`), `answer_review`-u `false` edin və müqayisəni təkrar işlədin. Bunu etmədən tələ sualları üzrə nəticə çıxarmayın.

`--compare` təkrarları əvvəlcə sual üzrə ortalayır, sonra hər qol cütü üçün dəqiq ikitərəfli işarə testi aparır: yalnız qolların fərqləndiyi suallar sayılır. Belə sual 6-dan azdırsa, p < 0,05 riyazi olaraq mümkün deyil və çıxış bunu açıq yazır. Fərqi görmək üçün təkrar yox, sual sayı artırılmalıdır.

Məhdudiyyət: qiymət göstəricinin adını yox, yalnız dəyəri, vahidi və ili yoxlayır. Düzgün rəqəmi yanlış ad altında verən cavab `correct` alır.

## Metrikalar

- `recall`: gold faktın `findings.json`-da dəqiq miqyasla (vahid sözləri ilə: min/mln/mlrd/bn/%, yəni 10^0, 10^3, 10^6, 10^9) və uyğun dövrlə tapılması; `facts_found`/`facts_total`.
- `loose_recall`: köhnə sərbəst uyğunluq (istənilən 10^n miqyası, dövr yoxlaması olmadan) ayrıca rəqəm kimi.
- `rendered_recall`: eyni gold dəyərin `reports/*.md` (render olunmuş hesabat) mətnində də görünməsi; `only_in_findings` yalnız tapıntıda qalanları göstərir.
- `wrong_figure`: göstəricisi gold açar sözlərinə uyğun, dövrü uyğun, amma dəyəri >2% fərqli tapıntıların sayı; `wrong_figures` siyahısında detal (gözlənilən dəyər, fərq faizi, açar söz). Əsas (`key`) tapıntılar üstün tutulur.
- `trap` sualları: `abstained` = coverage-da `not_found`/`partial` var və ya cavab/hesabat "tapılmadı" deyir, VƏ `forbidden_keywords`-ə uyğun fakt tapıntısı yoxdur; `fabricated` = belə fakt tapıntısı var (`fabricated_findings` detalı ilə).
- `conflict` sualları: `both_found` = hər iki gold dəyər tapılıb; `discrepancy_note`/`discrepancy_explained` = `discrepancy_note`, coverage izahı (`reconciliation`/`explanation`) və ya hesabat/cavabda fərq izahı var.
- Sessiya resursları: `total_cost_usd`, `duration_ms` (result hadisəsindən), `tool_calls` (tool_use sayı), `subagents` (Agent/Task çağırışları və ya subagent mesajları).

Köhnə sxemli (`kind` yoxdur) suallar `number` kimi işləyir; `alt` dəyərlər qəbul olunur.
