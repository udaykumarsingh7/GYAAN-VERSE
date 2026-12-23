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
