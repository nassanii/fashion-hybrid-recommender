# Architecture

How the system fits together, from raw Amazon data to the storefront.

## 1. Overview

The system has two parts that never run at the same time:

- **Offline:** Jupyter notebooks clean the data, train three models and save them to `ai/models/`. They run again only when the data changes.
- **Online:** a FastAPI server loads those models **once** at startup and serves every request from memory. A React storefront calls it over HTTP, and PostgreSQL stores what shoppers do.

```mermaid
flowchart LR
    subgraph Offline["Offline: notebooks"]
        raw[("Amazon reviews and metadata")] --> clean["01 cleaning"]
        clean --> parquet[("interactions.parquet, products.parquet")]
        parquet --> pop["02 popularity"]
        parquet --> cb["03 TF-IDF"]
        parquet --> cf["04 SVD"]
        pop --> models[("ai/models")]
        cb --> models
        cf --> models
    end

    subgraph Online["Online: every request"]
        web["React storefront :5173"] -->|JSON| api["FastAPI :8000"]
        api --> rec["RecommenderService"]
        rec --> retr["RetrievalService"]
        rec --> cat["CatalogService"]
        api --> db[("PostgreSQL :5432")]
    end

    models -.->|loaded at startup| retr
    parquet -.->|loaded at startup| cat
```

The API never trains anything. After retraining, restart the server so it loads the new models.

## 2. Offline pipeline

| Notebook | What it does | Output |
|---|---|---|
| `01_data_cleaning` | Cleans titles (scraped code, HTML), flags estimated prices, merges product variants | `ai/data/processed/*.parquet` |
| `02_popularity_baseline` | Bayesian score `(v/(v+m))·R + (m/(v+m))·C`, so an item with one 5-star review does not top the list | `popularity_baseline.parquet` |
| `03_content_based_tfidf` | TF-IDF over brand ×2 + title ×2 + description, 1-2 word n-grams | `content_based_tfidf.joblib` |
| `04_collaborative_filtering` | TruncatedSVD, 32 latent factors, on the user × item rating matrix | `collaborative_filtering.joblib` |
| `05_cf_temporal_evaluation` | Benchmark of collaborative filtering alone | — |
| `06_hybrid_honest_evaluation` | Benchmark of the whole funnel with one global time cutoff | — |

Data after cleaning: **175,413 products**, **860,622 interactions**, 749,233 users.

## 3. Backend

### 3.1 Layers

```
backend/app/
├── main.py                 lifespan: loads the services into app.state
├── core/config.py          settings (pool sizes, brand cap, similar slots)
├── api/v1/*_router.py      HTTP endpoints; they validate input and call a service
├── schemas/*_schemas.py    Pydantic request/response models: the contract with the frontend
├── services/*_service.py   business logic
├── models/*.py             SQLAlchemy tables
└── db/database.py          engine and per-request session
```

Services are built once in `main.py` and handed to each other (dependency injection), so the recommender never loads files itself.

| Service | Responsibility | Loads |
|---|---|---|
| `CatalogService` | Product metadata and the "displayable" rule (title, image, price ≥ 1) | `products.parquet` |
| `RetrievalService` | The three models: candidate retrieval (`retrieve_*`) and CF re-scoring (`score_cf_for_items`) | `ai/models/*` |
| `RecommenderService` | The 5-stage funnel only | nothing; gets the two services above |
| `interaction_service` | Reads and writes interactions in PostgreSQL | — |

### 3.2 Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Are the models loaded? |
| GET | `/api/v1/recommendations` | Picks. All parameters optional: `user_id`, `current_item_id`, `session_id`, `top_k` (1-50) |
| GET | `/api/v1/products` | Paged catalog (`limit` 1-100, `offset`) |
| GET | `/api/v1/products/{item_id}` | One product, or 404 |
| POST | `/api/v1/interactions` | Record `view`, `add_to_cart` or `purchase` (201) |
| GET | `/api/v1/users/sample` | Demo shoppers for the storefront's "Shopping as" menu |
| GET | `/api/v1/users/{user_id}/interactions` | A user's interactions |

Interactive docs: `http://localhost:8000/docs`.

## 4. The recommendation funnel

