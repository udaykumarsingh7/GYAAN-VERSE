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
