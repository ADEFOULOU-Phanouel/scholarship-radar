-- Scholarship Radar · module Bourses (F01–F11)
-- Profils, fiches de bourses, candidatures et documents, avec sécurité au niveau des lignes.
-- Conçu pour Supabase (schéma auth fourni par Supabase).

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- Types
-- ---------------------------------------------------------------------------
create type public.user_role as enum ('student', 'contributor', 'admin');
create type public.study_level as enum ('licence_1', 'licence_2', 'licence_3', 'master', 'integrated_master_phd');
create type public.scholarship_type as enum ('excellence', 'need_based', 'partial', 'mobility', 'assistantship', 'other');
create type public.provider_kind as enum ('government', 'university', 'foundation', 'international_org', 'company', 'other');
create type public.offer_status as enum ('draft', 'pending_review', 'published', 'archived');
create type public.application_status as enum ('spotted', 'preparing', 'submitted', 'interview', 'accepted', 'rejected');
create type public.document_kind as enum (
  'cv', 'transcript', 'motivation_letter', 'recommendation_letter', 'certificate', 'language_test', 'other'
);

-- ---------------------------------------------------------------------------
-- Profils (un par compte Supabase)
-- ---------------------------------------------------------------------------
create table public.profiles (
  id                uuid primary key references auth.users (id) on delete cascade,
  display_name      text check (length(display_name) <= 120),
  role              public.user_role not null default 'student',
  nationality       char(2) check (nationality ~ '^[A-Z]{2}$'),          -- ISO 3166-1 alpha-2
  residence_country char(2) check (residence_country ~ '^[A-Z]{2}$'),
  current_level     public.study_level,
  target_levels     public.study_level[] not null default '{}',
  domains           text[] not null default '{}',                        -- domaines d'études choisis
  languages         text[] not null default '{}',                        -- ISO 639-1
  timezone          text not null default 'Africa/Porto-Novo',
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- Fiches de bourses (F01)
-- ---------------------------------------------------------------------------
create table public.scholarships (
  id                     uuid primary key default gen_random_uuid(),
  name                   text not null check (length(name) between 3 and 300),
  provider               text not null check (length(provider) between 2 and 200),
  provider_kind          public.provider_kind not null,
  host_countries         char(2)[] not null default '{}',
  levels                 public.study_level[] not null check (cardinality(levels) > 0),
  domains                text[] not null default '{}',                   -- vide = tous les domaines
  scholarship_type       public.scholarship_type not null,
  amount                 numeric(12, 2) check (amount >= 0),
  currency               char(3) check (currency ~ '^[A-Z]{3}$'),
  covers                 text[] not null default '{}'
                         check (covers <@ array['tuition', 'stipend', 'travel', 'insurance', 'housing']),
  teaching_languages     text[] not null default '{}',
  eligible_nationalities char(2)[],                                      -- null = toutes
  excluded_nationalities char(2)[] not null default '{}',
  required_documents     text[] not null default '{}',
  opens_at               date,
  deadline               timestamptz,                                    -- instant exact, fuseau inclus
  deadline_timezone      text,                                           -- fuseau affiché par la source
  official_url           text check (official_url ~ '^https://'),
  verified_at            timestamptz,
  summary                text check (length(summary) <= 1200),
  status                 public.offer_status not null default 'draft',
  is_sample              boolean not null default false,                 -- donnée fictive de démonstration
  created_by             uuid references public.profiles (id) on delete set null,
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now(),
  search                 tsvector generated always as (
                           to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(provider, '') || ' ' || coalesce(summary, ''))
                         ) stored,
  -- F09 : aucune fiche publiée sans lien officiel, date de vérification ni date limite.
  constraint published_needs_source
    check (status <> 'published' or (official_url is not null and verified_at is not null and deadline is not null)),
  constraint amount_has_currency check ((amount is null) = (currency is null)),
  constraint opens_before_deadline check (opens_at is null or deadline is null or opens_at <= deadline::date)
);

create index scholarships_status_deadline_idx on public.scholarships (status, deadline);
create index scholarships_domains_idx on public.scholarships using gin (domains);
create index scholarships_levels_idx on public.scholarships using gin (levels);
create index scholarships_host_countries_idx on public.scholarships using gin (host_countries);
create index scholarships_search_idx on public.scholarships using gin (search);

