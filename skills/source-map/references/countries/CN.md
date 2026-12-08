# Çin (CN)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur. Qeyd: `fetch_text.py` çıxışını terminalda simvol sayı ilə kəsmə (`cut -c`, `head -c`): çoxbaytlı heroqlif ortadan bölünüb "�" kimi görünür; sitatı tam çıxışdan köçür.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| NBS (Milli Statistika Bürosu) | https://www.stats.gov.cn/ | ÜDM, VPI, sənaye, pərakəndə, PMI | 1 | işləyir. Son buraxılışlar: `/sj/zxfb/`; buraxılış: `/sj/zxfb/<YYYYMM>/t<YYYYMMDD>_<id>.html` (məs. `/sj/zxfb/202611/t20261109_1965795.html`, oktyabr VPI, rəqəmlər görünür); əlavə XLSX eyni qovluqda: `/sj/zxfb/202611/P020261109323821273144.xlsx` (oxunur). Data bölməsi `/sj/` |
| NBS verilənlər bazası (国家数据) | https://data.stats.gov.cn/ | zaman sıraları | 1 | qismən (JavaScript); `easyquery.htm` sorğusu 403 |
| PBOC (mərkəzi bank) | https://www.pbc.gov.cn/ | pul siyasəti | 1 | işləyir |
| PBOC statistika (调查统计司) | https://www.pbc.gov.cn/diaochatongjisi/116219/index.html | pul kütləsi, kredit, sosial maliyyələşmə | 1 | işləyir (bölmə). İllik data səhifəsi `/diaochatongjisi/116219/116319/2026ntjsj/index.html` açılır, cədvəl linkləri mətnə düşmür |
| CFETS / ChinaMoney | https://www.chinamoney.com.cn/chinese/bkccpr/ | CNY mərkəzi pariteti | 1 | işləyir. JSON: `https://www.chinamoney.com.cn/r/cms/www/chinamoney/data/fx/ccpr.json` (USD/CNY rəqəmi görünür) |
| SAFE (valyuta idarəsi) | https://www.safe.gov.cn/ | ödəniş balansı, ehtiyatlar | 1 | işləyir |
| GACC (gömrük) | http://www.customs.gov.cn/ | xarici ticarət statistikası | 1 | əlçatmaz (412, bot qoruması; `stats.customs.gov.cn` də). İngilis versiyası `http://english.customs.gov.cn/` açılır (qanunlar, elanlar; statistika yox) |
| MOFCOM | https://www.mofcom.gov.cn/ | ticarət siyasəti, XBİ | 1 | işləyir. Data mərkəzi: `https://data.mofcom.gov.cn/` (açılır) |
| GSXT (milli şirkət kredit sistemi) | https://www.gsxt.gov.cn/ | rəsmi şirkət reyestri | 1 | əlçatmaz (403) |
| Qichacha | https://www.qcc.com/ | şirkət məlumatı (kommersiya) | 4 | işləyir (ana səhifə); ətraflı məlumat giriş tələb edir. Tianyancha 419 |
| SAMR (bazar nəzarəti) | https://www.samr.gov.cn/ | şirkət qeydiyyatı, rəqabət | 1 | işləyir |
| NPC qanun bazası (国家法律法规数据库) | https://flk.npc.gov.cn/ | qanunlar | 1 | qismən (JavaScript). `www.npc.gov.cn` TLS handshake xətası |
| gov.cn (Dövlət Şurası) | https://www.gov.cn/zhengce/ | qərarlar, siyasət sənədləri | 1 | işləyir. Son sənədlər: `/zhengce/zuixin/`; ingiliscə `https://english.www.gov.cn/`. `/gongbao/` yönləndirmə səhifəsi qaytarır |
| STA (vergi) | https://www.chinatax.gov.cn/ | vergi siyasəti | 1 | işləyir. Son sənədlər: `/chinatax/n810341/n810755/index.html` |
| CSRC (qiymətli kağızlar) | https://www.csrc.gov.cn/ | kapital bazarı | 1 | işləyir |
| NFRA (maliyyə tənzimləyicisi) | https://www.nfra.gov.cn/ | bank/sığorta | 1 | qismən: yalnız başlıq; daxili səhifə 403 |
| MIIT | https://www.miit.gov.cn/ | sənaye, telekom | 1 | işləyir |
| Şanxay birjası | https://www.sse.com.cn/ | qiymətlər, açıqlamalar | 2 | işləyir. Açıqlamalar: `/disclosure/listedinfo/announcement/` (siyahı JavaScript ola bilər) |
| Şençjen birjası | https://www.szse.cn/ | qiymətlər, açıqlamalar | 2 | işləyir. Açıqlamalar: `/disclosure/listed/notice/index.html` |
| CNINFO (巨潮, rəsmi açıqlama platforması) | https://www.cninfo.com.cn/new/index | listinqli şirkət hesabatları | 2 | işləyir (ana səhifə); `/new/disclosure` 500 |
| Taobao | https://www.taobao.com/ | e-ticarət | 6 | işləyir (ana səhifə) |
| Pinduoduo | https://www.pinduoduo.com/ | e-ticarət | 6 | işləyir (korporativ səhifə) |
| JD.com | https://www.jd.com/ | e-ticarət | 6 | qismən (JavaScript) |
| 58同城 | https://www.58.com/ | elanlar | 6 | işləyir |
| Lianjia, Beike | https://www.lianjia.com/ , https://www.ke.com/ | daşınmaz əmlak | 6 | işləyir (hər ikisi) |
| BOSS直聘, Zhaopin | https://www.zhipin.com/ , https://www.zhaopin.com/ | iş elanları | 6 | işləyir (hər ikisi) |
