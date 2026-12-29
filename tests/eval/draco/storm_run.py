"""STORM wiki axını öz standart parametrləri ilə; model: körpü, axtarış: SearXNG. storm_run.py PORT QUESTION_FILE OUT"""
import sys, json, glob, os
sys.path.insert(0, "/home/user/vr-arms/storm-src")
from knowledge_storm import STORMWikiRunnerArguments, STORMWikiRunner, STORMWikiLMConfigs
from knowledge_storm.lm import LitellmModel
from knowledge_storm.rm import SearXNG
from knowledge_storm.utils import WebPageHelper
class PageRM(SearXNG):   # SearXNG yalnız qısa parça qaytarır; səhifə mətni STORM-un öz WebPageHelper-i ilə oxunur (SerperRM-dəki kimi)
    helper = WebPageHelper(min_char_count=150, snippet_chunk_size=1000, max_thread_num=8)
    def forward(self, query_or_queries, exclude_urls=[]):
        rows = super().forward(query_or_queries, exclude_urls)
        got = self.helper.urls_to_snippets([r["url"] for r in rows])
        for r in rows:
            if r["url"] in got: r["snippets"] = got[r["url"]]["snippets"]
        return rows
port, q, out = sys.argv[1], open(sys.argv[2]).read().strip(), sys.argv[3]
c = STORMWikiLMConfigs()
mk = lambda n: LitellmModel(model="openai/claude", api_key="x", api_base="http://127.0.0.1:%s/v1" % port, max_tokens=n)
c.set_conv_simulator_lm(mk(500)); c.set_question_asker_lm(mk(500)); c.set_outline_gen_lm(mk(400)); c.set_article_gen_lm(mk(700)); c.set_article_polish_lm(mk(4000))
a = STORMWikiRunnerArguments(output_dir=out, max_conv_turn=3, max_perspective=3, search_top_k=3, max_thread_num=3)
r = STORMWikiRunner(a, c, PageRM(searxng_api_url="http://127.0.0.1:%s/search" % port, k=3))
r.run(topic=q, do_research=True, do_generate_outline=True, do_generate_article=True, do_polish_article=True); r.post_run(); r.summary()
d = os.path.dirname(glob.glob(out + "/*/storm_gen_article_polished.txt")[0]); t = open(d + "/storm_gen_article_polished.txt").read()
u = json.load(open(d + "/url_to_info.json")); ix = u.get("url_to_unified_index", {})
src = "\n".join("%d. [%s](%s)" % (i, (u["url_to_info"].get(k) or {}).get("title", k), k) for k, i in sorted(ix.items(), key=lambda x: x[1]))
open(os.path.join(os.path.dirname(out.rstrip("/")), "report.md"), "w").write(t + "\n\n## References\n\n" + src + "\n")
