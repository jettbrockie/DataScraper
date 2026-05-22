-- ScoutHQ — Supabase schema + RLS
-- Run with: psql "$SUPABASE_DB_URL" -f supabase/schema.sql

-- ── Extensions ────────────────────────────────────────────────────────────────

create extension if not exists "uuid-ossp";
create extension if not exists "pgcrypto";

-- ── Enums ─────────────────────────────────────────────────────────────────────

create type sport_enum      as enum ('football', 'basketball', 'baseball');
create type org_type_enum   as enum ('college', 'pro');
create type league_enum     as enum ('NFL', 'NBA', 'MLB');
create type pipeline_stage  as enum (
  'identified', 'contacted', 'evaluating',
  'offer_extended', 'committed', 'signed', 'passed'
);
create type contract_status_enum as enum (
  'active', 'expiring', 'free_agent',
  'practice_squad', 'injured_reserve', 'minor_league', 'option_year'
);
create type transfer_status_enum as enum ('entered', 'committed', 'withdrawn');

-- ── organizations ─────────────────────────────────────────────────────────────

create table organizations (
  id          uuid primary key default uuid_generate_v4(),
  name        text not null,
  sport       sport_enum not null,
  org_type    org_type_enum not null,
  league      league_enum,
  logo_url    text,
  plan        text not null default 'starter',  -- starter | pro | enterprise
  created_at  timestamptz not null default now()
);

alter table organizations enable row level security;

-- ── users ─────────────────────────────────────────────────────────────────────

create table users (
  id          uuid primary key references auth.users on delete cascade,
  org_id      uuid not null references organizations on delete cascade,
  email       text not null,
  full_name   text,
  role        text not null default 'scout',  -- admin | scout | analyst | viewer
  created_at  timestamptz not null default now()
);

alter table users enable row level security;

create policy "users: own org only"
  on users for all
  using (org_id = (select org_id from users where id = auth.uid()));

-- ── prospects ─────────────────────────────────────────────────────────────────

create table prospects (
  id                    uuid primary key default uuid_generate_v4(),
  org_id                uuid not null references organizations on delete cascade,
  external_id           text,          -- scraper-assigned id
  name                  text not null,
  sport                 sport_enum not null,
  org_type              org_type_enum not null,
  league                league_enum,
  position              text not null,
  height                text,
  weight                text,
  age                   numeric,

  -- College fields
  grad_year             int,
  high_school           text,
  previous_college      text,
  rating                numeric check (rating between 1 and 5),
  ranking_source        text,
  transfer_portal_status transfer_status_enum,
  eligibility_remaining int,
  nil_deals             text[] default '{}',
  ncaa_eligibility_flags text[] default '{}',

  -- Pro fields
  current_team          text,
  contract_status       contract_status_enum,
  contract_value        numeric,
  contract_years        int,
  annual_avg_value      numeric,
  agent_name            text,
  agent_contact         text,
  draft_year            int,
  draft_round           int,
  draft_pick            int,

  -- JSONB stats blobs (mirrors schema)
  nfl_stats             jsonb,
  nba_stats             jsonb,
  mlb_stats             jsonb,
  baseball_college_stats jsonb,

  top_schools_or_suitors text[] default '{}',
  highlight_url         text,
  source_url            text,
  scraped_at            timestamptz,
  watchlist_status      text,

  created_at            timestamptz not null default now(),
  updated_at            timestamptz not null default now(),

  unique (org_id, external_id)
);

alter table prospects enable row level security;

create policy "prospects: own org only"
  on prospects for all
  using (org_id = (select org_id from users where id = auth.uid()));

create index idx_prospects_org_sport on prospects(org_id, sport);
create index idx_prospects_position  on prospects(org_id, position);

-- auto-update updated_at
create or replace function set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger prospects_updated_at
  before update on prospects
  for each row execute function set_updated_at();

-- ── roster ────────────────────────────────────────────────────────────────────

create table roster (
  id          uuid primary key default uuid_generate_v4(),
  org_id      uuid not null references organizations on delete cascade,
  prospect_id uuid not null references prospects on delete cascade,
  jersey      text,
  depth_chart_slot int,
  notes       text,
  added_at    timestamptz not null default now(),
  unique (org_id, prospect_id)
);

alter table roster enable row level security;

create policy "roster: own org only"
  on roster for all
  using (org_id = (select org_id from users where id = auth.uid()));

-- ── pipeline_entries ──────────────────────────────────────────────────────────

create table pipeline_entries (
  id          uuid primary key default uuid_generate_v4(),
  org_id      uuid not null references organizations on delete cascade,
  prospect_id uuid not null references prospects on delete cascade,
  stage       pipeline_stage not null default 'identified',
  assigned_to uuid references users,
  priority    int default 3 check (priority between 1 and 5),
  notes       text,
  due_date    date,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (org_id, prospect_id)
);

alter table pipeline_entries enable row level security;

create policy "pipeline_entries: own org only"
  on pipeline_entries for all
  using (org_id = (select org_id from users where id = auth.uid()));

create trigger pipeline_entries_updated_at
  before update on pipeline_entries
  for each row execute function set_updated_at();

-- ── scouting_reports ──────────────────────────────────────────────────────────

create table scouting_reports (
  id          uuid primary key default uuid_generate_v4(),
  org_id      uuid not null references organizations on delete cascade,
  prospect_id uuid not null references prospects on delete cascade,
  author_id   uuid references users,
  title       text not null,
  body        text not null,            -- AI-generated or manual markdown
  ai_generated boolean not null default false,
  grade       text,                     -- A+ / A / B+ / B / C / D / F
  created_at  timestamptz not null default now()
);

alter table scouting_reports enable row level security;

create policy "scouting_reports: own org only"
  on scouting_reports for all
  using (org_id = (select org_id from users where id = auth.uid()));

create index idx_scouting_reports_prospect on scouting_reports(prospect_id);

-- ── contact_log ───────────────────────────────────────────────────────────────

create table contact_log (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid not null references organizations on delete cascade,
  prospect_id   uuid not null references prospects on delete cascade,
  scout_id      uuid references users,
  contact_date  date not null default current_date,
  method        text,   -- call | email | visit | text | dm
  notes         text,
  ncaa_compliant boolean default true,
  created_at    timestamptz not null default now()
);

alter table contact_log enable row level security;

create policy "contact_log: own org only"
  on contact_log for all
  using (org_id = (select org_id from users where id = auth.uid()));

create index idx_contact_log_prospect on contact_log(prospect_id, contact_date desc);
