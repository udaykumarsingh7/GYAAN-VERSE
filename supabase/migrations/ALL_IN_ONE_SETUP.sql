-- === 001_initial_schema.sql ===
-- StudyAI Initial Supabase Schema (Modules 1 & 2, plus core RLS foundations)
-- Run in Supabase SQL Editor or via Supabase CLI migrations.

create extension if not exists "uuid-ossp";
create extension if not exists vector;

-- 1. Student Profiles (Module 1 - FR-01)
create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  email text not null default '',
  full_name text not null default 'Student',
  institution text not null default '',
  semester text not null default '',
  timezone text not null default 'UTC',
  daily_study_minutes integer not null default 120 check (daily_study_minutes between 15 and 720),
  exam_dates jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

create policy "Users can view own profile"
  on public.profiles for select
  using (auth.uid() = user_id);

create policy "Users can insert own profile"
  on public.profiles for insert
  with check (auth.uid() = user_id);

create policy "Users can update own profile"
  on public.profiles for update
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- 2. Documents (Module 3 - FR-03; queried by Module 2 Dashboard)
create table if not exists public.documents (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  filename text not null,
  storage_path text not null,
  mime_type text not null default 'application/pdf',
  size_bytes bigint not null default 0,
  page_count integer not null default 0,
  status text not null default 'uploaded' check (status in ('uploaded', 'processing', 'ready', 'failed')),
  error_message text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.documents enable row level security;

create policy "Users manage own documents"
  on public.documents for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- 3. Quiz Attempts (Module 6 - FR-07; queried by Module 2 Dashboard)
create table if not exists public.quiz_attempts (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  quiz_id uuid not null,
  quiz_title text not null default '',
  difficulty text not null default 'medium',
  status text not null default 'in_progress' check (status in ('in_progress', 'submitted')),
  score numeric(6,2) not null default 0,
  max_score numeric(6,2) not null default 0,
  percentage numeric(5,2) not null default 0,
  weak_topics jsonb not null default '[]'::jsonb,
  started_at timestamptz not null default now(),
  submitted_at timestamptz
);

alter table public.quiz_attempts enable row level security;

create policy "Users view own quiz attempts"
  on public.quiz_attempts for select
  using (auth.uid() = user_id);

-- 4. Study Tasks (Module 7 - FR-08; queried by Module 2 Dashboard)
create table if not exists public.study_tasks (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  task_date date not null,
  start_time time,
  duration_minutes integer not null default 30,
  topic text not null default '',
  document_id uuid references public.documents(id) on delete set null,
  status text not null default 'pending' check (status in ('pending', 'completed')),
  completed_at timestamptz,
  created_at timestamptz not null default now()
);

alter table public.study_tasks enable row level security;

create policy "Users manage own study tasks"
  on public.study_tasks for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- 5. Activity Log (Module 2 Dashboard)
create table if not exists public.activity_log (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  activity_type text not null,
  title text not null,
  ref_id text,
  created_at timestamptz not null default now()
);

alter table public.activity_log enable row level security;

create policy "Users view own activity log"
  on public.activity_log for select
  using (auth.uid() = user_id);


-- === 002_documents_chunks_storage.sql ===
-- Module 3: Document Chunks & Private Storage Bucket Policies

create table if not exists public.document_chunks (
  id uuid primary key default uuid_generate_v4(),
  document_id uuid not null references public.documents(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  chunk_index integer not null,
  page_number integer not null default 1,
  content text not null,
  token_count integer not null default 0,
  created_at timestamptz not null default now()
);

create index if not exists idx_document_chunks_doc_idx
  on public.document_chunks(user_id, document_id, chunk_index);

alter table public.document_chunks enable row level security;

create policy "Users can view own document chunks"
  on public.document_chunks for select
  using (auth.uid() = user_id);

-- Private Storage bucket for uploaded PDFs
insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;

create policy "Users can upload own PDFs"
  on storage.objects for insert
  with check (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Users can read own PDFs"
  on storage.objects for select
  using (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Users can delete own PDFs"
  on storage.objects for delete
  using (
    bucket_id = 'documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );


-- === 003_summaries_flashcards_ai_usage.sql ===
-- Module 4: Summaries, Flashcard Decks, and Server-Only AI Usage Tracking

create table if not exists public.summaries (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  document_title text not null default '',
  title text not null,
  summary_type text not null default 'overview' check (
    summary_type in ('overview', 'chapter', 'topics', 'key_points', 'definitions', 'revision_notes')
  ),
  content jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_summaries_user_created
  on public.summaries(user_id, created_at desc);

alter table public.summaries enable row level security;

create policy "Users manage own summaries"
  on public.summaries for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create table if not exists public.flashcard_decks (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  document_title text not null default '',
  title text not null,
  card_count integer not null default 0,
  cards jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_flashcard_decks_user_created
  on public.flashcard_decks(user_id, created_at desc);

alter table public.flashcard_decks enable row level security;

create policy "Users manage own flashcard decks"
  on public.flashcard_decks for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- Server-only AI rate limit tracking (no client policies)
create table if not exists public.ai_usage (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  endpoint text not null,
  created_at timestamptz not null default now()
);

create index if not exists idx_ai_usage_user_created
  on public.ai_usage(user_id, created_at desc);

alter table public.ai_usage enable row level security;


-- === 004_conversations_rag.sql ===
-- Module 5: AI Study Assistant Conversations & Messages

create table if not exists public.conversations (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  document_title text not null default 'All Documents',
  title text not null default 'New Study Chat',
  last_message_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create index if not exists idx_conversations_user_recent
  on public.conversations(user_id, last_message_at desc);

alter table public.conversations enable row level security;

create policy "Users manage own conversations"
  on public.conversations for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create table if not exists public.chat_messages (
  id uuid primary key default uuid_generate_v4(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  grounded boolean not null default true,
  sources jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_chat_messages_conv_created
  on public.chat_messages(conversation_id, created_at asc);

alter table public.chat_messages enable row level security;

create policy "Users manage own chat messages"
  on public.chat_messages for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);


-- === 005_quizzes_and_attempts.sql ===
-- Module 6: Intelligent Quizzes, Server-Only Answer Keys, and Attempt Responses

create table if not exists public.quizzes (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  document_title text not null default '',
  title text not null,
  difficulty text not null default 'medium' check (difficulty in ('easy', 'medium', 'hard')),
  question_types jsonb not null default '["mcq"]'::jsonb,
  question_count integer not null default 0,
  questions jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_quizzes_user_created
  on public.quizzes(user_id, created_at desc);

alter table public.quizzes enable row level security;

create policy "Users view own quizzes"
  on public.quizzes for select
  using (auth.uid() = user_id);

-- Server-only answer keys (RLS enabled, ZERO client policies)
create table if not exists public.quiz_answer_keys (
  quiz_id uuid primary key references public.quizzes(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  answers jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

alter table public.quiz_answer_keys enable row level security;

-- Extend quiz_attempts from 001_initial_schema.sql with responses & duration
alter table public.quiz_attempts
  add column if not exists duration_seconds integer not null default 0,
  add column if not exists responses jsonb not null default '[]'::jsonb;

create index if not exists idx_quiz_attempts_user_submitted
  on public.quiz_attempts(user_id, submitted_at desc);


-- === 006_planner_enhancements.sql ===
-- Module 7: Extend study_tasks with priority and task_type for personalized schedules

alter table public.study_tasks
  add column if not exists priority text not null default 'medium' check (priority in ('high', 'medium', 'low')),
  add column if not exists task_type text not null default 'revision' check (
    task_type in ('read', 'summary', 'flashcards', 'quiz', 'revision')
  );

create index if not exists idx_study_tasks_user_date
  on public.study_tasks(user_id, task_date asc, start_time asc);


-- === 007_study_sessions_analytics.sql ===
-- Module 8: Tracked Study Sessions for Learning Analytics

create table if not exists public.study_sessions (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  module text not null default 'general',
  duration_minutes integer not null check (duration_minutes between 1 and 720),
  document_id uuid references public.documents(id) on delete set null,
  created_at timestamptz not null default now()
);

create index if not exists idx_study_sessions_user_created
  on public.study_sessions(user_id, created_at desc);

alter table public.study_sessions enable row level security;

create policy "Users manage own study sessions"
  on public.study_sessions for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);


-- === 008_grant_service_role.sql ===
-- Grant schema & table privileges so Flask (service_role) and RLS-protected clients (authenticated) work cleanly

grant usage on schema public to anon, authenticated, service_role;
grant all on all tables in schema public to service_role;
grant all on all sequences in schema public to service_role;
grant select, insert, update, delete on all tables in schema public to authenticated;
grant usage, select on all sequences in schema public to authenticated;

