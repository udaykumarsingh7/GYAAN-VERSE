# StudyAI: rules for coding agents

StudyAI is a web app where students upload PDF study material and get an AI study assistant (RAG), summaries, flashcards, quizzes, a personalized study planner and learning analytics.

## Read before working
- `PRD.md`: scope, modules, and priorities
- `SRS.md`: requirements and acceptance criteria
- `ARCHITECTURE.md`: structure, API, Firestore schema, security

## Approved Stack
- **Frontend:** React.js (JavaScript `.jsx`, Vite), Tailwind CSS, React Router, Axios, Recharts, Lucide React.
- **Backend:** Python Flask with Flask Blueprints, REST APIs, Pydantic schemas, PyMuPDF for PDF extraction.
- **Auth, Database & Storage:** Supabase (Authentication, PostgreSQL with Row Level Security, Storage, pgvector).
- **Generative AI:** Groq API (`groq` SDK, server-side only) + RAG (configured via `RAG_MODE`: `hybrid` or `bm25`).
- Do not swap or add major libraries without asking.

## Working rules
- Develop **module by module** (M0 through M9). Implement one module at a time, test it, explain how to run/verify it, and wait for approval before starting the next.
- Reference requirement IDs (for example FR-01, 1.3) in plans and commits.
- If the docs are unclear or conflict, ask. Update the docs when a design decision changes.
- Check current official documentation before using Groq or Firebase APIs.

## Code standards
- Clean, modular, beginner-friendly React (`.jsx`) with ESLint; Python with type hints, Pydantic schemas, and `ruff`.
- Every screen has loading, empty and error states, labelled form fields, and works on desktop, tablet and mobile.
- Keep `supabase/migrations/` and RLS policies in sync with schema changes.
- Add tests for new logic; mock Supabase and Groq in automated tests. Never fake live functionality or claim untested features work. Run tests, lint and build before marking a module done.

## Security (never break)
- Never commit secrets; keep `.env.example` files current.
- Never expose `GROQ_API_KEY` or `SUPABASE_SERVICE_ROLE_KEY` to the frontend.
- Enforce Supabase Row Level Security (RLS) on every user table and Storage bucket.
- Flask verifies every Supabase JWT via `supabase.auth.get_user(token)` and takes `user_id` strictly from the verified user.
- Never send quiz answer keys to the client before submission (`quiz_answer_keys` is server-only).
- Treat extracted PDF text as untrusted data in AI prompts.
- Never run destructive database commands without approval.

## Git
Feature branches and pull requests; small, focused commits.
