# Variables de entorno en Render

Configúralas en **Render → tu servicio → Environment** (nunca subas claves a GitHub):

## Persistencia permanente 24/7 (Supabase Postgres)
- `SUPABASE_URL` — `https://cjzvgovzbehvuvygxmwr.supabase.co`
- `SUPABASE_KEY` — Tu clave secreta **`sb_secret_...`** (recomendada) o legacy **`service_role`**. *(Soporta ambos formatos automáticamente).*

## Administración segura (opcional)
- `ADMIN_TOKEN` — Clave larga aleatoria para activar el botón **reasignar** en el feed y los endpoints `POST /api/admin/override` y `POST /api/admin/backfill`. Si no se define, ambos endpoints quedan bloqueados (`403`).

## Alertas instantáneas y resumen horario (opcional)
- `DISCORD_WEBHOOK_URL` — URL del webhook de Discord.
- `TELEGRAM_BOT_TOKEN` — Token de tu bot de `@BotFather`.
- `TELEGRAM_CHAT_ID` — ID numérico de tu chat/grupo de Telegram.
- `ALERT_MIN_USD` — Monto mínimo para alerta de Super Chat grande (default: `50`).
- `HOURLY_DIGEST` — Resumen ejecutivo automático cada hora (`true`/`false`, default: `true`).

## Directo de YouTube
- `YT_LIVE_URL` — Default: `https://www.youtube.com/@Alofokeradioshow/live`
- `YT_CHANNEL_ID` — Default: `UCvDvBAOuJIHKWK59duvM0JQ`
- `YT_VIDEO_ID` — Respaldo si `/live` devuelve `429` (se actualiza automáticamente).

## Rutas públicas
- `/` — Panel principal 24/7 (`Ranking`, `Donadores`, `Audiencia`, `Análisis`, `Alofoke`) + botón **Tarjeta** (PNG 9:16 / 1:1) y **Reel**.
- `/reel` — **Reel en Vivo de Super Chats** (formato 9:16 en tiempo real vía SSE, swipe/auto-loop, chime opcional y descarga PNG Story por cada Super Chat).
- `/api/stream` — Stream en tiempo real **SSE (Server-Sent Events)** de Super Chats, suscriptores y reasignaciones.
- `/manifest.json`, `/sw.js`, `/icon-192.png`, `/icon-512.png`, `/icon.svg` — **PWA instalable** en iPhone/Android.
- `/overlay` — Overlay limpio para OBS o pantalla secundaria (`/overlay?bg=dark` para fondo oscuro).
- `/api/stats?window=all|today|24h|6h|1h` — API JSON en vivo.
- `/api/audit` — Auditoría completa (uptime, huecos, anomalías, clasificación, clientes SSE, suscriptores).
- `/api/export.csv` — Exportación CSV completa.
- `/health` — Health check para UptimeRobot / Render (ping cada 5 min para mantener encendido 24/7).
