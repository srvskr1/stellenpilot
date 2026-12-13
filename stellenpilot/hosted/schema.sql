-- Hosted data pipeline. Safe to run on every start: nothing here drops or rewrites data.

CREATE TABLE IF NOT EXISTS pipeline_runs (
  id          bigserial PRIMARY KEY,
  day         date NOT NULL,
  started_at  timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  status      text NOT NULL DEFAULT 'running',   -- running, ok, partial, failed
  note        text NOT NULL DEFAULT ''
);

-- One row per stage, so a slow or broken stage shows up on its own.
CREATE TABLE IF NOT EXISTS stage_runs (
  run_id   bigint NOT NULL REFERENCES pipeline_runs(id),
  stage    text NOT NULL,
  started_at  timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  rows     integer NOT NULL DEFAULT 0,
  error    text NOT NULL DEFAULT '',
  PRIMARY KEY (run_id, stage)
);

-- Every job exactly as a source adapter returned it, kept so any day can be cleaned again.
CREATE TABLE IF NOT EXISTS raw_jobs (
  id         bigserial PRIMARY KEY,
  run_id     bigint NOT NULL REFERENCES pipeline_runs(id),
  source     text NOT NULL,
  target     text NOT NULL,
  fetched_at timestamptz NOT NULL DEFAULT now(),
  hash       text NOT NULL,
  payload    jsonb NOT NULL,
  UNIQUE (source, hash)
);

-- How each source did on each run: the base for "0 jobs" and "half as many as usual" alerts.
CREATE TABLE IF NOT EXISTS source_health (
  run_id  bigint NOT NULL REFERENCES pipeline_runs(id),
  day     date NOT NULL,
  source  text NOT NULL,
  jobs    integer NOT NULL,
  errors  integer NOT NULL,
  seconds real NOT NULL,
  last_error text NOT NULL DEFAULT '',
  PRIMARY KEY (run_id, source)
);

-- One row per real job. The same ad on three boards is one row with three sources.
CREATE TABLE IF NOT EXISTS jobs (
  key          text PRIMARY KEY,           -- company|title|city, normalized
  title        text NOT NULL,
  company      text NOT NULL,
  city         text,
  state        text,
  remote       boolean NOT NULL DEFAULT false,
  job_type     text NOT NULL DEFAULT '',
  url          text NOT NULL DEFAULT '',
  description  text NOT NULL DEFAULT '',
  posted_at    date,
  first_seen   date NOT NULL,
  last_seen    date NOT NULL,
  sources      text[] NOT NULL DEFAULT '{}',
  german_level text,                       -- A1..C2 the ad asks for, NULL when it asks for none
  ad_language  text NOT NULL DEFAULT '',
  skills       text[] NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS jobs_last_seen ON jobs (last_seen);
CREATE INDEX IF NOT EXISTS jobs_state_city ON jobs (state, city);

-- What the map, treemap and insights read. Rebuilt for the day on every run.
CREATE TABLE IF NOT EXISTS region_stats (
  day          date NOT NULL,
  state        text NOT NULL,
  city         text NOT NULL,             -- '' is the whole state
  open_jobs    integer NOT NULL,
  new_jobs     integer NOT NULL,
  no_german    integer NOT NULL,
  english_ads  integer NOT NULL,
  PRIMARY KEY (day, state, city)
);

CREATE TABLE IF NOT EXISTS alerts (
  id      bigserial PRIMARY KEY,
  run_id  bigint NOT NULL REFERENCES pipeline_runs(id),
  at      timestamptz NOT NULL DEFAULT now(),
  level   text NOT NULL,                  -- warn, error
  kind    text NOT NULL,                  -- source_empty, source_drop, source_failed, quality
  message text NOT NULL
);
