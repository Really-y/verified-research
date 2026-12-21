"""PMC bot yoxlaması göstərəndə eyni məqalə Europe PMC API-sindən oxunur; başqa bloklanmış saytlara toxunulmur (şəbəkəsiz)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_report as V
V.time.sleep = lambda s: None
BLOCK = (202, "", "BOT YOXLAMASI (CAPTCHA səhifəsi)", "")
calls = []
open_access = True
def once(url, timeout=25, headers=None):
    calls.append(url)
    if "europepmc" in url:
        return (200, "r = .20", "", "<p>r = .20</p>") if open_access else (404, "", "HTTP 404", "")
    return BLOCK
V._fetch_once = once
for u in ("https://pmc.ncbi.nlm.nih.gov/articles/PMC9279878", "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9279878/"):
    calls.clear(); V.EPMC_USED.clear()
    assert V.fetch(u)[:2] == (200, "r = .20") and len(calls) == 2 and "PMC9279878/fullTextXML" in calls[1]
    assert u in V.EPMC_USED
V.EPMC_USED.clear(); calls.clear()
assert V.fetch("https://example.com/articles/PMC9279878")[0] == 202 and not any("europepmc" in c for c in calls)
open_access = False
assert V.fetch("https://pmc.ncbi.nlm.nih.gov/articles/PMC1/")[0] == 202 and not V.EPMC_USED, "açıq olmayan məqalədə bloklama qalmalıdır"
print("europe pmc: OK")
