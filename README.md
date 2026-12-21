# Alofoke Live · Auditoría de Super Chats

## Despliegue gratis en Render.com + UptimeRobot

1. Sube esta carpeta a un repositorio en **GitHub** (público o privado).
2. Entra a **[dashboard.render.com](https://dashboard.render.com/)** → **New +** → **Web Service**.
3. Conecta tu repositorio de GitHub:
   - **Runtime:** `Docker`
   - **Instance Type:** `Free`
   - Haz clic en **Deploy Web Service**.
4. Cuando termine, copia tu URL (`https://alofoke-tracker-xxxx.onrender.com`).
5. Entra a **[uptimerobot.com](https://uptimerobot.com/)** (gratis) → **Add New Monitor**:
   - **Monitor Type:** `HTTP(s)`
   - **URL:** `https://alofoke-tracker-xxxx.onrender.com/health`
   - **Monitoring Interval:** `5 minutes`
   Esto mantiene el rastreador despierto 24/7 aunque apagues tu PC.
