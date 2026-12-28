# Rəqəm iddialarının siyahıya alınması

Sənə bir bazar hesabatı verilir. Hesabatdakı BÜTÜN faktiki rəqəm iddialarını siyahıya al. Heç nəyi yoxlama, internetə girmə, başqa fayla baxma.

Qaydalar:
1. Bir iddia = bir rəqəm + onun mənası (kim/nə, göstərici, dövr, vahid). Bir sətirdə pay və aptek sayı varsa, bu, İKİ iddiadır. "13,3–18,8%" kimi aralıq bir iddiadır.
2. Eyni iddia mətndə bir neçə yerdə təkrarlanırsa, BİR dəfə yaz. Linki ən yaxşı göstərilən yerdən götür. Eyni göstərici üçün iki fərqli rəqəm varsa, ikisini də yaz.
3. Daxil ETMƏ: tarix və nəşr ili (iddianın özü deyilsə), bölmə/mənbə nömrəsi, müəllifin plan və tövsiyə rəqəmləri (mərhələ müddəti, "10%-dən çox azalırsa dayan", "3–5 hədəf"), hədəf aptek sayı kimi fərziyyələr.
4. `kind`:
   - "source": mənbədən götürülmüş fakt kimi təqdim olunur;
   - "calc": hesabat özü bunun hesablama, təxmin və ya öz çıxarışı olduğunu yazır (TƏXMİN, "bizim hesab", H kodu və s.), yaxud cümlədən açıq görünür ki, başqa rəqəmlərdən hesablanıb.
5. `url`: iddiaya aid mənbənin TAM linki. Link/istinad həmin cümlədə, həmin cədvəl sətrində, cədvəlin başlığında/qeydində və ya bölmənin girişində ("mənbə: ...") ola bilər. "[2]", "A1", "[BCCI]" kimi istinadı mənbələr siyahısından tam linkə çevir. Eyni rəqəm hesabatın başqa yerində linklə verilibsə, o linki yaz. Heç bir yerdə istinad yoxdursa: "" (boş). Təxmin etmə: mənbənin adı çəkilib, amma nə link, nə nömrə varsa, bu da "" sayılır və `note`-da adı yazılır.
6. `claim`: tək başına aydın olan tam cümlə (göstərici, kim, dövr, dəyər, vahid, mənbənin/auditorun adı mətndə varsa o da). Hesabatın üslubunu saxlama, neytral yaz. Kodları (A1, C8) yazma.
7. "calc" üçün `calc_inputs`: hesabatda verilən düstur və ya giriş rəqəmləri (varsa), yoxdursa "".

Nəticəni JSON massivi kimi göstərilən fayla yaz: [{"n":1,"claim":"...","value":"...","kind":"source|calc","url":"...","calc_inputs":"","note":""}]. Sonda hesabatı ikinci dəfə başdan-sona oxu və buraxılan rəqəmləri əlavə et. Python ilə faylın düzgün JSON olduğunu yoxla. Cavabında yalnız sayı yaz.
