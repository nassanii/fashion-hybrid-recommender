# Production-Style E-Commerce Recommendation Engine

A high-performance, production-grade hybrid recommendation system for a modern fashion e-commerce storefront. Designed with a decoupled architecture separating offline machine learning pipelines from sub-100ms real-time serving.

---

## 🌟 Key System Capabilities

- **Multi-Stage Serving Funnel**: Sequential candidate reduction from 10,000+ items to Top-$K$ recommendations:
  1. **Candidate Retrieval**: Concurrently querying Collaborative Filtering, Content-Based (FAISS), and Popularity baselines.
  2. **Hybrid Fusion**: Adaptive weighted scoring balancing personalization and popularity.
  3. **Ranking**: Contextual recency decay and category affinity weighting.
  4. **Business Filtering & Diversity**: Real-time out-of-stock exclusion, session deduplication, and category diversity constraints.
  5. **Top-$K$ Output**: Serialized JSON payload delivered under 50ms ($P_{95}$).
- **Cold-Start Resilience**: Dynamic weight redistribution to content-based similarity and trending items when user interaction history is sparse.
- **Ultra-Fast Vector Search**: In-memory dense item embeddings indexed via **FAISS** for millisecond retrieval.
- **Production Event Telemetry**: High-throughput asynchronous interaction ingestion (`view`, `click`, `add_to_cart`, `purchase`).

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Data Processing & ML** | Python 3.14, Pandas, NumPy, Scikit-Learn, SciPy, PyArrow |
| **Vector Search** | FAISS (Facebook AI Similarity Search - CPU) |
| **API Gateway & Serving** | FastAPI, Uvicorn (ASGI), Pydantic |
| **Event Database** | SQLite (V1 Local ACID) $\to$ PostgreSQL (V2 Distributed) |
| **Frontend Client** | Vite, React / HTML5 & Vanilla CSS |
| **Environment & Tooling** | Python `venv`, Jupyter Notebook, Docker |

---

## 📁 Repository Structure

```text
├── README.md                  # Project overview & quickstart documentation
├── requirements.txt           # Production Python dependencies
├── .gitignore                 # Excluded environments, data, and internal docs
├── ai/
│   ├── data/
│   │   ├── raw/               # Raw Amazon Fashion catalog & review datasets
│   │   ├── processed/         # Cleaned Parquet tables & interaction matrices
│   │   └── embeddings/        # FAISS vector indexes & dense item embeddings
│   ├── notebooks/             # Exploratory data analysis & prototyping
│   ├── models/                # Serialized model artifacts (.pkl, .faiss)
│   └── src/                   # Production modules (data loading, models, evaluation)
│       └── models/            # Recommendation algorithms (CF, Content-Based, Popularity)
├── backend/                   # FastAPI gateway & real-time recommendation service
└── frontend/                  # Interactive fashion storefront web application
```

---

## 🚀 Quick Start Guide

### 1. Clone & Navigate to Repository
```bash
git clone <repository-url>
cd "Recommendation System"
```

### 2. Create and Activate Virtual Environment
```bash
# Create virtual environment
python3 -m venv venv

# Activate on macOS / Linux
source venv/bin/activate
```

### 3. Install Required Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Verify Environment Installation
```bash
python -c "import pandas, numpy, sklearn, faiss; print('All core libraries loaded successfully!')"
```

---

## 🗺️ Engineering Roadmap

- [x] **Phase 1: Architecture & Technical Specifications**
  - System Requirements Specification (SRS)
  - System Architecture Document (SAD) & multi-stage funnel design
- [ ] **Phase 2: Data Exploration & Preprocessing** *(Current Phase)*
  - Amazon Fashion dataset ingestion & deduplication
  - Missing value imputation and timestamp normalization
  - Compressed Parquet generation
- [ ] **Phase 3: Offline Machine Learning Modeling**
  - Content-based dense feature embeddings & FAISS indexing
  - Implicit collaborative filtering matrix factorization
  - Popularity baseline aggregation & offline evaluation
- [ ] **Phase 4: Serving Engine & FastAPI Gateway**
  - Multi-stage hybrid merger & real-time ranking engine
  - Business rules, category diversity sliding window & deduplication
  - REST API contracts (`POST /interactions`, `GET /recommendations`)
- [ ] **Phase 5: Interactive Storefront UI**
  - Modern, responsive fashion e-commerce client
  - Non-blocking telemetry tracking and live recommendation carousels
- [ ] **Phase 6: Docker Containerization & Deployment**
  - Multi-container Docker Compose orchestration
  - Persistent volume mounts and production SLA benchmarks

---

## 📄 License
This project is licensed under the MIT License.
