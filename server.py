import datetime
import http.server
import json
import os
import re
import socketserver
import threading
import time
import urllib.request

CHANNEL_LIVE_URL = os.environ.get("YT_LIVE_URL", "https://www.youtube.com/@Alofokeradioshow/live")
FALLBACK_VIDEO_ID = os.environ.get("YT_VIDEO_ID", "Dxi1CRQMQZo")
PORT = int(os.environ.get("PORT", "8080"))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
LOG_FILE = os.path.join(DATA_DIR, "superchats.jsonl")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+999",
}

PARTICIPANTS = {
    "Edward Cruz": ["edward", "eduard"],
    "Pouzi": ["pouzi", "pouzii", "teampou"],
    "Bororo": ["bororo"],
    "Valu Valcarcel": ["valu", "vanessa", "valcarcel", "valcárcel"],
    "Placi": ["placi"],
    "Davis Flow": ["davis"],
    "Kerry Kambell": ["kerry", "kambell"],
    "Hector Poncelas": ["hector", "héctor", "poncelas"],
    "Alondra Carvajal": ["alondra", "londy"],
    "Andrea Valdiri": ["valdiri", "valdiris", "andrea"],
    "Nesi PR": ["nesi"],
    "Genesis Escorihuela": ["genesis", "génesis"],
    "Serpiente Venenosa": ["serpiente", "venenosa"],
    "Masha": ["masha"],
    "Manuel Conet": ["manuel", "conet"],
    "Carlos Montesquieu": ["montesquieu", "carlos"],
}

STATE_LOCK = threading.Lock()
STATE = {
    "video_id": None,
    "title": "Buscando directo...",
    "is_live": False,
    "last_poll": None,
    "last_error": None,
    "total_chat_actions": 0,
    "superchats": [],
    "seen_ids": set(),
}


def parse_amount(amount_str):
    if not amount_str:
        return 0.0, "UNK"
    s = amount_str.strip()
    currency = "USD" if "$" in s and "DOP" not in s and "MX" not in s else "OTHER"
    if "DOP" in s or "RD$" in s:
        currency = "DOP"
    elif "EUR" in s or "€" in s:
        currency = "EUR"
    elif "MX" in s:
        currency = "MXN"
    num_match = re.search(r"[\d,]+(?:\.\d+)?", s)
    val = float(num_match.group(0).replace(",", "")) if num_match else 0.0
    return val, currency


def match_participant(message):
    if not message:
        return "Sin asignar"
    low = message.lower()
    for name, keywords in PARTICIPANTS.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", low):
                return name
    return "Sin asignar"


def load_existing():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(LOG_FILE):
        return
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                sid = item.get("id")
                if sid and sid not in STATE["seen_ids"]:
                    STATE["seen_ids"].add(sid)
                    STATE["superchats"].append(item)
            except json.JSONDecodeError:
                pass


