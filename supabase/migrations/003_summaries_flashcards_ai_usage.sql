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
