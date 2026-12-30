-- Tests des contraintes et de la sécurité au niveau des lignes du module Bourses.
-- À lancer après auth_stub.sql et les migrations. Toute erreur arrête le script (ON_ERROR_STOP).

\set ON_ERROR_STOP on

-- Comptes de test : alice et bob (étudiants), carla (contributrice), dan (administrateur).
insert into auth.users (id) values
  ('00000000-0000-0000-0000-00000000000a'),
  ('00000000-0000-0000-0000-00000000000b'),
  ('00000000-0000-0000-0000-00000000000c'),
  ('00000000-0000-0000-0000-00000000000d');
insert into public.profiles (id, display_name, role, nationality, residence_country) values
  ('00000000-0000-0000-0000-00000000000a', 'Alice', 'student', 'BJ', 'BJ'),
  ('00000000-0000-0000-0000-00000000000b', 'Bob', 'student', 'BJ', 'BJ'),
  ('00000000-0000-0000-0000-00000000000c', 'Carla', 'contributor', 'BJ', 'BJ'),
  ('00000000-0000-0000-0000-00000000000d', 'Dan', 'admin', 'BJ', 'BJ');

insert into public.scholarships
  (id, name, provider, provider_kind, levels, scholarship_type, official_url, verified_at, deadline, status, is_sample)
values
  ('10000000-0000-0000-0000-000000000001', 'Bourse exemple publiée', 'Organisme exemple', 'government',
   '{master}', 'need_based', 'https://example.org/bourse', now(), now() + interval '60 days', 'published', true);
insert into public.scholarships (id, name, provider, provider_kind, levels, scholarship_type, status, created_by, is_sample)
values
  ('10000000-0000-0000-0000-000000000002', 'Brouillon de Carla', 'Organisme exemple', 'foundation',
   '{licence_3}', 'partial', 'draft', '00000000-0000-0000-0000-00000000000c', true);

-- Contrainte F09 : une fiche publiée sans lien officiel est refusée, même pour le propriétaire de la base.
do $$ begin
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type, status)
    values ('Sans source', 'X', 'other', '{master}', 'excellence', 'published');
    raise exception 'FAIL: published scholarship without source accepted';
  exception when check_violation then null;
  end;
end $$;

-- ---------------------------------------------------------------- Alice (étudiante)
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);

do $$ begin
  if (select count(*) from public.scholarships) <> 1 then
    raise exception 'FAIL: a student must only see published scholarships';
  end if;
end $$;

insert into public.applications (scholarship_id) values ('10000000-0000-0000-0000-000000000001');

do $$ begin
  begin
    update public.profiles set role = 'admin' where id = auth.uid();
    raise exception 'FAIL: a student changed their own role';
  exception when raise_exception then
    if sqlerrm like 'FAIL%' then raise; end if;
  end;
end $$;

do $$ begin
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type)
    values ('Tentative', 'X', 'other', '{master}', 'excellence');
    raise exception 'FAIL: a student created a scholarship';
  exception when insufficient_privilege then null;
  end;
end $$;

-- ---------------------------------------------------------------- Bob (autre étudiant)
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', false);

do $$
declare n int;
begin
  if (select count(*) from public.applications) <> 0 then
    raise exception 'FAIL: Bob can see Alice''s application';
  end if;
  update public.applications set notes = 'piraté' where true;
  get diagnostics n = row_count;
  if n <> 0 then raise exception 'FAIL: Bob updated Alice''s application'; end if;
  if (select count(*) from public.profiles) <> 1 then
    raise exception 'FAIL: Bob can see other profiles';
  end if;
end $$;

-- ---------------------------------------------------------------- Carla (contributrice)
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000c', false);

do $$ begin
  if (select count(*) from public.scholarships) <> 2 then
    raise exception 'FAIL: a contributor must see published scholarships and her own drafts';
  end if;
  begin
    insert into public.scholarships
      (name, provider, provider_kind, levels, scholarship_type, status, created_by, official_url, verified_at, deadline)
    values ('Publication directe', 'X', 'other', '{master}', 'mobility', 'published', auth.uid(),
            'https://example.org', now(), now() + interval '10 days');
    raise exception 'FAIL: a contributor published directly';
  exception when insufficient_privilege then null;
  end;
end $$;

insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type, status, created_by)
values ('Proposition de Carla', 'Organisme exemple', 'university', '{master}', 'assistantship', 'pending_review', auth.uid());

-- ---------------------------------------------------------------- Dan (administrateur)
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000d', false);

do $$ begin
  begin
    update public.scholarships set status = 'published' where id = '10000000-0000-0000-0000-000000000002';
    raise exception 'FAIL: published without source';
  exception when check_violation then null;
  end;
end $$;

update public.scholarships
set status = 'published', official_url = 'https://example.org/carla', verified_at = now(),
    deadline = now() + interval '30 days'
where id = '10000000-0000-0000-0000-000000000002';

do $$ begin
  if (select count(*) from public.applications) <> 0 then
    raise exception 'FAIL: even an admin must not read students'' applications';
  end if;
end $$;

-- ---------------------------------------------------------------- Visiteur non connecté
reset role;
set role anon;
select set_config('request.jwt.claim.sub', '', false);

do $$ begin
  if (select count(*) from public.scholarships) <> 2 then
    raise exception 'FAIL: a visitor must see exactly the published scholarships';
  end if;
  begin
    perform 1 from public.applications;
    raise exception 'FAIL: a visitor can read applications';
  exception when insufficient_privilege then null;
  end;
end $$;

reset role;

-- ---------------------------------------------------------------- Contrôles de 0002
do $$ begin
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type, amount, currency)
    values ('Sans période', 'Test', 'government', '{master}', 'excellence', 1400, 'EUR');
    raise exception 'FAIL: amount without period accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type,
                                     deadline, early_deadline, early_deadline_label)
    values ('Anticipée après', 'Test', 'government', '{master}', 'excellence',
            '2027-01-15', '2027-01-20', 'Date anticipée');
    raise exception 'FAIL: early deadline after the deadline accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type,
                                     deadline, early_deadline)
    values ('Anticipée muette', 'Test', 'government', '{master}', 'excellence',
            '2027-01-15', '2027-01-10');
    raise exception 'FAIL: unexplained early deadline accepted';
  exception when check_violation then null;
  end;
  begin
    insert into public.scholarships (name, provider, provider_kind, levels, scholarship_type,
                                     language_requirements)
    values ('Langues objet', 'Test', 'government', '{master}', 'excellence', '{"en": "B2"}');
    raise exception 'FAIL: language_requirements must be an array';
  exception when check_violation then null;
  end;
end $$;

select 'RLS tests passed' as result;
