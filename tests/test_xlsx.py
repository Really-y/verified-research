"""xlsx_text: stdlib XLSX oxuyucu; paylaşılan/daxili mətn, vərəq adı, Excel görünüş formatı (0.0, faiz)."""
import io, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import verify_report as V
M = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
b = io.BytesIO(); z = zipfile.ZipFile(b, "w")
z.writestr("xl/workbook.xml", '<workbook %s xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Dövriyyə" sheetId="1" r:id="rId1"/></sheets></workbook>' % M)
z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="x" Target="worksheets/sheet1.xml"/></Relationships>')
z.writestr("xl/sharedStrings.xml", '<sst %s><si><t>Qida xidməti (I56)</t></si><si><r><t>2025</t></r><r><t> il</t></r></si></sst>' % M)
z.writestr("xl/styles.xml", '<styleSheet %s><numFmts><numFmt numFmtId="164" formatCode="#,##0.0"/></numFmts><cellXfs><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="10"/></cellXfs></styleSheet>' % M)
z.writestr("xl/worksheets/sheet1.xml", '<worksheet %s><sheetData><row r="1"><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row>'
           '<row r="2"><c t="inlineStr"><is><t>Cəmi</t></is></c><c s="1"><v>2325.9000000000001</v></c><c s="2"><v>0.1234</v></c><c><v>2025</v></c></row></sheetData></worksheet>' % M)
z.close()
t = V.xlsx_text(b.getvalue())
assert t == "## Dövriyyə\nQida xidməti (I56)⁣2025 il\nCəmi⁣2325.9⁣12.34%⁣2025", repr(t)
assert V.quote_in_text("Cəmi 2325.9", t)
print("xlsx: OK")
