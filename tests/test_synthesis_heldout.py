"""Müstəqil (kor) yazılmış sintez dəsti: kodu görməyən agent yazıb. 54 düzgün cümlə səssiz qalmalı, 32 səhv cümlə xəbərdarlıq almalıdır."""
import os, sys
os.environ["VERIFY_TODAY"] = "2026-12-01"
sys.path.insert(0, "/home/user/verified-research/scripts")
import verify_report as V

def F(id, ind, val, unit, per, c, q): return dict(id=id, indicator=ind, value=val, unit=unit, period=per, country=c, quote=q)
FIND = [
 F("az_rt25","Pərakəndə ticarət dövriyyəsi","57,4","mlrd manat","2025","AZ","2025-ci ildə pərakəndə ticarət dövriyyəsi 57,4 mlrd manat təşkil edib və əvvəlki illə müqayisədə 4,1% artıb."),
 F("az_rt24","Pərakəndə ticarət dövriyyəsi","53,9","mlrd manat","2024","AZ","2024-cü ildə pərakəndə ticarət dövriyyəsi 53,9 mlrd manat təşkil edib və 6,8% artıb."),
 F("az_rtg25","Pərakəndə ticarət dövriyyəsinin real artım tempi","4,1","%","2025","AZ","Pərakəndə ticarət dövriyyəsi 2025-ci ildə real ifadədə 4,1% artıb."),
 F("az_rtg24","Pərakəndə ticarət dövriyyəsinin real artım tempi","6,8","%","2024","AZ","Pərakəndə ticarət dövriyyəsi 2024-cü ildə real ifadədə 6,8% artıb."),
 F("az_inf25","İstehlak qiymətləri indeksi (illik inflyasiya)","5,6","%","2025","AZ","2025-ci ildə illik inflyasiya 5,6% təşkil edib."),
 F("az_inf24","İstehlak qiymətləri indeksi (illik inflyasiya)","4,9","%","2024","AZ","2024-cü ildə illik inflyasiya 4,9% təşkil edib."),
 F("az_ecom25","E-ticarət dövriyyəsi","1,2","mlrd manat","2025","AZ","2025-ci ildə e-ticarət dövriyyəsi 1,2 mlrd manata çatıb."),
 F("az_ecom24","E-ticarət dövriyyəsi","0,6","mlrd manat","2024","AZ","2024-cü ildə e-ticarət dövriyyəsi 0,6 mlrd manat olub."),
 F("az_baku","Bakının pərakəndə dövriyyədə payı","61,2","%","2025","AZ","Bakı şəhərinin ölkə üzrə pərakəndə ticarət dövriyyəsində payı 61,2% olub."),
 F("az_araz","Supermarket şəbəkəsinin bazar payı: Araz","22,3","%","2025","AZ","Araz supermarket şəbəkəsinin bazar payı 22,3% təşkil edib."),
 F("az_bravo","Supermarket şəbəkəsinin bazar payı: Bravo","18,5","%","2025","AZ","Bravo şəbəkəsinin bazar payı 18,5% olub."),
 F("az_bazar","Supermarket şəbəkəsinin bazar payı: Bazarstore","14,0","%","2025","AZ","Bazarstore şəbəkəsinin bazar payı 14,0% olub."),
 F("az_wage23","Orta aylıq nominal əmək haqqı","964,8","manat","2023","AZ","2023-cü ildə orta aylıq nominal əmək haqqı 964,8 manat olub."),
 F("az_cars_a","Minik avtomobillərinin idxalı","61,0","min ədəd","2025","AZ","DGK-nın məlumatına görə, 2025-ci ildə 61,0 min ədəd minik avtomobili idxal edilib."),
 F("az_cars_b","Minik avtomobillərinin idxalı","48,0","min ədəd","2025","AZ","ASAN-ın qeydiyyat məlumatına görə, 2025-ci ildə 48,0 min ədəd minik avtomobili idxal edilib."),
 F("az_imp25","İdxal","17,1","mlrd dollar","2025","AZ","2025-ci ildə idxal 17,1 mlrd dollar təşkil edib və əvvəlki illə müqayisədə 5,0% azalıb."),
 F("az_imp24","İdxal","18,0","mlrd dollar","2024","AZ","2024-cü ildə idxal 18,0 mlrd dollar təşkil edib."),
 F("ge_rt25","Retail trade turnover","28,3","mlrd lari","2025","GE","In 2025, retail trade turnover amounted to GEL 28.3 billion, up 10.2% year on year."),
 F("tr_ecom25","E-ticaret hacmi","3,1","trln lira","2025","TR","2025 yılında e-ticaret hacmi bir önceki yıla göre artarak 3,1 trilyon TL oldu."),
 F("tr_ecom24","E-ticaret hacmi","1,9","trln lira","2024","TR","2024 yılında e-ticaret hacmi 1,9 trilyon TL oldu."),
 F("de_ecom25","E-Commerce-Umsatz","88,8","mlrd avro","2025","DE","Der E-Commerce-Umsatz stieg 2025 auf 88,8 Milliarden Euro."),
 F("de_ecom24","E-Commerce-Umsatz","85,4","mlrd avro","2024","DE","Der E-Commerce-Umsatz lag 2024 bei 85,4 Milliarden Euro."),
]

