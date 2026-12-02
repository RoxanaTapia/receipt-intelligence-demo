# Receipt Intelligence

Open a receipt, see a category on every line, and ask where the money went.

[Live demo](https://receipt-intelligence.roxanatapia.dev/) · [Watch the demo](https://youtu.be/m2YzXVfSf6c) · [Read the case](https://roxanatapia.dev/cases/receipts/)

<img src="docs/screenshots/case-light-1280x800.png" alt="August receipts on the page, and a place to ask where the money went" width="560">

```mermaid
flowchart LR
  classDef data fill:#e7f6ee,stroke:#2f6f4e,color:#163024
  classDef code fill:#eef3fb,stroke:#3d5278,color:#1b2433
  classDef ai fill:#fde8f0,stroke:#9d174d,color:#3a1024
  classDef done fill:#fbf6ee,stroke:#8a6840,color:#2c2418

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
demo/app/
├── main.py                The visitor page
├── receipt_answers.py     Totals from the receipts on the page
├── receipt_export.py      CSV and Excel of those lines
├── sample_receipt.py      The sample receipt, with a category on each line
└── n8n_client.py          Sends the sample PDF to be read
demo/seed/                 Fictional receipts already on the page
demo/samples/              The sample PDF
demo/tests/                Automated tests
deploy/                    Compose files for this page, the API, and n8n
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

Questions about the receipts already on the page do not call hosted AI. Reading the sample PDF needs the workflow from [receipt-intelligence-n8n](https://github.com/RoxanaTapia/receipt-intelligence-n8n) active in n8n, and the key above. A new read of the sample, and a question asked when the page has no receipts, each pause when the hour or the day is used up. The page then asks you to try again later.

[Running the stack](DEPLOYMENT.md) · [License](LICENSE)
