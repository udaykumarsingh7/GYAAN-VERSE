# StudyAI: System Architecture

Version 2.0 | 23 December 2026 | Implements [SRS.md](SRS.md). Approved stack: React + Vite + Flask + Firebase + Groq.

## 1. Overview
```mermaid
flowchart LR
  U[Student browser] --> FE["React + Vite SPA"]
  FE -->|sign up, login, reset| AUTH["Firebase Auth"]
  FE -->|REST + Firebase ID Token| API["Flask REST API (Blueprints)"]
  API -->|verify_id_token| AUTH
  API --> DB[("Cloud Firestore")]
  API --> ST["Firebase Storage"]
  API --> AI["Groq API (Server-side)"]
```

## 2. Approved Stack
- **Frontend:** React.js (Vite, `.jsx`), Tailwind CSS, React Router, Axios, Recharts, Lucide React, Firebase Web SDK (Auth only).
- **Backend:** Python Flask, Flask Blueprints, Flask-CORS, Pydantic, PyMuPDF, `firebase-admin`, `groq` SDK.
- **Database & Storage:** Cloud Firestore and Firebase Storage (with `firestore.rules`, `firestore.indexes.json`, `storage.rules`).
- **Generative AI & RAG:** Groq API for LLM generation (note: Groq does not host native embedding models). Retrieval strategy is controlled by `RAG_MODE`: `hybrid` (local `sentence-transformers` + BM25) or `bm25` (lightweight lexical fallback).

## 3. Repository Layout
```text
study ai/
  AGENTS.md, PRD.md, SRS.md, ARCHITECTURE.md, PROMPTS.md
  firebase.json, firestore.rules, firestore.indexes.json, storage.rules
  frontend/
    .env.example, package.json, vite.config.js, tailwind.config.js
    src/{config,context,routes,services,components,pages,utils}
  backend/
    .env.example, requirements.txt, run.py, wsgi.py, pytest.ini
    app/{__init__.py,config.py,extensions.py,middleware,blueprints,services,schemas,utils}
    tests/
```
`blueprints/` holds thin HTTP route handlers only; `services/` holds business logic; `schemas/` holds Pydantic validation models.

## 4. Key Flows
- **Authentication (M1):** Client signs up / logs in / resets password directly via Firebase Auth. Axios attaches `Authorization: Bearer <idToken>` on every API call. Flask middleware `@require_auth` verifies the token via `firebase_admin.auth.verify_id_token` and sets `g.uid`. All backend queries scope by `g.uid`.
- **Document Processing (M3):** Validate `.pdf` extension, magic bytes (`%PDF-`), size (<= 10 MB), page count (<= 200) -> upload to `users/{uid}/documents/{docId}/{filename}` -> extract text page-by-page via PyMuPDF -> reject corrupted/empty/scanned PDFs with clear error -> chunk (~800 tokens, 100 overlap, preserving page numbers) -> index in `document_chunks` -> mark `ready` or `failed`.
- **RAG Assistant (M5):** Score user question against user's chunks -> if nothing meets similarity threshold, state that documents do not cover the question -> otherwise send untrusted-delimited passages to Groq -> validate cited page numbers/document IDs server-side -> persist to `conversations/{id}/messages`.
- **Generation (M4, M6):** Collect chunks (section-wise map-reduce for long PDFs) -> request structured JSON from Groq -> validate with Pydantic -> retry once -> save.
- **Quiz Scoring (M6):** Correct answers and explanations live exclusively in server-only `quiz_answer_keys/{quizId}`. `POST /attempts/{id}/submit` grades on the server and records weak topics.
- **Personalization (M7, M8):** Rule-based `recommendation_service.py` (ML-ready interface). Weak topic: >= 5 answered questions and accuracy < 60%; Strong topic: >= 5 and accuracy >= 80%; otherwise `"Not enough data"`.