-- ---------------------------------------------------------------------------
-- Candidatures (F06) et documents (F10)
-- ---------------------------------------------------------------------------
create table public.applications (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  scholarship_id uuid not null references public.scholarships (id) on delete cascade,
  status         public.application_status not null default 'spotted',
  checklist      jsonb not null default '[]' check (jsonb_typeof(checklist) = 'array'),
  notes          text check (length(notes) <= 4000),
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  unique (user_id, scholarship_id)
);

create index applications_user_idx on public.applications (user_id);

create table public.documents (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  kind         public.document_kind not null,
  title        text not null check (length(title) between 1 and 200),
  storage_path text not null,                                            -- chemin dans un bucket privé
  created_at   timestamptz not null default now()
);

create index documents_user_idx on public.documents (user_id);

-- ---------------------------------------------------------------------------
-- Fonctions utilitaires et déclencheurs
-- ---------------------------------------------------------------------------
create or replace function public.touch_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create trigger profiles_touch before update on public.profiles
  for each row execute function public.touch_updated_at();
create trigger scholarships_touch before update on public.scholarships
  for each row execute function public.touch_updated_at();
create trigger applications_touch before update on public.applications
  for each row execute function public.touch_updated_at();

-- Rôle de l'utilisateur connecté. security definer : lit profiles sans repasser par ses propres règles.
create or replace function public.current_user_role() returns public.user_role
language sql stable security definer set search_path = public as $$
  select role from public.profiles where id = auth.uid();
$$;

-- Un utilisateur ne peut pas changer son propre rôle ; seul un administrateur le peut.
create or replace function public.protect_role() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.role is distinct from old.role and coalesce(public.current_user_role() <> 'admin', true) then
    raise exception 'only an admin can change a role';
  end if;
  return new;
end;
$$;

create trigger profiles_protect_role before update on public.profiles
  for each row execute function public.protect_role();

-- ---------------------------------------------------------------------------
-- Sécurité au niveau des lignes
-- ---------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.scholarships enable row level security;
alter table public.applications enable row level security;
alter table public.documents enable row level security;

-- Profils : chacun lit et modifie le sien ; l'administrateur lit tout.
create policy profiles_select on public.profiles for select to authenticated
  using (id = auth.uid() or public.current_user_role() = 'admin');
create policy profiles_insert on public.profiles for insert to authenticated
  with check (id = auth.uid() and role = 'student');
create policy profiles_update on public.profiles for update to authenticated
  using (id = auth.uid() or public.current_user_role() = 'admin')
  with check (id = auth.uid() or public.current_user_role() = 'admin');

-- Bourses : tout le monde lit les fiches publiées ; les contributeurs proposent ; l'administrateur publie.
create policy scholarships_select_published on public.scholarships for select to anon, authenticated
  using (status = 'published');
create policy scholarships_select_own_or_admin on public.scholarships for select to authenticated
  using (created_by = auth.uid() or public.current_user_role() = 'admin');
create policy scholarships_insert on public.scholarships for insert to authenticated
  with check (
    public.current_user_role() = 'admin'
    or (public.current_user_role() = 'contributor' and created_by = auth.uid()
        and status in ('draft', 'pending_review'))
  );
create policy scholarships_update on public.scholarships for update to authenticated
  using (
    public.current_user_role() = 'admin'
    or (public.current_user_role() = 'contributor' and created_by = auth.uid()
        and status in ('draft', 'pending_review'))
  )
  with check (
    public.current_user_role() = 'admin'
    or (public.current_user_role() = 'contributor' and created_by = auth.uid()
        and status in ('draft', 'pending_review'))
  );
create policy scholarships_delete on public.scholarships for delete to authenticated
  using (public.current_user_role() = 'admin');

-- Candidatures et documents : strictement privés.
create policy applications_owner on public.applications for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy documents_owner on public.documents for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());

grant usage on schema public to anon, authenticated;
grant select on public.scholarships to anon;
grant select, insert, update, delete on public.profiles, public.scholarships, public.applications, public.documents
  to authenticated;
