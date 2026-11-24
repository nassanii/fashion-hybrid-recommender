# Fashion Hybrid Recommender

A hybrid recommendation engine for a fashion e-commerce store, built on the Amazon Fashion dataset. It combines three models (collaborative filtering, content-based TF-IDF, and Bayesian popularity) in a 5-stage funnel, and serves them through a FastAPI backend.

> **Status: work in progress.** The offline models and the recommendation API work today. The interactions database, the React storefront, and the Docker deployment are next (see [Roadmap](#roadmap)).

---

## What works today

- **3 trained models**, loaded into memory once at startup:
  - **Collaborative Filtering** (TruncatedSVD on a sparse user-item matrix): "users like you also bought..."
  - **Content-Based** (TF-IDF over product titles, cosine similarity): "similar to this product"
  - **Popularity** (Bayesian weighted rating): a fallback for brand-new visitors
- **A 5-stage hybrid funnel** that picks model weights per scenario (see below).
- **REST API** with input validation, pagination, and interactive docs at `/docs`.
- **Cold-start handling:** an unknown user is served popular items instead of an error.

## How a recommendation is made

```
Request (user_id?, current_item_id?)
   │
   ▼
1. Retrieval     up to 100 candidates from each model that applies to the scenario
2. Fusion        weighted sum of the normalized scores  (α·CF + β·CB + γ·Pop)
3. Re-ranking    drop the item being viewed, small boost for well-rated items
4. Business      skip items without title/image/price, deduplicate titles,
   rules         max 2 items per brand
5. Top-K         return the first K, with each model's score for transparency
```

The weights depend on what the request contains:

| Scenario | Sent | CF (α) | Content (β) | Popularity (γ) |
|---|---|:---:|:---:|:---:|
| Pure cold start | nothing | 0 | 0 | 1.00 |
| Known user, home feed | `user_id` | 0.85 | 0 | 0.15 |
| Anonymous visitor on a product page | `current_item_id` | 0 | 0.75 | 0.25 |
| Known user on a product page | both | 0.60 | 0.30 | 0.10 |

Every response includes the scenario, the weights, and per-item scores (`cf_score`, `cb_score`, `pop_score`), so you can see *why* each item was recommended.

## Offline evaluation

Collaborative filtering was evaluated on a **strict temporal split**: for each user, the first 80% of interactions (by time) are training data, and the last 20% are hidden "future" purchases the model must predict. The SVD model used for evaluation is trained on the past 80% only.

| Metric (@10) | Score |
|---|---|
| Recall | **37.83%** |
| NDCG | **37.91%** |
| Precision | 7.60% |

### The data leakage story

The first evaluation scored only **9.4% Recall@10**, and the number was wrong for two reasons:

1. **Temporal leakage:** the model had been trained on *all* interactions, including the future ones it was being tested on.
2. **A sparse-matrix masking bug:** setting a test item to `0.0` in a SciPy `csr_matrix` does not remove it from `.indices`, so the code that hides already-seen items also hid the *target* item.

After isolating the training data in time, adding a check that the train and test sets share zero interactions, and fixing the masking bug, Recall@10 rose to **37.83%**: a number that can be trusted.

> The split above is per user, so one user's training data can come from after another user's test period. The hybrid funnel benchmark below uses a stricter global cutoff.

### Hybrid funnel benchmark

The full funnel is evaluated in `06_hybrid_honest_evaluation` with **one global time cutoff** (2017-03-15, 80% of interactions before it). Popularity, TF-IDF, and SVD are all rebuilt from the data before the cutoff, so no model sees anything that happened after it. Test users are split by what the store knows about them (up to 2,000 sampled users per segment):

| Segment | Input | Recall@10 | NDCG@10 | Hit@10 | Recall@10 before merging variants |
|---|---|---|---|---|---|
| Returning user, viewing an item | history + last item | **2.40%** | 1.19% | 2.50% | 1.98% |
| Returning user, home feed | history | 1.71% | 0.93% | 1.85% | 1.10% |
| Returning user, popularity only | none | 1.07% | 0.61% | 1.10% | 0.85% |
| New user, viewing an item | first item after the cutoff | **4.04%** | 2.60% | 4.21% | 4.68% |
| New user, popularity only | none | 0.80% | 0.42% | 0.80% | 1.48% |

What the numbers say:

- The funnel beats popularity in every segment: about **2.2×** for returning users and **5×** for new users.
- The item being viewed is the strongest signal: it lifts recall for returning users from 1.71% to 2.40%.
- Merging product variants (each color and size was its own product) made returning users' recall rise by about a fifth. The new-user segment changed users (878 instead of 523), so its before/after is not a direct comparison.
- The absolute numbers are low because the data is very sparse (most users write one or two reviews), and 13.6% of test interactions are on items that did not exist before the cutoff, which no model can recommend.
- An earlier version of this benchmark reported **40.58% Recall@10**. It reused models trained on the full dataset, so the future leaked in.
- A first run of the new benchmark gave new users **52% Recall@10**, also wrong: Amazon copies one review onto every color and size of a product, in the same second. The "next purchase" was often the same product in another color. Only purchases made later, with a different title, count as correct.

### Product page for a returning user (T-31)

Before, the product page for a returning user was led by taste alone, so a shopper viewing a ring could get only tops. Now the first 5 picks are anchored on the item being viewed (content similarity finds them, CF only orders them) and the last 5 are the usual funnel:

| Layout | Recall@10 | NDCG@10 |
|---|---|---|
| 10 picks for your taste (before) | 2.40% | 1.19% |
| **5 similar + 5 for your taste** | **2.40%** | 1.12% |
| 10 similar | 1.61% | 0.87% |

Same recall, and the page always shows items like the one being viewed.

## API

Run the server (see [Getting started](#getting-started)), then open **http://127.0.0.1:8000/docs** to try every endpoint in the browser.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/recommendations` | Recommendations. Optional: `user_id`, `current_item_id`, `top_k` (1-50, default 10) |
| `GET` | `/api/v1/products` | Catalog sorted by popularity. `limit` (1-100), `offset` |
| `GET` | `/api/v1/products/{item_id}` | One product, or `404` |
| `GET` | `/health` | Server status and whether the models are loaded |

```bash
# A known user browsing a product
curl "http://127.0.0.1:8000/api/v1/recommendations?user_id=A2RYJBGBV98W7P&current_item_id=B00RLSCLJM&top_k=5"

# Second page of the catalog, 20 per page
curl "http://127.0.0.1:8000/api/v1/products?limit=20&offset=20"
```

## Architecture

Full write-ups: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (offline pipeline, services, funnel, frontend, design decisions) and [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) (schemas, tables, indexes).

The backend separates the three responsibilities into services, wired together at startup:

```
backend/app/
├── main.py                 App setup: lifespan (loads models once), CORS, logging, routers
├── core/config.py          Settings: paths, funnel constants, allowed CORS origins
├── api/v1/                 HTTP layer: validation and error codes only
│   ├── recommendation_router.py
│   └── product_router.py
├── schemas/                Pydantic response models (the API contract)
└── services/
    ├── catalog_service.py      Products: details, display rules, pagination
    ├── retrieval_service.py    The 3 models: load them and return scored candidates
    └── recommender_service.py  The 5-stage funnel; receives the other two services
```

## Tech stack

| Layer | Tools |
|---|---|
| Data & ML | Python 3.14, pandas, NumPy, SciPy, scikit-learn, PyArrow |
| API | FastAPI, Uvicorn, Pydantic |
| Notebooks | Jupyter |

## Getting started

### 1. Install

```bash
git clone https://github.com/nassanii/fashion-hybrid-recommender.git
cd fashion-hybrid-recommender
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt   # requirements.txt alone is enough to run the API
```

### 2. Build the data and models

The dataset and trained models are too large for Git, so you generate them locally:

1. Download the **Amazon Fashion** files (reviews and metadata) from the [Amazon Review Data (2018)](https://nijianmo.github.io/amazon/index.html) and place them in `ai/data/raw/` as `AMAZON_FASHION (1).json` and `meta_AMAZON_FASHION.json`.
2. Run the notebooks in `ai/notebooks/` in order:

| Notebook | Produces |
|---|---|
| `01_data_cleaning` | `ai/data/processed/interactions.parquet`, `products.parquet` |
| `02_popularity_baseline` | `ai/models/popularity_baseline.parquet` |
| `03_content_based_tfidf` | `ai/models/content_based_tfidf.joblib` |
| `04_collaborative_filtering` | `ai/models/collaborative_filtering.joblib` |
| `05_cf_temporal_evaluation` | The collaborative filtering benchmark above (no files) |
| `06_hybrid_honest_evaluation` | The hybrid funnel benchmark above (no files) |

`scikit-learn` is pinned to the exact version used to save the TF-IDF model. If you retrain with a newer version, update the pin in `requirements.txt`.

### 3. Run the API

From the project root:

```bash
uvicorn backend.app.main:app --reload
```

Startup takes about 4 seconds while the models load into memory.

## Known limitations

- **Estimated prices:** about 90% of products have no price in the source data. For the storefront demo, these get a price sampled from the real price distribution (fixed seed), and every product carries `price_is_estimated` so an estimated price is never shown as a real one. Near-identical variants can therefore get quite different estimated prices.
- **Product variants:** Amazon lists each color and size as its own product and copies reviews across them. Cleaning merges products with the same title and brand (186k to 175k products); variants with different titles are still separate.
- **No online learning:** new interactions do not change recommendations until the models are retrained.
- **Ties are not deterministic:** two items with exactly the same score can swap places between server restarts.
- **Latency is measured in-process only** (`python -m backend.scripts.benchmark_recommender`, 200 calls per scenario): mean 0.3 ms for cold start up to 10 ms for a known user on a product page, on a laptop. End-to-end HTTP latency will be measured on the deployed server.

## Roadmap

- [x] Data cleaning: 861k interactions, 175k products (variants merged)
- [x] Models: popularity, TF-IDF content-based, SVD collaborative filtering
- [x] Leakage-free temporal evaluation of collaborative filtering
- [x] 5-stage hybrid funnel
- [x] Recommendations and products API, with validation, CORS, and logging
- [x] Data quality fixes: scraped-code titles removed, HTML stripped, estimated prices flagged
- [x] Leakage-free benchmark of the hybrid funnel
- [ ] Automated tests (pytest)
- [ ] Interactions database (SQLite): exclude items a user already viewed or bought
- [ ] React storefront with a "why this recommendation?" panel
- [ ] Docker deployment with HTTPS

## License

MIT
