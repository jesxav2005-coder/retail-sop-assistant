# Retail SOP Assistant

Retail SOP Assistant is an internal support bot for retail standard operating procedures. It helps users search SOP content for billing exceptions, returns, ordering, cancellations, and stock processes with role-based access, cited answers, document version tracking, and answer-quality feedback.

## Project Details

- Project Code: PRJ-048
- Domain: Retail
- Category: Internal SOP Assistants
- Focus: GenAI / RAG
- Stack: FastAPI, Streamlit, LangChain, FAISS, SQLite

## Features

- Role-based SOP access for Customer, Cashier, Manager, and Admin.
- SOP search using a FAISS vector index.
- Cited answers with source document names and versions.
- Admin document upload and vector index refresh.
- Versioned document records in SQLite.
- Good/Bad answer feedback with rating, issue reason, suggestion, citations, and review status.
- Admin feedback dashboard with metrics, table view, pending-review count, and CSV export.
- Local launcher scripts for backend and frontend.
- Automated API validation tests.

## Role Access

| Role | Access |
|---|---|
| Customer | Ordering, cancellation, returns |
| Cashier | Customer SOPs plus billing exceptions |
| Manager | Billing, returns, ordering, cancellation, stock |
| Admin | Document upload, version history, feedback dashboard |

## Demo Passwords

| Role | Password |
|---|---|
| Cashier | `cash123` |
| Manager | `manager123` |
| Admin | `admin123` |

Customer does not require a password.

## Project Structure

```text
retail-sop-assistant/
  app/
    main.py          # FastAPI backend
    ui.py            # Streamlit frontend
    database.py      # SQLite helpers
    vector_store.py  # FAISS document index and retrieval
  docs/              # Sample SOP documents
  faiss_index/       # Generated FAISS index
  tests/             # Automated API tests
  requirements.txt
  start_backend.bat
  start_streamlit.bat
```

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

## Run The Application

Start the FastAPI backend:

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 9000
```

Start the Streamlit frontend in a second terminal:

```powershell
.venv\Scripts\python.exe -m streamlit run app\ui.py --server.port 8501
```

Open:

```text
http://127.0.0.1:8501
```

On Windows, you can also double-click:

- `start_backend.bat`
- `start_streamlit.bat`

Keep both terminal windows open while using the app.

## Testing

Run automated tests:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Current test coverage includes:

- Backend health endpoint.
- Customer stock access denial.
- Cashier billing answer with citations.
- Manager stock answer with citations.
- Feedback save and admin feedback dashboard.

## Demo Flow

1. Open the Streamlit app.
2. Ask as Customer: `stock process`.
   - Expected: access denied.
3. Switch to Cashier using `cash123`.
4. Ask: `billing exception`.
   - Expected: billing SOP answer with citations.
5. Click Bad feedback.
   - Choose a reason, rating, and suggestion.
6. Switch to Admin using `admin123`.
7. Open Answer Quality Feedback.
   - Expected: feedback metrics, table, pending review, CSV download.
8. Upload a new `.txt` SOP document in Knowledge Repository.
   - Expected: version record saved and FAISS index refreshed.

## Notes

- The app uses sample/dummy SOP data in the `docs/` folder.
- No private API keys are required.
- The FAISS retriever uses deterministic local embeddings so the demo can run offline.
