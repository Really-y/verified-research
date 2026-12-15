---
name: research-tools
description: Use to choose which tool to use for a research step - web search, public APIs, scraping, surveys or interviews - to find the free route before a paid one, and to set up or check SearXNG multi-engine search.
---

# Alətlər

Cədvəl: [references/tools.md](references/tools.md). Defolt olaraq pulsuz yolu seç. Pullu alət yalnız iş qovluğundakı `.env`-də açarı varsa istifadə olunur.

**SearXNG (çox motorlu axtarış):** vəziyyət `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searxng_setup.py" --status`. Qurmaq və ya işə salmaq üçün `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/searxng_setup.py"` işlət (Bash timeout 600000): Docker varsa konteyner qurur, yoxdursa SearXNG-ni ayrıca Python venv-də (təxminən 200 MB) quraşdırır. Docker-in özünü quraşdırma. İstifadəçi `VERIFIED_RESEARCH_SEARXNG=off` təyin edibsə, qurma. Eyni əmr RustXNG-ni də (`full` profili, ikinci mənbə) qurur; `searx_search.py` işləyirsə onu avtomatik əlavə edir. İmtina: `VERIFIED_RESEARCH_RUSTXNG=off`.

Əlçatmaz alət üçün nəticə uydurma: hesabatın "Boşluqlar" bölməsində "bu data üçün X aləti lazımdır" yaz.

İnsanın icra etdiyi işlər (sorğu, müsahibə, mystery shopping) üçün agent sual dəstini və yoxlama vərəqini hazırlayır, toplanmış cavabları (CSV, transkript) təhlil edir.
