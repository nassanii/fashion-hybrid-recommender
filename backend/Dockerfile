FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/


CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]



#  ┌───────────────────────────┐
#  │ CMD  uvicorn ...          │  ← metadata only
#  ├───────────────────────────┤
#  │ COPY backend/             │  ← your code         (changes daily)
#  ├───────────────────────────┤
#  │ RUN  pip install          │  ← libraries ~500MB  (changes rarely)
#  ├───────────────────────────┤
#  │ COPY requirements.txt     │
#  ├───────────────────────────┤
#  │ FROM python:3.14-slim     │  ← base image
#  └───────────────────────────┘