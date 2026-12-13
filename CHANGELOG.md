# Changelog

Older history: `git log` and `tests/RESULTS.md`.

## 0.6.21 (2026-12-13)

- Official APIs: World Bank, Eurostat JSON-stat and UN Comtrade responses are rendered as `country | indicator | period | value` lines, so a quote ties a figure to its labels.
- Hook: rotates the fact-check signing key when a Read, Grep, Glob or Bash call reaches for the key or a receipt file. The hook matcher now includes Read, Grep, Glob and MultiEdit.
- Quality measurement: `tests/eval/quality.py` (expert checklists, coverage, source tiers, corroboration, dropped facts, critique, blind LLM rubric), three new gold questions, plugin version stamped on each measured session.
- Agent accuracy sets: `tests/agents/` (fact-checker semantics, critic).
- CI: GitHub Actions runs the test suite and strict plugin validation.
