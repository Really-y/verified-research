"""Ədəd tanıma sınaqları. DSK cədvəllərində ədədlər yanaşı durur: '58 997,7 103,7'."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from verify_report import raw_numbers, value_in, splits_into

t = "Pərakəndə ticarət dövriyyəsi 58 997,7 103,7"
assert raw_numbers(t) == ["58 997,7", "103,7"]
assert value_in("58 997,7", t) and value_in("58997.7", t) and value_in("103,7", t)
assert not value_in("8 997,7", t) and not value_in("58 997", t)
assert not value_in("997,7", t) and not value_in("61 200,0", t)
assert value_in("3,7", "real ifadədə 3,7 faiz")
assert not value_in("3,7", "real ifadədə 13,7 faiz") and not value_in("3,7", "3,75 faiz")
assert value_in("51.6", "51,6%") and value_in("2023", "2023-cü ildə")
assert splits_into("30 439 102", {"30439", "102"}) and not splits_into("30 439 102", {"30439"})
assert value_in("102", "30 439 102") and not value_in("39", "30 439 102")
assert value_in("10 180,8", "sayı 10\u00a0180,8 min")
e = "Revenue was $1,234,567.89 in 2024, up 12.5% year over year."
assert raw_numbers(e) == ["1,234,567.89", "2024", "12.5"]
assert value_in("1,234,567.89", e) and value_in("12.5", e) and not value_in("234,567.89", e) and not value_in("2.5", e)
assert value_in("1.234.567,89", "Der Umsatz betrug 1.234.567,89 Euro") and not value_in("1.234.567", "betrug 1.234.567,89 Euro")
assert value_in("3,400", "employed 3,400 people") and not value_in("400", "employed 3,400 people")
# tarixlər və çoxhissəli dəyərlər (real sınaqda tapıldı: texniki araşdırmada tarixlər yanlış rədd edilirdi)
assert value_in("November 8, 2029", "17 17.12 Yes September 26, 2024 November 8, 2029")
assert value_in("2032-04-30", '"eol":"2032-04-30"') and value_in("8 noyabr 2029", "8 noyabr 2029-cu il")
assert not value_in("November 8, 2029", "November 18, 2029") and not value_in("2032-04-30", "2032-04-29")
assert not value_in("2032-04-30", "2032-04-301") and not value_in("8 noyabr 2029", "18 noyabr 2029")
# hüquq real sınağında tapıldı: söz ilə tarix və mənbə siyahısındakı identifikatorlar mənbəsiz rəqəm sayılırdı
from verify_report import strip_for_scan, numbers_in
t = ("- Komissiya 14 June 2028-ə qədər qəbul etməlidir; November 8, 2029; 8 noyabr 2029-cu il.\n"
     "- AQTA (Fərman № 1200)\nBazar 57,4 mlrd manat, 14 ölkə, June artımı 12,5%.\n## Mənbələr\n- [tariffnumber.com, 0409](https://x)")
assert numbers_in(strip_for_scan(t)) == ["57.4", "14", "12.5"], numbers_in(strip_for_scan(t))
# müstəqil tənqiddə tapıldı: mənbələr bölməsindən kənardakı link sətrindəki rəqəmlər və `61.3%` gizlənirdi
assert numbers_in(strip_for_scan("- [Lider 5 400 mağaza](https://x)\npay `61.3%`, akt `2021/405`")) == ["5400", "61.3"], numbers_in(strip_for_scan("- [Lider 5 400 mağaza](https://x)\npay `61.3%`, akt `2021/405`"))
# deep-research real sınağında tapıldı: onluq kəsrli value_num yanlış rədd edilirdi
from verify_report import sig_digits
assert sig_digits(2195294.36) == sig_digits("2195294.36") and sig_digits(10247391.049) == sig_digits("10247391.049")
assert sig_digits(58997700000) == sig_digits("58 997,7") and sig_digits(6.8) == sig_digits("6,8") and sig_digits(1e-7) == "1"
print("KEÇDİ   ədəd tanıma (36 yoxlama)")
