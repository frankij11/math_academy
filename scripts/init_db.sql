-- Ahmed Math Academy — core schema + RLS
--
-- Run this FIRST in the Supabase SQL Editor.
-- Then enable the Stripe Sync Engine in Supabase Dashboard -> Integrations.
-- Finally run `init_stripe_view.sql` to create the subscription view.

create extension if not exists "pgcrypto";

-- ============================================================================
-- parents — identity only. Subscription state lives in stripe.* (Sync Engine).
-- ============================================================================
create table if not exists public.parents (
    id                    uuid primary key references auth.users(id) on delete cascade,
    email                 text not null,
    full_name             text default '',
    stripe_customer_id    text,                         -- links to stripe.customers.id
    created_at            timestamptz not null default now(),
    updated_at            timestamptz not null default now()
);

create index if not exists parents_stripe_customer_idx
    on public.parents (stripe_customer_id);

alter table public.parents enable row level security;

drop policy if exists "parents read own" on public.parents;
create policy "parents read own" on public.parents
    for select using (auth.uid() = id);

drop policy if exists "parents insert own" on public.parents;
create policy "parents insert own" on public.parents
    for insert with check (auth.uid() = id);

drop policy if exists "parents update own" on public.parents;
create policy "parents update own" on public.parents
    for update using (auth.uid() = id) with check (auth.uid() = id);

-- ============================================================================
-- tier_prices — maps Stripe price IDs -> our internal tier names
-- Seed this AFTER you've created your Stripe products. See scripts/seed_tier_prices.sql.
-- ============================================================================
create table if not exists public.tier_prices (
    tier              text primary key
                        check (tier in ('practice','homework','elite')),
    stripe_price_id   text not null unique
);

alter table public.tier_prices enable row level security;

-- Everyone authenticated can read (needed so the view below can resolve tiers)
drop policy if exists "tier_prices read auth" on public.tier_prices;
create policy "tier_prices read auth" on public.tier_prices
    for select using (auth.role() = 'authenticated');
-- writes via service_role only (bypasses RLS)

-- ============================================================================
-- students
-- ============================================================================
create table if not exists public.students (
    id             uuid primary key default gen_random_uuid(),
    parent_id      uuid not null references public.parents(id) on delete cascade,
    display_name   text not null,
    grade_level    int  not null check (grade_level between 1 and 12),
    interests      text[] not null default '{}',
    avatar_color   text default 'teal',
    created_at     timestamptz not null default now()
);

create index if not exists students_parent_idx on public.students (parent_id);

alter table public.students enable row level security;

drop policy if exists "students access own" on public.students;
create policy "students access own" on public.students
    for all using (parent_id = auth.uid()) with check (parent_id = auth.uid());

-- ============================================================================
-- concepts (static reference)
-- ============================================================================
create table if not exists public.concepts (
    concept_id        text primary key,
    course            text not null,
    skill             text not null,
    grade_level       int  not null,
    concept_level     int  not null,
    prerequisite_ids  text[] not null default '{}',
    description       text default ''
);

alter table public.concepts enable row level security;

drop policy if exists "concepts readable to auth" on public.concepts;
create policy "concepts readable to auth" on public.concepts
    for select using (auth.role() = 'authenticated');

-- ============================================================================
-- questions (static reference)
-- ============================================================================
create table if not exists public.questions (
    question_id        text primary key,
    concept_id         text not null references public.concepts(concept_id),
    difficulty         int  not null check (difficulty between 1 and 5),
    foundational_tags  text[] not null default '{}',
    interest_tags      text[] not null default '{}',
    question_text      text not null,
    choices            jsonb not null,
    correct_answer     text not null,
    hint               text default '',
    explanation        text default ''
);

create index if not exists questions_concept_idx on public.questions (concept_id);

alter table public.questions enable row level security;

drop policy if exists "questions readable to auth" on public.questions;
create policy "questions readable to auth" on public.questions
    for select using (auth.role() = 'authenticated');

-- ============================================================================
-- attempts (per-answer log)
-- ============================================================================
create table if not exists public.attempts (
    id             uuid primary key default gen_random_uuid(),
    student_id     uuid not null references public.students(id) on delete cascade,
    question_id    text not null references public.questions(question_id),
    concept_id     text not null references public.concepts(concept_id),
    chosen_answer  text not null,
    is_correct     boolean not null,
    hint_used      boolean not null default false,
    answered_at    timestamptz not null default now()
);

create index if not exists attempts_student_time_idx
    on public.attempts (student_id, answered_at desc);
create index if not exists attempts_student_concept_idx
    on public.attempts (student_id, concept_id);

alter table public.attempts enable row level security;

drop policy if exists "attempts via own student" on public.attempts;
create policy "attempts via own student" on public.attempts
    for all
    using (exists (select 1 from public.students s
                   where s.id = attempts.student_id and s.parent_id = auth.uid()))
    with check (exists (select 1 from public.students s
                        where s.id = attempts.student_id and s.parent_id = auth.uid()));

-- ============================================================================
-- concept_mastery (rollup per student+concept)
-- ============================================================================
create table if not exists public.concept_mastery (
    student_id          uuid not null references public.students(id) on delete cascade,
    concept_id          text not null references public.concepts(concept_id),
    attempts_count      int  not null default 0,
    correct_count       int  not null default 0,
    hint_used_count     int  not null default 0,
    last_attempted_at   timestamptz,
    primary key (student_id, concept_id)
);

alter table public.concept_mastery enable row level security;

drop policy if exists "mastery via own student" on public.concept_mastery;
create policy "mastery via own student" on public.concept_mastery
    for all
    using (exists (select 1 from public.students s
                   where s.id = concept_mastery.student_id and s.parent_id = auth.uid()))
    with check (exists (select 1 from public.students s
                        where s.id = concept_mastery.student_id and s.parent_id = auth.uid()));

-- ============================================================================
-- updated_at trigger
-- ============================================================================
create or replace function public.set_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

drop trigger if exists parents_updated_at on public.parents;
create trigger parents_updated_at
    before update on public.parents
    for each row execute function public.set_updated_at();
