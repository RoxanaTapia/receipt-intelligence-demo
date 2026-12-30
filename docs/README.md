# Documentation

## Background

This page is the map of the repository. The [root README](../README.md) is the product overview. Start here when you want to know where code lives and how a receipt becomes an answer.

> **Takeaway:** Visitor UX in `apps/demo/`. Ops in `deploy/`.

---

## Where to find what

```text
.
├── README.md          Client overview and live demo
├── CHANGELOG.md       Unreleased notes for the tidy work
├── AGENTS.md          Tests, layout, and review note
├── DEPLOYMENT.md      Self-host and VPS notes
├── apps/demo/         Visitor UI (FastAPI + Jinja)
├── tests/             Automated tests for that page
├── deploy/            Dockerfile, Compose, Caddy overlays
├── vendor/demo-kit/   Shared header, tokens, fonts, and icons
├── data/receipts/     Runtime receipt JSON
├── .cursor/           Coding and docs conventions
└── docs/              You are here
      product/         Architecture (what runs on the VM)
      screenshots/     60s Loom frames (1920×1080)
```

| Path | Open it for |
|------|-------------|
| [`apps/demo/app.py`](../apps/demo/app.py) | App wiring and route registration |
| [`apps/demo/routes/`](../apps/demo/routes/) | Sample download, live ingest, spending context, Q&A form |
| [`apps/demo/ingest/client.py`](../apps/demo/ingest/client.py) | UX → n8n ingest webhook (Compose network only) |
| [`apps/demo/api/client.py`](../apps/demo/api/client.py) | UX → analytics and questions API |
| [`apps/demo/seed/`](../apps/demo/seed/) | Fictional example receipts for the seeded path |
| [`apps/demo/samples/`](../apps/demo/samples/) | Allowlisted PDF the visitor downloads and uploads |
| [`deploy/Dockerfile`](../deploy/Dockerfile) | App image. Build from the repo root with `docker build -f deploy/Dockerfile .` |
| [`deploy/`](../deploy/) | Compose stack, Caddy overlays, and the seed script |
| [`docs/product/architecture.md`](product/architecture.md) | What runs on the VM |
| [`docs/screenshots/`](screenshots/) | Before/after and storyboard frames for the visitor demo |
| [`DEPLOYMENT.md`](../DEPLOYMENT.md) | Firewall, `.env`, shared-host vs solo Caddy |
| [`AGENTS.md`](../AGENTS.md) | How to run tests and what lives where |
| [`CHANGELOG.md`](../CHANGELOG.md) | Unreleased notes for the tidy work |
| [`tests/`](../tests/) | Automated tests, grouped to match the source |

---

## How a receipt becomes an answer

Two layers: the running services, then the steps that turn a PDF into a spend answer.

### Runtime

The browser never talks to n8n. Caddy terminates HTTPS and edge basic auth. The demo UX calls n8n and the API on the private Docker network. n8n writes categorized JSON to a shared volume; the API reads that same folder.

Deploy picture and sequence: [product/architecture.md](product/architecture.md).

### Pipeline

| Stage | Where | Role |
|-------|-------|------|
| Ingest | n8n | Read the PDF. Fill a receipt schema. Categorize each line. |
| Validate | n8n | Schema and taxonomy checks, with a short retry. |
| Persist | shared volume | Canonical JSON. One store for writer and reader. |
| Analytics | API | Totals by date and category. Deterministic. |
| Answer | API | Route the question, then narrate those totals. |
| Show | `apps/demo/` | Categories, spending bars, and the reply. |

The visitor overview is the [README](../README.md).

---

Self-host steps stay in [DEPLOYMENT.md](../DEPLOYMENT.md). Live demo: [receipt-intelligence.roxanatapia.dev](https://receipt-intelligence.roxanatapia.dev/).
