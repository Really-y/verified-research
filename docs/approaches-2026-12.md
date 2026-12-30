# Başqa dərin araşdırma alətlərinin yanaşmaları (dekabr 2026)

Məqsəd: daha çox aid məlumat toplamaq, onu düzgün sintez etmək, fərqli bucaqlardan düzgün fikir yürütmək. Alətlərin faylları oxunub, işlədilməyib. "Fayda" sütunu dərc olunmuş ölçmədir; bizim plugin-də ayrıca ölçülməyib.

| Yanaşma | Kimdə var | Dərc olunmuş ölçmə | Bizdə (0.17.0) |
|---|---|---|---|
| Obyekt × sahə cədvəli, boş xana keçmir | weizhena (`validate_json.py`) | yoxdur | `plan.json` + `evidence.py gate` |
| Hər bənd üçün əsas, ilkin və əks axtarış | hyperresearch (`2-width-sweep`) | yoxdur | `collector` qaydası |
| Açılmamış mənbələri geri qaytarmaq | hyperresearch | yoxdur | `collector` cavabı, ikinci dalğa |
| Daha çox toplama dövrəsi | GPT Researcher | 3→5→10 dövrə: keyfiyyət 51,2→52,4→53,1, xərc 6,10→8,16→12,54 USD ([FS-Researcher](https://arxiv.org/abs/2602.01566)) | bir əlavə dalğa: sonrakılar az verir |
| Toplama və yazını ayırmaq, bölmə-bölmə yazmaq | STORM, GPT Researcher | bir agentdə birləşdirmək −10,4; birdəfəlik yazmaq −5,1 (eyni mənbə) | `sintez.json`, sonra bölmələr |
| Ziddiyyətin növünü əvvəl adlandırmaq | hyperresearch, 199-bio şablonu | düzgün davranış +9 bənd, qısa cavablarda ([CONFLICTS](https://arxiv.org/abs/2506.08500)) | `sintez.json`: `conflict` |
| Əvvəl fərqli istiqamətlər, sonra paralel fikir | STORM (persona) | müxtəliflik artır ([Anchorless](https://arxiv.org/abs/2605.30150)); koordinasiyasız paralel agentlər isə 12–21% az müxtəlifdir ([ACL 2026](https://aclanthology.org/2026.findings-acl.1894.pdf)) | `questioner`: ayrı baxışlar |
| Rəqib izahı sınayıb rədd etmək | hyperresearch: yalnız "nə yıxardı" axtarışı | yoxdur | `rival` bəndi və `result` |

**Pullu alətlərdən götürülən yanaşmalar (0.21.0, alətlərin özü qoşulmayıb, API açarı lazım deyil).** Mənbə: [top-mcps](https://top-mcps.com/guides/best-mcps-for-research), [NewsCatcher](https://www.newscatcherapi.com/blog-posts/best-deep-research-tools). İkincisi öz məhsulunu satır; hər ikisinin iddiası müstəqil ölçmə deyil.

| Kimdə | Yanaşma | Bizdə |
|---|---|---|
| Exa | açar sözlə yox, axtarılan səhifənin təsviri ilə sorğu | `collector`: ideal səhifənin təsviri |
| NewsCatcher | əvvəl çox tap, sonra təkrarı at və yoxla | paralel ifadələr, surətlər bir mənbə sayılır |
| NewsCatcher yazısı | ilk dövrədən sonra planı yeniləmək | `gate`: `after_findings` bəndi olmadan keçmir |
| Perplexity, Claude Research | qaralamadan sonra istinad yoxlaması | artıq vardı (`verify`, `checker`) |
| Firecrawl | bot qorumasını keçmək | götürülmədi: bloklanan saytı yan keçmirik |

**hyperresearch-ə ikinci, daha dərin baxış (0.22.0).** MIT lisenziyalı açıq kodu oxunub, bizdəki kod ayrıca yazılıb. Medium-dakı icmal bizim oxucuya bağlı idi (403); istifadəçinin göndərdiyi giriş hissəsinə və kodun özünə baxılıb. DRACO 77,7 və liderlik iddiaları müəllifin öz ölçməsidir.

| Orada | Bizdə |
|---|---|
| Stop hook: addım qalıbsa, sessiyanı bitirməyə qoymur (yalnız Codex-də) | `stop_gate.py`: hesabat yazılıb, yoxlama atlanıbsa, bir dəfə davam etdirir |
| `independence`: bir press-relizin surətləri bir mənbə çəkisindədir | `gate`: nəticənin bütün mənbələri eyni mətnin surətidirsə, keçmir (yalnız sözbəsöz surət) |
| vault: əvvəlki araşdırmanın biliyi yeni suala qayıdır | `evidence.py recall`: eyni iş qovluğunda |
| 3 qaralama, 4 tənqidçi, yamaqçı | götürülmədi: xərc və məna sürüşməsi |
| 250+ mənbə | götürülmədi: mənbə sayı artdıqca istinad dəqiqliyi düşə bilər (yuxarıda) |

**Çox mənbədən sintez: indiki arxitektura (0.24.0).**

1. **Topla:** `collector` agentləri ana sənədləri bütöv oxuyur; hook hər axtarışın bütün nəticələrini yadda saxlayır.
2. **Xəritə:** `evidence.py map` mənbələri plan bəndi üzrə yan-yana qoyur (müstəqil mənbə sayı, razılaşmayan rəqəmlər).
3. **Özək sintez:** 3–6 nəticə, yalnız ən güclü sübutdan.
4. **Süpürmə:** `sweep.py` heç kimin açmadığı səhifələri pulsuz oxuyur; ən çox 12 fakt, əvvəl nəticəyə qarşı olanlar.
5. **Sınaq:** `evidence.py challenge` sintezin toxunmadığı hər faktı göstərir; nəticə yerində düzəlir, yenidən yazılmır.
6. **Qapı:** əks sübut sintezdə və ya hesabatda yoxdursa, `gate`, `render` və Stop hook bunu deyir.

Niyə belə: A/B nəticələri `tests/RESULTS.md`, v0.24.0.

**Götürülmədi:** üç tam qaralama və dörd tənqidçi (bahadır, hər yenidən yazma təhrif riski yaradır); "suggests"-i "shows"-a çevirən cilalama (mənanı dəyişir); sərbəst təkrar redaktə (yaxşı məzmunun 16–28%-ni pozur, [Mr Dre](https://arxiv.org/abs/2601.13217)).

**Bilinməyən:** dərc olunmuş təsirlərin çoxu 0,5–3 baldır və müəlliflərin öz sistemlərindədir. Mənbə sayı artdıqca istinad dəqiqliyi düşə bilər (2-dən 150 alət çağırışına: 80%→58%, [Cited but Not Verified](https://arxiv.org/abs/2605.06635)), ona görə hər fakt ayrıca yoxlanmağa davam edir.