### 4.1 Four scenarios

The funnel picks its weights from what it knows about the request:

| Scenario | Known user? | Viewing an item? | CF / CB / Popularity |
|---|---|---|---|
| Pure Cold Start | no | no | 0 / 0 / 1.00 |
| Cold Start User + Active Item | no | yes | 0 / 0.75 / 0.25 |
| Registered User (Home Feed) | yes | no | 0.85 / 0 / 0.15 |
| Registered User + Active Item | yes | yes | two sections (4.3) |

"Known user" means the user is in the SVD matrix. A new shopper who buys something is still treated as a guest until the models are retrained.

### 4.2 Five stages

```
Stage 1  Retrieval   each model returns up to 100 candidates, scored 0-1
                     CF: the user's taste · CB: similar to the current item · Pop: popular
Stage 2  Fusion      score = α·CF + β·CB + γ·Pop
Stage 3  Re-rank     small popularity boost (≤ 5%); ties broken by item_id, so order is stable
Stage 4  Rules       displayable, not purchased, not seen this session, no repeated title,
                     at most 2 per brand
Stage 5  Top-K       first K, plus metadata (scenario, weights, latency)
```

Stages 2-4 live in one method, `_rank_and_filter`, so they can run once per section.

### 4.3 Product page for a known user

With a fixed 0.60 / 0.30 / 0.10 mix, collaborative filtering took every top slot: a shopper viewing a ring saw only tops and bags. The page now has two sections:

```mermaid
flowchart LR
    item["current item"] --> cb200["CB: 200 similar items"] --> rerank["CF re-ranks them"] --> s["first 5: similar"]
    both["user and item"] --> funnel["usual funnel 0.60, 0.30, 0.10"] --> f["last 5: for_you"]
```

Both sections share the seen-titles set and brand counts, so the second never repeats the first. Settings: `SIMILAR_SLOTS = 5`, `ANCHOR_POOL_SIZE = 200` in `core/config.py`.

Measured in notebook 06 (returning users, Recall@10): 10 taste-led picks 2.40%, **5 similar + 5 taste-led 2.40%**, 10 similar 1.61%. The split keeps the recall and makes the page always relevant to the item on screen.

## 5. Database

PostgreSQL 16 in Docker, one database with two schemas: `store` (users, products) and `recsys` (interactions). Full design: [DATABASE_DESIGN.md](DATABASE_DESIGN.md).

The funnel uses interactions for two things: never recommend what the user **bought**, and never recommend what this browser **session** already viewed.

## 6. Frontend

React + Vite + TypeScript.

| Page | Picks |
|---|---|
| `/` | Guest: "Popular right now" · Shopper: "Picked for you" |
| `/product/:id` | Guest: "You may also like" · Shopper: "Similar to this item" and "Picked for your taste" |

- **"Shopping as"** menu: demo shoppers, remembered in `localStorage`.
- Every view, add to cart and purchase is sent to `POST /interactions` with a per-tab `session_id`.
- **"Why these picks?"** panel shows the scenario and weights; each product has a **hang tag** with its CF / CB / popularity share.

## 7. Decisions

| # | Decision | Why |
|---|---|---|
| ADR-01 | Multi-stage hybrid funnel, not one model | Works for guests and known users; each stage can be explained and measured |
| ADR-02 | FastAPI | Pydantic validation and generated OpenAPI docs |
| ADR-03 | PostgreSQL, not SQLite | Real foreign keys, schemas, and the same database as production |
| ADR-04 | TF-IDF, not dense embeddings / FAISS | A 175k-item sparse matrix fits in memory and answers in under 30 ms; embeddings are on the backlog |
| ADR-05 | Models in memory, loaded at startup | Fastest serving; costs about 1.3 GB RAM and a restart after retraining |
| ADR-06 | One global time cutoff for evaluation | A per-user split leaks other users' future into training |
| ADR-07 | Two sections on the product page | Same recall, and the page respects the item being viewed |

## 8. Running locally

```bash
docker compose up -d                          # PostgreSQL
venv/bin/uvicorn backend.app.main:app         # API on :8000
cd frontend && npm run dev                    # storefront on :5173
venv/bin/pytest -q                            # 37 tests
```
