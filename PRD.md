# StudyAI: Product Requirements Document

Version 1.2 | 23 December 2026 | Status: Approved (Flask + Firebase + Groq + React/Vite)
Related: [SRS.md](SRS.md) (detailed behaviour), [ARCHITECTURE.md](ARCHITECTURE.md) (design)

## 1. Summary
StudyAI is a web-based, AI-powered personalized learning and assessment platform. Students upload study material and get summaries, flashcards, quizzes, a document-grounded AI tutor, a study planner and performance analytics in one place. It is an academic software development project.

## 2. Problem
Students spend much time making notes and practice questions by hand, struggle with complex concepts, lack personalized help, find scheduling hard, do not know their weak areas, and use scattered tools that each cover one activity.

## 3. Vision
Make education more accessible, organized, personalized and efficient through AI.

## 4. Objectives
1. Central management of study materials
2. Automatic summaries, flashcards and quizzes from documents
3. Personalized explanations through an AI tutor
4. Study scheduling
5. Progress tracking, weak-topic identification and recommendations
6. Less manual preparation time, with a simple interface

## 5. Users
| User | Needs | Release |
|---|---|---|
| Student (primary) | Upload, understand, revise, practise, plan, track | MVP |
| Administrator (secondary) | Monitor usage, manage accounts, review system issues | Later |

## 6. Scope
**In:** authentication, dashboard, document upload and management, text extraction, AI tutor, summaries, flashcards, quizzes, study planner, analytics.

**Out (initial release):** live classes, video calls, student social networking, teacher/institution portals, paid subscriptions, collaborative classrooms, native mobile apps, offline AI, administrator functions.

## 7. Features and priority
| ID | Feature | MVP phase |
|---|---|---|
| FR-01 | Authentication | 1 |
| FR-02 | Dashboard | 1 (grows each phase) |
| FR-03 | Document upload and processing | 1 |
| FR-04 | AI tutor | 1 |
| FR-05 | Summaries | 1 |
| FR-06 | Flashcards | 2 |
| FR-07 | Quizzes and assessment history | 2 |
| FR-08 | Study planner | 3 |
| FR-09 | Analytics and weak topics | 3 |

Phase 3 also covers UI improvement and optimization.

## 8. Primary user flow
Register or log in → dashboard → upload document → system processes it → choose a feature → AI generates the resource → review and save → practise → activity recorded → check analytics → update study plan.

## 9. Success metrics
Numerical targets are set after testing with sample users.

| Metric | Measurement |
|---|---|
| Registration success | Successful registrations / attempts |
| Upload success | Successful / attempted uploads |
| AI generation success | Successful outputs / requests (also per type: summary, flashcard) |
| Quiz completion | Completed / started quizzes |
| Planner usage | Tasks created and completed |
| Engagement | Learning activities per student |
| Reliability | Successful / total requests |

## 10. Risks
| Risk | Mitigation |
|---|---|
| Incorrect AI answers | Retrieval, source references, clear labelling |
| AI rate limits | Request limits, retries, clear errors |
| Large PDFs | Size limit, background processing |
| Poor text extraction | Validate extracted text |
| Unauthorized access | Per-user access policies |
| Complexity | Build one module at a time |
| Team integration | GitHub branches and pull requests |
| Deployment | Test locally first |

## 11. Assumptions and dependencies
Students have internet access and readable digital documents. AI features depend on the external API, its quotas and pricing. Web application first; GitHub for version control.

## 12. Future enhancements
Telugu and multilingual explanations, voice tutor, OCR for scanned PDFs, adaptive learning, spaced repetition, advanced recommendations, teacher/admin dashboards, mobile app, collaboration, exam preparation modes.

## 13. Milestones
Requirements and documentation → environment and repository → frontend → backend and database → document processing and AI → learning modules → testing and integration → deployment and final documentation. Timelines depend on team size and availability. During implementation, each feature is built end to end (database, API, UI, tests).

## 14. Demo readiness
Students can register and log in; upload and process documents; ask questions and get context-based answers; generate summaries; generate and revise flashcards; take quizzes with saved results; create study schedules; view analytics; and their data is access-controlled.

**MVP-ready:** the core flow (upload → generate → save activity) works end to end. **Demo-ready:** all of the above, so all three phases.
