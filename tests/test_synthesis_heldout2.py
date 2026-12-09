"""Müstəqil (kor) yazılmış ikinci sintez dəsti (Özbəkistan bank sektoru): 67 düzgün cümlə səssiz, 35 səhv cümlə xəbərdarlıq almalıdır."""
import os, sys
os.environ["VERIFY_TODAY"] = "2026-12-01"
sys.path.insert(0, "/home/user/verified-research/scripts")
import verify_report as V

def F(id, ind, val, unit, per, q, c="UZ"):
    return {"id": id, "indicator": ind, "value": val, "unit": unit, "period": per, "country": c, "quote": q}

T = "trln so'm"
FIND = [
    F("assets_2023", "Banking system total assets", "614,3", T, "2023", "Total assets of the banking system reached 614,3 trillion soums at the end of 2023."),
    F("assets_2024", "Banking system total assets", "720,1", T, "2024", "Total assets of the banking system amounted to 720,1 trillion soums in 2024, up from 614,3 trillion a year earlier."),
    F("assets_2025", "Banking system total assets", "852,6", T, "2025", "Total banking assets increased to 852,6 trillion soums as of 1 January 2026."),
    F("loans_2024", "Bank loan portfolio", "498,2", T, "2024", "The loan portfolio of commercial banks stood at 498,2 trillion soums in 2024."),
    F("loans_2025", "Bank loan portfolio", "571,9", T, "2025", "The loan portfolio grew to 571,9 trillion soums in 2025."),
    F("dep_2024", "Bank deposits", "263,5", T, "2024", "Deposits in the banking system totalled 263,5 trillion soums in 2024."),
    F("dep_2025", "Bank deposits", "318,4", T, "2025", "Deposits rose to 318,4 trillion soums in 2025."),
    F("lg_2024", "Loan growth rate", "17,9", "%", "2024", "Loan portfolio growth was 17,9% in 2024."),
    F("lg_2025", "Loan growth rate", "14,8", "%", "2025", "Credit growth slowed to 14,8% in 2025."),
    F("dg_2024", "Deposit growth rate", "16,3", "%", "2024", "Deposit growth was 16,3% in 2024."),
    F("dg_2025", "Deposit growth rate", "20,8", "%", "2025", "Deposit growth accelerated to 20,8% in 2025."),
    F("npl_2024", "Non-performing loan ratio", "4,1", "%", "2024", "The NPL ratio stood at 4,1% at end-2024."),
    F("npl_2025", "Non-performing loan ratio", "4,6", "%", "2025", "The share of non-performing loans rose to 4,6% at end-2025."),
    F("refi_2024", "Policy rate", "14,0", "%", "2024", "The policy rate was kept at 14,0% throughout 2024."),
    F("refi_2025", "Policy rate", "13,5", "%", "2025", "Центральный банк снизил основную ставку до 13,5% годовых."),
    F("sh_nbu", "Market share by assets, National Bank of Uzbekistan", "16,2", "%", "2025", "National Bank of Uzbekistan held 16,2% of banking assets in 2025."),
    F("sh_sqb", "Market share by assets, Uzsanoatqurilishbank (SQB)", "12,4", "%", "2025", "SQB accounted for 12,4% of banking assets in 2025."),
    F("sh_kap", "Market share by assets, Kapitalbank", "9,8", "%", "2025", "Kapitalbank's share of sector assets was 9,8% in 2025."),
    F("sh_ipo", "Market share by assets, Ipoteka Bank", "8,7", "%", "2025", "Ipoteka Bank held 8,7% of sector assets in 2025."),
    F("state_sh", "Share of state-owned banks in total assets", "68,0", "%", "2025", "State-owned banks accounted for 68,0% of total banking assets in 2025."),
    F("fx_sh", "Share of foreign-currency loans", "41,5", "%", "2025", "Foreign-currency loans made up 41,5% of the loan book in 2025."),
    F("banks_n", "Number of commercial banks", "35", "banks", "2025", "There were 35 commercial banks operating in 2025."),
    F("remit_2021", "Personal remittances received", "8,1", "mlrd USD", "2021", "Remittances to Uzbekistan totalled 8,1 billion US dollars in 2021."),
]
CONF = [
    F("profit_cbu", "Banking sector net profit (Central Bank)", "21,4", T, "2025", "According to the Central Bank, net profit of banks was 21,4 trillion soums in 2025."),
    F("profit_stat", "Banking sector net profit (Statistics Agency)", "18,9", T, "2025", "The Statistics Agency estimates banking sector profit at 18,9 trillion soums for 2025."),
]

