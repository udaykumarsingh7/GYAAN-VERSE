-- Module 7: Extend study_tasks with priority and task_type for personalized schedules

alter table public.study_tasks
  add column if not exists priority text not null default 'medium' check (priority in ('high', 'medium', 'low')),
  add column if not exists task_type text not null default 'revision' check (
    task_type in ('read', 'summary', 'flashcards', 'quiz', 'revision')
  );

create index if not exists idx_study_tasks_user_date
  on public.study_tasks(user_id, task_date asc, start_time asc);
