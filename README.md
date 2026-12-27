# ShopMate AI

A conversational shopping assistant: MySQL + hybrid search + RAG + an LLM tool-calling agent,
with a FastAPI backend and a React (Vite) UI.

> All brands, products, reviews and users are **fictional, synthetic data**.

## Architecture

```
React + Vite (frontend/)
      | HTTP (/api proxy)
FastAPI (src/api.py)
      |
ShopService (src/agent/service.py)  - memory, fallback, fact checks
      |-- LLM agent (LangChain create_agent + LangGraph memory)   if GEMINI_API_KEY is set
      |-- Offline router (rule-based)                             otherwise, or if the LLM fails
      |
Toolbox: product search · semantic search · recommendation · comparison ·
         inventory · review analysis · RAG question answering
      |                              |
    MySQL (source of truth)        ChromaDB (descriptions, specs, reviews)
```

**Hybrid search:** SQL first narrows products by price, rating, stock, brand and exact specs;
vector search ranks only those; the two rankings are fused; product details are re-read from SQL.
Price and stock are never stored in the vector index.

## Quick start with Docker

### Windows PowerShell

From the project folder, copy the example settings, set a local database password, then start
the application:

```powershell
Copy-Item .env.example .env
code .env
docker compose up --build
```

Set `DB_PASSWORD` in `.env` before starting Compose. Docker Desktop must be installed and running.
Open http://localhost:3000 when the services are ready.

### macOS / Linux

```bash
cp .env.example .env      # set DB_PASSWORD; optionally GEMINI_API_KEY
docker compose up --build
```
Open http://localhost:3000. The first run downloads images and the embedding model and can take a while.

## Local setup (Python 3.11+, MySQL 8.0.16+)

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt                      # Linux without a GPU: first run
                                                     # pip install torch --index-url https://download.pytorch.org/whl/cpu
cp .env.example .env                                 # set DB_PASSWORD
docker compose up -d mysql                           # or run database/create_user.sql as root
python -m src.database.generate_data
python -m src.database.load_data                     # --reset to reload
python -m src.rag.index                              # rerun whenever product text or reviews change
uvicorn src.api:app --port 8000                      # terminal 1
cd frontend && npm install && npm run dev            # terminal 2 (http://localhost:5173)
```
`python main.py chat` gives a terminal chat without the servers.
(With Docker Compose for the database only, Compose still needs `DB_PASSWORD` in `.env`.)

## Settings (`.env`)

| Variable | Meaning |
|---|---|
| DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME | MySQL connection |
| GEMINI_API_KEY | From https://aistudio.google.com/apikey. Empty = offline mode |
| GEMINI_MODEL | Default `gemini-3.8-flash`; check Google's model list if it is rejected |
| EMBEDDING_BACKEND | `sentence-transformers` (semantic) or `hashing` (keyword only, no download) |
| EMBEDDING_MODEL | Default `BAAI/bge-small-en-v1.5` |
| API_URL | Where the UI finds the API |

Changing the embedding backend or model requires rebuilding the index.

## Try it

- Recommend a laptop under ₹60,000 → Which one has the best battery? → Show me a cheaper alternative
- Compare LAP-001 and LAP-002
- Is TAB-003 in stock? / What do people say about CAM-004? / Does AUD-005 have noise cancelling?

## Accuracy safeguards

- Product cards and comparison tables are built from SQL, never from LLM text.
- The LLM is told to use only tool results. Rupee amounts it quotes are checked against the database
  and flagged if unknown. This check covers amounts only, not free-text claims.
- Missing data is reported as unavailable.
- Database errors return a plain message; LLM errors fall back to offline mode.

## Testing and evaluation

```bash
pytest -q                                  # needs a loaded MySQL; DB tests skip without it
python -m src.evaluation.evaluate          # metrics
python -m src.evaluation.evaluate --judge  # adds LLM-scored faithfulness and relevance (needs key)
```

| Metric | How it is measured |
|---|---|
| Precision@5, Recall@5, MRR | 10 queries, vector search only; relevant = products matching an equivalent SQL filter |
| Answer faithfulness | Share of product codes, prices and ratings in answers that exist in the database |
| Response relevance | Share of messages routed to the expected tool |
| Recommendation quality | Share of shown products that meet the constraints, are in stock, and rate 3.5+ |

Baseline with the **hashing** embedder in **offline** mode (not representative of the real models):

| precision@5 | recall@5 (ceiling) | MRR | faithfulness | relevance | constraints met | in stock | rated 3.5+ |
|---|---|---|---|---|---|---|---|
| 0.62 | 0.18 (0.21) | 0.70 | 1.00 | 1.00 | 1.00 | 0.93 | 0.93 |

Recall is capped because many queries have far more than 5 relevant products.
The chat cases are few and were written alongside the router, so treat the 1.00 scores as a
regression check, not as proof of accuracy on real user messages.

## Verification status

| Part | Status |
|---|---|
| SQL, indexing, tools, memory, API, offline chat | Tested against MySQL 8.0 |
| React UI | Built with Vite (`npm run build`) |
| LLM agent | Tested with a scripted fake model; tool schemas accepted by the Gemini library. **Not run against Gemini** |
| `bge-small` embeddings | Loading code tested with a tiny local model. **Real model not downloaded** |
| Dockerfile, Compose, CI workflow | **Not run** |

## Project layout

```
config/            settings from environment variables
database/          schema.sql, create_user.sql
data/              generated CSV files
embeddings/        ChromaDB index (generated)
src/database/      data generator, loader, repository (all SQL)
src/models/        ORM models and validated schemas
src/rag/           documents, embeddings, index, hybrid retriever, RAG, LLM factory
src/tools/         the seven tools
src/agent/         LLM agent, offline router, parser, session memory, service
src/evaluation/    metrics, test cases, evaluation script
src/api.py         FastAPI
frontend/          React + Vite UI (HTML, CSS, JS)
tests/             pytest suite
```

## Publishing to GitHub

```bash
git init && git add . && git commit -m "ShopMate AI"
gh repo create shopmate-ai --private --source=. --push     # or create the repo on github.com and push
```
`.env` is git-ignored. Check `git status` before pushing.

## Limits before real-world use

- No login or rate limiting; keep the ports bound to localhost or add authentication.
- Chat memory lives in one API process and is lost on restart.
- Offline mode understands common English phrasings only.
- Images are placeholders from placehold.co.