CORRECT = [
"Total banking assets rose from {{fu:assets_2023}} in {{y:2023}} to {{fu:assets_2024}} in {{y:2024}} and further to {{fu:assets_2025}} in {{y:2025}}.",
"As of {{y:2025}}, the sector's assets stood at {{f:assets_2025}} trillion so'm, while the loan portfolio reached {{fu:loans_2025}}.",
"Bank deposits increased to {{fu:dep_2025}} in {{y:2025}} compared with {{fu:dep_2024}} a year earlier.",
"Credit growth slowed from {{fu:lg_2024}} in {{y:2024}} to {{fu:lg_2025}} in {{y:2025}}, even though the loan book itself kept expanding.",
"Deposit growth, by contrast, accelerated to {{fu:dg_2025}} from {{fu:dg_2024}}.",
"The NPL ratio edged up to {{fu:npl_2025}} from {{fu:npl_2024}}, signalling some deterioration in asset quality.",
"The Central Bank cut the policy rate to {{fu:refi_2025}} from {{fu:refi_2024}} in {{y:2024}}.",
"National Bank of Uzbekistan remained the largest bank by assets with a share of {{fu:sh_nbu}}.",
"SQB was the second-largest lender with {{fu:sh_sqb}} of sector assets, ahead of Kapitalbank ({{fu:sh_kap}}).",
"Kapitalbank, the largest private bank, held {{fu:sh_kap}}, slightly more than Ipoteka Bank's {{fu:sh_ipo}}.",
"The top three banks – NBU, SQB and Kapitalbank – together controlled a substantial part of the market.",
"NBU's share ({{fu:sh_nbu}}) was almost twice that of Ipoteka Bank ({{fu:sh_ipo}}).",
"State-owned banks still accounted for the majority of assets, at {{fu:state_sh}} in {{y:2025}}.",
"Foreign-currency loans made up {{fu:fx_sh}} of the loan book, i.e. less than half.",
"There were {{f:banks_n}} commercial banks operating in the country as of {{y:2025}}.",
"The loan portfolio was considerably larger than the deposit base: {{fu:loans_2025}} versus {{fu:dep_2025}}.",
"Loans exceeded deposits by a wide margin in {{y:2025}} ({{fu:loans_2025}} against {{fu:dep_2025}}).",
"Deposits remained smaller than loans, at {{fu:dep_2025}}.",
"Sector assets grew by roughly 39% over two years, from {{fu:assets_2023}} to {{fu:assets_2025}}.",
"The NPL ratio did not decline in {{y:2025}}; it stood at {{fu:npl_2025}}.",
"Despite monetary easing, the policy rate remained high at {{fu:refi_2025}}.",
"Remittances totalled {{f:remit_2021}} billion US dollars in {{y:2021}}, according to the most recent comparable data.",
"Net profit of the sector was {{fu:profit_cbu}} according to the Central Bank, whereas the Statistics Agency put it at {{fu:profit_stat}}.",
"Estimates of banking profit diverge: the Statistics Agency reports {{fu:profit_stat}}, compared with {{fu:profit_cbu}} in Central Bank data.",
"Bank aktivləri {{y:2023}}-cü ildəki {{fu:assets_2023}}-dan {{y:2025}}-ci ildə {{fu:assets_2025}}-a qədər artıb.",
"Kredit portfeli {{y:2025}}-ci ildə {{fu:loans_2025}} təşkil edib, depozitlər isə {{fu:dep_2025}} olub.",
"Kredit artımı {{fu:lg_2024}}-dən {{fu:lg_2025}}-ə qədər yavaşlayıb.",
"Depozit artımı isə {{fu:dg_2025}}-ə qədər sürətlənib.",
"Problemli kreditlərin payı {{fu:npl_2025}}-ə yüksəlib və azalmayıb.",
"Mərkəzi Bank uçot dərəcəsini {{fu:refi_2025}}-ə endirib.",
"Özbəkistan Milli Bankı {{fu:sh_nbu}} payla sektorun ən böyük bankı olaraq qalır.",
"SQB {{fu:sh_sqb}} payla ikinci ən böyük bankdır.",
"Dövlət banklarının payı {{fu:state_sh}} olub, yəni aktivlərin əksəriyyəti dövlətin nəzarətindədir.",
"Xarici valyutada kreditlərin payı {{fu:fx_sh}} təşkil edib ki, bu da yarıdan azdır.",
"Kapitalbankın payı ({{fu:sh_kap}}) Ipoteka Bankın payından ({{fu:sh_ipo}}) bir qədər çoxdur.",
"Rəqabət mühitindən asılı olaraq bazar payları dəyişə bilər.",
"Sektorun aktivləri {{y:2025}}-ci ildə {{f:assets_2025}} trilyon som təşkil edib.",
"Активы банковской системы выросли до {{fu:assets_2025}} в {{y:2025}} году по сравнению с {{fu:assets_2024}} годом ранее.",
"Темпы роста кредитования замедлились до {{fu:lg_2025}}, а рост депозитов ускорился до {{fu:dg_2025}}.",
"Доля проблемных кредитов увеличилась до {{fu:npl_2025}} с {{fu:npl_2024}}.",
"Центральный банк снизил ключевую ставку до {{fu:refi_2025}}.",
"Национальный банк Узбекистана сохранил лидерство с долей {{fu:sh_nbu}} активов.",
"Депозиты банков составили {{fu:dep_2025}}, что меньше объёма кредитного портфеля ({{fu:loans_2025}}).",
"На долю государственных банков приходилось большинство активов – {{fu:state_sh}}.",
"Кредитный портфель вырос с {{fu:loans_2024}} до {{fu:loans_2025}}.",
"По данным ЦБ, чистая прибыль банков составила {{fu:profit_cbu}}, тогда как Агентство статистики оценивает её в {{fu:profit_stat}}.",
"В стране работали {{f:banks_n}} коммерческих банков.",
"Bankacılık sektörünün aktifleri {{y:2025}} yılında {{fu:assets_2025}} seviyesine yükseldi.",
"Kredi büyümesi {{fu:lg_2025}} seviyesine yavaşlarken mevduat büyümesi {{fu:dg_2025}} ile hızlandı.",
"Takipteki kredi oranı {{fu:npl_2025}} ile bir önceki yıla göre yükseldi.",
"Merkez Bankası politika faizini {{fu:refi_2025}} seviyesine indirdi.",
"NBU, {{fu:sh_nbu}} pay ile sektörün en büyük bankası olmaya devam etti.",
"Kamu bankaları aktiflerin çoğunluğunu ({{fu:state_sh}}) elinde tuttu.",
"Deposits grew faster than loans in {{y:2025}}, with deposit growth of {{fu:dg_2025}} against credit growth of {{fu:lg_2025}}.",
"Loan growth decelerated to {{fu:lg_2025}}, the slowest pace in recent years according to the regulator.",
"Asset quality weakened somewhat: the NPL ratio increased to {{fu:npl_2025}}.",
"Ipoteka Bank's share ({{fu:sh_ipo}}) was smaller than SQB's ({{fu:sh_sqb}}).",
"The sector did not shrink in {{y:2024}}: assets grew to {{fu:assets_2024}}.",
"Compared with the previous year, deposits expanded to {{fu:dep_2025}}.",
"Lending remained the main driver of balance-sheet growth, with the portfolio climbing to {{fu:loans_2025}}.",
"The policy rate was lowered rather than raised, ending {{y:2025}} at {{fu:refi_2025}}.",
"Assets in {{y:2024}} were {{fu:assets_2024}}, which is lower than the {{fu:assets_2025}} recorded in {{y:2025}}.",
"Deposit growth picked up to {{fu:dg_2025}} in {{y:2025}} after {{fu:dg_2024}} in {{y:2024}}.",
"Kapitalbank ranked third by assets with {{fu:sh_kap}}.",
"Ipoteka Bank, with {{fu:sh_ipo}}, is among the top five lenders.",
"Sektorda {{f:banks_n}} kommersiya bankı fəaliyyət göstərir.",
"Mərkəzi Bankın məlumatına görə xalis mənfəət {{fu:profit_cbu}}, Statistika Agentliyinə görə isə {{fu:profit_stat}} olub.",
]

