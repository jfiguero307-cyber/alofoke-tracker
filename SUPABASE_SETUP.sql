-- Esquema completo 24/7 para Supabase Postgres (ejecutado en el proyecto cjzvgovzbehvuvygxmwr)
-- Variables de entorno en Render -> Environment:
--   SUPABASE_URL = https://cjzvgovzbehvuvygxmwr.supabase.co
--   SUPABASE_KEY = tu_secret_key (sb_secret_...) o legacy service_role key

CREATE TABLE IF NOT EXISTS public.superchats (
  id TEXT PRIMARY KEY,
  timestamp TEXT NOT NULL,
  video_id TEXT,
  type TEXT,
  author TEXT,
  amount_text TEXT,
  amount_val DOUBLE PRECISION NOT NULL DEFAULT 0,
  currency TEXT NOT NULL DEFAULT 'USD',
  participant TEXT NOT NULL DEFAULT 'Sin asignar',
  match_reason TEXT,
  message TEXT,
  source TEXT NOT NULL DEFAULT 'seed',
  author_channel_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_superchats_timestamp ON public.superchats (timestamp);
CREATE INDEX IF NOT EXISTS idx_superchats_participant ON public.superchats (participant);

CREATE TABLE IF NOT EXISTS public.donor_profiles (
  author_channel_id TEXT PRIMARY KEY,
  author TEXT,
  joined_date TEXT,
  account_age_days INTEGER,
  subscribers_num INTEGER,
  videos_num INTEGER,
  views_num BIGINT,
  is_member BOOLEAN NOT NULL DEFAULT false,
  badge_text TEXT,
  trust_score INTEGER NOT NULL DEFAULT 50,
  trust_label TEXT NOT NULL DEFAULT 'SIN VERIFICAR',
  signals TEXT,
  checked_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_donor_profiles_score ON public.donor_profiles (trust_score);

CREATE TABLE IF NOT EXISTS public.channel_metrics (
  id BIGSERIAL PRIMARY KEY,
  ts TIMESTAMPTZ NOT NULL DEFAULT now(),
  video_id TEXT,
  subscribers BIGINT,
  api_subscribers BIGINT,
  viewers INTEGER,
  likes BIGINT,
  views BIGINT,
  videos INTEGER,
  source TEXT
);
CREATE INDEX IF NOT EXISTS idx_channel_metrics_ts ON public.channel_metrics (ts DESC);

CREATE TABLE IF NOT EXISTS public.official_cuts (
  cut_id TEXT PRIMARY KEY,
  cut_title TEXT,
  fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  total_pts INTEGER NOT NULL DEFAULT 0,
  data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS public.alofoke_insults (
  id TEXT PRIMARY KEY,
  ts TIMESTAMPTZ NOT NULL DEFAULT now(),
  source TEXT NOT NULL,
  author TEXT,
  term TEXT,
  message TEXT
);
CREATE INDEX IF NOT EXISTS idx_alofoke_insults_ts ON public.alofoke_insults (ts DESC);

CREATE TABLE IF NOT EXISTS public.memberships (
  id TEXT PRIMARY KEY,
  ts TIMESTAMPTZ NOT NULL DEFAULT now(),
  type TEXT NOT NULL,
  author TEXT,
  text TEXT,
  count INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_memberships_ts ON public.memberships (ts DESC);

CREATE TABLE IF NOT EXISTS public.gift_rollups (
  bucket_hour TEXT NOT NULL,
  gift TEXT NOT NULL,
  count INTEGER NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (bucket_hour, gift)
);

CREATE TABLE IF NOT EXISTS public.participant_overrides (
  superchat_id TEXT PRIMARY KEY,
  participant TEXT NOT NULL,
  note TEXT,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.stream_gaps (
  id BIGSERIAL PRIMARY KEY,
  video_id TEXT,
  started_at TIMESTAMPTZ NOT NULL,
  ended_at TIMESTAMPTZ NOT NULL,
  duration_sec INTEGER NOT NULL,
  reason TEXT
);
CREATE INDEX IF NOT EXISTS idx_stream_gaps_started ON public.stream_gaps (started_at DESC);

CREATE TABLE IF NOT EXISTS public.streams (
  video_id TEXT PRIMARY KEY,
  title TEXT,
  first_seen TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_seen TIMESTAMPTZ NOT NULL DEFAULT now(),
  started_at TIMESTAMPTZ,
  replay_backfilled BOOLEAN NOT NULL DEFAULT false,
  replay_sc_added INTEGER NOT NULL DEFAULT 0
);

-- RLS habilitado en todas las tablas: solo el backend en Render (sb_secret_ / service_role)
-- accede a los datos; ningún cliente público anon/authenticated puede falsificar ni borrar registros.
ALTER TABLE public.superchats ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.channel_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.official_cuts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.alofoke_insults ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.gift_rollups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.participant_overrides ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.stream_gaps ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.streams ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.donor_profiles ENABLE ROW LEVEL SECURITY;
