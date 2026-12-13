# financial-cockpit-mcp

**A read-only MCP connector that lets AI assistants reason over company fundamentals, news, X market signals and _your own_ valuation models — without locking those models inside a closed platform.**

> Status: **early stage (v0.1).** This is the open, generic core of a tool the author uses every day for personal investment research. It has no other users yet. Everything in this repository runs on fictitious demo data.

## The problem

Individual investors keep their thinking in many places: spreadsheets with their own valuation models, filings, news sites, and posts on X. AI assistants are good at connecting those pieces, but today you either paste data by hand or hand your models to a closed platform.

`financial-cockpit-mcp` exposes that information to any assistant that speaks the [Model Context Protocol](https://modelcontextprotocol.io), through **read-only** tools, while your models stay on your machine.

## Architecture

```
  SOURCES (yours)              CONNECTOR (this repo)              CLIENTS
 ┌───────────────────┐       ┌───────────────────────────┐     ┌──────────────────┐
 │ Company data JSON │──────▶│ CompanyStore              │     │ AI assistant     │
 │ (filings, results,│       │                           │     │ (any MCP client) │
 │  consensus)       │       │ Toolbox: 8 read-only tools│◀───▶│  stdio or HTTP   │
 ├───────────────────┤       │                           │     ├──────────────────┤
 │ News feeds        │──────▶│ NewsDB (SQLite, metadata  │     │ Web panel (demo) │
 │ (links only)      │       │  + links, no bodies)      │◀───▶│  GET /api/...    │
 ├───────────────────┤       │                           │     └──────────────────┘
 │ X API v2          │──────▶│ XClient (your token,      │
 │ (your credentials)│       │  rate-limit aware)        │       Auth: bearer token,
 ├───────────────────┤       │                           │       scope cockpit.read
 │ Your models folder│──────▶│ ModelStore (local-first,  │
 │ (<TICKER>.json)   │       │  never uploaded)          │
 └───────────────────┘       └───────────────────────────┘
```

More detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## MCP tools

| Tool | What it returns |
|---|---|
| `list_companies` | Companies available in the connector |
| `company_profile` | Name, sector, currency, short profile |
| `results` | Reported results by fiscal period |
| `segments_kpis` | Revenue by segment and operating KPIs |
| `consensus` | Analyst consensus snapshot (target, rating, forward estimates) |
| `user_model` | **Your** valuation model, read locally, tagged `user_local_model` |
| `news` | News metadata and links, searchable by ticker or keyword |
| `x_signals` | Recent posts mentioning the cashtag via the official X API |

All tools are read-only. Missing data is returned as `null` or with a `reason`, never as zero.

## How the pieces combine

Ask your assistant: *"Compare DEMO1's consensus target with my own model, and tell me whether this week's news or X activity changes anything."* The assistant calls `consensus`, `user_model`, `news` and `x_signals`, and answers with each source kept separate — analyst numbers are never mixed with your assumptions.

## X post history → consensus and estimates (in development)

The author's private setup already keeps, for each company, a history of posts from a curated list of X accounts (analysts, industry experts, company insiders' public statements). The next step, now being built, is to turn that history into **community-driven consensus and estimates**:

1. Collect posts per company from user-chosen accounts through the official X API (your own credentials).
2. Extract the numbers people state (revenue, margins, EPS, targets), with the post link as the source.
3. Aggregate them into a dated consensus and estimate series, kept separate from analyst consensus and from your own model.
4. Track revisions over time, so an assistant can tell whether the crowd is moving ahead of the official numbers.

In this repository today, `x_signals` returns recent posts with links and metrics; the extraction and aggregation steps are on the roadmap below.

## Quick start (demo, no credentials needed)

```bash
git clone https://github.com/ManuBrown98/financial-cockpit-mcp
cd financial-cockpit-mcp
pip install -e .

# MCP over stdio (point your MCP client at this command)
python -m financial_cockpit.server

# or HTTP + demo web panel at http://127.0.0.1:8765
python -m financial_cockpit.server --http 8765
```

Example MCP client config:

```json
{ "mcpServers": { "financial-cockpit": { "command": "python", "args": ["-m", "financial_cockpit.server"] } } }
```

## Using your own data

Copy `.env.example` to `.env` and set:
- `COCKPIT_DEMO=0`, `COCKPIT_COMPANIES=/path/to/companies.json`
- `MODELS_DIR=/path/to/your/models` — one `<TICKER>.json` per company ([example](examples/models/DEMO1.json))
- `X_BEARER_TOKEN` — your own X API credentials (optional)
- `COCKPIT_TOKEN` — required before exposing the HTTP transport beyond localhost

## Roadmap

- [ ] Build consensus and estimate series from X post history (extraction, aggregation, revisions)
- [ ] Full OAuth 2.1 authorization server (PKCE, dynamic client registration) with read-only scope
- [ ] Ingestion adapters: SEC XBRL filings, RSS news feeds
- [ ] Spreadsheet / Google Sheets → model JSON exporter
- [ ] Point-in-time snapshots so answers cite their data cut-off date
- [ ] Packaged release on PyPI

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Use fictitious data only.

## License

MIT — see [LICENSE](LICENSE).

---

## En español

`financial-cockpit-mcp` es un conector MCP de solo lectura que permite a un asistente de IA cruzar datos de empresas, noticias, señales de X y **tus propios modelos de valoración**, sin encerrarlos en una plataforma cerrada. Los modelos se leen de una carpeta local y no se suben a ningún servidor. Las noticias se guardan como metadatos y enlaces, sin el texto del artículo. X se consulta con la API oficial y las credenciales de cada usuario. En desarrollo: construir consenso y estimaciones a partir del histórico de posts de cuentas elegidas en X.

Es un proyecto en fase temprana: el núcleo genérico de una herramienta que el autor usa a diario para su análisis personal, publicado con datos ficticios. Para probarlo: `pip install -e .` y `python -m financial_cockpit.server --http 8765`.