WRONG = [
"Total banking assets fell to {{fu:assets_2025}} in {{y:2025}} from {{fu:assets_2024}}.",
"Deposits declined to {{fu:dep_2025}} in {{y:2025}}.",
"Credit growth accelerated to {{fu:lg_2025}} in {{y:2025}}.",
"Deposit growth slowed to {{fu:dg_2025}} from {{fu:dg_2024}}.",
"The NPL ratio decreased to {{fu:npl_2025}}, pointing to better asset quality.",
"The Central Bank raised the policy rate to {{fu:refi_2025}}.",
"Assets in {{y:2025}} ({{fu:assets_2025}}) were twice as large as in {{y:2023}} ({{fu:assets_2023}}).",
"Loans were three times larger than deposits ({{fu:loans_2025}} vs {{fu:dep_2025}}).",
"SQB, with {{fu:sh_sqb}}, was the largest bank in the country.",
"Kapitalbank is the market leader with a {{fu:sh_kap}} share.",
"Ipoteka Bank's share ({{fu:sh_ipo}}) was larger than Kapitalbank's ({{fu:sh_kap}}).",
"Deposits exceeded loans in {{y:2025}} ({{fu:dep_2025}} vs {{fu:loans_2025}}).",
"Half of all loans are denominated in foreign currency.",
"The majority of the sector's assets belong to private banks.",
"Total assets reached {{fu:assets_2025}} in {{y:2024}}.",
"The NPL ratio stood at {{fu:npl_2024}} in {{y:2025}}.",
"Sector assets amounted to {{f:assets_2025}} billion so'm.",
"Remittances reached {{f:remit_2021}} million dollars.",
"Remittances this year totalled {{fu:remit_2021}}.",
"The latest data show remittances at {{fu:remit_2021}}.",
"Net profit of the banking sector reached {{fu:profit_cbu}} in {{y:2025}}.",
"Bank aktivləri {{y:2025}}-ci ildə {{fu:assets_2025}}-a qədər azalıb.",
"Kredit artımı {{fu:lg_2025}}-ə qədər sürətlənib.",
"Problemli kreditlərin payı {{fu:npl_2025}}-ə qədər azalıb.",
"Kapitalbank {{fu:sh_kap}} payla bazarın lideridir.",
"Активы банков сократились до {{fu:assets_2025}}.",
"Рост депозитов замедлился до {{fu:dg_2025}}.",
"Ipoteka Bank занимает крупнейшую долю рынка – {{fu:sh_ipo}}.",
"Mevduatlar {{fu:dep_2025}} seviyesine geriledi.",
"Merkez Bankası politika faizini {{fu:refi_2025}} seviyesine yükseltti.",
"The loan portfolio shrank to {{fu:loans_2025}} from {{fu:loans_2024}}.",
"NBU's share of {{fu:sh_nbu}} was smaller than SQB's {{fu:sh_sqb}}.",
"Deposits in {{y:2025}} were three times their {{y:2024}} level ({{fu:dep_2025}} vs {{fu:dep_2024}}).",
"Kredit portfeli {{y:2025}}-ci ildə {{f:loans_2025}} milyard som olub.",
"По данным Агентства статистики, прибыль банков составила {{fu:profit_stat}}.",
]

def run(s):
    fs = FIND + (CONF if "profit_" in s else [])
    return V.synthesis_warnings(s, fs)

print("CORRECT", len(CORRECT), "WRONG", len(WRONG))
fp = 0
for s in CORRECT:
    w = run(s)
    if w:
        fp += 1
        print("FP:", s, "\n   ->", w)
miss = 0
for s in WRONG:
    if not run(s):
        miss += 1
        print("MISS:", s)
print("FP", fp, "MISS", miss)
sys.exit(1 if fp or miss else 0)
