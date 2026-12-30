-- Scholarship Radar · conditions et dates précises des vraies bourses
-- Miroir de backend/app/scholarships/models.py : chaque contrôle de l'API existe aussi ici.

create type public.deadline_kind as enum ('student', 'institution');
create type public.cefr_level as enum ('A1', 'A2', 'B1', 'B2', 'C1', 'C2');

-- ---------------------------------------------------------------------------
-- Fiches de bourses
-- ---------------------------------------------------------------------------
alter table public.scholarships
  -- « 1 400 € » ne veut rien dire sans période : par mois, par an ou au total.
  add column amount_period text check (amount_period in ('month', 'year', 'total')),
  -- student = date que l'étudiant doit respecter ;
  -- institution = date de dépôt par l'établissement (Eiffel), celle de l'étudiant est plus tôt.
  add column deadline_kind public.deadline_kind not null default 'student',
  add column early_deadline timestamptz,
  add column early_deadline_label text check (length(early_deadline_label) <= 160),
  -- false = dates du calendrier habituel, édition pas encore annoncée.
  add column dates_confirmed boolean not null default true,
  add column eligible_residence_countries char(2)[],                -- null = toute résidence
  add column max_age smallint check (max_age between 15 and 99),
  add column min_prior_degree_years smallint check (min_prior_degree_years between 1 and 8),
  -- [{"language": "en", "min_level": "B2", "accepted_tests": ["IELTS Academic 5.5"]}]
  add column language_requirements jsonb not null default '[]'
    check (jsonb_typeof(language_requirements) = 'array'),
  add constraint amount_has_period
    check (amount is null or amount_period is not null),
  add constraint early_deadline_before_deadline
    check (early_deadline is null or (deadline is not null and early_deadline < deadline)),
  add constraint early_deadline_explained
    check (early_deadline is null or early_deadline_label is not null);

-- ---------------------------------------------------------------------------
-- Profils : ce qu'il faut pour vérifier ces conditions
-- ---------------------------------------------------------------------------
alter table public.profiles
  add column birth_date date check (birth_date > date '1900-01-01'),
  add column prior_degree_years smallint check (prior_degree_years between 1 and 8),
  -- {"en": "B2", "fr": "C2"}
  add column language_levels jsonb not null default '{}'
    check (jsonb_typeof(language_levels) = 'object');
