# Contract Clause Finder

Upload contracts (PDF or plain text) and search them by clause type —
indemnification, termination, non-compete, confidentiality, governing law,
limitation of liability, force majeure, and assignment.

Full-stack app: **React** (Vite) frontend, **Flask** API, **SQLAlchemy**
storage (PostgreSQL or SQLite), and a **scikit-learn** clause classifier
(TF-IDF word + character n-grams, logistic regression) trained on a labeled
seed corpus of contract clauses. **Macro F1 ≈ 0.91** under stratified 5-fold
cross-validation (`python backend/train.py` reproduces the report).

> Learning project — not legal advice, and classifier output should always be
> reviewed by a human.

## How it works

1. **Extract** — `pypdf` pulls text out of uploaded PDFs (plain `.txt` is read
   directly).
2. **Segment** — contracts are split into clause candidates using paragraph
   breaks and section-heading patterns (`Section 4.`, `ARTICLE IV`, `1.2`,
   `(a)`), with short fragments merged so no text is lost.
3. **Classify** — each clause gets a type and a confidence from the trained
   pipeline; anything below the confidence threshold is labeled `other`
   instead of being force-fitted into a category.
4. **Store & search** — documents and classified clauses are persisted with
   SQLAlchemy; the API supports filtering by clause type, substring text
   search, and a minimum-confidence cutoff.

## Running locally

### Backend (Flask, port 5000)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
python train.py                  # prints the evaluation report, saves the model
python app.py
```

By default the backend uses a local SQLite file. To use PostgreSQL instead:

```bash
docker compose up -d db          # from the repo root
set DATABASE_URL=postgresql+psycopg2://clausefinder:clausefinder@localhost:5432/clausefinder
pip install psycopg2-binary
python app.py
```

### Frontend (React, port 5173)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — API calls are proxied to the Flask server.
Try uploading `sample-contracts/consulting-agreement.txt`.

### Tests

```bash
cd backend
python -m pytest tests -v
```

## API

| Method | Route | Description |
| ------ | ----- | ----------- |
| POST | `/api/documents` | Upload a `.pdf`/`.txt` contract (multipart `file`); returns the stored document |
| GET | `/api/documents` | List uploaded documents |
| GET | `/api/documents/<id>` | One document with all classified clauses |
| DELETE | `/api/documents/<id>` | Remove a document and its clauses |
| GET | `/api/search?type=&q=&min_confidence=` | Search clauses by type, text, confidence |
| GET | `/api/clause-types` | Categories and how many stored clauses match each |

## Classifier evaluation

Run `python backend/train.py` to reproduce:

```
                         precision    recall  f1-score   support
             assignment       0.94      0.85      0.89        20
        confidentiality       1.00      0.70      0.82        20
          force_majeure       1.00      0.95      0.97        20
          governing_law       0.90      0.90      0.90        20
        indemnification       0.91      0.95      0.93        21
limitation_of_liability       0.78      0.95      0.86        19
            non_compete       0.91      1.00      0.95        20
            termination       0.87      0.95      0.91        21

               accuracy                           0.91       161
              macro avg       0.91      0.91      0.91       161

Macro F1: 0.9052
```

Design choice worth noting: no stop-word filtering. In legal text the function
words *are* signal — "may **not** assign", "shall **not** disclose", "in **no**
event" — and removing them measurably hurt accuracy.

## License

MIT
