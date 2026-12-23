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
