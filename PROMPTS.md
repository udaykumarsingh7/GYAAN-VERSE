# Prompts for Antigravity

Open the `studyai` folder as your workspace. Run one prompt at a time, review the plan, then test before the next.

**0. Understand**
> Read AGENTS.md and everything in docs/. Summarize the project, list unclear points and propose an implementation plan. Do not write code yet.

**1. Setup**
> Scaffold the repository layout in ARCHITECTURE.md section 3, with .env.example files, a health endpoint and lint and test setup. No features yet.

**2. Database and authentication**
> Create Supabase migrations with RLS for profiles, documents, chunks and activity_log, then implement FR-01 and the dashboard shell (FR-02). Test that one user cannot read another's data.

**3. Documents**
> Implement FR-03 end to end, including status, retry and delete. Test with valid, oversized, wrong-type and scanned files.

**4. Tutor and summaries (completes Phase 1)**
> Implement FR-04 and FR-05 with the retrieval flow in ARCHITECTURE.md section 4. Verify that an off-topic question gets the limitation message.

**5. Flashcards and quizzes (Phase 2)**
> Implement FR-06 and FR-07. Verify that correct answers are not in any response before submission.

**6. Planner and analytics (Phase 3)**
> Implement FR-08 and FR-09 and complete the dashboard. Unit test the weak-topic rule.

**7. Release**
> Check every acceptance criterion in SRS.md and report pass or fail with evidence. Fix failures, then prepare deployment to Vercel and Render with a README.
