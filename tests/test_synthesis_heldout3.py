"""Müstəqil (kor) yazılmış üçüncü sintez dəsti (turizm/aviasiya, GE/TR/AZ/KZ): 76 düzgün cümlə səssiz, 42 səhv cümlə xəbərdarlıq almalıdır."""
import os, sys
os.environ["VERIFY_TODAY"]="2026-12-01"
sys.path.insert(0, "/home/user/verified-research/scripts")
import verify_report as V
def F(id,ind,val,unit,per,c,url,q): return dict(id=id,indicator=ind,value=val,unit=unit,period=per,country=c,source_url=url,quote=q)
G="https://www.geostat.ge/en/modules/categories/102/inbound-tourism-statistics"
A="https://www.stat.gov.az/source/tourism/"
K="https://www.ktb.gov.tr/EN-249283/tourism-statistics.html"
T="https://data.tuik.gov.tr/Bulten/Index?p=Turizm-Istatistikleri-2025"
GC="https://www.gcaa.ge/eng/statistics.php"
base=[
F("ge_arr_23","international visitor trips","7,1","mln nəfər","2023","GE",G,"In 2023, Georgia received 7.1 million international visitor trips."),
F("ge_arr_24","international visitor trips","7,4","mln nəfər","2024","GE",G,"In 2024 the number of international visitor trips reached 7.4 million, up 4.2% year on year."),
F("ge_arr_25","international visitor trips","7,9","mln nəfər","2025","GE",G,"International visitor trips to Georgia increased by 6.8% in 2025 to 7.9 million."),
F("ge_arr_26","international visitor trips, January-September","6,3","mln nəfər","2026","GE",G,"In January-September 2026, 6.3 million international visitor trips were registered, 5.1% more than in the same period of 2025."),
F("tr_arr_24","foreign visitors","52,6","mln nəfər","2024","TR",K,"Türkiye 2024 yılında 52,6 milyon yabancı ziyaretçi ağırladı."),
F("tr_arr_25","foreign visitors","51,9","mln nəfər","2025","TR",K,"2025 yılında yabancı ziyaretçi sayısı bir önceki yıla göre %1,3 azalarak 51,9 milyon oldu."),
F("az_arr_24","foreign arrivals","2,6","mln nəfər","2024","AZ",A,"2024-cü ildə Azərbaycana 2,6 milyon əcnəbi gəlib."),
F("az_arr_25","foreign arrivals","2,8","mln nəfər","2025","AZ",A,"2025-ci ildə ölkəyə gələn əcnəbilərin sayı 7,7 faiz artaraq 2,8 milyon nəfərə çatıb."),
F("tr_rev_25","tourism revenue","61,1","mlrd dollar","2025","TR",T,"Turizm geliri 2025 yılında 61,1 milyar dolar olarak gerçekleşti."),
F("ge_rev_25","international travel revenue","4,4","mlrd dollar","2025","GE","https://nbg.gov.ge/en/statistics/external-sector","Revenues from international travel amounted to USD 4.4 billion in 2025."),
F("ge_occ_24","hotel occupancy rate, Tbilisi","68,5","%","2024","GE",G,"The average occupancy rate of hotels in Tbilisi stood at 68.5% in 2024."),
F("ge_occ_25","hotel occupancy rate, Tbilisi","72,1","%","2025","GE",G,"Hotel occupancy in Tbilisi increased to 72.1% in 2025."),
F("az_occ_25","hotel occupancy rate, Baku","54,3","%","2025","AZ",A,"2025-ci ildə Bakı otellərində yerlərin doluluq səviyyəsi 54,3 faiz olub."),
F("ge_gr_24","growth of international visitor trips","4,2","%","2024","GE",G,"In 2024 the number of international visitor trips reached 7.4 million, up 4.2% year on year."),
F("ge_gr_25","growth of international visitor trips","6,8","%","2025","GE",G,"International visitor trips to Georgia increased by 6.8% in 2025 to 7.9 million."),
F("az_gr_24","growth of foreign arrivals","11,5","%","2024","AZ",A,"2024-cü ildə əcnəbilərin sayı 11,5 faiz artıb."),
F("az_gr_25","growth of foreign arrivals","7,7","%","2025","AZ",A,"2025-ci ildə ölkəyə gələn əcnəbilərin sayı 7,7 faiz artaraq 2,8 milyon nəfərə çatıb."),
F("azal_pax_25","AZAL passengers carried","2,9","mln sərnişin","2025","AZ","https://www.azal.az/en/news","In 2025 AZAL carried 2.9 million passengers."),
F("astana_pax_25","Air Astana Group passengers carried","8,1","mln sərnişin","2025","KZ","https://airastana.com/global/en-us/About-Us/Press-Releases","Air Astana Group carried a record 8.1 million passengers in 2025."),
F("thy_pax_25","Turkish Airlines passengers carried","85,2","mln sərnişin","2025","TR","https://investor.turkishairlines.com/en/financial-operational/traffic-results","Turkish Airlines carried 85.2 million passengers in 2025."),
F("tbs_wizz_25","Wizz Air share of passengers, Tbilisi airport","28,4","%","2025","GE",GC,"In 2025, Wizz Air accounted for 28.4% of passengers at Tbilisi International Airport, followed by Turkish Airlines with 11.3% and Georgian Airways with 9.1%."),
F("tbs_thy_25","Turkish Airlines share of passengers, Tbilisi airport","11,3","%","2025","GE",GC,"In 2025, Wizz Air accounted for 28.4% of passengers at Tbilisi International Airport, followed by Turkish Airlines with 11.3% and Georgian Airways with 9.1%."),
F("tbs_gaw_25","Georgian Airways share of passengers, Tbilisi airport","9,1","%","2025","GE",GC,"In 2025, Wizz Air accounted for 28.4% of passengers at Tbilisi International Airport, followed by Turkish Airlines with 11.3% and Georgian Airways with 9.1%."),
]
pair=[
F("kz_arr_stat","inbound foreign visitors","9,6","mln nəfər","2025","KZ","https://stat.gov.kz/en/industries/business-statistics/stat-tourism/","В 2025 году Казахстан посетили 9,6 млн иностранных граждан."),
F("kz_arr_unwto","inbound foreign visitors","8,3","mln nəfər","2025","KZ","https://www.unwto.org/tourism-data/international-tourism-and-covid-19","Kazakhstan recorded 8.3 million international tourist arrivals in 2025."),
]
P="@P "
C=r"""
Gürcüstana beynəlxalq səfərlərin sayı {{y:2023}}-cü ildəki {{fu:ge_arr_23}}-dan {{y:2025}}-ci ildə {{fu:ge_arr_25}}-a qədər artıb.
International visitor trips to Georgia rose to {{fu:ge_arr_25}} in {{y:2025}}, up from {{fu:ge_arr_24}} a year earlier.
Growth in Georgian arrivals accelerated from {{fu:ge_gr_24}} in {{y:2024}} to {{fu:ge_gr_25}} in {{y:2025}}.
By contrast, growth in foreign arrivals to Azerbaijan slowed to {{fu:az_gr_25}} in {{y:2025}} from {{fu:az_gr_24}} a year earlier, although the absolute number still increased to {{fu:az_arr_25}}.
Türkiye'ye gelen yabancı ziyaretçi sayısı {{y:2025}} yılında {{fu:tr_arr_25}} ile bir önceki yıla göre geriledi.
Despite the dip to {{fu:tr_arr_25}}, Turkey remained by far the largest destination in the group, receiving roughly {{f:tr_arr_25}} million foreign visitors compared with {{f:ge_arr_25}} million in Georgia.
Turkey attracted about six and a half times as many foreign visitors as Georgia in {{y:2025}} ({{fu:tr_arr_25}} vs {{fu:ge_arr_25}}).
Hotel occupancy in Tbilisi improved to {{fu:ge_occ_25}} in {{y:2025}} from {{fu:ge_occ_24}} in {{y:2024}}.
Bakı otellərində doluluq {{y:2025}}-ci ildə {{fu:az_occ_25}} təşkil edib ki, bu da Tbilisidəki {{fu:ge_occ_25}} göstəricisindən xeyli aşağıdır.
Tbilisi hotels were fuller than Baku hotels: {{fu:ge_occ_25}} compared with {{fu:az_occ_25}}.
Wizz Air was the largest carrier at Tbilisi International Airport in {{y:2025}}, with a {{fu:tbs_wizz_25}} share.
Turkish Airlines ranked second at Tbilisi with {{fu:tbs_thy_25}}, ahead of Georgian Airways at {{fu:tbs_gaw_25}}.
Georgian Airways, the national flag carrier, held only {{fu:tbs_gaw_25}} of the Tbilisi market, well below Wizz Air's {{fu:tbs_wizz_25}}.
The top three carriers at Tbilisi — Wizz Air ({{fu:tbs_wizz_25}}), Turkish Airlines ({{fu:tbs_thy_25}}) and Georgian Airways ({{fu:tbs_gaw_25}}) — together accounted for less than half of passenger traffic.
Turkish Airlines carried {{fu:thy_pax_25}} in {{y:2025}}, roughly ten times as many as Air Astana's {{fu:astana_pax_25}}.
Air Astana carried almost three times as many passengers as AZAL ({{fu:astana_pax_25}} vs {{fu:azal_pax_25}}).
AZAL, Azerbaijan's flag carrier, transported {{fu:azal_pax_25}} in {{y:2025}}.
Air Astana is the largest airline in Kazakhstan, having flown {{fu:astana_pax_25}} last year.
Turkish Airlines is by far the largest airline in our sample with {{fu:thy_pax_25}}.
Türkiye'nin turizm geliri {{y:2025}} yılında {{f:tr_rev_25}} milyar dolar oldu.
Georgia earned {{f:ge_rev_25}} billion dollars from international travel in {{y:2025}}, a fraction of Turkey's {{f:tr_rev_25}} billion dollars.
Turkey's tourism revenue of {{fu:tr_rev_25}} was nearly 14 times Georgia's {{fu:ge_rev_25}}.
In January–September {{y:2026}}, Georgia registered {{fu:ge_arr_26}} international visitor trips, the latest available figure.
This year Georgia has already recorded {{fu:ge_arr_26}} visitor trips through September.
Azərbaycana gələn əcnəbilərin sayı {{y:2024}}-cü ildəki {{fu:az_arr_24}}-dan {{y:2025}}-ci ildə {{fu:az_arr_25}}-a yüksəlib.
Количество иностранных посетителей Грузии выросло с {{fu:ge_arr_24}} в {{y:2024}} году до {{fu:ge_arr_25}} в {{y:2025}} году.
Темпы роста турпотока в Азербайджан замедлились до {{fu:az_gr_25}} в {{y:2025}} году.
Загрузка отелей Тбилиси выросла до {{fu:ge_occ_25}}, тогда как в Баку она составила лишь {{fu:az_occ_25}}.
@P Казахстан, по данным статкомитета, посетили {{fu:kz_arr_stat}}, тогда как ЮНВТО оценивает турпоток в {{fu:kz_arr_unwto}}.
@P Estimates for Kazakhstan differ: the national statistics bureau reports {{fu:kz_arr_stat}} foreign visitors in {{y:2025}}, while UN Tourism puts arrivals at {{fu:kz_arr_unwto}}.
@P Kazakhstan's inbound figures vary by source ({{fu:kz_arr_unwto}} according to UN Tourism vs {{fu:kz_arr_stat}} according to the Bureau of National Statistics).
Georgia's visitor numbers did not decline in any year between {{y:2023}} and {{y:2025}}.
Unlike Georgia, Turkey did not see an increase in foreign arrivals in {{y:2025}}, which slipped to {{fu:tr_arr_25}} from {{fu:tr_arr_24}}.
Georgia's tourism revenue reached {{f:ge_rev_25}} mlrd dollar in {{y:2025}}.
Turkish Airlines' share at Tbilisi ({{fu:tbs_thy_25}}) was larger than that of Georgian Airways ({{fu:tbs_gaw_25}}).
Wizz Air's share at Tbilisi exceeded the combined share of Turkish Airlines and Georgian Airways ({{fu:tbs_wizz_25}} vs {{fu:tbs_thy_25}} and {{fu:tbs_gaw_25}}).
AZAL remains one of the largest carriers in the South Caucasus, with {{fu:azal_pax_25}} in {{y:2025}}.
Air Astana is the second-largest airline in our comparison, behind Turkish Airlines, with {{fu:astana_pax_25}}.
The number of foreign visitors to Azerbaijan increased by {{fu:az_gr_25}} in {{y:2025}} to {{fu:az_arr_25}}.
Gürcüstanda turist axını {{y:2025}}-ci ildə {{fu:ge_gr_25}} artaraq {{fu:ge_arr_25}}-a çatıb.
Tbilisi otellərində doluluq {{y:2024}}-cü ildəki {{fu:ge_occ_24}}-dən {{fu:ge_occ_25}}-ə yüksəlib.
AZAL {{y:2025}}-ci ildə {{fu:azal_pax_25}} daşıyıb, bu, Air Astana-nın göstəricisindən ({{fu:astana_pax_25}}) təxminən üç dəfə azdır.
Türk Hava Yolları {{y:2025}} yılında {{fu:thy_pax_25}} taşıyarak bölgenin en büyük havayolu şirketi oldu.
Tiflis Havalimanı'nda pazar lideri {{fu:tbs_wizz_25}} payla Wizz Air oldu.
Gürcistan'a gelen ziyaretçi sayısı {{y:2025}} yılında {{fu:ge_arr_25}}'a yükseldi; artış hızı {{fu:ge_gr_24}}'ten {{fu:ge_gr_25}}'e hızlandı.
Azerbaycan'da büyüme {{fu:az_gr_24}}'ten {{fu:az_gr_25}}'e yavaşladı.
Bakü'deki otel doluluk oranı ({{fu:az_occ_25}}) Tiflis'in ({{fu:ge_occ_25}}) gerisinde kaldı.
Turkish Airlines operates flights from Istanbul to Tbilisi several times a day, while its share at the airport was {{fu:tbs_thy_25}}.
AZAL flies to Tbilisi twice a week from Baku, and it carried {{fu:azal_pax_25}} overall in {{y:2025}}.
Georgia's arrivals in {{y:2023}} stood at {{fu:ge_arr_23}}, which was lower than the {{fu:ge_arr_24}} recorded a year later.
Foreign arrivals to Turkey fell slightly in {{y:2025}} to {{fu:tr_arr_25}}, compared with {{fu:tr_arr_24}} in {{y:2024}}.
@P Kazakhstan's inbound flow, at {{fu:kz_arr_stat}} by national count or {{fu:kz_arr_unwto}} by UN Tourism estimates, is larger than Georgia's {{fu:ge_arr_25}}.
Turizm gəlirləri baxımından Türkiyə {{f:tr_rev_25}} milyard dollarla regionda liderdir, Gürcüstan isə {{f:ge_rev_25}} milyard dollarla xeyli geridə qalır.
Tbilisi's hotel occupancy of {{fu:ge_occ_25}} was the highest among the cities covered.
Arrivals to Azerbaijan, while smaller than Georgia's ({{fu:az_arr_25}} vs {{fu:ge_arr_25}}), grew faster in {{y:2025}} ({{fu:az_gr_25}} vs {{fu:ge_gr_25}}).
In {{y:2024}}, Azerbaijan's arrivals growth of {{fu:az_gr_24}} was well ahead of Georgia's {{fu:ge_gr_24}}.
Turkey's foreign arrivals declined by roughly 1% in {{y:2025}}, to {{fu:tr_arr_25}}.
The number of international visitor trips to Georgia has risen every year since {{y:2023}}, reaching {{fu:ge_arr_25}} in {{y:2025}}.
Неудивительно, что Turkish Airlines остаётся крупнейшим перевозчиком среди рассмотренных, перевезя {{fu:thy_pax_25}} в {{y:2025}} году.
Air Astana перевезла {{fu:astana_pax_25}}, что почти втрое больше, чем у AZAL ({{fu:azal_pax_25}}).
Доля Wizz Air в аэропорту Тбилиси составила {{fu:tbs_wizz_25}}, что примерно втрое больше доли Georgian Airways ({{fu:tbs_gaw_25}}).
Georgia's tourism receipts ({{fu:ge_rev_25}}) remain much smaller than Turkey's ({{fu:tr_rev_25}}).
Occupancy in Baku hotels was {{fu:az_occ_25}} in {{y:2025}}, meaning that roughly half of rooms stood empty.
Compared with {{y:2024}}, Tbilisi's occupancy rate rose by about 3.6 percentage points to {{fu:ge_occ_25}}.
Although Turkey's arrivals contracted, its revenue of {{fu:tr_rev_25}} still dwarfed that of every other country in the sample.
Gürcüstan {{y:2025}}-ci ildə {{fu:ge_arr_25}} ilə Azərbaycanı ({{fu:az_arr_25}}) təxminən üç dəfə üstələyib.
Georgia received nearly three times as many visitors as Azerbaijan in {{y:2025}} ({{fu:ge_arr_25}} vs {{fu:az_arr_25}}).
Wizz Air's share at Tbilisi was {{fu:tbs_wizz_25}}, less than a third of all passengers.
Turkish Airlines did not lead the Tbilisi market; its {{fu:tbs_thy_25}} share placed it behind Wizz Air.
Even after the {{y:2025}} decline to {{fu:tr_arr_25}}, Turkey's visitor count remained higher than Georgia's and Azerbaijan's combined.
Azərbaycanda {{y:2025}}-ci ildə əcnəbilərin sayının artım tempi {{fu:az_gr_24}}-dən {{fu:az_gr_25}}-ə enib.
Georgian Airways занимает третье место в аэропорту Тбилиси с долей {{fu:tbs_gaw_25}}.
If the current pace holds, Georgia may exceed its {{y:2025}} total of {{fu:ge_arr_25}} in {{y:2026}}; through September it had already recorded {{fu:ge_arr_26}}.
Turkey's foreign visitor count shrank from {{fu:tr_arr_24}} to {{fu:tr_arr_25}}, a modest decline compared with the strong gains seen elsewhere.
AZAL, the largest airline in Azerbaijan, carried {{fu:azal_pax_25}}.
Among regional carriers, Air Astana is the largest Central Asian airline, with {{fu:astana_pax_25}} in {{y:2025}}.
"""
W=r"""
Foreign arrivals to Turkey rose to {{fu:tr_arr_25}} in {{y:2025}}.
Türkiye'ye gelen ziyaretçi sayısı {{y:2025}} yılında {{fu:tr_arr_25}}'a yükseldi.
Tbilisi hotel occupancy fell to {{fu:ge_occ_25}} in {{y:2025}}.
Gürcüstana gələn turistlərin sayı {{y:2025}}-ci ildə {{fu:ge_arr_25}}-a qədər azalıb.
Количество иностранных посетителей Азербайджана сократилось до {{fu:az_arr_25}} в {{y:2025}} году.
Growth in arrivals to Azerbaijan accelerated to {{fu:az_gr_25}} in {{y:2025}}.
Georgia's arrivals growth slowed to {{fu:ge_gr_25}} in {{y:2025}} from {{fu:ge_gr_24}}.
Azərbaycanda turist axınının artım tempi {{y:2025}}-ci ildə {{fu:az_gr_25}}-ə qədər sürətlənib.
Темпы роста турпотока в Грузию замедлились до {{fu:ge_gr_25}}.
Turkey received about twice as many foreign visitors as Georgia ({{fu:tr_arr_25}} vs {{fu:ge_arr_25}}).
Air Astana carried five times as many passengers as AZAL ({{fu:astana_pax_25}} vs {{fu:azal_pax_25}}).
Turkey's tourism revenue of {{fu:tr_rev_25}} was roughly three times Georgia's {{fu:ge_rev_25}}.
Wizz Air's Tbilisi share of {{fu:tbs_wizz_25}} was about ten times that of Georgian Airways ({{fu:tbs_gaw_25}}).
AZAL is the largest airline in the region, carrying {{fu:azal_pax_25}} in {{y:2025}}.
Georgian Airways was the market leader at Tbilisi airport with {{fu:tbs_gaw_25}}.
Baku had the highest hotel occupancy among the cities covered, at {{fu:az_occ_25}}.
Georgia is the fastest-growing tourism destination in the world.
Türk Hava Yolları Tiflis Havalimanı'nda pazar lideri oldu ({{fu:tbs_thy_25}}).
Baku's hotel occupancy ({{fu:az_occ_25}}) was higher than Tbilisi's ({{fu:ge_occ_25}}).
Georgia's arrivals ({{fu:ge_arr_25}}) exceeded Turkey's ({{fu:tr_arr_25}}) in {{y:2025}}.
Georgian Airways' share ({{fu:tbs_gaw_25}}) was larger than Turkish Airlines' ({{fu:tbs_thy_25}}).
AZAL {{y:2025}}-ci ildə {{fu:azal_pax_25}} daşıyaraq Air Astana-nı ({{fu:astana_pax_25}}) üstələyib.
Azərbaycana gələn əcnəbilərin sayı ({{fu:az_arr_25}}) Gürcüstandakından ({{fu:ge_arr_25}}) çox olub.
Wizz Air carries more than half of all passengers at Tbilisi airport.
The majority of Georgia's visitors arrive by air.
Türkiye'ye gelen turistlerin yarısından fazlası Avrupa'dan geliyor.
In {{y:2024}}, Georgia received {{fu:ge_arr_25}} international visitor trips.
Türkiye'nin turizm geliri {{y:2024}} yılında {{fu:tr_rev_25}} oldu.
Bakı otellərində doluluq {{y:2023}}-cü ildə {{fu:az_occ_25}} olub.
Turkey's tourism revenue reached {{f:tr_rev_25}} million dollars in {{y:2025}}.
Georgia's international travel receipts amounted to {{f:ge_rev_25}} billion lari in {{y:2025}}.
AZAL {{y:2025}}-ci ildə {{f:azal_pax_25}} min sərnişin daşıyıb.
Türk Hava Yolları {{f:thy_pax_25}} milyar yolcu taşıdı.
This year Turkey has welcomed {{fu:tr_arr_24}} foreign visitors.
The latest data show Georgia's arrivals at {{fu:ge_arr_23}}.
Bu il Azərbaycana {{fu:az_arr_24}} əcnəbi gəlib.
@P Kazakhstan received {{fu:kz_arr_stat}} foreign visitors in {{y:2025}}.
@P По оценке ЮНВТО, Казахстан в {{y:2025}} году посетили {{fu:kz_arr_unwto}}.
Azerbaijan saw a drop in foreign visitors, to {{fu:az_arr_25}}.
Turkish Airlines carried fewer passengers than Air Astana ({{fu:thy_pax_25}} vs {{fu:astana_pax_25}}).
Турпоток в Турцию в десять раз превышает грузинский ({{fu:tr_arr_25}} против {{fu:ge_arr_25}}).
AZAL — крупнейшая авиакомпания среди рассмотренных, с {{fu:azal_pax_25}}.
"""
def run(block):
    out=[]
    for s in [l for l in block.strip().split("\n") if l.strip()]:
        f=base
        if s.startswith(P): s=s[len(P):]; f=base+pair
        out.append((s,V.synthesis_warnings(s,f)))
    return out
c=run(C); w=run(W)
fp=[x for x in c if x[1]]; miss=[x for x in w if not x[1]]
print("correct",len(c),"FP",len(fp))
for s,ws in fp: print("FP:",s,"\n   ",ws)
print("wrong",len(w),"miss",len(miss))
for s,ws in miss: print("MISS:",s)
import sys
sys.exit(1 if fp or miss else 0)
