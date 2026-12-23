# StudyAI: Software Requirements Specification

Version 1.0 | 22 December 2026 | Source: [PRD.md](PRD.md)

## 1. Introduction
**Purpose:** testable requirements for developers, testers and AI coding agents.
**Scope:** responsive web app as defined in PRD section 6.
**Terms:** RAG = retrieval-augmented generation. RLS = Row Level Security. Chunk = a passage of extracted text.
**Note:** values marked **[P]** are proposed defaults not stated in the original PRD. The team should confirm them.

## 2. Overview
React.js (Vite) client, Python Flask backend (Blueprints), Supabase (Auth, Postgres, Storage, pgvector), Groq API. One user role in this release: student. Needs internet; current Chrome, Edge, Firefox and Safari **[P]**.

Note: Module 1–9 implementation defaults use PDF-only upload (max 10 MB / 200 pages), `quiz_answer_keys` isolated in a server-only Firestore collection, and weak-topic threshold of ≥ 5 answered questions and < 60% accuracy.

## 3. Functional requirements

### 3.1 Authentication (FR-01)
- 1.1 Register with name, email and password (minimum 8 characters **[P]**).
- 1.2 Log in and log out.
- 1.3 Reset a forgotten password by emailed link.
- 1.4 Keep the session across page reloads until logout or expiry.
- 1.5 Each user can access only their own data.

**Accept:** valid registration succeeds; wrong credentials show a generic error that does not reveal whether the email exists; protected pages redirect to login; protected APIs return 401.

### 3.2 Dashboard (FR-02)
- 2.1 Show profile, documents, quiz statistics, study progress and recent activity.
- 2.2 Link to all modules.
- 2.3 Show helpful empty states when there is no data.

**Accept:** figures match stored records of the signed-in student; all links work.

### 3.3 Documents (FR-03)
- 3.1 Upload PDF and TXT, maximum 10 MB and 200 pages **[P]**.
- 3.2 Validate extension, content type and size on the server.
- 3.3 Store file and metadata; extract text; chunk and embed it.
- 3.4 Show status: `uploaded`, `processing`, `ready`, `failed` (with reason).
- 3.5 List and delete documents. Deletion removes file, text, chunks and embeddings. Saved summaries, flashcards and quiz history remain, without the document link **[P]**.
- 3.6 A failed document can be retried.

**Accept:** valid files reach `ready`; other formats are rejected; a PDF without extractable text fails with a clear message (no OCR in this release); text is linked to the correct document.

### 3.4 AI tutor (FR-04)
- 4.1 Ask questions about one selected document or all ready documents **[P]**.
- 4.2 Retrieve relevant chunks belonging to the user and answer from them.
- 4.3 Show a conversation view and save the history.
- 4.4 Cite source document and page for document-based answers.
- 4.5 If the documents do not cover the question, say so. Any general explanation offered must be clearly labelled as not from the documents.

**Accept:** answers display with real source references; an off-topic question gets the limitation message and no invented citation.

### 3.5 Summaries (FR-05)
- 5.1 Generate a concise summary of a selected ready document, organised into overview and key concepts.
- 5.2 Long documents are summarised in sections and then combined.
- 5.3 Save, list, view and delete summaries.

**Accept:** content comes from the selected document; saved summaries reopen later.

### 3.6 Flashcards (FR-06)
- 6.1 Generate 10 cards by default (5 to 30) **[P]** with question, answer and topic.
- 6.2 Show question first; reveal answer; move previous and next.
- 6.3 Save decks and revise them later.

**Accept:** cards match the selected material; saved decks are reviewable.

### 3.7 Quizzes (FR-07)
- 7.1 Generate multiple-choice quizzes of 5 to 20 questions, default 10 **[P]**.
- 7.2 Each question has 4 options, exactly one correct, a topic and an explanation **[P]**.
- 7.3 Correct answers are not sent to the client before submission.
- 7.4 The server scores submissions; unanswered questions count as wrong.
- 7.5 After submission show score, correct answers and explanations.
- 7.6 Store every attempt and show history.

**Accept:** scoring is correct; results are saved to the right account; one attempt cannot be submitted twice.

### 3.8 Study planner (FR-08)
- 8.1 Create, edit and delete tasks with title, date and duration; optional start time and linked document.
- 8.2 Calendar or schedule view plus upcoming list.
- 8.3 Mark complete or incomplete; show completion rate.

**Accept:** tasks appear on the correct date in the user's time zone; status persists.

### 3.9 Analytics (FR-09)
- 9.1 Show scores over time, average score, history and task completion, with charts.
- 9.2 Weak topic: at least 5 answered questions in the topic and accuracy below 60% **[P]**.
- 9.3 With less data, show "not enough data" instead of a judgement.
- 9.4 Recommend revision actions for weak topics (review summary, flashcards, new quiz).

**Accept:** values are computed only from stored attempts and tasks, and match manual calculation.

## 4. External interfaces
- **UI:** desktop and mobile responsive; consistent navigation; loading, empty and error states.
- **API:** REST over HTTPS, JSON, Bearer token. See ARCHITECTURE.md section 5.
- **Services:** Supabase Auth, Storage and Postgres; Groq API.

## 5. Non-functional requirements
| ID | Requirement |
|---|---|
| NFR-01 | Pages usable within 3 s on broadband **[P]** |
| NFR-02 | Non-AI API calls respond within 1 s for 95% of requests under demo load **[P]** |
| NFR-03 | Long tasks show processing status |
| NFR-04 | Support 20 concurrent users in demo deployment **[P]** |
| NFR-05 | HTTPS in production; secrets only in server environment variables |
| NFR-06 | RLS on every user table; file access restricted to owner |
| NFR-07 | Uploaded text is treated as data, never as instructions to the AI |
| NFR-08 | AI requests limited per user (20 per minute, 200 per day **[P]**) |
| NFR-09 | AI failures give a clear retryable error; saved progress is never lost |
| NFR-10 | Keyboard accessible, labelled form fields **[P]** |
| NFR-11 | Modular code; AI provider behind one interface |

## 6. Verification
| Requirement | Test method |
|---|---|
| FR-01, NFR-05/06 | API tests with two users; cross-user access must fail |
| FR-03 | Valid, oversized, wrong-type, scanned and corrupt files |
| FR-04 to FR-07 | Mocked AI unit tests plus manual quality review on sample documents |
| FR-07, FR-09 | Unit tests for scoring and weak-topic rules |
| FR-02, FR-08 | End-to-end UI tests |