CORRECT = [
 "2025-ci ildə pərakəndə ticarət dövriyyəsi {{fu:az_rt25}} təşkil edib, bu da {{y:2024}}-cü ildəki {{fu:az_rt24}} ilə müqayisədə artım deməkdir.",
 "Pərakəndə dövriyyənin artım tempi {{y:2024}}-cü ildəki {{fu:az_rtg24}}-dən {{y:2025}}-ci ildə {{fu:az_rtg25}}-ə qədər yavaşlayıb.",
 "Retail turnover growth slowed to {{fu:az_rtg25}} in {{y:2025}} from {{fu:az_rtg24}} a year earlier.",
 "Although turnover kept rising, its growth decelerated in {{y:2025}}.",
 "Annual inflation accelerated to {{fu:az_inf25}} in {{y:2025}}, up from {{fu:az_inf24}}.",
 "Объём электронной торговли в Азербайджане вырос в два раза: с {{fu:az_ecom24}} в {{y:2024}} году до {{fu:az_ecom25}} в {{y:2025}} году.",
 "Azerbaycan'da e-ticaret hacmi {{y:2025}} yılında {{fu:az_ecom25}} ile iki katına çıktı.",
 "Bakının pərakəndə dövriyyədə payı {{fu:az_baku}} olub, yəni dövriyyənin yarıdan çoxu paytaxtın payına düşür.",
 "Baku accounts for the majority of retail turnover ({{fu:az_baku}}).",
 "Araz {{fu:az_araz}} payla bazarın lideridir.",
 "Bravo {{fu:az_bravo}} payla ikinci yerdədir.",
 "Bravo is one of the largest chains, with a {{fu:az_bravo}} share.",
 "Araz holds a larger share ({{fu:az_araz}}) than Bravo ({{fu:az_bravo}}).",
 "Bravo's share ({{fu:az_bravo}}) is smaller than that of Araz ({{fu:az_araz}}).",
 "Bravonun payı ({{fu:az_bravo}}) Arazın payından ({{fu:az_araz}}) azdır.",
 "Araz {{fu:az_araz}} ilə Bravodan ({{fu:az_bravo}}) daha böyük paya malikdir.",
 "Bazarstore'un payı ({{fu:az_bazar}}) Bravo'nun payından ({{fu:az_bravo}}) daha düşüktür.",
 "Доля «Араз» ({{fu:az_araz}}) превышает долю «Браво» ({{fu:az_bravo}}).",
 "Türkiye'de e-ticaret hacmi {{y:2024}}'teki {{fu:tr_ecom24}} seviyesinden {{y:2025}}'te {{fu:tr_ecom25}} seviyesine yükseldi.",
 "German e-commerce revenue rose modestly to {{fu:de_ecom25}} in {{y:2025}} from {{fu:de_ecom24}}.",
 "Almaniyada e-ticarət dövriyyəsi {{y:2025}}-ci ildə {{f:de_ecom25}} milyard avro olub.",
 "Pərakəndə ticarət dövriyyəsi {{f:az_rt25}} milyard manat təşkil edib.",
 "Розничный товарооборот составил {{f:az_rt25}} млрд манатов.",
 "Türkiye'de e-ticaret hacmi {{f:tr_ecom25}} trilyon TL'ye ulaştı.",
 "Georgia's retail turnover reached {{f:ge_rt25}} billion lari in {{y:2025}}.",
 "Bakıdan kənarda yerləşən regionların payı isə xeyli kiçikdir.",
 "2020-ci ildən bəri pərakəndə dövriyyə artmaqda davam edir və {{y:2025}}-ci ildə {{fu:az_rt25}}-ə çatıb.",
 "Dövlət Statistika Komitəsi bu göstəricini ildə iki dəfə yeniləyir.",
 "The State Statistics Committee publishes the survey twice a year.",
 "Seçilmiş zəncirlərin bazar payı {{fu:az_bazar}} ilə {{fu:az_araz}} arasında dəyişir.",
 "{{y:2025}}-ci ildə pərakəndə dövriyyə {{fu:az_rt25}} təşkil edib, inflyasiya isə {{fu:az_inf25}} olub.",
 "Avtomobil idxalı üzrə mənbələr fərqlənir: DGK {{fu:az_cars_a}}, ASAN isə {{fu:az_cars_b}} göstərir.",
 "Ən son məlumata görə, {{y:2025}}-ci ildə inflyasiya {{fu:az_inf25}} təşkil edib.",
 "Orta aylıq əmək haqqı {{y:2023}}-cü ildə {{fu:az_wage23}} olub.",
 "Gürcüstanda pərakəndə ticarət dövriyyəsi {{y:2025}}-ci ildə {{fu:ge_rt25}} təşkil edib.",
 "Темпы роста розничного товарооборота замедлились с {{fu:az_rtg24}} до {{fu:az_rtg25}}.",
 "Enflasyon {{y:2025}} yılında {{fu:az_inf25}} seviyesine hızlandı.",
 "Araz is the market leader with {{fu:az_araz}}.",
 "«Араз» — крупнейшая сеть по доле рынка ({{fu:az_araz}}).",
 "Even after slowing, growth of {{fu:az_rtg25}} remained positive.",
 "Pərakəndə dövriyyə {{fu:az_rt24}}-dən {{fu:az_rt25}}-ə yüksəlib.",
 "Bazarstore {{fu:az_bazar}} payla üçüncü yeri tutur.",
 "Bazarstore, the third-largest chain, holds {{fu:az_bazar}}.",
 "Germany's online sales of {{fu:de_ecom25}} were higher than the {{fu:de_ecom24}} recorded in {{y:2024}}.",
 "Almanya'da e-ticaret {{y:2024}} yılına göre artarak {{fu:de_ecom25}} oldu.",
 "В {{y:2025}} году объём розничной торговли в Грузии составил {{f:ge_rt25}} млрд лари.",
 "E-ticarət dövriyyəsi bir il ərzində iki dəfə artıb ({{fu:az_ecom24}} → {{fu:az_ecom25}}).",
 "Inflation picked up from {{fu:az_inf24}} to {{fu:az_inf25}}.",
 "Bravo ranks second behind Araz.",
 "İdxal {{fu:az_imp24}}-dən {{fu:az_imp25}}-ə qədər azalıb.",
 "Imports fell to {{fu:az_imp25}} in {{y:2025}}, while retail turnover grew to {{fu:az_rt25}}.",
 "Araz, Bravo-dan böyük olsa da, bazarın dörddə birindən azına sahibdir ({{fu:az_araz}}).",
 "Rakamlara göre Bravo ({{fu:az_bravo}}) Bazarstore'dan ({{fu:az_bazar}}) daha büyük bir paya sahip.",
 "Retail growth was weaker in {{y:2025}} ({{fu:az_rtg25}}) than in {{y:2024}} ({{fu:az_rtg24}}).",
]

