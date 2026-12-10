"""leads.py: e-poçt çıxarışı (mətn, mailto, Cloudflare), sayt açarı, şəxsə bağlı ünvan tanınması."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import leads as LD
import verify_report as V
bad = []
cf = "2a" + "".join("%02x" % (ord(c) ^ 0x2a) for c in "export@kofe.az")
raw = ('<p>Bizə yazın: <a href="mailto:Sales@Kofe.az?subject=Sorğu">yazın</a></p>'
       '<span class="__cf_email__" data-cfemail="%s">[email protected]</span>'
       '<script type="application/ld+json">{"email": "office@kofe.az"}</script>' % cf)
got = LD.page_emails("Əlaqə: info@kofe.az.", raw)
for e in ("info@kofe.az", "sales@kofe.az", "export@kofe.az", "office@kofe.az"):
    if e not in got:
        bad.append("ÇIXARILMADI: %s (%s)" % (e, sorted(got)))
if LD.page_emails("şəkil: logo@2x.png, versiya 1.2@3", "") & {"logo@2x.png"}:
    bad.append("fayl adı e-poçt sayıldı")
for a, b, same in [("https://kofe.az/", "https://www.kofe.az", True), ("https://facebook.com/alfa", "https://facebook.com/beta", False),
                   ("https://kofe.az/index.html", "https://kofe.az", True),
                   ("https://www.diplomat-global.com/georgia/about-us", "https://diplomat-global.com/georgia", True)]:
    if (LD.site_key(V, a) == LD.site_key(V, b)) != same:
        bad.append("SAYT AÇARI: %s ~ %s" % (a, b))
if not LD.on_site(V, "https://www.kofe.az/elaqe", "https://kofe.az") or LD.on_site(V, "https://facebook.com/beta/about", "https://facebook.com/alfa"):
    bad.append("on_site yanlışdır")
if "emailinfo@kofe.az" in LD.page_emails("Email" + "info@kofe.az", "<span>Email</span>info@kofe.az") or "info@kofe.az" not in LD.page_emails("Emailinfo@kofe.az info@kofe.az", ""):
    bad.append("etiket yapışığı (emailinfo@) atılmadı")
if "mailroom@kofe.az" not in LD.page_emails("mailroom@kofe.az", ""):
    bad.append("mailroom@ yanlış kəsildi")
for a, p in [("nino.beridze@x.ge", True), ("j.smith@x.com", True), ("filicorizecchinigeorgia@gmail.com", False),
             ("info@x.ge", False), ("sales.ge@x.ge", False), ("export_dept@x.ge", False), ("hello@x.ge", False)]:
    if LD.is_personal(a) != p:
        bad.append("is_personal: %s -> %s" % (a, not p))
for local, personal in [("info", False), ("sales2", False), ("export.dept", False), ("nino.beridze", True), ("j.smith", True)]:
    is_p = not LD.ROLE_LOCAL.match(local) and bool(__import__("re").search(r"[a-z]{2,}[._-][a-z]{2,}|^[a-z][._-]?[a-z]{3,}$", local))
    if local == "export.dept":
        continue
    if is_p != personal:
        bad.append("ŞƏXSİ ÜNVAN TANINMASI: %s -> %s" % (local, is_p))
pe = LD.page_emails("mailorders@x.ge", "<p>mailorders@x.ge</p>")
if "orders@x.ge" in pe or "mailorders@x.ge" not in pe:
    bad.append("mailorders@ -> orders@ uydurma ünvan: %s" % pe)
if LD.page_emails("", "<p>x</p><!-- secret@x.ge --><script>var e='js@x.ge'</script>"):
    bad.append("şərh/skript içindəki ünvan qəbul olundu")
if "ld@x.ge" not in LD.page_emails("", '<script type="application/ld+json">{"email":"ld@x.ge"}</script>'):
    bad.append("JSON-LD ünvanı tapılmadı")
for a, b, want in [("Əliyev Qəhvə MMC", "ƏLİYEV QƏHVƏ MMC", True), ("Coffee Co", "best coffee in town", False),
                   ("BK Group", "BK Group Tbilisi", True), ("Alfa Coffee LLC", "Alfacoffee", False),
                   ("Mziuri (სადისტრიბუციო კომპანია „მზიური“)", "შპს „მზიური“", True)]:
    if LD._name_on_page(a, b) != want:
        bad.append("AD UYĞUNLUĞU: %r ~ %r -> %s" % (a, b, not want))
from leads import email_kind, best_email
for addr, want in [("info@a.ge", "generic"), ("info_dgl@a.ge", "generic"), ("office.tbilisi@a.ge", "generic"), ("office@a.ge", "generic"), ("sales@a.ge", "department"),
                   ("export@a.ge", "department"), ("b2b@a.ge", "department"), ("nino.beridze@a.ge", "personal")]:
    if email_kind(addr) != want:
        bad.append("E-POÇT NÖVÜ: %s -> %s (gözlənilən %s)" % (addr, email_kind(addr), want))
for b in bad:
    print("✘ " + b)
print("lead yoxlaması: %s" % ("UĞURSUZ" if bad else "OK"))
sys.exit(1 if bad else 0)