def append_superchat(item):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def http_get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def http_post_json(url, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={**HEADERS, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def discover_live():
    for url in (CHANNEL_LIVE_URL, "https://www.youtube.com/@Alofokeradioshow/streams"):
        html = http_get(url)
        is_live = '"isLive":true' in html or '"style":"LIVE"' in html
        live_m = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"[^}]{0,400}"isLive":true', html)
        if not live_m:
            live_m = re.search(r'"isLive":true[^}]{0,400}"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if not live_m and is_live:
            live_m = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if live_m:
            vid = live_m.group(1)
            vhtml = http_get(f"https://www.youtube.com/watch?v={vid}")
            title_m = re.search(r"<title>(.*?)</title>", vhtml)
            title = title_m.group(1).replace(" - YouTube", "") if title_m else "En Vivo"
            if '"isLive":true' in vhtml:
                return vid, title, True
    if FALLBACK_VIDEO_ID:
        vhtml = http_get(f"https://www.youtube.com/watch?v={FALLBACK_VIDEO_ID}")
        if '"isLive":true' in vhtml:
            title_m = re.search(r"<title>(.*?)</title>", vhtml)
            title = title_m.group(1).replace(" - YouTube", "") if title_m else "En Vivo"
            return FALLBACK_VIDEO_ID, title, True
    return None, "Sin directo activo", False


def get_chat_init(video_id):
    html = http_get(f"https://www.youtube.com/live_chat?v={video_id}")
    key_m = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
    ver_m = re.search(r'"clientVersion":"([^"]+)"', html)
    cont_m = re.search(r'"continuation":"([^"]+)"', html)
    if not key_m or not cont_m:
        return None, None, None
    return key_m.group(1), (ver_m.group(1) if ver_m else "2.20261217.11.00"), cont_m.group(1)


def tracker_loop():
    load_existing()
    while True:
        try:
            vid, title, is_live = discover_live()
            with STATE_LOCK:
                STATE["video_id"] = vid
                STATE["title"] = title
                STATE["is_live"] = is_live
                STATE["last_error"] = None

            if not vid or not is_live:
                time.sleep(30)
                continue

            api_key, client_ver, cont = get_chat_init(vid)
            if not api_key or not cont:
                with STATE_LOCK:
                    STATE["last_error"] = "No se pudo obtener el token de live chat."
                time.sleep(15)
                continue

            consecutive_errors = 0
            while consecutive_errors < 5:
                payload = {
                    "context": {"client": {"clientName": "WEB", "clientVersion": client_ver}},
                    "continuation": cont,
                }
                resp = http_post_json(
                    f"https://www.youtube.com/youtubei/v1/live_chat/get_live_chat?key={api_key}",
                    payload,
                )
                lcc = resp.get("continuationContents", {}).get("liveChatContinuation", {})
                actions = lcc.get("actions", [])

                with STATE_LOCK:
                    STATE["last_poll"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                    STATE["total_chat_actions"] += len(actions)

                for act in actions:
                    item = act.get("addChatItemAction", {}).get("item", {})
                    r = item.get("liveChatPaidMessageRenderer")
                    sc_type = "SuperChat"
                    if not r:
                        r = item.get("liveChatPaidStickerRenderer")
                        sc_type = "SuperSticker"
                    if not r:
                        continue

                    sid = r.get("id")
                    if not sid:
                        continue
                    with STATE_LOCK:
                        if sid in STATE["seen_ids"]:
                            continue

                    author = r.get("authorName", {}).get("simpleText", "Anónimo")
                    amt_text = r.get("purchaseAmountText", {}).get("simpleText", "$0")
                    runs = r.get("message", {}).get("runs", [])
                    msg = "".join(run.get("text", "") for run in runs)
                    val, curr = parse_amount(amt_text)
                    participant = match_participant(msg)

                    entry = {
                        "id": sid,
                        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                        "video_id": vid,
                        "type": sc_type,
                        "author": author,
                        "amount_text": amt_text,
                        "amount_val": val,
                        "currency": curr,
                        "participant": participant,
                        "message": msg,
                    }
                    with STATE_LOCK:
                        STATE["seen_ids"].add(sid)
                        STATE["superchats"].append(entry)
                    append_superchat(entry)

                next_cont = None
                wait_ms = 3000
                conts = lcc.get("continuations", [])
                if conts:
                    c0 = conts[0]
                    c_data = c0.get("invalidationContinuationData") or c0.get("timedContinuationData") or {}
                    next_cont = c_data.get("continuation")
                    if c_data.get("timeoutMs"):
                        wait_ms = min(5000, max(1500, int(c_data["timeoutMs"])))

                if not next_cont:
                    break
                cont = next_cont
                consecutive_errors = 0
                time.sleep(wait_ms / 1000.0)

        except Exception as exc:
            with STATE_LOCK:
                STATE["last_error"] = str(exc)
            time.sleep(10)


def build_stats():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
        by_participant = {}
        totals_by_currency = {}
        for s in scs:
            p = s.get("participant", "Sin asignar")
            c = s.get("currency", "USD")
            v = float(s.get("amount_val", 0.0))
            totals_by_currency[c] = round(totals_by_currency.get(c, 0.0) + v, 2)
            if p not in by_participant:
                by_participant[p] = {"count": 0, "usd": 0.0, "other": {}}
            by_participant[p]["count"] += 1
            if c == "USD":
                by_participant[p]["usd"] = round(by_participant[p]["usd"] + v, 2)
            else:
                by_participant[p]["other"][c] = round(by_participant[p]["other"].get(c, 0.0) + v, 2)

        ranked = sorted(by_participant.items(), key=lambda kv: (kv[1]["usd"], kv[1]["count"]), reverse=True)
        return {
            "video_id": STATE["video_id"],
            "title": STATE["title"],
            "is_live": STATE["is_live"],
            "last_poll": STATE["last_poll"],
            "last_error": STATE["last_error"],
            "total_chat_actions": STATE["total_chat_actions"],
            "total_superchats": len(scs),
            "totals_by_currency": totals_by_currency,
            "leaderboard": [{"participant": k, **v} for k, v in ranked],
            "recent": list(reversed(scs[-50:])),
        }


DASHBOARD_HTML = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Alofoke Live · Auditoría de Super Chats</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #0d0f14; color: #eef2f7; margin: 0; padding: 20px; }
    .wrap { max-width: 1100px; margin: 0 auto; }
    h1 { margin: 0 0 6px; font-size: 22px; }
    .meta { color: #9aa4b2; font-size: 13px; margin-bottom: 18px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }
    .live { background: #16a34a; color: #fff; }
    .off { background: #dc2626; color: #fff; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 20px; }
    .card { background: #161a22; border: 1px solid #262c38; border-radius: 10px; padding: 14px; }
    .label { color: #9aa4b2; font-size: 12px; text-transform: uppercase; }
    .val { font-size: 24px; font-weight: 700; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; background: #161a22; border: 1px solid #262c38; border-radius: 10px; overflow: hidden; margin-bottom: 20px; }
    th, td { padding: 10px 12px; border-bottom: 1px solid #262c38; text-align: left; font-size: 14px; }
    th { background: #1d222d; color: #9aa4b2; font-weight: 600; }
    .amt { color: #4ade80; font-weight: 700; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Auditoría en Vivo · Super Chats</h1>
    <div class="meta" id="meta">Cargando...</div>
    <div class="grid">
      <div class="card"><div class="label">Total Super Chats</div><div class="val" id="totalSc">0</div></div>
      <div class="card"><div class="label">Recaudado USD</div><div class="val" id="totalUsd">$0.00</div></div>
      <div class="card"><div class="label">Mensajes de chat</div><div class="val" id="totalChat">0</div></div>
    </div>
    <h3>Por Participante</h3>
    <table><thead><tr><th>Participante</th><th>Super Chats</th><th>USD</th><th>Otras monedas</th></tr></thead><tbody id="lb"></tbody></table>
    <h3>Últimos 50 Super Chats</h3>
    <table><thead><tr><th>Hora (UTC)</th><th>Autor</th><th>Monto</th><th>Participante</th><th>Mensaje</th></tr></thead><tbody id="recent"></tbody></table>
  </div>
  <script>
    async function refresh() {
      const r = await fetch('/api/stats');
      const d = await r.json();
      const status = d.is_live ? '<span class="badge live">EN VIVO</span>' : '<span class="badge off">OFFLINE</span>';
      document.getElementById('meta').innerHTML = `${status} · <b>${d.title}</b> (${d.video_id || '-'}) · Último poll: ${d.last_poll || '-'}`;
      document.getElementById('totalSc').textContent = d.total_superchats;
      document.getElementById('totalUsd').textContent = '$' + (d.totals_by_currency.USD || 0).toFixed(2);
      document.getElementById('totalChat').textContent = d.total_chat_actions;
      document.getElementById('lb').innerHTML = d.leaderboard.map(x =>
        `<tr><td>${x.participant}</td><td>${x.count}</td><td class="amt">$${x.usd.toFixed(2)}</td><td>${JSON.stringify(x.other)}</td></tr>`
      ).join('') || '<tr><td colspan="4">Sin Super Chats aún</td></tr>';
      document.getElementById('recent').innerHTML = d.recent.map(x =>
        `<tr><td>${x.timestamp}</td><td>${x.author}</td><td class="amt">${x.amount_text}</td><td>${x.participant}</td><td>${x.message}</td></tr>`
      ).join('') || '<tr><td colspan="5">Esperando Super Chats...</td></tr>';
    }
    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/stats"):
            body = json.dumps(build_stats(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/debug"):
            dbg = {}
            try:
                h = http_get(f"https://www.youtube.com/live_chat?v={FALLBACK_VIDEO_ID}")
                dbg = {
                    "len": len(h),
                    "has_api_key": '"INNERTUBE_API_KEY"' in h,
                    "has_cont": '"continuation"' in h,
                    "bot_check": ("confirm you’re not a bot" in h.lower() or "confirm you're not a bot" in h.lower() or "consent.youtube.com" in h.lower()),
                }
            except Exception as exc:
                dbg = {"error": str(exc)}
            body = json.dumps(dbg, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            body = DASHBOARD_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        return


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == "__main__":
    t = threading.Thread(target=tracker_loop, daemon=True)
    t.start()
    with ThreadedTCPServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"Alofoke Super Chat Tracker listening on port {PORT}", flush=True)
        httpd.serve_forever()