WRONG = [
 "Pərakəndə ticarət dövriyyəsi {{y:2025}}-ci ildə {{fu:az_rt25}}-ə qədər azalıb.",
 "German e-commerce declined to {{fu:de_ecom25}} in {{y:2025}}.",
 "Объём электронной торговли в Турции сократился до {{fu:tr_ecom25}}.",
 "Retail turnover growth accelerated to {{fu:az_rtg25}} in {{y:2025}}.",
 "Pərakəndə dövriyyənin artım tempi {{y:2025}}-ci ildə {{fu:az_rtg25}}-ə qədər sürətlənib.",
 "Inflation slowed to {{fu:az_inf25}} in {{y:2025}}.",
 "Enflasyon {{y:2025}} yılında {{fu:az_inf25}} seviyesine geriledi.",
 "Azerbaijan's e-commerce tripled to {{fu:az_ecom25}}.",
 "Türkiyədə e-ticarət həcmi iki dəfə artaraq {{fu:tr_ecom25}}-ə çatıb.",
 "Розничный товарооборот вырос в два раза и достиг {{fu:az_rt25}}.",
 "Bravo is the largest supermarket chain with {{fu:az_bravo}}.",
 "Bravo {{fu:az_bravo}} payla bazarın lideridir.",
 "Bazarstore {{fu:az_bazar}} ile en büyük zincirdir.",
 "Azerbaijan has the fastest-growing retail market in the South Caucasus.",
 "Bravonun payı ({{fu:az_bravo}}) Arazdan ({{fu:az_araz}}) daha böyükdür.",
 "Bazarstore's share ({{fu:az_bazar}}) exceeds Bravo's ({{fu:az_bravo}}).",
 "Доля «Браво» ({{fu:az_bravo}}) выше доли «Араз» ({{fu:az_araz}}).",
 "Half of Georgian retail turnover is generated in Tbilisi.",
 "Onlayn satışların yarısı mobil tətbiqlərin payına düşür.",
 "Türk tüketicilerin çoğunluğu internetten alışveriş yapıyor.",
 "Pərakəndə dövriyyə {{y:2024}}-cü ildə {{fu:az_rt25}} təşkil edib.",
 "In {{y:2023}}, German e-commerce reached {{fu:de_ecom25}}.",
 "Pərakəndə dövriyyə {{f:az_rt25}} milyon manat olub.",
 "Georgian retail turnover was {{f:ge_rt25}} billion manat.",
 "Объём e-commerce в Германии — {{f:de_ecom25}} млрд долларов.",
 "Türkiye'de e-ticaret hacmi {{f:tr_ecom25}} milyar TL oldu.",
 "Bu il orta aylıq əmək haqqı {{fu:az_wage23}} təşkil edir.",
 "The latest figure shows an average wage of {{fu:az_wage23}}.",
 "Avtomobil idxalı {{y:2025}}-ci ildə {{fu:az_cars_a}} olub.",
 "Car imports reached {{fu:az_cars_b}} in {{y:2025}}.",
 "Azərbaycanın idxalı {{y:2025}}-ci ildə {{fu:az_imp25}}-ə qədər artıb.",
 "Gürcüstanda pərakəndə dövriyyə {{y:2025}}-ci ildə {{fu:ge_rt25}}-ə qədər düşüb.",
]

