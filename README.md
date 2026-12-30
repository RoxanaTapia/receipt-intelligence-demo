# Receipt Intelligence

Open a receipt, see a category on every line, and ask where the money went.

[Live demo](https://receipt-intelligence.roxanatapia.dev/) · [Watch the demo](https://youtu.be/m2YzXVfSf6c) · [Read the case](https://roxanatapia.dev/cases/receipts/)

<img src="docs/screenshots/case-light-1280x800.png" alt="August receipts on the page, and a place to ask where the money went" width="560">

```mermaid
flowchart LR
  classDef data fill:#E8F5EC,stroke:#166534,color:#101E40
  classDef code fill:#EEF1F5,stroke:#525B6E,color:#101E40
  classDef ai fill:#FCE6E3,stroke:#AA4A46,color:#101E40
  classDef done fill:#FFFFFF,stroke:#101E40,color:#101E40

  subgraph from ["Where the data comes from"]
    direction LR
    PDF["🧾 Receipt"]:::data --> Lines["📖 The lines on it"]:::data
  end

  subgraph middle ["Plain code and hosted AI"]
    direction LR
    Read["✍️ Hosted AI names a category"]:::ai --> Add["➕ Plain code adds the totals"]:::code
  end

  subgraph checked ["How every answer is checked"]
    Done["✅ From these receipts, or it says so"]:::done
  end

  from --> middle --> checked
```

- Sample receipts are already on the page. A new one starts from the sample PDF.
- Hosted AI names a category on each line. Plain code adds the totals from the lines you can see.
- You see that total, tied to those receipts. If the question is not one the page can answer from them, it says: "I couldn't match that to a spending question for these receipts."

## 🧩 The problem

A studio wants to know where the money went, without retyping every line.

They open a receipt, see a category on each line, and ask in plain language. The totals come from the receipts on the page. The merchants in the demo are fictional.

## 🗂️ Repo structure

```text
README.md                  Product overview and the live demo
CHANGELOG.md               Unreleased notes for the tidy work
AGENTS.md                  Tests, layout, and review note
DEPLOYMENT.md              Operator deploy guide
apps/demo/app.py           App wiring and route registration
apps/demo/settings.py      Paths, env knobs, and the URL prefix
apps/demo/clients.py       Live API and ingest clients
apps/demo/api/             Companion analytics and questions client
apps/demo/ingest/          Sample ingest webhook client
apps/demo/session/         Visitor session cookies
apps/demo/usage/           Hourly and daily demo limits
apps/demo/domain/          Catalog, totals, questions, and answers
apps/demo/export/          CSV and Excel of those lines
apps/demo/panels/          Visitor page and the live receipt panel
apps/demo/routes/          Sample download, live ingest, questions, exports
apps/demo/static/          Page CSS and images
apps/demo/templates/       Jinja templates
apps/demo/seed/            Fictional receipts already on the page
apps/demo/samples/         The sample PDF
apps/demo/scripts/         Sample PDF generator
apps/demo/requirements.txt App packages
apps/demo/requirements-dev.txt Test and style packages
tests/                     Automated tests, grouped to match the source
deploy/Dockerfile          App image
deploy/                    Compose files, Caddy overlays, and the seed script
docs/                      Architecture notes and the screenshot map
vendor/demo-kit/           Shared header, tokens, fonts, and icons
data/receipts/             Runtime receipt JSON
pytest.ini                 Pytest paths for the visitor tests
pyproject.toml             Ruff settings
LICENSE                    License
.env.example               Env template
.github/                   Tests workflow and issue and pull request forms
.cursor/rules/             Short rules for the agents
```

Under the hood: reading a PDF happens in [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n). The API that Compose builds beside this page lives in [receipt-intelligence-api](https://github.com/RoxanaTapia/receipt-intelligence-api). On this page, a question about the receipts you can see is answered in plain code. You can download those lines as CSV or Excel.

## 🛠️ How I work

Each change is its own issue and pull request that I review and merge, with automated tests on every change.

### 🌱 My principles

- Plain code where it's enough, AI only where it adds value.
- Every answer is traceable to the receipts on the page, or it says it doesn't know.
- One issue, one pull request, automated tests on every change, and I review and merge.
- Client data stays private, and hosted AI is used only with the client's OK.
- You get code you can run yourself, with docs for your team and your developers.

## ▶️ Run it yourself

```bash
git clone https://github.com/RoxanaTapia/receipt-intelligence-demo.git
cd receipt-intelligence-demo
cp .env.example .env
```

Clone [receipt-intelligence-api](https://github.com/RoxanaTapia/receipt-intelligence-api) as a sibling of this repo. Compose builds the API from that folder. Set `N8N_BASIC_AUTH_PASSWORD` in `.env`. This pilot uses one hosted AI provider. Put the key in `.env` when you want a receipt read.

```bash
docker compose --env-file .env -f deploy/docker-compose.yml up --build -d
```

The page is at [http://localhost:8080](http://localhost:8080).

Automated tests, from the repo root:

```bash
pip install -r apps/demo/requirements-dev.txt
python3 -m pytest tests
```

Questions about the receipts already on the page do not call hosted AI. Reading the sample PDF needs the workflow from [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n) active in n8n, and the key above. A new read of the sample, and a question asked when the page has no receipts, each pause when the hour or the day is used up. The page then asks you to try again later.

[Running the stack](DEPLOYMENT.md) · [Changelog](CHANGELOG.md) · [License](LICENSE)