## 5. API (`/api/v1`, Bearer Firebase ID Token required except `/health`)
| Method and path | Purpose |
|---|---|
| `GET /health` | Health check |
| `GET, PATCH /profile` | Read / update student profile & preferences |
| `GET /dashboard` | Aggregated overview (M2) |
| `POST, GET /documents` · `GET, DELETE /documents/{id}` · `GET /documents/{id}/view-url` · `POST /documents/{id}/retry` | PDF upload, list, status, preview, retry, delete (M3) |
| `POST /summaries/generate` · `GET /summaries` · `GET, DELETE /summaries/{id}` | AI summaries & study notes (M4) |
| `POST /flashcards/generate` · `GET /flashcards` · `PATCH, DELETE /flashcards/{id}` | Flashcards (M4) |
| `POST, GET /assistant/conversations` · `DELETE /assistant/conversations/{id}` · `GET /assistant/conversations/{id}/messages` · `POST /assistant/conversations/{id}/chat` | RAG tutor & history (M5) |
| `POST /quizzes/generate` · `GET /quizzes` · `GET, DELETE /quizzes/{id}` | Quizzes without answers (M6) |
| `POST /quizzes/{id}/attempts` · `POST /attempts/{id}/submit` · `GET /attempts` · `GET /attempts/{id}` | Quiz taking, grading, history (M6) |
| `POST /planner/generate` · `GET, POST /planner/tasks` · `PATCH, DELETE /planner/tasks/{id}` · `GET /planner/recommendations` | Planner & rule-based recs (M7) |
| `GET /analytics` · `POST /analytics/study-session` | Analytics & study-time tracking (M8) |

Errors: `{"error": {"code": "...", "message": "..."}}` with HTTP 400, 401, 403, 404, 409, 413, 415, 429, 500, or 502.

## 6. Firestore Collections
1. `users/{uid}`: profile, timezone, `daily_study_minutes`, `exam_dates`
2. `documents/{docId}`: owner metadata, `storage_path`, `status`, `chapters`, `chunk_count`
3. `document_chunks/{chunkId}` *(server-only)*: page-mapped text chunks (+ optional embeddings)
4. `summaries/{summaryId}`: overview, chapter summaries, topics, key points, definitions, revision notes
5. `flashcards/{deckId}`: decks and cards with `mastered` flags
6. `conversations/{convId}` + `messages/{msgId}`: assistant history and citations
7. `quizzes/{quizId}`: safe quiz questions (MCQ, fill-in-the-blank, short answer) — **no answers**
8. `quiz_answer_keys/{quizId}` *(server-only)*: correct answers and explanations
9. `quiz_attempts/{attemptId}`: submitted responses, scores, explanations, `weak_topics`
10. `study_schedules/{scheduleId}`: generated & manual study tasks
11. `learning_analytics/{uid}` + `activity_log/{logId}`: aggregated stats and recent activity
12. `ai_usage/{usageId}` *(server-only)*: per-user AI rate-limit tracking

## 7. Security
- Browser gets only Firebase Web public config (`VITE_FIREBASE_*`) and `VITE_API_BASE_URL`.
- `GROQ_API_KEY` and Firebase Admin service account are strictly backend-only.
- Firestore rules enforce `user_id == request.auth.uid` on user collections and deny all direct client access to `document_chunks`, `quiz_answer_keys`, and `ai_usage`.
- Storage rules restrict `users/{uid}/documents/{allPaths=**}` to the owning user (`application/pdf`, `<= 10 MB`).
- CORS restricted to `FRONTEND_ORIGIN`. Uploaded text treated as untrusted data; AI output rendered safely without raw HTML.

## 8. Configuration
- **Frontend:** `VITE_API_BASE_URL`, `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_STORAGE_BUCKET`, `VITE_FIREBASE_MESSAGING_SENDER_ID`, `VITE_FIREBASE_APP_ID`
- **Backend:** `FLASK_ENV`, `PORT`, `FRONTEND_ORIGIN`, `MAX_UPLOAD_MB`, `MAX_PDF_PAGES`, `FIREBASE_SERVICE_ACCOUNT_PATH`, `FIREBASE_SERVICE_ACCOUNT_JSON`, `FIREBASE_STORAGE_BUCKET`, `GROQ_API_KEY`, `GROQ_MODEL`, `RAG_MODE`, `AI_RATE_LIMIT_PER_MIN`, `AI_RATE_LIMIT_PER_DAY`
