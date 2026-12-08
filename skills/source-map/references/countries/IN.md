# Hindistan (IN)

Yoxlanılıb: 2026-12-08. Hər URL həmin gün `fetch_text.py` ilə canlı açılıb (bir yükləmə); real sessiya statistikası hələ yoxdur.

| Qurum | URL | Hansı data | Səviyyə | Status |
|---|---|---|---|---|
| MoSPI (milli statistika) | https://www.mospi.gov.in/ | ÜDM, VPI, IIP, PLFS | 1 | qismən: ana səhifə JavaScript. Press-reliz PDF-ləri oxunur: `/uploads/latestreleasesfiles/<id>-Press%20Release%20for%20the%20month%20of%20September,%202026.pdf`, `/uploads/PressRelease/CPI%20Press%20Release%20of%20April%202026.pdf` (VPI baza 2024=100, rəqəmlər görünür) |
| MoSPI API | https://api.mospi.gov.in/API/CPI%20API%20User%20Manual.pdf | VPI qrup/məhsul indeksləri (`/api/getCPIIndex`, `/api/getItemIndex`) | 1 | qismən: təlimat oxunur; API qeydiyyat + token tələb edir (tokensiz ilk 10 qeyd), `api/getCPIIndex` GET ilə JS səhifə qaytardı. `esankhyiki.mospi.gov.in` JavaScript; `cpi.mospi.gov.in` bağlantı kəsildi |
| RBI (mərkəzi bank) | https://www.rbi.org.in/ | pul siyasəti, faiz, bank | 1 | işləyir. Press-relizlər: `/Scripts/BS_PressReleaseDisplay.aspx?prid=<id>` (məs. `prid=64146`, pul bazarı əməliyyatları, rəqəmlər görünür); Handbook: `/Scripts/AnnualPublications.aspx?head=Handbook%20of%20Statistics%20on%20Indian%20Economy`; WSS: `/Scripts/BS_ViewWssExtractdata.aspx` |
| RBI DBIE | https://data.rbi.org.in/DBIE/ | zaman sıraları | 1 | qismən (JavaScript) |
| RBI istinad məzənnəsi | https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx | INR məzənnəsi | 1 | qismən: forma açılır, rəqəmlər POST tələb edir |
| TRADESTAT (Ticarət Nazirliyi) | https://tradestat.commerce.gov.in/ | ixrac/idxal (məhsul, ölkə) | 1 | qismən: səhifə açılır (son yenilənmə tarixi görünür), hesabatlar forma ilə; `/eidb/default.asp` 404 |
| DGCI&S | https://www.dgciskol.gov.in/ | ticarət statistikası | 1 | qismən (JavaScript) |
| Ticarət Nazirliyi | https://commerce.gov.in/ | ticarət siyasəti | 1 | qismən (JavaScript) |
| MCA (şirkət reyestri) | https://www.mca.gov.in/ | şirkət master data | 1 | əlçatmaz (403; bütün yollar) |
| India Code | https://indiacode.gov.in/ | qanunlar | 1 | qismən: yalnız başlıq; köhnə `indiacode.nic.in` yeni domenə yönləndirir |
| eGazette | https://egazette.gov.in/ | rəsmi qəzet | 1 | əlçatmaz (TLS sertifikat xətası) |
| Gəlir Vergisi Departamenti | https://www.incometax.gov.in/iec/foportal/ | gəlir vergisi | 1 | işləyir |
| GST portalı | https://www.gst.gov.in/ | GST | 1 | işləyir (ana səhifə) |
| CBIC (dolayı vergi, gömrük) | https://www.cbic.gov.in/ | gömrük, GST qaydaları | 1 | əlçatmaz (TLS sertifikat xətası) |
| SEBI | https://www.sebi.gov.in/ | kapital bazarı | 1 | işləyir. Sirkulyarlar: `/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=7&smid=0` |
| TRAI | https://www.trai.gov.in/ | telekom | 1 | işləyir |
| CCI | https://www.cci.gov.in/ | rəqabət | 1 | işləyir |
| PIB (hökumət press-relizləri) | https://pib.gov.in/ | nazirlik press-relizləri | 2 | işləyir. Reliz: `/PressReleasePage.aspx?PRID=<id>` (dil reliz versiyasından asılıdır) |
| BSE | https://www.bseindia.com/ | qiymətlər, açıqlamalar | 2 | qismən: ana səhifə açılır, açıqlamalar (`/corporates/ann.html`) JavaScript; API 403 |
| NSE | https://www.nseindia.com/ | qiymətlər, açıqlamalar | 2 | əlçatmaz (403) |
| Flipkart | https://www.flipkart.com/ | e-ticarət | 6 | işləyir (ana səhifə) |
| Amazon.in | https://www.amazon.in/ | e-ticarət | 6 | işləyir (ana səhifə) |
| MagicBricks | https://www.magicbricks.com/ | daşınmaz əmlak | 6 | işləyir |
| Naukri | https://www.naukri.com/ | iş elanları | 6 | qismən (JavaScript) |
| 99acres | https://www.99acres.com/ | daşınmaz əmlak | 6 | əlçatmaz (403) |
| OLX India | https://www.olx.in/ | elanlar | 6 | əlçatmaz (timeout) |
| Indeed India, foundit | https://www.indeed.co.in/ , https://www.foundit.in/ | iş elanları | 6 | əlçatmaz (403; hər ikisi) |
| data.gov.in | https://www.data.gov.in/ | açıq data | 2 | əlçatmaz (503) |
