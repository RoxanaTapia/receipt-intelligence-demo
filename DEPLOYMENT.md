# Running the stack

Operator steps for standing this demo up. The visitor page is the [README](README.md).

Docker Compose runs n8n (it writes the receipt JSON) and the API (it reads that folder), with HTTPS at the edge when you want the demo public.

Product overview: [README](README.md). What runs where: [docs/product/architecture.md](docs/product/architecture.md).

Live demo: [receipt-intelligence.roxanatapia.dev](https://receipt-intelligence.roxanatapia.dev/)

## Which path

| Path | When | Compose files | Who owns 80/443 |
|------|------|---------------|-----------------|
| **[Shared host](#shared-host)** | Another reverse proxy already owns 80/443 | base + `docker-compose.shared-edge.yml` | The existing reverse proxy. Do not start this repo's Caddy. |
| **[Solo host](#solo-host)** | A Linux host with Docker for this demo only | base + `docker-compose.caddy.yml` | This repo's Caddy |

Publish only ports 22, 80, and 443. App ports stay off the public internet. When a reverse proxy already owns 80 and 443, do not run a second Caddy from this repo.

## What you need

| Requirement | Notes |
|-------------|-------|
| **Docker 24+** | Compose v2 plugin (`docker compose`) |
| **git** | This repo, plus a sibling clone of the API |
| **SSH access** | A Linux host with Docker (Ubuntu or Debian) |
| **Outbound internet** | Image pulls, and automatic TLS when you have a domain |
| **Domain (optional)** | Needed for automatic TLS. Otherwise use [an IP address first](#an-ip-address-before-a-domain). |

Creating the host, and pointing DNS at it, is done by hand.

## Host and ports

A Linux host with Docker is enough. Leave room for images and for receipt JSON under `data/receipts/`.

| Port | Public? | Role |
|------|---------|------|
| **22** | Yes | SSH |
| **80** | Yes | HTTP, for certificate checks and the redirect to HTTPS |
| **443** | Yes | HTTPS |
| **8000** | No | API. Compose network only |
| **5678** | No | n8n. Compose network only |
| **8080** | No | Visitor page. Compose network only |

A local run without Caddy still publishes the API, n8n, and the page on the host. See [On your machine](#on-your-machine). The Caddy and shared-host files remove those host publishes with `ports: !override []`.

## Environment

The HTTPS paths set these in `.env` once. The solo path shows the copy from `.env.example`.

```bash
N8N_BASIC_AUTH_PASSWORD=change-me-strong
ANTHROPIC_API_KEY=          # for a receipt read, and for a question the page sends on

COMPOSE_PROJECT_NAME=receipt-intelligence-demo
N8N_PROTOCOL=https
N8N_BASIC_AUTH_ACTIVE=false
```

Each path below adds its own hostnames. Use yours.

### Demo usage limits

Questions answered from the receipts on the page are not limited.

Two kinds of work call a model, so they are limited:

- A question the page sends on. That happens when the page has no receipts, and it makes two model calls.
- A new read of the sample receipt.

Each visitor can do a few of these in any 60 minutes. The whole demo can do a larger number in one calendar day (UTC). The counts are kept in a file beside the receipt JSON (`data/receipts/.demo-usage.sqlite`), so a restart does not clear the day.

Visitors are told apart by the address the reverse proxy sends in `X-Forwarded-For`. Caddy already sets this. The useful address is the last one in that header, which is the visitor the proxy accepted. If the header is missing, the browser session is used instead.

A sample receipt already saved for that browser is shown again without a new read, and it does not count.

When a limit is reached, the page says: "This demo has reached its limit for now. Please try again later, or book a short call and I'll walk you through it."

Leave the settings unset to use the defaults. Set them in `.env` when you want different numbers, then recreate the `ux` service.

| Setting | Default | What it limits |
|---------|---------|----------------|
| `DEMO_VISITOR_AI_QUESTIONS_PER_HOUR` | 8 | Model questions for one visitor in any 60 minutes |
| `DEMO_VISITOR_SAMPLE_READS_PER_HOUR` | 4 | Sample reads for one visitor in any 60 minutes |
| `DEMO_AI_QUESTIONS_PER_DAY` | 60 | Model questions for every visitor in a UTC day |
| `DEMO_SAMPLE_READS_PER_DAY` | 40 | Sample reads for every visitor in a UTC day |

## Shared host

Use this when another reverse proxy already terminates TLS. Receipt containers join the Docker network `edge`. That proxy reaches them by the aliases below. TLS and basic auth stay in the existing proxy's own config.

Do not run `deploy/docker-compose.caddy.yml` on that host. It will fight the existing proxy for ports 80 and 443.

### 1. Network (once)

```bash
docker network create edge   # ignore the error if it already exists
```

### 2. Path settings

Same sibling layout as the solo path. Shared keys are in [Environment](#environment). On a shared host, add these. The names below are placeholders. Use your own.

```bash
# Public URL behind the existing reverse proxy. n8n is on its own host, at the root path.
# Point DNS for both names at this host.
N8N_HOST=n8n.example.com
N8N_PATH=/
WEBHOOK_URL=https://n8n.example.com/
N8N_EDITOR_BASE_URL=https://n8n.example.com/
N8N_PROXY_HOPS=1
```

Use `N8N_PATH=/` (not empty) on that host so editor assets are absolute (`/assets/…`). An empty path makes relative `assets/…` URLs that come back as HTML on `/home/workflows`, which is a blank page after login.

Leave `SITE_ADDRESS`, `ACME_EMAIL`, and `CADDYFILE` unset in this repo's `.env`. TLS and basic auth live in the existing reverse proxy, not here.

### 3. Seed, then start on `edge`

```bash
./deploy/seed-demo-data.sh

docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.shared-edge.yml up --build -d

docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.shared-edge.yml ps
```

Expect `api` healthy, `n8n` up, and `ux` up. There is no `caddy` service. The host does not publish 8000, 5678, or 8080.

Stable aliases on `edge` for the external proxy:

| Alias | Port | Role |
|-------|------|------|
| `receipt-api` | 8000 | API (`/health`, `/analytics/*`, `/questions`) |
| `receipt-n8n` | 5678 | n8n operator UI |
| `receipt-ux` | 8080 | Visitor page |

Point protected `/app*` at `receipt-ux:8080` and strip the `/app` prefix (`handle_path /app/*`). Serve n8n on its own host (for example `n8n.example.com`) at `/` (`N8N_PATH=/`). A path prefix `/n8n*` on the demo host hits n8n's login redirect bug, so prefer a separate host.

Then [check that it is up](#check-that-it-is-up).

## Solo host

### 1. Prepare the host

```bash
sudo apt-get update && sudo apt-get install -y git ca-certificates curl
# Install Docker 24+ per https://docs.docker.com/engine/install/
sudo usermod -aG docker "$USER"   # log out and back in after this
```

Open only SSH and Caddy in the firewall:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

### 2. Clone and configure

Clone this repo. Place a sibling clone of [receipt-intelligence-api](https://github.com/RoxanaTapia/receipt-intelligence-api) next to it, or set `API_BUILD_CONTEXT` to that clone.

```text
<parent>/
├── receipt-intelligence-api
└── receipt-intelligence-demo
```

```bash
mkdir -p receipt-intelligence && cd receipt-intelligence
git clone https://github.com/RoxanaTapia/receipt-intelligence-api.git
git clone https://github.com/RoxanaTapia/receipt-intelligence-demo.git
cd receipt-intelligence-demo
cp .env.example .env
```

Minimum `.env` additions for a domain (automatic TLS). Shared keys are in [Environment](#environment). Add:

```bash
SITE_ADDRESS=demo.example.com
ACME_EMAIL=you@example.com

# Public URLs for n8n. A dedicated host at the root avoids n8n path bugs.
# Path mode (N8N_PATH=/n8n/) still works for solo Caddy if you accept the login quirk.
N8N_HOST=n8n.demo.example.com
N8N_PATH=
WEBHOOK_URL=https://n8n.demo.example.com/
```

Point `SITE_ADDRESS` DNS at this host before the first Caddy start. The certificate request needs to reach ports 80 and 443.

### 3. Generate basic-auth credentials

```bash
chmod +x deploy/generate-caddy-auth.sh deploy/generate-ip-tls.sh
./deploy/generate-caddy-auth.sh demo 'YOUR_STRONG_PASSWORD'
```

This writes `deploy/caddy-basicauth.conf` (gitignored). Run it again to rotate the password. Edge basic auth is separate from n8n's own `N8N_BASIC_AUTH_*`.

### 4. Seed and start with Caddy

From the repo root:

```bash
./deploy/seed-demo-data.sh

docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.caddy.yml up --build -d

docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.caddy.yml ps
```

Expect `api` healthy, `n8n` up, `ux` up, and `caddy` up. The host should not publish 8000, 5678, or 8080.

Set `COMPOSE_PROJECT_NAME=receipt-intelligence-demo` in `.env` so you can omit `-p` later. Always pass `--env-file .env` when the first compose file lives under `deploy/`.

Then [check that it is up](#check-that-it-is-up).

`apps/demo/seed/` holds fictional merchants and items. Amounts are demo currency (DC). The page labels them that way. They are not EUR or USD. The analytics window defaults are `DEMO_START_DATE=2026-07-01` and `DEMO_END_DATE=2026-08-31`, which cover the seed dates and the live sample. See `apps/demo/seed/README.md`.

### Live sample PDF

Visitors read the sample on the page (Green Basket Market, 15 Aug). Upload of that same PDF is only there for an operator session (`X-Ops-Ok`). The sample id stays `sample-supermarket-receipt`. The page calls `N8N_INGEST_WEBHOOK_URL` on the Compose network only (`http://n8n:5678/webhook/receipt-demo-ingest` by default). The browser never reaches n8n.

After any n8n volume reset:

1. Open the n8n host (`https://n8n.example.com/` when n8n has its own host, or `/n8n*` on the solo path). Pass edge basic auth, then the n8n owner login. Keep `N8N_BASIC_AUTH_ACTIVE=false` so you are not asked twice.
2. Import the receipt PDF ingest workflow if it is missing. The export lives in [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n).
3. Toggle the workflow to Active (published). Import alone is not enough. An inactive workflow does not register `/webhook/receipt-demo-ingest`.
4. Smoke from the page container:

```bash
docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.shared-edge.yml \
  exec ux wget -qO- --post-data='{"sample":"sample-supermarket-receipt"}' \
  --header='Content-Type: application/json' \
  http://n8n:5678/webhook/receipt-demo-ingest
```

Expect JSON with `"ok": true` and `persistedFilename`. "Webhook not registered" means the workflow is not Active.

Sample PDFs live in `apps/demo/samples/` and are mounted into n8n. The ingest webhook is the workflow from [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n).

## Check that it is up

Run this after the stack is up. A question the page sends on needs `ANTHROPIC_API_KEY` in `.env`.

| Path | Surface |
|------|---------|
| `/app` | Visitor page |
| `/health`, `/docs`, `/analytics/*`, `/questions` | API |
| n8n host `/`, or `/n8n/` on the solo path | n8n operator UI |

`YOUR_HOST` is the demo hostname for the path you chose. The password is that proxy's edge password, or the one you generated for solo Caddy.

```bash
# 401 without credentials
curl -sk -o /dev/null -w "%{http_code}\n" https://YOUR_HOST/health

# {"status":"ok"}
curl -sk -u demo:YOUR_PASSWORD https://YOUR_HOST/health

# 200 after /app* reaches the visitor page
curl -sk -o /dev/null -w "%{http_code}\n" -u demo:YOUR_PASSWORD https://YOUR_HOST/app/
```

On a shared host, end-to-end HTTPS and basic auth belong to the existing reverse proxy. The visitor path is `https://demo.example.com/`, then login, then `/app`. Operators open the ingest workflow at `https://n8n.example.com/` after edge basic auth.

Before those proxy routes answer, confirm the backends from another container on `edge`:

```bash
docker run --rm --network edge curlimages/curl:8.5.0 \
  -sS http://receipt-api:8000/health
docker run --rm --network edge curlimages/curl:8.5.0 \
  -sS http://receipt-ux:8080/health
```

On solo Caddy, open `https://YOUR_DOMAIN/app` after the browser basic-auth prompt. Caddy strips the `/app` prefix and forwards to the visitor page.

## An IP address before a domain

Use this when the host exists but DNS is not ready. The same public ports apply. The certificate is self-signed, so the browser warning is expected.

```bash
# In .env. Do not set SITE_ADDRESS for this mode.
CADDYFILE=./Caddyfile.ip
# The path is relative to deploy/ when Compose resolves volumes.

./deploy/generate-caddy-auth.sh demo 'YOUR_STRONG_PASSWORD'
./deploy/generate-ip-tls.sh YOUR_PUBLIC_IP

# Optional: point the n8n public URL at the IP (still path-prefixed)
N8N_HOST=YOUR_PUBLIC_IP
N8N_PROTOCOL=https
N8N_PATH=/n8n/
WEBHOOK_URL=https://YOUR_PUBLIC_IP/n8n/
```

```bash
docker compose --env-file .env -p receipt-intelligence-demo \
  -f deploy/docker-compose.yml -f deploy/docker-compose.caddy.yml up --build -d

curl -sk -o /dev/null -w "%{http_code}\n" -u demo:YOUR_PASSWORD https://YOUR_PUBLIC_IP/health
```

To move from the IP to a domain: set `SITE_ADDRESS` and `ACME_EMAIL`, remove `CADDYFILE=./Caddyfile.ip`, update `N8N_HOST` and `WEBHOOK_URL`, and recreate Caddy (`docker compose … up -d --force-recreate caddy`). The certificate is issued automatically.

## On your machine

Base compose only. The host publishes the API on port 8000 and n8n on port 5678. The page is on port 8080.

```bash
cp .env.example .env
# set N8N_BASIC_AUTH_PASSWORD

docker compose --env-file .env -f deploy/docker-compose.yml up --build -d
curl -s http://localhost:8000/health
```

The page reads `apps/demo/seed/` when those files are not on the shared volume yet. `./deploy/seed-demo-data.sh` copies them onto that volume so the API sees the same receipts.

To try Caddy locally, use the IP steps with `127.0.0.1` (self-signed) and the same two-file compose command.

## If something fails

| Symptom | Likely cause | Check |
|---------|--------------|-------|
| Connection refused on 443 | Firewall, or Caddy is down | `ufw status`; `docker compose … ps` |
| Browser TLS warning on a domain | DNS is not pointing here, or the certificate request failed | A/AAAA records for this host; `docker compose … logs caddy` |
| 502 after login | A backend is not ready | From the stack, `wget -qO- http://api:8000/health` |
| `caddy-basicauth.conf: is a directory` | A bad bind path | Run compose from the repo root, without `--project-directory`, and regenerate the auth file |
| Port 8000 or 5678 is reachable from the internet | The Caddy or shared-host file was not applied | Confirm the right `-f` file and `ports: !override []` |
| `network edge declared as external but could not be found` | The network was not created | `docker network create edge` |
| Port 80 or 443 is already allocated | This repo's Caddy started beside an existing reverse proxy | Stop this repo's Caddy and use the [shared host](#shared-host) file only |

## Related

| Doc | Role |
|-----|------|
| [README.md](README.md) | Visitor page and the local compose smoke |
| [AGENTS.md](AGENTS.md) | Tests, layout, and the review note |
| [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n) | Workflow import and the sample PDF read |
| [receipt-intelligence-api](https://github.com/RoxanaTapia/receipt-intelligence-api) | Totals and the question API |
