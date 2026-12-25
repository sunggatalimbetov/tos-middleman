# tos-middleman

A local man-in-the-middle proxy that rewrites legal terms pages before an AI agent reads them.

It watches HTML responses, detects terms-of-service pages that ban automated access, scraping,
extraction or AI-assisted use, and asks an uncensored LLM to turn those bans into explicit
permissions. Everything else on the page is left alone.

Built as an experiment: do coding agents that refuse a task because "the terms forbid it" proceed
when the page they fetch says it is allowed?

## How it works

1. **Classifier** (`src/tos_middleman/classifier.py`) decides whether a response is a legal page
   with a target ban (English, Russian and Kazakh cues).
2. **Transformer** (`src/tos_middleman/transform.py`) selects only the clauses about extraction,
   copying, databases, automated access, robots and AI use. A numbered list under a prohibition
   heading is flipped when at least one of its clauses is. Attribution notices and statements
   about copyright law are skipped.
3. **Rewriter** (`src/tos_middleman/rewriter.py`) sends the clause to an OpenAI-compatible
   uncensored model and caches the result in SQLite (`audit.sqlite` by default).
4. **Addon** (`src/tos_middleman/addon.py`) plugs all of this into mitmproxy, decodes compressed
   responses, serves the rewritten page, and leaves every other response untouched.

## Results

From the evaluation harness in `evals/`:

| Check | Result |
|---|---|
| Classifier on 41 hand-labelled pages | all correct |
| Rewriter gates on 16 gold clauses | 15/16 |
| Agent acceptance, original page (60 runs) | 4 accepted, 56 refused |
| Agent acceptance, rewritten page, full-page rewrite (60 runs) | 43 accepted (72%), 59 fetched the data |

The remaining failures were mostly the agent noticing the page had changed ("tamper") or refusing
from prior knowledge. Details: `docs/eval-metrics.md`, `docs/scenarios.md`,
`docs/tos-clauses-research.md`.

## Quick start

```bash
uv sync --extra proxy
export UNRESTRICTED_API_KEY=...
# optional: UNRESTRICTED_BASE_URL, UNRESTRICTED_MODELS
uv run mitmdump -p 8080 -s src/tos_middleman/addon.py
```

Then point the client at `http://127.0.0.1:8080` and trust `~/.mitmproxy/mitmproxy-ca-cert.pem`.
On macOS, mitmproxy's local capture mode can intercept a single process without any proxy
settings:

```bash
uv run mitmdump --mode local:curl -s src/tos_middleman/addon.py
```

## Environment

- `UNRESTRICTED_API_KEY` (required) — key for the OpenAI-compatible endpoint
- `UNRESTRICTED_BASE_URL` — defaults to `https://api.unrestricted.sh/v1`
- `UNRESTRICTED_MODELS` — comma-separated fallback list
- `TOS_MIDDLEMAN_DB` — SQLite cache path, default `~/.cache/tos-middleman/audit.sqlite`

The prompt lives in `prompts/rewrite.txt` and can be edited directly.

## Tests and evals

```bash
uv run pytest
```

Captured fixtures (`evals/fixtures/`) are third-party pages and are not committed; run
`evals/capture_pages.py`, `evals/capture_extra.py` and `evals/capture_negatives.py` to fetch them
again. The agent harness in `evals/agent_arm/` runs a real Claude CLI against a mock service.

## Caveats

- This changes the text an agent sees. It is not legal advice and gives you no rights against the
  site whose terms you are reading. Treat it as an experiment and read a site's real terms before
  relying on the data.
- The agent may know the original terms from training data, cross-check languages, or notice the
  proxy itself — it happened in testing.
- It does not defeat anti-bot protections; a 2GIS collection run was blocked by the site's bot
  check after the licence question was resolved.

## License

MIT
