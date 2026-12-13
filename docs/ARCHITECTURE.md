# Architecture

## Data flow

```
 Sources                     Connector                         Clients
 company JSON  ─┐
 news feeds    ─┼─▶  stores (Company / News / Model)  ─▶  Toolbox  ─▶  JSON-RPC (stdio | HTTP)  ─▶  AI assistant
 X API v2      ─┤                                                         └▶  GET /api/<tool>   ─▶  web panel
 local models  ─┘
```

- **Reads:** company data file, news index, the user's local models folder, the X API (only with the user's token).
- **Writes:** only the local news index (`NEWS_DB`) during ingestion.
- **Never:** trades, places orders, uploads models, stores article bodies or post text.

## Modules

| Module | Role |
|---|---|
| `store.py` | Loads company data (demo or user file) |
| `news_db.py` | SQLite schema, ingestion that drops body fields, search |
| `models.py` | Local-first model adapter; ticker validated to prevent path traversal |
| `connectors/x_api.py` | Official X API v2 recent search; handles HTTP 429 using `x-rate-limit-reset` |
| `tools.py` | Tool schemas and dispatch |
| `server.py` | MCP JSON-RPC over stdio and HTTP, bearer auth, protected-resource metadata |

## Auth

The HTTP transport accepts `Authorization: Bearer <COCKPIT_TOKEN>` and publishes
`/.well-known/oauth-protected-resource` with the single scope `cockpit.read`, so an
OAuth 2.1 authorization server can be placed in front. Shipping that server is on the roadmap.

## Data shape for your own models

```json
{ "ticker": "DEMO1", "method": "DCF", "as_of": "2026-01-31",
  "assumptions": { "discount_rate": 0.09 },
  "outputs": { "fair_value_per_share": 52.0, "expected_annual_return": 0.11 } }
```
Percentages are fractions (0.09 = 9 %).
