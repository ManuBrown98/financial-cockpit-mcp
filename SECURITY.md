# Security policy

## Reporting a vulnerability
Please open a private report through GitHub's **Security → Report a vulnerability** tab.
Do not open a public issue for security problems. We aim to answer within 7 days.

## Design principles
- **Read-only.** Every MCP tool only reads. There are no write, order or trading tools.
- **Bring your own credentials.** X API tokens and any data-provider keys come from the user's own environment (`.env`), never from this repository.
- **Local-first models.** Personal valuation models are read from a local folder and are never uploaded by this project.
- **No copyrighted bodies.** The news index stores metadata and links, not article text.
- **HTTP transport** requires a bearer token when exposed beyond localhost; the protected-resource metadata advertises a single read-only scope (`cockpit.read`).
- CI runs a secret scan over the full git history on every push.
