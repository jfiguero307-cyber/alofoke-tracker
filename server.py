import csv
import datetime
import http.server
import io
import json
import os
import re
import socketserver
import threading
import time
import unicodedata
import urllib.request

CHANNEL_LIVE_URL = os.environ.get("YT_LIVE_URL", "https://www.youtube.com/@Alofokeradioshow/live")
FALLBACK_VIDEO_ID = os.environ.get("YT_VIDEO_ID", "Dxi1CRQMQZo")
PORT = int(os.environ.get("PORT", "8080"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
LOG_FILE = os.path.join(DATA_DIR, "superchats.jsonl")
SEED_FILE = os.path.join(BASE_DIR, "seed_superchats.jsonl")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+999",
}

PARTICIPANTS = [
    ("Edward Cruz", ["edward", "eduard", "edwardcruz"], ["teamedward", "edwardcruz"]),
    ("Pouzi", ["pouzi", "pouzii", "pou"], ["teampou", "pouzii", "pouzi"]),
    ("Bororo", ["bororo"], ["teambororo", "veloahibororo"]),
    ("Valu Valcarcel", ["valu", "vanessa", "valcarcel"], ["teamvalu", "teamvanessa", "valuvalcarcel"]),
    ("Placi", ["placi"], ["teamplaci", "placioficial"]),
    ("Davis Flow", ["davis"], ["teamdavis", "davisflow", "eldavisflow"]),
    ("Kerry Kambell", ["kerry", "kambell"], ["teamkerry", "kerrykambell"]),
    ("Hector Poncelas", ["hector", "poncelas"], ["teamhector", "hponcelas", "poncelas"]),
    ("Alondra Carvajal", ["alondra", "londy"], ["teamalondra", "teamlondy", "alondracarvajal"]),
    ("Andrea Valdiri", ["valdiri", "valdiris", "andrea"], ["teamvaldiri", "teamandrea", "andreavaldiri"]),
    ("Nesi PR", ["nesi"], ["teamnesi", "nesipr"]),
    ("Genesis Escorihuela", ["genesis", "escorihuela"], ["teamgenesis", "genesisescorihuela"]),
    ("Serpiente Venenosa", ["serpiente", "venenosa"], ["teamserpiente", "serpientevenenosa"]),
    ("Masha", ["masha"], ["teammasha", "lamasha"]),
    ("Manuel Conet", ["manuel", "conet"], ["teammanuel", "teamconet", "manuelconet"]),
    ("Carlos Montesquieu", ["montesquieu", "carlos"], ["teammontesquieu", "teamcarlos", "carlosmontesquieu"]),
]

PARTICIPANT_NAMES = [p[0] for p in PARTICIPANTS]

STATE_LOCK = threading.Lock()
STATE = {
    "video_id": None,
    "title": "La Casa de Alofoke 3 (En Vivo)",
    "is_live": False,
    "last_poll": None,
    "last_error": None,
    "total_chat_actions": 0,
    "started_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    "superchats": [],
    "seen_ids": set(),
}


def strip_accents(text):
    if not text:
        return ""
    norm = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


def parse_amount(amount_str):
    if not amount_str:
        return 0.0, "UNK"
    s = amount_str.strip()
    up = s.upper()
    if "DOP" in up or "RD$" in up:
        currency = "DOP"
    elif "MX$" in up or "MXN" in up:
        currency = "MXN"
    elif "CA$" in up or "CAD" in up:
        currency = "CAD"
    elif "COL$" in up or "COP" in up:
        currency = "COP"
    elif "AR$" in up or "ARS" in up:
        currency = "ARS"
    elif "CL$" in up or "CLP" in up:
        currency = "CLP"
    elif "EUR" in up or "€" in s:
        currency = "EUR"
    elif "GBP" in up or "£" in s:
        currency = "GBP"
    elif "BRL" in up or "R$" in up:
        currency = "BRL"
    elif "PEN" in up or "S/" in up:
        currency = "PEN"
    elif "GTQ" in up or "HNL" in up or "CRC" in up:
        currency = up[:3]
    elif "US$" in up or "USD" in up or "$" in s:
        currency = "USD"
    else:
        m = re.match(r"([A-Z]{3})", up)
        currency = m.group(1) if m else "OTHER"

    num_match = re.search(r"\d[\d.,]*", s)
    if not num_match:
        return 0.0, currency
    num_str = num_match.group(0)
    if "," in num_str and "." in num_str:
        if num_str.rfind(",") > num_str.rfind("."):
            num_str = num_str.replace(".", "").replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
    elif "," in num_str:
        parts = num_str.split(",")
        if len(parts[-1]) == 2:
            num_str = num_str.replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
    try:
        val = float(num_str)
    except ValueError:
        val = 0.0
    return val, currency


def match_participant(message):
    if not message:
        return "Sin asignar"
    low = strip_accents(message.lower())
    compact = re.sub(r"[^a-z0-9]", "", low)
    best_name = None
    best_pos = 10**9

    for name, word_kws, tag_kws in PARTICIPANTS:
        for kw in word_kws:
            m = re.search(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", low)
            if m and m.start() < best_pos:
                best_pos = m.start()
                best_name = name
        for tk in tag_kws:
            pos = compact.find(tk)
            if pos != -1 and (pos * 1) < best_pos and best_name is None:
                best_pos = pos
                best_name = name
            elif pos != -1:
                m2 = re.search(re.escape(tk), re.sub(r"[^a-z0-9]", " ", low))
                if m2 and m2.start() < best_pos:
                    best_pos = m2.start()
                    best_name = name

    if best_name:
        return best_name

    # Second pass for hashtag forms like #TeamEdward inside joined text
    for name, word_kws, tag_kws in PARTICIPANTS:
        for tk in tag_kws:
            if tk in compact:
                return name
        for kw in word_kws:
            if len(kw) >= 4 and ("team" + kw) in compact:
                return name
    return "Sin asignar"


def _load_jsonl(path):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                sid = item.get("id")
                if not sid or sid in STATE["seen_ids"]:
                    continue
                val, curr = parse_amount(item.get("amount_text", ""))
                if val > 0:
                    item["amount_val"] = val
                    item["currency"] = curr
                item["participant"] = match_participant(item.get("message", ""))
                STATE["seen_ids"].add(sid)
                STATE["superchats"].append(item)
            except json.JSONDecodeError:
                pass


def load_existing():
    os.makedirs(DATA_DIR, exist_ok=True)
    with STATE_LOCK:
        _load_jsonl(SEED_FILE)
        _load_jsonl(LOG_FILE)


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
    try:
        html = http_get(CHANNEL_LIVE_URL)
        is_live = '"isLive":true' in html or '"style":"LIVE"' in html
        live_m = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"[^}]{0,400}"isLive":true', html)
        if not live_m:
            live_m = re.search(r'"isLive":true[^}]{0,400}"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if not live_m and is_live:
            live_m = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if live_m:
            return live_m.group(1), "La Casa de Alofoke 3 (En Vivo)", True
    except Exception:
        pass
    if FALLBACK_VIDEO_ID:
        return FALLBACK_VIDEO_ID, "La Casa de Alofoke 3 (En Vivo)", True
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
                time.sleep(20)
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
            time.sleep(20 if "429" in str(exc) else 10)


def build_stats():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
        totals_by_currency = {}
        by_participant = {
            name: {"count": 0, "usd": 0.0, "other": {}, "donors": {}}
            for name in PARTICIPANT_NAMES
        }
        unassigned = {"count": 0, "usd": 0.0, "other": {}, "donors": {}}
        global_donors = {}

        for s in scs:
            p = s.get("participant", "Sin asignar")
            author = s.get("author") or "Anónimo"
            c = s.get("currency", "USD")
            v = float(s.get("amount_val", 0.0))
            ts = s.get("timestamp", "")

            totals_by_currency[c] = round(totals_by_currency.get(c, 0.0) + v, 2)
            bucket = by_participant[p] if p in by_participant else unassigned
            bucket["count"] += 1
            if c == "USD":
                bucket["usd"] = round(bucket["usd"] + v, 2)
            else:
                bucket["other"][c] = round(bucket["other"].get(c, 0.0) + v, 2)

            d = bucket["donors"].setdefault(author, {"count": 0, "usd": 0.0, "other": {}, "last_time": ts})
            d["count"] += 1
            d["last_time"] = ts
            if c == "USD":
                d["usd"] = round(d["usd"] + v, 2)
            else:
                d["other"][c] = round(d["other"].get(c, 0.0) + v, 2)

            gd = global_donors.setdefault(author, {"count": 0, "usd": 0.0, "other": {}, "last_time": ts, "by_p": {}})
            gd["count"] += 1
            gd["last_time"] = ts
            if c == "USD":
                gd["usd"] = round(gd["usd"] + v, 2)
                gd["by_p"][p] = round(gd["by_p"].get(p, 0.0) + v, 2)
            else:
                gd["other"][c] = round(gd["other"].get(c, 0.0) + v, 2)
                gd["by_p"].setdefault(p, 0.0)

        def format_donors(dmap, limit=10):
            items = sorted(dmap.items(), key=lambda kv: (kv[1]["usd"], kv[1]["count"], kv[0].lower()), reverse=True)
            return [
                {
                    "author": author,
                    "count": info["count"],
                    "usd": info["usd"],
                    "other": info["other"],
                    "last_time": info["last_time"],
                }
                for author, info in items[:limit]
            ]

        total_usd_all = round(totals_by_currency.get("USD", 0.0), 2)
        ranked = []
        for name, info in by_participant.items():
            donors_list = format_donors(info["donors"], limit=10)
            share = round((info["usd"] / total_usd_all * 100.0), 1) if total_usd_all > 0 else 0.0
            ranked.append({
                "participant": name,
                "count": info["count"],
                "usd": info["usd"],
                "other": info["other"],
                "share_pct": share,
                "top_donor": donors_list[0] if donors_list else None,
                "top_donors": donors_list,
            })

        ranked.sort(key=lambda x: (-x["usd"], -x["count"], x["participant"]))

        unassigned_donors = format_donors(unassigned["donors"], limit=10)
        unassigned_summary = {
            "participant": "Sin asignar",
            "count": unassigned["count"],
            "usd": unassigned["usd"],
            "other": unassigned["other"],
            "share_pct": round((unassigned["usd"] / total_usd_all * 100.0), 1) if total_usd_all > 0 else 0.0,
            "top_donor": unassigned_donors[0] if unassigned_donors else None,
            "top_donors": unassigned_donors,
        }

        gd_sorted = sorted(global_donors.items(), key=lambda kv: (kv[1]["usd"], kv[1]["count"], kv[0].lower()), reverse=True)
        global_top = []
        for author, info in gd_sorted[:25]:
            by_p_sorted = sorted(info["by_p"].items(), key=lambda x: -x[1])
            global_top.append({
                "author": author,
                "count": info["count"],
                "usd": info["usd"],
                "other": info["other"],
                "last_time": info["last_time"],
                "primary_participant": by_p_sorted[0][0] if by_p_sorted else "Sin asignar",
                "breakdown": [{"participant": k, "usd": v} for k, v in by_p_sorted],
            })

        return {
            "video_id": STATE["video_id"],
            "title": STATE["title"],
            "is_live": STATE["is_live"],
            "started_at": STATE["started_at"],
            "last_poll": STATE["last_poll"],
            "last_error": STATE["last_error"],
            "total_chat_actions": STATE["total_chat_actions"],
            "total_superchats": len(scs),
            "totals_by_currency": totals_by_currency,
            "leaderboard": ranked,
            "unassigned": unassigned_summary,
            "global_top_donors": global_top,
            "recent": list(reversed(scs[-100:])),
        }


def build_csv():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf)
    w.writerow(["timestamp", "video_id", "type", "author", "amount_text", "amount_val", "currency", "participant", "message"])
    for s in scs:
        w.writerow([
            s.get("timestamp", ""),
            s.get("video_id", ""),
            s.get("type", ""),
            s.get("author", ""),
            s.get("amount_text", ""),
            s.get("amount_val", 0),
            s.get("currency", ""),
            s.get("participant", ""),
            s.get("message", ""),
        ])
    return buf.getvalue().encode("utf-8")


DASHBOARD_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover" />
<meta name="theme-color" content="#080809" />
<title>La Casa de Alofoke 3 · Auditoría de Super Chats</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #0c0c0d;
    --bg-deep: #080809;
    --surface: #131315;
    --surface-row: #0f0f11;
    --surface-head: #101013;
    --surface-lead: #171011;
    --surface-open: #16161a;
    --rule: #252529;
    --rule-soft: #1b1b1f;
    --ink: #f3f3f1;
    --ink-soft: #d4d4d8;
    --muted: #8a8a93;
    --accent: #e10600;
    --bar-top: #d4d4d8;
    --bar-rest: #52525b;
    --bar-track: #1f1f24;
    --font-display: 'Barlow Condensed', system-ui, -apple-system, sans-serif;
    --font-body: 'Inter', system-ui, -apple-system, sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-body);
    -webkit-font-smoothing: antialiased;
    overflow-x: clip;
  }
  body { min-height: 100vh; display: flex; flex-direction: column; }
  button, a, input { font-family: inherit; color: inherit; }
  button:focus-visible, a:focus-visible, input:focus-visible, .p-row:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: -2px;
  }

  /* Topbar */
  .topbar {
    position: sticky;
    top: 0;
    z-index: 30;
    border-bottom: 2px solid var(--accent);
    background: var(--bg-deep);
    padding: 0 24px;
    height: 54px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .brand { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .live-tag {
    flex-shrink: 0;
    background: var(--accent);
    color: #fff;
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 13px;
    letter-spacing: 0.08em;
    padding: 3px 8px;
    border-radius: 1px;
    line-height: 1;
    text-transform: uppercase;
  }
  .live-tag.off { background: #3f3f46; color: #d4d4d8; }
  .brand h1 {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 25px;
    letter-spacing: 0.02em;
    line-height: 1;
    text-transform: uppercase;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .brand .vid {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--muted);
    padding-left: 12px;
    border-left: 1px solid var(--rule);
    white-space: nowrap;
  }
  .topbar-right {
    display: flex;
    align-items: center;
    gap: 14px;
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
  }
  .btn-csv {
    border: 1px solid var(--rule);
    background: var(--surface);
    color: var(--ink-soft);
    text-decoration: none;
    padding: 5px 10px;
    font-family: var(--font-mono);
    font-size: 11px;
    border-radius: 2px;
    min-height: 30px;
    display: inline-flex;
    align-items: center;
    white-space: nowrap;
  }
  .btn-csv:hover { border-color: var(--ink-soft); color: #fff; }

  /* Summary Strip */
  .summary-strip {
    display: grid;
    grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr) minmax(0, 1.15fr) minmax(0, 1.2fr);
    border-bottom: 1px solid var(--rule);
    background: var(--surface);
    width: 100%;
  }
  .sum-cell {
    padding: 16px 24px;
    border-right: 1px solid var(--rule);
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }
  .sum-cell:last-child { border-right: none; }
  .sum-label {
    font-family: var(--font-mono);
    font-size: 10.5px;
    color: var(--muted);
    letter-spacing: 0.03em;
  }
  .sum-val {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 44px;
    line-height: 0.96;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .sum-val.sm { font-size: 32px; margin-top: 6px; }
  .sum-sub {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--muted);
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* View Tabs + Filter Bar */
  .control-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 0 24px;
    border-bottom: 1px solid var(--rule);
    background: var(--surface-head);
    min-height: 44px;
  }
  .tabs { display: flex; align-items: stretch; gap: 4px; height: 44px; }
  .tab {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 0 14px;
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-weight: 500;
    color: var(--muted);
    cursor: pointer;
    letter-spacing: 0.03em;
    display: inline-flex;
    align-items: center;
    white-space: nowrap;
  }
  .tab:hover { color: var(--ink); }
  .tab.active { color: var(--ink); border-bottom-color: var(--accent); font-weight: 600; }
  .tab.mobile-only { display: none; }
  .search-wrap { display: flex; align-items: center; gap: 8px; }
  .search-input {
    background: var(--bg);
    border: 1px solid var(--rule);
    color: var(--ink);
    font-family: var(--font-mono);
    font-size: 11.5px;
    padding: 6px 10px;
    width: 240px;
    border-radius: 2px;
  }
  .search-input::placeholder { color: #67676f; }

  /* Error Banner */
  .err-banner {
    display: none;
    background: #231113;
    border-bottom: 1px solid var(--accent);
    color: #fca5a5;
    padding: 8px 24px;
    font-family: var(--font-mono);
    font-size: 11px;
  }
  .err-banner.show { display: block; }

  /* Desktop Split Workspace */
  .main-grid {
    flex: 1;
    display: grid;
    grid-template-columns: minmax(0, 1.85fr) minmax(0, 1fr);
    min-height: 0;
  }
  .col-left { border-right: 1px solid var(--rule); display: flex; flex-direction: column; min-width: 0; }
  .col-right { display: flex; flex-direction: column; background: var(--surface); min-width: 0; }

  .sec-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 11px 24px;
    border-bottom: 1px solid var(--rule);
    background: var(--surface-head);
    font-family: var(--font-mono);
    font-size: 10.5px;
    color: var(--muted);
  }
  .sec-head strong { color: var(--ink); font-weight: 600; letter-spacing: 0.04em; }

  /* Leaderboard Table / Rows */
  .lb-head {
    display: grid;
    grid-template-columns: 54px minmax(150px, 1.25fr) minmax(120px, 1.6fr) 44px 58px 82px 102px;
    align-items: center;
    gap: 12px;
    padding: 9px 24px;
    border-bottom: 1px solid var(--rule);
    background: var(--bg);
    font-family: var(--font-mono);
    font-size: 10px;
    color: var(--muted);
    letter-spacing: 0.05em;
  }
  .lb-head .r { text-align: right; }

  .p-item { border-bottom: 1px solid var(--rule-soft); background: var(--bg); }
  .p-item:nth-child(even) { background: var(--surface-row); }
  .p-item.leader { background: var(--surface-lead); }
  .p-item.unassigned { background: #101012; border-top: 1px solid var(--rule); }

  .p-row {
    width: 100%;
    background: transparent;
    border: none;
    display: grid;
    grid-template-columns: 54px minmax(150px, 1.25fr) minmax(120px, 1.6fr) 44px 58px 82px 102px;
    align-items: center;
    gap: 12px;
    padding: 9px 24px;
    text-align: left;
    cursor: pointer;
    position: relative;
    min-height: 46px;
    font-variant-numeric: tabular-nums;
  }
  .p-row:hover { background: rgba(255,255,255,0.03); }
  .p-item.leader .p-row::before {
    content: "";
    position: absolute;
    left: 0; top: 0; bottom: 0; width: 4px;
    background: var(--accent);
  }
  .pos {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 20px;
    color: var(--muted);
    line-height: 1;
  }
  .p-item.leader .pos { color: var(--ink); }
  .name-col { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .p-name { font-size: 13.5px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .p-topdonor {
    font-family: var(--font-mono);
    font-size: 10px;
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .p-topdonor b { color: var(--ink-soft); font-weight: 500; }

  .track { width: 100%; height: 10px; background: var(--bar-track); position: relative; }
  .fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--bar-rest); }
  .p-item.leader .fill { background: var(--accent); }
  .p-item.top3 .fill { background: var(--bar-top); }
  .p-item.unassigned .fill { background: #3f3f46; }

  .num-sc, .num-pct, .num-gap {
    text-align: right;
    font-family: var(--font-mono);
    font-size: 11.5px;
    color: var(--muted);
    white-space: nowrap;
  }
  .num-usd {
    text-align: right;
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 600;
    color: var(--ink);
    white-space: nowrap;
  }
  .num-other {
    display: block;
    font-size: 9.5px;
    font-weight: 400;
    color: var(--muted);
  }
  .chev { color: #8a8a93; font-family: var(--font-mono); font-size: 11px; margin-left: 6px; }

  /* Expandable Top Donors Drawer per Participant */
  .donor-drawer {
    display: none;
    background: var(--surface-open);
    border-top: 1px solid var(--rule);
    padding: 12px 24px 14px 78px;
  }
  .p-item.open .donor-drawer { display: block; }
  .drawer-title {
    font-family: var(--font-mono);
    font-size: 10px;
    color: var(--muted);
    letter-spacing: 0.04em;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
  }
  .d-row {
    display: grid;
    grid-template-columns: 28px minmax(120px, 1fr) minmax(80px, 1.1fr) 44px 86px;
    align-items: center;
    gap: 10px;
    padding: 5px 0;
    border-bottom: 1px solid #222228;
    font-family: var(--font-mono);
    font-size: 11.5px;
    font-variant-numeric: tabular-nums;
  }
  .d-row:last-child { border-bottom: none; }
  .d-rank { color: var(--muted); font-size: 10.5px; }
  .d-author { color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .d-track { height: 6px; background: #232329; position: relative; }
  .d-fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink-soft); }
  .p-item.leader .d-row.d-first .d-fill { background: var(--accent); }
  .d-sc { text-align: right; color: var(--muted); font-size: 10.5px; }
  .d-usd { text-align: right; color: var(--ink); font-weight: 600; }

  /* Donors Full View */
  .donors-view { display: none; flex: 1; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); }
  .donors-view.active { display: grid; }
  .p-donors-card {
    padding: 14px 24px;
    border-bottom: 1px solid var(--rule);
  }
  .p-donors-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 8px;
  }
  .p-donors-head h3 { font-size: 14px; font-weight: 700; }
  .p-donors-head span { font-family: var(--font-mono); font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .g-row {
    display: grid;
    grid-template-columns: 34px minmax(130px, 1.2fr) minmax(80px, 1fr) 44px 92px;
    align-items: center;
    gap: 10px;
    padding: 10px 24px;
    border-bottom: 1px solid var(--rule-soft);
    font-variant-numeric: tabular-nums;
  }
  .g-row:nth-child(even) { background: var(--surface-row); }
  .g-who { min-width: 0; }
  .g-author { font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .g-break { font-family: var(--font-mono); font-size: 10px; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* Live Feed */
  .feed-item {
    padding: 14px 22px;
    border-bottom: 1px solid var(--rule);
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .feed-item.big { border-left: 3px solid var(--accent); padding-left: 19px; }
  .feed-top { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
  .feed-amt {
    font-family: var(--font-display);
    font-weight: 800;
    font-size: 24px;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    color: var(--ink);
  }
  .feed-time { font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .feed-mid { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; }
  .feed-author {
    font-family: var(--font-mono);
    font-size: 11.5px;
    color: var(--ink-soft);
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .feed-target {
    flex-shrink: 0;
    font-family: var(--font-mono);
    font-size: 10px;
    color: var(--ink);
    border: 1px solid #35353c;
    padding: 2px 6px;
    background: #1c1c20;
  }
  .feed-target.lead { border-color: var(--accent); color: #fff; }
  .feed-msg { font-size: 13px; line-height: 1.42; color: #b8b8c0; word-break: break-word; }
  .empty {
    padding: 28px 24px;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 1.5;
  }

  /* Desktop visibility */
  .main-grid.hidden, .donors-view.hidden { display: none; }

  /* Mobile (< 960px) */
  @media (max-width: 960px) {
    .topbar { padding: 0 12px; height: 50px; width: 100%; }
    .brand { gap: 8px; flex: 1; min-width: 0; }
    .brand .vid, .topbar-right .poll-txt { display: none; }
    .brand h1 { font-size: 18px; }
    .btn-csv { padding: 4px 8px; font-size: 10px; }

    .summary-strip { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); width: 100%; }
    .sum-cell { padding: 11px 12px; border-bottom: 1px solid var(--rule); min-width: 0; overflow: hidden; }
    .sum-cell:nth-child(2n) { border-right: none; }
    .sum-cell:nth-child(3), .sum-cell:nth-child(4) { border-bottom: none; }
    .sum-val { font-size: 28px; }
    .sum-val.sm { font-size: 19px; margin-top: 3px; }
    .sum-label { font-size: 9.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .sum-sub { font-size: 9.5px; }

    .control-bar { padding: 0 12px 8px; flex-wrap: wrap; gap: 6px; width: 100%; }
    .tabs { width: 100%; height: 42px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0; }
    .tab { justify-content: center; padding: 0 4px; font-size: 11px; }
    .tab.mobile-only { display: inline-flex; }
    .tab .d-lbl { display: none; }
    .search-wrap { width: 100%; }
    .search-input { width: 100%; min-height: 36px; font-size: 12.5px; }

    .main-grid { grid-template-columns: minmax(0, 1fr); width: 100%; }
    .col-left, .col-right, .p-item { border-right: none; width: 100%; min-width: 0; max-width: 100%; }
    .main-grid[data-mobile-tab="ranking"] .col-right { display: none; }
    .main-grid[data-mobile-tab="feed"] .col-left { display: none; }

    .sec-head { padding: 9px 12px; font-size: 9.5px; flex-wrap: wrap; gap: 4px; }
    .lb-head { display: none; }

    .p-row {
      width: 100%;
      max-width: 100%;
      grid-template-columns: 28px minmax(0, 1fr) auto;
      grid-template-areas:
        "pos name usd"
        "pos bar bar"
        "pos donor donor";
      gap: 6px 8px;
      padding: 11px 12px;
      overflow: hidden;
    }
    .p-row .pos { grid-area: pos; font-size: 20px; align-self: start; padding-top: 1px; }
    .p-row .name-col { grid-area: name; min-width: 0; }
    .p-row .p-topdonor, .p-row .num-sc, .p-row .num-pct, .p-row .num-gap { display: none; }
    .p-row .p-name { font-size: 14px; }
    .p-row .track { grid-area: bar; height: 8px; width: 100%; }
    .p-row .num-usd { grid-area: usd; font-size: 13px; text-align: right; }
    .p-row .m-donor-line {
      grid-area: donor;
      font-family: var(--font-mono);
      font-size: 10px;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      min-width: 0;
    }
    .p-row .m-donor-line b { color: var(--ink-soft); font-weight: 500; }

    .donor-drawer { padding: 10px 12px 12px 12px; width: 100%; overflow: hidden; }
    .d-row { grid-template-columns: 22px minmax(0, 1fr) 36px 72px; gap: 6px; font-size: 11px; }
    .d-track { display: none; }

    .donors-view { grid-template-columns: minmax(0, 1fr); width: 100%; }
    .donors-view .col-left { border-right: none; }
    .g-row { grid-template-columns: 28px minmax(0, 1fr) 42px 78px; gap: 8px; padding: 10px 12px; }
    .g-row .pos { font-size: 17px; }
    .g-row .d-track { display: none; }
    .p-donors-card { padding: 12px; }
    .feed-item { padding: 12px; }
    .feed-item.big { padding-left: 9px; }
  }
  @media (min-width: 961px) {
    .m-donor-line { display: none; }
  }
  @media (prefers-reduced-motion: reduce) {
    * { scroll-behavior: auto !important; }
  }
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="live-tag" id="liveBadge">EN VIVO</span>
      <h1>La Casa de Alofoke 3</h1>
      <span class="vid" id="vidInfo">Dxi1CRQMQZo</span>
    </div>
    <div class="topbar-right">
      <span class="poll-txt" id="pollTime">Conectando...</span>
      <a class="btn-csv" href="/api/export.csv">CSV</a>
    </div>
  </header>

  <div class="err-banner" id="errBanner"></div>

  <section class="summary-strip" aria-label="Resumen en vivo">
    <div class="sum-cell">
      <span class="sum-label">Total Super Chats (USD)</span>
      <div class="sum-val" id="totalUsd">$0.00</div>
      <span class="sum-sub" id="otherCurr">Esperando envíos</span>
    </div>
    <div class="sum-cell">
      <span class="sum-label">Super Chats registrados</span>
      <div class="sum-val sm" id="totalSc">0</div>
      <span class="sum-sub" id="avgSc">Promedio $0.00</span>
    </div>
    <div class="sum-cell">
      <span class="sum-label">Líder actual</span>
      <div class="sum-val sm" id="leaderName">—</div>
      <span class="sum-sub" id="leaderSub">Sin donaciones asignadas</span>
    </div>
    <div class="sum-cell">
      <span class="sum-label">Mayor donador global</span>
      <div class="sum-val sm" id="topDonorGlobal">—</div>
      <span class="sum-sub" id="topDonorSub">0 mensajes de chat leídos</span>
    </div>
  </section>

  <nav class="control-bar" aria-label="Vistas">
    <div class="tabs">
      <button class="tab active" type="button" data-view="ranking">Ranking</button>
      <button class="tab" type="button" data-view="donors"><span class="d-lbl">Top&nbsp;</span>Donadores</button>
      <button class="tab mobile-only" type="button" data-view="feed">En Vivo</button>
    </div>
    <div class="search-wrap">
      <input class="search-input" id="filterInput" type="search" placeholder="Filtrar participante, @donador o texto..." aria-label="Filtrar datos" />
    </div>
  </nav>

  <!-- Main Ranking + Feed View -->
  <main class="main-grid" id="mainGrid" data-mobile-tab="ranking">
    <section class="col-left">
      <div class="sec-head">
        <strong>TABLA DE POSICIONES · SUPER CHATS</strong>
        <span id="scaleInfo">Toca un participante para ver sus top donadores</span>
      </div>
      <div class="lb-head">
        <span>POS</span>
        <span>PARTICIPANTE</span>
        <span>DISTRIBUCIÓN</span>
        <span class="r">SC</span>
        <span class="r">CUOTA</span>
        <span class="r">DIF.</span>
        <span class="r">USD</span>
      </div>
      <div id="lbRows"></div>
    </section>

    <aside class="col-right">
      <div class="sec-head">
        <strong>REGISTRO EN VIVO</strong>
        <span id="feedCount">0 envíos</span>
      </div>
      <div id="feedList"></div>
    </aside>
  </main>

  <!-- Dedicated Top Donors View -->
  <section class="donors-view hidden" id="donorsView">
    <div class="col-left">
      <div class="sec-head">
        <strong>TOP 25 DONADORES GLOBALES</strong>
        <span>Suma total por cuenta</span>
      </div>
      <div id="globalDonors"></div>
    </div>
    <aside class="col-right">
      <div class="sec-head">
        <strong>TOP DONADORES POR PARTICIPANTE</strong>
        <span>Top 5 de cada concursante</span>
      </div>
      <div id="participantDonors"></div>
    </aside>
  </section>

<script>
let currentView = "ranking";
let expanded = new Set();
let lastData = null;

const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = v => "$" + Number(v || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtOther = obj => Object.entries(obj || {}).map(([k,v]) => `${k} ${Number(v).toLocaleString("en-US",{maximumFractionDigits:2})}`).join(" · ");

function fmtTime(utcStr) {
  if (!utcStr) return "—";
  const iso = utcStr.replace(" UTC", "Z").replace(" ", "T");
  const d = new Date(iso);
  if (isNaN(d)) return utcStr;
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function setView(v) {
  currentView = v;
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  const mg = document.getElementById("mainGrid");
  const dv = document.getElementById("donorsView");
  if (v === "donors") {
    mg.classList.add("hidden");
    dv.classList.remove("hidden");
    dv.classList.add("active");
  } else {
    dv.classList.add("hidden");
    dv.classList.remove("active");
    mg.classList.remove("hidden");
    mg.setAttribute("data-mobile-tab", v === "feed" ? "feed" : "ranking");
  }
}

document.querySelectorAll(".tab").forEach(b => b.addEventListener("click", () => setView(b.dataset.view)));
document.getElementById("filterInput").addEventListener("input", () => { if (lastData) render(lastData); });

function toggleRow(name) {
  if (expanded.has(name)) expanded.delete(name);
  else expanded.add(name);
  if (lastData) render(lastData);
}

function render(d) {
  lastData = d;
  const q = document.getElementById("filterInput").value.trim().toLowerCase();

  const badge = document.getElementById("liveBadge");
  badge.textContent = d.is_live ? "EN VIVO" : "OFFLINE";
  badge.classList.toggle("off", !d.is_live);
  document.getElementById("vidInfo").textContent = d.video_id || "—";
  document.getElementById("pollTime").textContent = d.last_poll ? `Poll ${fmtTime(d.last_poll)} · ${d.total_chat_actions.toLocaleString("en-US")} msgs` : "Conectando...";

  const errB = document.getElementById("errBanner");
  if (d.last_error) { errB.textContent = `Aviso: ${d.last_error}`; errB.classList.add("show"); }
  else { errB.classList.remove("show"); }

  const totalUsd = Number((d.totals_by_currency && d.totals_by_currency.USD) || 0);
  const otherTot = Object.entries(d.totals_by_currency || {}).filter(([k]) => k !== "USD");
  document.getElementById("totalUsd").textContent = money(totalUsd);
  document.getElementById("otherCurr").textContent = otherTot.length
    ? "Otras: " + otherTot.map(([k,v]) => `${k} ${v}`).join(" · ")
    : `${d.total_chat_actions.toLocaleString("en-US")} mensajes leídos`;

  document.getElementById("totalSc").textContent = d.total_superchats.toLocaleString("en-US");
  const avg = d.total_superchats > 0 ? totalUsd / d.total_superchats : 0;
  document.getElementById("avgSc").textContent = `Promedio ${money(avg)}`;

  const lb = d.leaderboard || [];
  const lead = lb[0] && (lb[0].usd > 0 || lb[0].count > 0) ? lb[0] : null;
  document.getElementById("leaderName").textContent = lead ? lead.participant.toUpperCase() : "—";
  if (lead && lb[1]) {
    const diff = lead.usd - lb[1].usd;
    document.getElementById("leaderSub").textContent = `${money(lead.usd)} · +${money(diff)} vs #2`;
  } else {
    document.getElementById("leaderSub").textContent = "Esperando envíos asignados";
  }

  const gTop = (d.global_top_donors || [])[0];
  document.getElementById("topDonorGlobal").textContent = gTop ? gTop.author : "—";
  document.getElementById("topDonorSub").textContent = gTop
    ? `${money(gTop.usd)} · ${gTop.count} SC · ${gTop.primary_participant}`
    : `${d.total_chat_actions.toLocaleString("en-US")} msgs leídos`;

  const maxUsd = Math.max(lead ? lead.usd : 0, 1);
  const scaleInfo = document.getElementById("scaleInfo");
  scaleInfo.textContent = lead ? `Escala 0 — ${money(maxUsd)} · Toca una fila para sus donadores` : "Toca una fila para ver sus donadores";

  const filteredLb = lb.filter(x => {
    if (!q) return true;
    if (x.participant.toLowerCase().includes(q)) return true;
    return (x.top_donors || []).some(dn => dn.author.toLowerCase().includes(q));
  });

  const rowsHtml = filteredLb.map((x) => {
    const realIdx = lb.indexOf(x);
    const isLeader = realIdx === 0 && x.usd > 0;
    const isTop3 = realIdx < 3 && x.usd > 0;
    const isOpen = expanded.has(x.participant);
    const barW = x.usd > 0 ? Math.max(2, (x.usd / maxUsd * 100)).toFixed(1) : "0";
    const gap = isLeader || x.usd === 0 ? "—" : "-" + money(lead.usd - x.usd).replace(".00","");
    const otherStr = fmtOther(x.other);
    const td = x.top_donor;
    const tdText = td ? `Top: <b>${esc(td.author)}</b> · ${money(td.usd)}` : "Sin donaciones";
    const dMax = td ? Math.max(td.usd, 1) : 1;

    const drawerBody = (x.top_donors && x.top_donors.length)
      ? x.top_donors.map((dn, idx) => `
          <div class="d-row ${idx === 0 ? "d-first" : ""}">
            <span class="d-rank">${String(idx+1).padStart(2,"0")}</span>
            <span class="d-author">${esc(dn.author)}</span>
            <div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/dMax*100).toFixed(1):0}%"></div></div>
            <span class="d-sc">${dn.count} SC</span>
            <span class="d-usd">${money(dn.usd)}</span>
          </div>`).join("")
      : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Aún no hay Super Chats registrados para ${esc(x.participant)}.</div>`;

    return `
      <div class="p-item ${isLeader ? "leader" : (isTop3 ? "top3" : "")} ${isOpen ? "open" : ""}">
        <button class="p-row" type="button" onclick="toggleRow('${esc(x.participant)}')" aria-expanded="${isOpen}">
          <span class="pos">${String(realIdx+1).padStart(2,"0")}</span>
          <span class="name-col">
            <span class="p-name">${esc(x.participant)}<span class="chev">${isOpen ? "▾" : "▸"}</span></span>
            <span class="p-topdonor">${tdText}</span>
          </span>
          <div class="track"><div class="fill" style="width:${barW}%"></div></div>
          <span class="num-sc">${x.count}</span>
          <span class="num-pct">${Number(x.share_pct || 0).toFixed(1)}%</span>
          <span class="num-gap">${gap}</span>
          <span class="num-usd">${money(x.usd)}${otherStr ? `<span class="num-other">${esc(otherStr)}</span>` : ""}</span>
          <span class="m-donor-line">${x.count} SC · ${Number(x.share_pct||0).toFixed(1)}% · ${tdText}</span>
        </button>
        <div class="donor-drawer">
          <div class="drawer-title"><span>TOP DONADORES DE ${esc(x.participant.toUpperCase())}</span><span>${(x.top_donors||[]).length} cuenta(s)</span></div>
          ${drawerBody}
        </div>
      </div>`;
  }).join("");

  const u = d.unassigned;
  let unassignedHtml = "";
  if (u && (u.count > 0 || !q)) {
    const showU = !q || "sin asignar".includes(q) || (u.top_donors || []).some(dn => dn.author.toLowerCase().includes(q));
    if (showU && u.count > 0) {
      const isOpen = expanded.has("Sin asignar");
      const uBar = u.usd > 0 ? Math.max(2, (u.usd / maxUsd * 100)).toFixed(1) : "0";
      const uMax = u.top_donor ? Math.max(u.top_donor.usd, 1) : 1;
      const uDrawer = (u.top_donors || []).map((dn, idx) => `
        <div class="d-row">
          <span class="d-rank">${String(idx+1).padStart(2,"0")}</span>
          <span class="d-author">${esc(dn.author)}</span>
          <div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/uMax*100).toFixed(1):0}%"></div></div>
          <span class="d-sc">${dn.count} SC</span>
          <span class="d-usd">${money(dn.usd)}</span>
        </div>`).join("");
      unassignedHtml = `
        <div class="p-item unassigned ${isOpen ? "open" : ""}">
          <button class="p-row" type="button" onclick="toggleRow('Sin asignar')" aria-expanded="${isOpen}">
            <span class="pos">—</span>
            <span class="name-col">
              <span class="p-name">Sin asignar<span class="chev">${isOpen ? "▾" : "▸"}</span></span>
              <span class="p-topdonor">Mensajes generales sin participante</span>
            </span>
            <div class="track"><div class="fill" style="width:${uBar}%"></div></div>
            <span class="num-sc">${u.count}</span>
            <span class="num-pct">${Number(u.share_pct||0).toFixed(1)}%</span>
            <span class="num-gap">—</span>
            <span class="num-usd">${money(u.usd)}</span>
            <span class="m-donor-line">${u.count} SC · Mensajes generales</span>
          </button>
          <div class="donor-drawer">
            <div class="drawer-title"><span>DONADORES GENERALES (SIN PARTICIPANTE)</span><span>${u.top_donors.length} cuenta(s)</span></div>
            ${uDrawer}
          </div>
        </div>`;
    }
  }
  document.getElementById("lbRows").innerHTML = rowsHtml + unassignedHtml;

  // Live feed
  const recent = (d.recent || []).filter(s => {
    if (!q) return true;
    return (s.author || "").toLowerCase().includes(q)
      || (s.participant || "").toLowerCase().includes(q)
      || (s.message || "").toLowerCase().includes(q);
  });
  document.getElementById("feedCount").textContent = `${recent.length} envíos`;
  document.getElementById("feedList").innerHTML = recent.length
    ? recent.map(s => {
        const isBig = Number(s.amount_val || 0) >= 25;
        const isLeadTag = lead && s.participant === lead.participant;
        return `
          <div class="feed-item ${isBig ? "big" : ""}">
            <div class="feed-top">
              <span class="feed-amt">${esc(s.amount_text)}</span>
              <span class="feed-time" title="${esc(s.timestamp)}">${fmtTime(s.timestamp)}</span>
            </div>
            <div class="feed-mid">
              <span class="feed-author">${esc(s.author)}</span>
              <span class="feed-target ${isLeadTag ? "lead" : ""}">${esc(s.participant)}</span>
            </div>
            ${s.message ? `<p class="feed-msg">${esc(s.message)}</p>` : ""}
          </div>`;
      }).join("")
    : `<div class="empty">Esperando Super Chats en el directo actual...</div>`;

  // Global Top Donors view
  const gList = (d.global_top_donors || []).filter(g => {
    if (!q) return true;
    return g.author.toLowerCase().includes(q) || g.primary_participant.toLowerCase().includes(q);
  });
  const gMax = gList[0] ? Math.max(gList[0].usd, 1) : 1;
  document.getElementById("globalDonors").innerHTML = gList.length
    ? gList.map((g, i) => {
        const br = (g.breakdown || []).map(b => `${b.participant}: ${money(b.usd)}`).join(" · ");
        return `
          <div class="g-row">
            <span class="pos">${String(i+1).padStart(2,"0")}</span>
            <div class="g-who">
              <div class="g-author">${esc(g.author)}</div>
              <div class="g-break">${esc(br)}</div>
            </div>
            <div class="d-track"><div class="d-fill" style="width:${g.usd>0?Math.max(4,g.usd/gMax*100).toFixed(1):0}%;background:${i===0?'var(--accent)':'var(--bar-top)'}"></div></div>
            <span class="d-sc">${g.count} SC</span>
            <span class="d-usd">${money(g.usd)}</span>
          </div>`;
      }).join("")
    : `<div class="empty">Sin donadores registrados todavía.</div>`;

  // Top Donors per Participant view
  const pCards = lb.filter(x => x.count > 0 && (!q || x.participant.toLowerCase().includes(q) || x.top_donors.some(dn => dn.author.toLowerCase().includes(q))));
  document.getElementById("participantDonors").innerHTML = pCards.length
    ? pCards.map(x => {
        const localMax = x.top_donor ? Math.max(x.top_donor.usd, 1) : 1;
        return `
          <div class="p-donors-card">
            <div class="p-donors-head">
              <h3>${esc(x.participant)}</h3>
              <span>${money(x.usd)} · ${x.count} SC</span>
            </div>
            ${x.top_donors.slice(0,5).map((dn, idx) => `
              <div class="d-row">
                <span class="d-rank">${String(idx+1).padStart(2,"0")}</span>
                <span class="d-author">${esc(dn.author)}</span>
                <div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/localMax*100).toFixed(1):0}%"></div></div>
                <span class="d-sc">${dn.count} SC</span>
                <span class="d-usd">${money(dn.usd)}</span>
              </div>`).join("")}
          </div>`;
      }).join("")
    : `<div class="empty">Cuando lleguen Super Chats asignados, aquí aparecerá el Top 5 de donadores de cada participante.</div>`;
}

async function refresh() {
  try {
    const r = await fetch("/api/stats", { cache: "no-store" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const d = await r.json();
    render(d);
  } catch (e) {
    const errB = document.getElementById("errBanner");
    errB.textContent = `Sin conexión momentánea: ${e.message}`;
    errB.classList.add("show");
  }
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
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/export.csv"):
            body = build_csv()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="alofoke_superchats.csv"')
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
            self.send_header("Cache-Control", "no-store")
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
