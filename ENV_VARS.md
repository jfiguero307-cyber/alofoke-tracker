# Variables de entorno opcionales en Render

Agrega cualquiera de estas en **Render → tu servicio → Environment** (sin tocar código):

## Alertas instantáneas al celular
- `DISCORD_WEBHOOK_URL` — URL del webhook de un canal de Discord.
- `TELEGRAM_BOT_TOKEN` — Token de tu bot de `@BotFather`.
- `TELEGRAM_CHAT_ID` — ID numérico de tu chat/grupo de Telegram.
- `ALERT_MIN_USD` — Monto mínimo para disparar alerta de Super Chat grande (default: `50`).

## Persistencia permanente gratuita (Supabase Postgres)
1. Crea un proyecto gratis en https://supabase.com y ejecuta `SUPABASE_SETUP.sql` en el **SQL Editor**.
2. Agrega en Render:
   - `SUPABASE_URL` (`https://TU-PROYECTO.supabase.co`)
   - `SUPABASE_KEY` (clave `service_role` o `anon` con permiso INSERT/SELECT en `public.superchats`)

## Directo de YouTube
- `YT_LIVE_URL` — Default: `https://www.youtube.com/@Alofokeradioshow/live`
- `YT_VIDEO_ID` — Respaldo si `/live` devuelve `429` (se actualiza automáticamente cuando cambia el directo si `/live` responde).
