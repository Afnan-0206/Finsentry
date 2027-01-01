# FinSentry AI

FinSentry is a personal finance dashboard that helps you review transactions, recurring subscriptions, possible duplicate charges and unusual spending. It combines a React and TypeScript frontend, a FastAPI backend, SQLite storage and an Isolation Forest anomaly detector.

**Try the live app:** [finsentry.pages.dev](https://finsentry.pages.dev) · [API docs](https://finsentry-d4ye.onrender.com/docs) · [API status](https://finsentry-d4ye.onrender.com/api/system/status)

> FinSentry is an academic prototype using demonstration data. Alerts and forecasts are prompts for review, not proof of fraud or financial advice. Do not enter real financial records into the public demo.

## Start here: review a sample ledger

1. Open the demo using its synthetic transactions, or run a private local instance.
2. Use **Transactions** to filter the ledger or import an authorized sample CSV. Check the imported amounts, dates and categories against your source before trusting the totals.
3. Open **Subscriptions**, **Duplicates** and **Anomalies** to review candidates; these are clues to inspect, not automatic fraud decisions.
4. Use **Forecasting** to explore a possible cash-flow trend, then try the **AI Investigator** for supported questions about calculated ledger facts.

| View | What it helps you understand |
| --- | --- |
| Overview | Income, expenses, balance and activity at a glance |
| Transactions | Review, categorize and export records |
| Subscriptions / Duplicates | Recurring charges and possible repeated charges |
| Anomalies / Forecasting | Statistical outliers and history-based estimates |
| AI Investigator | Ledger-backed questions using the selected provider or rule-based fallback |

There is no bank connection, identity verification or shared-account security guarantee. Keep real financial records out of the hosted demo, and confirm predictions against the original ledger.

## What it does

- Imports, categorizes, filters and exports transaction records.
- Finds recurring charges and highlights possible subscription price increases.
- Surfaces duplicate-charge candidates for a person to verify.
- Forecasts near-term cash flow from transaction history and recurring items.
- Uses Isolation Forest to flag unusual expense patterns when at least 20 expense records are available.
- Answers supported questions using calculated ledger context, with local Ollama, optional Cloudflare Workers AI and a deterministic fallback.

## Results and model notes

The repository's backend tests cover transaction import/export, categorization, recurring charges, duplicate candidates, forecasts, recommendations, anomaly detection and the chat path. Run them locally with the command below to get a current result for your machine.

The project report records this **single-machine chat benchmark** from November 2026 on an Intel Core i5 CPU with Ollama 0.40.13. It is a latency comparison, not an accuracy evaluation.

| Chat mode | Reported time to first token | Reported generation |
| --- | ---: | ---: |
| Qwen 2.5 0.5B, cold / warm | 8.08 s / 2.1 s | 48.4 tokens/s |
| Qwen 2.5 7B, cold / warm | 31.56 s / 12.4 s | 4.45 tokens/s |
| Deterministic fallback | under 0.05 s | Rule-based |

These figures describe the report's setup. Your hardware, model availability and deployment can change response times. See [the full benchmark and method notes](docs/AI_PERFORMANCE_REPORT.md).

## Run locally

You need Python 3.11 or newer, Node.js 20 or newer, and npm. The frontend and API run in separate terminals.

### 1. Install backend dependencies

From the repository root, create a virtual environment and install the requirements.

**Windows PowerShell**

```powershell
py -3 -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
```

**macOS or Linux**

```sh
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
```

### 2. Start the API

From the repository root:

**Windows PowerShell**

```powershell
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --port 8001 --reload
```

**macOS or Linux**

```sh
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8001 --reload
```

The API docs are at [localhost:8001/docs](http://localhost:8001/docs). The default SQLite database is created at `backend/data/finsentry.db`. The backend creates tables on startup and seeds demo transactions only when the database has no transactions.

### 3. Start the frontend

Open a second terminal at the repository root:

```sh
cd frontend
npm ci --workspaces=false
npm run dev
```

Open [localhost:5173](http://localhost:5173). Vite proxies `/api` requests to the local API on port 8001.

### Optional chat providers

The rest of the dashboard can run without an LLM. Chat uses Ollama by default and can fall back to the deterministic provider. For local model chat, install Ollama and pull a model, for example `ollama pull qwen2.5:0.5b`. To select it, set `OLLAMA_MODEL=qwen2.5:0.5b` in the environment before starting the API. Cloudflare Workers AI configuration is documented in [AI provider setup](docs/AI_PROVIDER_SETUP.md). Never commit API credentials.

## Tests

Run the backend tests from the backend directory. The virtual environment was created at the repository root in the setup steps above.

**Windows PowerShell**

```powershell
cd backend
.venv/Scripts/python -m pytest tests -v
```

**macOS or Linux**

```sh
cd backend
.venv/bin/python -m pytest tests -v
```

The suite uses an in-memory SQLite database for its fixtures. It checks core services and deterministic chat behavior without requiring a live database. The Ollama availability test only checks whether the local provider responds and verifies its configured model.

## Limitations

- This is a student prototype, not a bank-connected or production financial service. Its seeded records are synthetic examples.
- Isolation Forest is unsupervised. A flagged transaction is an outlier under the current dataset and settings, not a confirmed fraudulent charge. It returns no trained result below 20 expenses.
- Recurrence detection and cash-flow forecasts depend on the imported history and configured assumptions. Sparse, mislabeled or irregular transactions can produce weak estimates.
- The chatbot's deterministic fallback handles supported intents. LLM responses can still be incomplete or incorrect, even when supplied with ledger facts.
- The public demo may be unavailable or cold-start slowly. For private data, run locally and use records you are authorized to process.

## Project map

```text
backend/app/ml/          Feature engineering and Isolation Forest
backend/app/services/    Transaction and financial intelligence logic
backend/app/api/routes/  FastAPI endpoints
backend/tests/           Pytest coverage with in-memory SQLite fixtures
frontend/src/            React, TypeScript and Vite client
docs/                    Architecture, provider, benchmark and demo notes
```

For a guided walkthrough, see [the demo script](docs/DEMO_SCRIPT.md). For architecture details, see [the technical overview](docs/TECHNICAL_ARCHITECTURE.md).

### Import statements without guessing

In Transactions, choose **Import CSV**, then explicitly select the bank's
amount convention (positive amount + type, either signed-amount convention, or
separate debit and credit columns) and exact date format. Preview checks the
whole statement without writing transactions. Invalid rows show their reason,
and duplicates are listed separately. Confirm to import only ready rows.
Download the in-app sample to try the flow using invented transactions.

CSV limits: UTF-8 (optional BOM), 1 MiB, 1,000 data rows, plain decimal amounts
with up to two places, and explicit valid dates. No currency symbols, grouping
commas, non-finite or zero amounts. Debit/credit requires exactly one positive
column. The app refuses conflicting repeated references instead of guessing.
References are treated as unique within this single-user ledger; if your bank
reuses references across accounts, resolve those conflicts before importing.
Without a reference, identical payments within one statement are preserved by
row position; reimporting the same statement and conventions is idempotent.
Identical-looking payments in different statements without a reference cannot
be reliably matched, so they are not automatically removed.

The API uses `POST /api/transactions/import/preview` with multipart file, mode
and date_format fields, followed by `POST /api/transactions/import` with the
same data plus review_token and confirmed=true. The review token binds the
statement to those conventions. Persisted identity records prevent duplicate
writes across retries; a preview never writes. Existing references are checked
against current ledger entries. Import identity remains even after an imported
transaction is manually removed so an accidental reimport cannot recreate it;
an explicit demo reset clears that history.
