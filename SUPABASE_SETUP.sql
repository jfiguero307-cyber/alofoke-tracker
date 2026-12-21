-- Ejecuta este SQL una sola vez en Supabase (SQL Editor) para activar
-- persistencia permanente gratuita de todos los Super Chats.
-- Luego agrega estas 2 variables de entorno en Render (Environment):
--   SUPABASE_URL = https://TU-PROYECTO.supabase.co
--   SUPABASE_KEY = tu_service_role_o_anon_key

CREATE TABLE IF NOT EXISTS public.superchats (
  id TEXT PRIMARY KEY,
  timestamp TEXT NOT NULL,
  video_id TEXT,
  type TEXT,
  author TEXT,
  amount_text TEXT,
  amount_val DOUBLE PRECISION DEFAULT 0,
  currency TEXT DEFAULT 'USD',
  participant TEXT DEFAULT 'Sin asignar',
  match_reason TEXT,
  message TEXT
);

CREATE INDEX IF NOT EXISTS idx_superchats_timestamp ON public.superchats (timestamp);
CREATE INDEX IF NOT EXISTS idx_superchats_participant ON public.superchats (participant);
