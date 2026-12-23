# StudyAI — AI-Powered Personalized Learning & Assessment Platform

StudyAI converts college textbooks and PDF study materials into personalized learning resources using Generative AI (Groq), Retrieval-Augmented Generation (RAG), and learning analytics.

## Modules Implemented
- **M1 — Authentication & Profile (`FR-01`):** Supabase Auth (register, login, logout, password reset, persistent sessions), protected routes, student profile & exam-date preferences.
- **M2 — Student Dashboard (`FR-02`):** Live KPI cards (documents, completed quizzes, average score, task progress), weak topics, upcoming tasks, and recent activity.
- **M3 — PDF Upload & Document Management (`FR-03`):** Drag-and-drop PDF upload (`<= 10 MB`, `<= 200` pages), Supabase Storage persistence, PyMuPDF text extraction & chunking, corrupt/scanned PDF error handling, signed-URL preview, retry, and delete.
- **M4 — AI Study Material Generation (`FR-05`, `FR-06`):** Groq-powered document overviews, chapter summaries, important topics, key points, definitions, revision notes, and interactive flip-card flashcards with mastery tracking.
- **M5 — AI Study Assistant / RAG (`FR-04`):** BM25 retrieval over your uploaded PDFs with source page citations, multi-conversation history, and an explicit "not covered" fallback when documents lack the answer.
- **M6 — Intelligent Quiz & Assessment (`FR-07`):** MCQ, fill-in-the-blank, and short-answer quizzes (`easy | medium | hard`, 5–20 questions), server-only `quiz_answer_keys`, server-side grading, explanations, history, and weak-topic detection.
- **M7 — Personalized Study Planner (`FR-08`):** Rule-based recommendation engine (ML-ready interface), daily/weekly schedule generator weighted by weak topics and exam dates, manual tasks, and completion tracking.
- **M8 — Learning Analytics (`FR-09`):** Tracked study time, score trends, topic-wise accuracy (`"Not enough data"` when `< 5` questions), and weekly progress charts via Recharts.

---

## Tech Stack
- **Frontend:** React.js (Vite, `.jsx`), Tailwind CSS, React Router, Axios, Recharts, Lucide React, `@supabase/supabase-js`
- **Backend:** Python Flask (Blueprints), Pydantic, PyMuPDF, `supabase`, `groq`, Gunicorn
- **Database, Auth & Storage:** Supabase (PostgreSQL with Row Level Security, Auth, Private Storage)

---

## Local Setup

### 1. Supabase Database & Storage
Run the SQL migrations in `supabase/migrations/` in order inside your Supabase **SQL Editor**:
1. `001_initial_schema.sql`
2. `002_documents_chunks_storage.sql`
3. `003_summaries_flashcards_ai_usage.sql`
4. `004_conversations_rag.sql`
5. `005_quizzes_and_attempts.sql`
6. `006_planner_enhancements.sql`
7. `007_study_sessions_analytics.sql`

### 2. Backend (Flask)
Requires **Python 3.11+**.
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Fill in SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, GROQ_API_KEY
pytest
ruff check .
python run.py
```
Verify `http://localhost:5000/api/v1/health` returns `{"status": "ok", ...}`.

### 3. Frontend (React + Vite)
```powershell
cd frontend
npm install
copy .env.example .env
# Fill in VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY
npm run lint
npm run build
npm run dev
```
Open `http://localhost:5173`.

---

## Deployment
- **Frontend (Vercel):** Set root directory to `frontend`, build command `npm run build`, output directory `dist`. `frontend/vercel.json` handles SPA routing. Add `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`.
- **Backend (Render):** Use `render.yaml` (root directory `backend`, Gunicorn `wsgi:app`). Add `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GROQ_API_KEY`, and `FRONTEND_ORIGIN`.

---

## Security Highlights
- `GROQ_API_KEY` and `SUPABASE_SERVICE_ROLE_KEY` are strictly server-side and never exposed to the browser.
- Flask verifies every Supabase JWT (`supabase.auth.get_user(token)`) and derives `user_id` strictly from the verified token.
- `quiz_answer_keys` and `ai_usage` have RLS enabled with zero client policies.
- Extracted PDF text is wrapped in `<DOCUMENT_TEXT>` untrusted-data delimiters in AI prompts.
