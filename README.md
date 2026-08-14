# Federal Register Policy Calendar

An evidence-first, read-only monitor for proposed rules, notices, and structured comment deadlines in the public Federal Register API. It preserves canonical JSON snapshots with SHA-256 hashes, identifies record changes, produces a Markdown briefing, and exports an `.ics` calendar.

## Important limitation

FederalRegister.gov is an informational resource, not the official legal edition. Calendar entries are deliberately labeled **VERIFY deadline**. Always confirm dates and requirements in the official Federal Register PDF before acting. This tool does not submit comments or contact agencies.

## Use

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
frpc check --config config/topics.example.json --store store
frpc report --store store --output POLICY-CALENDAR.md
frpc calendar --store store --output policy-deadlines.ics
```

Open the Markdown report for review. Import the `.ics` file into your calendar only after checking its dates. Customize the example JSON with a stable `id`, search `term`, types (`PRORULE`, `RULE`, or `NOTICE`), and a result limit up to 1,000.

No API key is needed. Each fetched response is preserved under `store/evidence`, while `store/latest` supports comparison and `store/observations.jsonl` records change history. Generated stores and reports are ignored by Git by default.

## Development

```bash
python -m pip install -e '.[dev]'
ruff check .
pytest -q
```

