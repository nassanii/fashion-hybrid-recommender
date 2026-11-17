# Selvedge storefront

React + TypeScript + Vite store for trying the recommender in a browser.

## Run

```bash
# 1. API (from the project root, with PostgreSQL running)
venv/bin/uvicorn backend.app.main:app --reload

# 2. Store
cd frontend
npm install
npm run dev        # http://localhost:5173
```

The API address comes from `VITE_API_URL` (default `http://localhost:8000/api/v1`). See `.env.example`.

## Layout

```
src/
  api/          HTTP only: client.ts (one fetch wrapper) + one file per endpoint, types.ts mirrors the API schemas
  hooks/        useAsync: loading / error / data for any request, cancels outdated requests
  lib/          small pure helpers (formatting)
  components/   reusable UI, one folder per component with its own CSS
  pages/        one folder per page, made of sections
  styles/       tokens.css (every color, size, font) and base.css (reset, shared classes)
```

Components never call `fetch` directly: pages and sections ask `api/`, through `useAsync`.
