# Hesablama iddialarının arifmetikası

Hər sətir hesabatın özünün hesabladığı və ya təxmin etdiyi rəqəmdir: `claim`, `value`, `calc_inputs`. Etiket:
- `düz`: verilən giriş rəqəmləri ilə nəticə alınır (yuvarlaqlaşdırma daxil, ±1%-ə qədər fərq olar);
- `yanlış`: verilən girişlərlə başqa nəticə alınır (öz nəticəni yaz);
- `yoxlanmaz`: giriş rəqəmləri və ya düstur verilməyib və iddiadan aydın deyil.
Giriş rəqəmi `calc_inputs`-da yoxdursa, amma batch-dəki başqa iddialardan və ya iddianın öz mətnindən birmənalı alınırsa, istifadə et və bunu `why`-da yaz. Ümumi köməkçi faktlar: 2025 Vi-ORTIS pərakəndə bazarı 667,7 mlrd tenge; Proxima 2025: bütün səbət 983,1, dərman 754,7 mlrd, ümumi istehlak 1,3 trln; şəbəkə/müstəqil aptek (Vi-ORTIS) 4 522 / 4 252, 2024-də 4 209 / 4 324; pay 76,3% / 23,7%; şəbəkələr (pay, aptek 2025 sonu, illik artım): Zerde 11,64% 471 +127; Biosfera 7,59% 456 +45; Rauza-ADE 7,45% 230 +67; Apteki so sklada 6,2% 505 +181; Murat Farm 3,07% 80 +7; Europharma 2,59% 186 −4; Farmakom 2,52% 124 +9; Sadıxan 2,51% 109 −17; Hippokrat 1,36% 63 +13; aptek sayı Almatı 1170, Astana 837, Şımkənt 692.
Hər hesabı Python (`-I`) ilə apar. Yalnız bu faylı və batch faylını oxu. Nəticə: [{"id":..., "label":"...", "why":"...", "result":"..."}], hər id üçün düz bir sətir. Cavabda sayları və `yanlış` olanları yaz.
