create table if not exists public.career_learning_roadmaps (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 title text not null,
 result jsonb not null,
 created_at timestamptz not null default now()
);
alter table public.career_learning_roadmaps enable row level security;
revoke all on public.career_learning_roadmaps from anon;
grant select,insert,delete on public.career_learning_roadmaps to authenticated;
drop policy if exists own_read on public.career_learning_roadmaps;
create policy own_read on public.career_learning_roadmaps for select to authenticated using (auth.uid()=user_id);
drop policy if exists own_insert on public.career_learning_roadmaps;
create policy own_insert on public.career_learning_roadmaps for insert to authenticated with check (auth.uid()=user_id);
drop policy if exists own_delete on public.career_learning_roadmaps;
create policy own_delete on public.career_learning_roadmaps for delete to authenticated using (auth.uid()=user_id);