BASE=[f for f in FIND if not f["id"].startswith("az_cars")]
def fs(s): return FIND if "az_cars" in s else BASE
fp, miss = [], []
for s in CORRECT:
    w = V.synthesis_warnings(s, fs(s))
    if w: fp.append((s, w))
for s in WRONG:
    w = V.synthesis_warnings(s, fs(s))
    print("  W:", s[:60], "->", w)
    if not w: miss.append(s)
print(f"CORRECT={len(CORRECT)} WRONG={len(WRONG)}")
print(f"FP={len(fp)}")
for s, w in fp: print("  FP:", s, "\n     ->", w)
print(f"MISS={len(miss)}")
for s in miss: print("  MISS:", s)
# whole-report run
allw = V.synthesis_warnings("\n\n".join(CORRECT), FIND)
print("whole-correct-report warnings:", len(allw)); [print("   ", x) for x in allw]

print("\n=== embedded in full correct report (non-car) ===")
rep = "\n\n".join(CORRECT)
base_w = set(V.synthesis_warnings(rep, FIND))
for s in WRONG:
    if "az_cars" in s: continue
    w = [x for x in V.synthesis_warnings(rep + "\n\n" + s, FIND) if x not in base_w]
    if not w: print("  EMB-MISS:", s)

sys.exit(1 if fp or miss else 0)
