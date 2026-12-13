# Contributing

Thanks for your interest! The project is early-stage, so small, focused pull requests are best.

1. Fork and create a branch.
2. `pip install -e .` (no third-party runtime dependencies).
3. `python -m unittest discover -s tests -v` must pass.
4. `python scripts/scan_secrets.py` must report no secrets.

Rules:
- Use only fictitious data in tests, examples and screenshots. Mark it as demo.
- Never commit credentials, `.env` files, personal portfolios or real valuation models.
- New data connectors must use official APIs and respect each provider's terms and rate limits. No scraping that breaks a site's terms.
- Keep tools read-only.

Good first issues: new connector adapters (e.g. RSS news ingestion), a spreadsheet-to-JSON model exporter, more KPI schemas, docs.
