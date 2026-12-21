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
    (
        "Edward Cruz",
        ["edward", "eduard", "edwar", "eduar", "eduwar", "edwardcruz", "eduardcruz", "edwardmusic", "chucky33"],
        ["teamedward", "teameduard", "teamedwar", "teameduar", "teameduwar", "teamchucky", "teamedwardmusic", "edwardcruz", "edwardmusic"],
    ),
    (
        "Pouzi",
        ["pouzi", "pouzii", "pousi", "pou", "pouziiuwu"],
        ["teampou", "teampouzi", "teampouzii", "teampousi", "teampouziiuwu", "pouzii", "pouzi"],
    ),
    (
        "Bororo",
        ["bororo", "eltalbororo"],
        ["teambororo", "teameltalbororo", "veloahibororo"],
    ),
    (
        "Valu Valcarcel",
        ["valu", "vanessa", "valcarcel", "valucita", "leopardo", "leopardos"],
        ["teamleopardo", "teamleopardos", "teamvalu", "teamvanessa", "teamvalcarcel", "valuvalcarcel"],
    ),
    (
        "Placi",
        ["placi", "plasi", "placioficial"],
        ["teamplaci", "teamplasi", "teamplacioficial", "placioficial"],
    ),
    (
        "Davis Flow",
        ["davis", "davisflow", "leones"],
        ["teamdavisflow", "teamdavis", "teamleon", "teamleones", "davisflow", "eldavisflow"],
    ),
    (
        "Kerry Kambell",
        ["kerry", "kambell"],
        ["teamkerry", "teamkambell", "kerrykambell"],
    ),
    (
        "Hector Poncelas",
        ["hector", "poncelas", "hponcelas"],
        ["teamponcelas", "teamhector", "hectorponcelas", "hponcelas"],
    ),
    (
        "Alondra Carvajal",
        ["alondra", "londy"],
        ["teamlondy", "teamalondra", "alondracarvajal"],
    ),
    (
        "Andrea Valdiri",
        ["valdiri", "valdiris", "valdi", "andrea"],
        ["teamvaldiri", "teamvaldiris", "teamvaldi", "teamandrea", "andreavaldiri"],
    ),
    (
        "Nesi PR",
        ["nesi", "nesipr"],
        ["teamnesi", "teamnesipr", "nesipr"],
    ),
    (
        "Genesis Escorihuela",
        ["genesis", "gennesis", "gennesise", "escorihuela"],
        ["teamgennesise", "teamgennesis", "teamgenesis", "teamescorihuela", "genesisescorihuela"],
    ),
    (
        "Serpiente Venenosa",
        ["serpiente", "venenosa"],
        ["teamserpiente", "teamvenenosa", "serpientevenenosa"],
    ),
    (
        "Masha",
        ["masha", "lamasha"],
        ["teammasha", "teamlamasha", "lamasha"],
    ),
    (
        "Manuel Conet",
        ["manuel", "conet"],
        ["teamconet", "teammanuel", "manuelconet"],
    ),
    (
        "Carlos Montesquieu",
        ["montesquieu", "carlos", "saltamontes"],
        ["teamsaltamontes", "teamsalt", "teammontesquieu", "teamcarlos", "carlosmontesquieu", "elsaltamontes"],
    ),
    # --- Participantes eliminados / fuera de la casa (10) ---
    (
        "Supremo",
        ["supremo", "pinguinos", "pinguino", "principedehonduras"],
        ["teamsupremo", "teampinguinos", "teampinguino", "lospinguinos"],
    ),
    (
        "Elsa Oseguera",
        ["elsa", "oseguera", "elsaoseguera"],
        ["teamelsa", "teamoseguera", "teamelsaoseguera", "elsaoseguera"],
    ),
    (
        "Rony Alca",
        ["rony", "ronny", "alca", "ronyalca", "ronnyalca"],
        ["teamrony", "teamronny", "teamalca", "teamronyalca", "teamronnyalca"],
    ),
    (
        "Salma Flores",
        ["salma", "salmaflores"],
        ["teamsalma", "teamsalmaflores", "salmaflores"],
    ),
    (
        "Monchy Cadena",
        ["monchy", "monchi", "cadena", "monchycadena"],
        ["teammonchy", "teammonchi", "teamcadena", "monchycadena"],
    ),
    (
        "Ely La Bella",
        ["elylabella", "ely", "labella"],
        ["teamely", "teamelylabella", "elylabella"],
    ),
    (
        "Luis Vergel",
        ["vergel", "luisvergel", "lucho"],
        ["teamvergel", "teamlucho", "teamluisvergel", "teamluis"],
    ),
    (
        "Kimberlyn Navarro",
        ["kimberlyn", "kimberly", "kimberli", "navarro"],
        ["teamkimberlyn", "teamkimberly", "teamkimberli", "teamnavarro"],
    ),
    (
        "Las Ocurrencias de Victor",
        ["ocurrenciasdevictor", "baujour", "victorbaujour", "victor"],
        ["teamvictor", "teamvictorbaujour", "lasocurrenciasdevictor"],
    ),
    (
        "Las Mellas 3030",
        ["mellas", "lasmellas", "mellas3030", "3030"],
        ["teammellas", "teamlasmellas", "teammellas3030", "lasmellas3030"],
    ),
]

ELIMINATED_NAMES = {
    "Supremo",
    "Elsa Oseguera",
    "Rony Alca",
    "Salma Flores",
    "Monchy Cadena",
    "Ely La Bella",
    "Luis Vergel",
    "Kimberlyn Navarro",
    "Las Ocurrencias de Victor",
    "Las Mellas 3030",
}

PARTICIPANT_NAMES = [p[0] for p in PARTICIPANTS]

ALOFOKE_TARGET_RE = re.compile(
    r"(?<![a-z0-9])(?:alofoke|alofoque|foke|foqu?e|santiago(?:\s+matias)?|matias|el\s+jefe|la\s+produccion|produccion)(?![a-z0-9])"
)
ALOFOKE_INSULT_PATTERNS = [
    ("ladron", r"\bladron(?:es|a)?\b"),
    ("estafa/estafador", r"\bestaf(?:a|ador(?:es|a)?|ando|aron)\b"),
    ("fraude", r"\bfraud(?:e|ulento)\b"),
    ("trampa/tramposo", r"\btramp(?:a|os[oa]s?)\b"),
    ("vendido", r"\bvendid[oa]s?\b"),
    ("corrupto", r"\bcorrupt[oa]s?\b"),
    ("mentiroso", r"\bmentiros[oa]s?\b"),
    ("falso", r"\bfals[oa]s?\b"),
    ("manipulador", r"\bmanipul(?:a|an|ador(?:es)?|acion|ando|aron|ad[oa])\b"),
    ("robo/roba", r"\b(?:rob(?:a|an|o|ando|aron)|rater[oa]s?|ratas?)\b"),
    ("basura", r"\bbasur(?:a|ita)\b"),
    ("porqueria", r"\bporqueria\b"),
    ("mierda", r"\bmierd(?:a|as|ita)?\b|\bmielda\b"),
    ("mamaguevo/mmg", r"\b(?:mamaweb[oa]?|mamaguev[oa]?|mmg|mmgvo)\b"),
    ("singao", r"\bsing(?:ao|a[oa]|ue)\b"),
    ("hdp/hijodeputa", r"\b(?:hdp|hij[oa]\s*de\s*puta|hijueputa)\b"),
    ("maldito", r"\bmaldit[oa]s?\b"),
    ("idiota", r"\bidiot(?:a|as)\b"),
    ("estupido", r"\bestupid[oa]s?\b"),
    ("pendejo", r"\bpendej[oa]s?\b"),
    ("cabron", r"\bcabron(?:es|a)?\b"),
    ("payaso", r"\bpayas[oa]s?\b"),
    ("ridiculo", r"\bridicul[oa]s?\b"),
    ("lambon", r"\blambon(?:es|a)?\b"),
    ("chota", r"\bchot(?:a|as)\b"),
    ("sucio", r"\b(?:suci[oa]|juega\s+sucio|jugando\s+sucio)\b"),
    ("jugo mal", r"\bjug(?:o|a|ando)\s+mal\b"),
    ("asqueroso/asco", r"\b(?:asqueros[oa]s?|das?\s+asco)\b"),
    ("farsa/circo/tongo", r"\b(?:farsa|tongo|arreglad[oa]|amañad[oa])\b"),
    ("abusador/abuso", r"\babus(?:o|ador(?:es)?)\b"),
    ("sinverguenza", r"\bsin\s*verguenz(?:a|as)\b"),
    ("traidor", r"\btraidor(?:es|a)?\b"),
    ("hipocrita", r"\bhipocrit(?:a|as)\b"),
    ("cobarde/cagon", r"\b(?:cobarde|cagon(?:es)?)\b"),
    ("pelon/calvo", r"\b(?:pelon|calv[oa]\s+maldit[oa])\b"),
    ("no sirve", r"\bno\s+sirve(?:s|n)?\b"),
    ("odio", r"\b(?:te\s+odio|odiamos|odio\s+a)\b"),
    ("fuck/jodete", r"\b(?:fuck|fok\s*u|jodete)\b"),
    ("boicot/cancelen", r"\b(?:boicot|cancelen|apagon)\b"),
    ("verguenza", r"\bverguenz(?:a|as)\b"),
    ("palomo", r"\bpalom[oa]\b"),
]
ALOFOKE_INSULT_RES = [(lbl, re.compile(pat)) for lbl, pat in ALOFOKE_INSULT_PATTERNS]

FX_LOCK = threading.Lock()
FX_STATE = {
    "rates": {
        "USD": 1.0, "EUR": 0.936057, "BRL": 5.676671, "GBP": 0.782327,
        "DOP": 61.462936, "MXN": 20.096388, "COP": 3458.921718,
        "CAD": 1.43, "ARS": 1020.0, "CLP": 990.0, "PEN": 3.73,
    },
    "source": "static-fallback",
    "updated_at": None,
    "last_fetch_ts": 0.0,
}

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
    "seen_chat_ids": set(),
    "alofoke_insults_chat": 0,
    "alofoke_insults_sc": 0,
    "alofoke_insults_recent": [],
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


def refresh_fx_rates(force=False):
    now = time.time()
    with FX_LOCK:
        if not force and (now - FX_STATE["last_fetch_ts"]) < 3600 and FX_STATE["updated_at"]:
            return
    sources = [
        ("open.er-api.com", "https://open.er-api.com/v6/latest/USD", "erapi"),
        ("jsdelivr-currency-api", "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json", "fawaz"),
        ("pagesdev-currency-api", "https://latest.currency-api.pages.dev/v1/currencies/usd.json", "fawaz"),
    ]
    for src_name, url, kind in sources:
        try:
            raw = http_get(url)
            data = json.loads(raw)
            parsed = {}
            updated = None
            if kind == "erapi" and data.get("result") == "success" and isinstance(data.get("rates"), dict):
                parsed = {str(k).upper(): float(v) for k, v in data["rates"].items() if isinstance(v, (int, float)) and v > 0}
                updated = data.get("time_last_update_utc")
            elif kind == "fawaz" and isinstance(data.get("usd"), dict):
                parsed = {str(k).upper(): float(v) for k, v in data["usd"].items() if isinstance(v, (int, float)) and v > 0}
                updated = data.get("date")
            if parsed and "EUR" in parsed and "BRL" in parsed and "DOP" in parsed:
                parsed["USD"] = 1.0
                with FX_LOCK:
                    FX_STATE["rates"] = parsed
                    FX_STATE["source"] = src_name
                    FX_STATE["updated_at"] = updated or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                    FX_STATE["last_fetch_ts"] = now
                return
        except Exception:
            continue
    with FX_LOCK:
        FX_STATE["last_fetch_ts"] = now - 3300  # retry in 5 min if all failed


def convert_to_usd(amount_val, currency):
    if amount_val is None:
        return 0.0, 0.0
    curr = (currency or "USD").upper()
    if curr == "USD":
        return round(float(amount_val), 2), 1.0
    with FX_LOCK:
        rate_per_usd = FX_STATE["rates"].get(curr)
    if rate_per_usd and rate_per_usd > 0:
        usd_val = round(float(amount_val) / float(rate_per_usd), 2)
        rate_to_usd = round(1.0 / float(rate_per_usd), 6)
        return usd_val, rate_to_usd
    return 0.0, 0.0


def classify_participant(message):
    if not message or not re.search(r"[a-zA-Z0-9]", message):
        return "Sin asignar", "vacio"

    low = strip_accents(message.lower())
    spaced = re.sub(r"[^a-z0-9]+", " ", low)
    compact = re.sub(r"[^a-z0-9]", "", low)

    # Pass 1a: Explicit #Team<name> or "team <name>" (highest intent priority)
    team_hits = []
    for name, word_kws, tag_kws in PARTICIPANTS:
        earliest = 10**9
        for kw in word_kws:
            m = re.search(r"(?<![a-z0-9])team\s*" + re.escape(kw) + r"(?![a-z0-9])", spaced)
            if m and m.start() < earliest:
                earliest = m.start()
        for tk in tag_kws:
            if tk.startswith("team"):
                rest = tk[4:]
                m = re.search(r"(?<![a-z0-9])team\s*" + re.escape(rest) + r"(?![a-z0-9])", spaced)
                if m and m.start() < earliest:
                    earliest = m.start()
                elif len(tk) >= 7 and tk in compact:
                    pos = compact.find(tk)
                    if pos < earliest:
                        earliest = pos
        if earliest < 10**9:
            team_hits.append((earliest, name))
    if team_hits:
        team_hits.sort(key=lambda x: x[0])
        return team_hits[0][1], "team"

    # Pass 1b: Explicit positive support phrases (excluding attacks/negations)
    support_hits = []
    for name, word_kws, _ in PARTICIPANTS:
        earliest = 10**9
        for kw in word_kws:
            kw_re = r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])"
            # e.g. "para valu", "arriba pouzi", "apoyo total para valu", "firme con edward", "fuerza bororo"
            pat = r"(?:(?:para|arriba|apoyo(?:\s+\w+){0,2}\s+(?:a|para)|firme\s+con|fuerza|dale|gana|vamos\s+(?:con|arriba))\s+)" + kw_re
            for m in re.finditer(pat, spaced):
                ctx_before = spaced[max(0, m.start() - 28):m.start()]
                if re.search(r"\b(?:no|nunca|ni|jamas)\b", ctx_before):
                    continue
                if m.start() < earliest:
                    earliest = m.start()
        if earliest < 10**9:
            support_hits.append((earliest, name))
    if support_hits:
        support_hits.sort(key=lambda x: x[0])
        return support_hits[0][1], "apoyo"

    # Pass 2: General mentions with negative-context filtering and anti-gossip multi-mention guard
    mentioned = {}
    negated = set()
    for name, word_kws, _ in PARTICIPANTS:
        positions = []
        for kw in word_kws:
            for m in re.finditer(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", spaced):
                positions.append((m.start(), m.end()))
        if not positions:
            continue
        is_neg_all = True
        for st, en in positions:
            before = spaced[max(0, st - 30):st]
            after = spaced[en:min(len(spaced), en + 30)]
            neg_hit = bool(
                re.search(r"\b(?:fuera|contra|saquen\s+a|eliminen\s+a|odian?\s+a|no\s+crean\s+(?:a|en)|no\s+apoyen\s+a|no\s+envien\s+(?:super\s*chats?\s+)?(?:a|para)|vamos\s+por|por)\s*$", before)
                or re.search(r"^\s*(?:es\s+fals[oa]|es\s+mal[oa]|es\s+hipocrita|me\s+cae\s+mal|no\s+sirve|no\s+merece|afuera|fuera|pa\s+fuera)\b", after)
            )
            if not neg_hit:
                is_neg_all = False
        if is_neg_all:
            negated.add(name)
        else:
            mentioned[name] = min(p[0] for p in positions)

    if len(mentioned) == 0:
        if negated:
            return "Sin asignar", "negativo"
        return "Sin asignar", "sin_nombre"
    if len(mentioned) >= 2:
        return "Sin asignar", "multi_mencion"
    only_name = next(iter(mentioned.keys()))
    return only_name, "mencion_unica"


def detect_alofoke_insult(message):
    if not message:
        return None
    low = strip_accents(message.lower())
    if not ALOFOKE_TARGET_RE.search(low):
        return None
    for lbl, rx in ALOFOKE_INSULT_RES:
        if rx.search(low):
            return lbl
    return None


def record_insult(source, author, message, term, timestamp=None):
    ts = timestamp or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    if source == "SuperChat":
        STATE["alofoke_insults_sc"] += 1
    else:
        STATE["alofoke_insults_chat"] += 1
    STATE["alofoke_insults_recent"].append({
        "timestamp": ts,
        "source": source,
        "author": author or "Anónimo",
        "term": term,
        "message": message,
    })
    if len(STATE["alofoke_insults_recent"]) > 60:
        STATE["alofoke_insults_recent"] = STATE["alofoke_insults_recent"][-60:]


def match_participant(message):
    name, _ = classify_participant(message)
    return name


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
                p_name, p_reason = classify_participant(item.get("message", ""))
                item["participant"] = p_name
                item["match_reason"] = p_reason
                STATE["seen_ids"].add(sid)
                STATE["superchats"].append(item)
                ins_term = detect_alofoke_insult(item.get("message", ""))
                if ins_term:
                    record_insult("SuperChat", item.get("author", ""), item.get("message", ""), ins_term, item.get("timestamp"))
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
    refresh_fx_rates(force=True)
    load_existing()
    while True:
        try:
            refresh_fx_rates(force=False)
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

                refresh_fx_rates(force=False)
                for act in actions:
                    item = act.get("addChatItemAction", {}).get("item", {})
                    # Check normal live chat messages for insults/criticism towards Alofoke
                    txt_r = item.get("liveChatTextMessageRenderer")
                    if txt_r:
                        cid = txt_r.get("id")
                        if cid:
                            with STATE_LOCK:
                                is_new_chat = cid not in STATE["seen_chat_ids"]
                                if is_new_chat:
                                    STATE["seen_chat_ids"].add(cid)
                                    if len(STATE["seen_chat_ids"]) > 15000:
                                        STATE["seen_chat_ids"].clear()
                            if is_new_chat:
                                c_msg = "".join(run.get("text", "") for run in txt_r.get("message", {}).get("runs", []))
                                ins_term = detect_alofoke_insult(c_msg)
                                if ins_term:
                                    c_author = txt_r.get("authorName", {}).get("simpleText", "Anónimo")
                                    with STATE_LOCK:
                                        record_insult("Chat", c_author, c_msg, ins_term)
                        continue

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
                    participant, match_reason = classify_participant(msg)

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
                        "match_reason": match_reason,
                        "message": msg,
                    }
                    with STATE_LOCK:
                        STATE["seen_ids"].add(sid)
                        STATE["superchats"].append(entry)
                        ins_term = detect_alofoke_insult(msg)
                        if ins_term:
                            record_insult("SuperChat", author, msg, ins_term, entry["timestamp"])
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
    with FX_LOCK:
        fx_source = FX_STATE["source"]
        fx_updated = FX_STATE["updated_at"]
        fx_rates_preview = {k: round(FX_STATE["rates"][k], 4) for k in ("EUR", "BRL", "GBP", "DOP", "MXN", "COP") if k in FX_STATE["rates"]}

    with STATE_LOCK:
        scs = list(STATE["superchats"])
        totals_by_currency = {}
        total_usd_equiv = 0.0
        unconverted = {}
        by_participant = {
            name: {"count": 0, "usd": 0.0, "other": {}, "donors": {}}
            for name in PARTICIPANT_NAMES
        }
        unassigned = {"count": 0, "usd": 0.0, "other": {}, "donors": {}}
        global_donors = {}
        enriched_recent = []

        for s in scs:
            p = s.get("participant", "Sin asignar")
            author = s.get("author") or "Anónimo"
            c = (s.get("currency") or "USD").upper()
            v = float(s.get("amount_val", 0.0))
            ts = s.get("timestamp", "")
            usd_eq, fx_rate = convert_to_usd(v, c)
            reason = s.get("match_reason", "")

            totals_by_currency[c] = round(totals_by_currency.get(c, 0.0) + v, 2)
            if usd_eq > 0 or c == "USD":
                total_usd_equiv = round(total_usd_equiv + usd_eq, 2)
            else:
                unconverted[c] = round(unconverted.get(c, 0.0) + v, 2)

            bucket = by_participant[p] if p in by_participant else unassigned
            bucket["count"] += 1
            if c == "USD":
                bucket["usd"] = round(bucket["usd"] + usd_eq, 2)
            else:
                bucket["usd"] = round(bucket["usd"] + usd_eq, 2)
                bucket["other"][c] = round(bucket["other"].get(c, 0.0) + v, 2)

            d = bucket["donors"].setdefault(author, {"count": 0, "usd": 0.0, "other": {}, "last_time": ts})
            d["count"] += 1
            d["last_time"] = ts
            d["usd"] = round(d["usd"] + usd_eq, 2)
            if c != "USD":
                d["other"][c] = round(d["other"].get(c, 0.0) + v, 2)

            gd = global_donors.setdefault(author, {"count": 0, "usd": 0.0, "other": {}, "last_time": ts, "by_p": {}})
            gd["count"] += 1
            gd["last_time"] = ts
            gd["usd"] = round(gd["usd"] + usd_eq, 2)
            gd["by_p"][p] = round(gd["by_p"].get(p, 0.0) + usd_eq, 2)
            if c != "USD":
                gd["other"][c] = round(gd["other"].get(c, 0.0) + v, 2)

            enriched_recent.append({
                **s,
                "usd_equiv": usd_eq,
                "fx_rate_to_usd": fx_rate,
                "match_reason": reason,
            })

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

        total_usd_all = round(total_usd_equiv, 2)
        ranked = []
        for name, info in by_participant.items():
            donors_list = format_donors(info["donors"], limit=10)
            share = round((info["usd"] / total_usd_all * 100.0), 1) if total_usd_all > 0 else 0.0
            ranked.append({
                "participant": name,
                "eliminated": name in ELIMINATED_NAMES,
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
            "total_usd_equiv": total_usd_all,
            "totals_by_currency": totals_by_currency,
            "unconverted_currencies": unconverted,
            "fx": {
                "source": fx_source,
                "updated_at": fx_updated,
                "rates_per_usd": fx_rates_preview,
            },
            "leaderboard": ranked,
            "unassigned": unassigned_summary,
            "global_top_donors": global_top,
            "alofoke_insults": {
                "total": STATE["alofoke_insults_chat"] + STATE["alofoke_insults_sc"],
                "chat": STATE["alofoke_insults_chat"],
                "superchat": STATE["alofoke_insults_sc"],
                "recent": list(reversed(STATE["alofoke_insults_recent"][-40:])),
            },
            "recent": list(reversed(enriched_recent[-100:])),
        }


def build_csv():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf)
    w.writerow(["timestamp", "video_id", "type", "author", "amount_text", "amount_val", "currency", "fx_rate_to_usd", "usd_equiv", "participant", "match_reason", "message"])
    for s in scs:
        c = (s.get("currency") or "USD").upper()
        v = float(s.get("amount_val", 0.0))
        usd_eq, fx_rate = convert_to_usd(v, c)
        w.writerow([
            s.get("timestamp", ""),
            s.get("video_id", ""),
            s.get("type", ""),
            s.get("author", ""),
            s.get("amount_text", ""),
            s.get("amount_val", 0),
            c,
            fx_rate,
            usd_eq,
            s.get("participant", ""),
            s.get("match_reason", ""),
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
    grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.85fr) minmax(0, 1fr) minmax(0, 1.05fr) minmax(0, 0.9fr);
    border-bottom: 1px solid var(--rule);
    background: var(--surface);
    width: 100%;
  }
  .sum-cell.sum-click { cursor: pointer; }
  .sum-cell.sum-click:hover { background: #191213; }
  .out-badge {
    font-family: var(--font-mono);
    font-size: 9px;
    font-weight: 500;
    color: var(--muted);
    border: 1px solid #35353c;
    padding: 1px 4px;
    margin-left: 6px;
    border-radius: 1px;
    vertical-align: middle;
    letter-spacing: 0.04em;
  }
  .p-item.elim .p-name { color: #b8b8c2; }
  .p-item.elim .fill { background: #3f3f46; }
  .status-pills { display: inline-flex; align-items: center; gap: 4px; }
  .s-pill {
    background: transparent;
    border: 1px solid var(--rule);
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 10px;
    padding: 3px 7px;
    border-radius: 1px;
    cursor: pointer;
  }
  .s-pill.on { background: #1a1a1f; border-color: #4b4b55; color: var(--ink); }
  .insult-view { display: none; flex: 1; flex-direction: column; min-width: 0; }
  .insult-view.active { display: flex; }
  .insult-stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    border-bottom: 1px solid var(--rule);
    background: var(--surface);
  }
  .insult-stat { padding: 16px 24px; border-right: 1px solid var(--rule); }
  .insult-stat:last-child { border-right: none; }
  .insult-item { padding: 13px 24px; border-bottom: 1px solid var(--rule-soft); display: flex; flex-direction: column; gap: 5px; }
  .insult-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-family: var(--font-mono); font-size: 11px; }
  .insult-term { border: 1px solid var(--accent); color: #fca5a5; padding: 1px 6px; font-size: 10px; }
  .insult-src { border: 1px solid #35353c; color: var(--ink-soft); padding: 1px 6px; font-size: 10px; }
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
    .sum-cell:nth-child(5) { grid-column: 1 / -1; border-right: none; border-bottom: none; display: flex; flex-direction: row; align-items: baseline; justify-content: space-between; gap: 8px; }
    .sum-cell:nth-child(5) .sum-val.sm { margin-top: 0; font-size: 24px; }
    .sum-val { font-size: 28px; }
    .sum-val.sm { font-size: 19px; margin-top: 3px; }
    .sum-label { font-size: 9.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .sum-sub { font-size: 9.5px; }

    .control-bar { padding: 0 10px 8px; flex-wrap: wrap; gap: 6px; width: 100%; }
    .tabs { width: 100%; height: 42px; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; }
    .tab { justify-content: center; padding: 0 2px; font-size: 10.5px; }
    .tab.mobile-only { display: inline-flex; }
    .tab .d-lbl { display: none; }
    .insult-stat { padding: 12px; }
    .insult-item { padding: 11px 12px; }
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
      <span class="sum-label">Total equivalente (USD)</span>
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
    <button class="sum-cell sum-click" type="button" onclick="setView('insults')" style="text-align:left;border-top:none;border-bottom:none;border-left:none;background:transparent">
      <span class="sum-label">Insultos a Alofoke</span>
      <div class="sum-val sm" id="insultTotal">0</div>
      <span class="sum-sub" id="insultSub">0 chat · 0 SC</span>
    </button>
  </section>

  <nav class="control-bar" aria-label="Vistas">
    <div class="tabs">
      <button class="tab active" type="button" data-view="ranking">Ranking</button>
      <button class="tab" type="button" data-view="donors"><span class="d-lbl">Top&nbsp;</span>Donadores</button>
      <button class="tab mobile-only" type="button" data-view="feed">En Vivo</button>
      <button class="tab" type="button" data-view="insults">Alofoke</button>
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
        <div class="status-pills" id="statusPills">
          <button class="s-pill on" type="button" data-status="all">Todos 26</button>
          <button class="s-pill" type="button" data-status="active">Activos 16</button>
          <button class="s-pill" type="button" data-status="out">OUT 10</button>
        </div>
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

  <!-- Dedicated Alofoke Insults / Criticism View -->
  <section class="insult-view" id="insultsView">
    <div class="insult-stats">
      <div class="insult-stat">
        <div class="sum-label">Total detectados</div>
        <div class="sum-val sm" id="insStatAll">0</div>
      </div>
      <div class="insult-stat">
        <div class="sum-label">Chat en vivo</div>
        <div class="sum-val sm" id="insStatChat">0</div>
      </div>
      <div class="insult-stat">
        <div class="sum-label">Super Chats</div>
        <div class="sum-val sm" id="insStatSc">0</div>
      </div>
    </div>
    <div class="sec-head">
      <strong>REGISTRO DE INSULTOS / CRÍTICAS A ALOFOKE</strong>
      <span>Detecta ataques a Alofoke, Foke, Santiago Matías o producción</span>
    </div>
    <div id="insultsList"></div>
  </section>

<script>
let currentView = "ranking";
let statusFilter = "all";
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
  const iv = document.getElementById("insultsView");
  mg.classList.add("hidden");
  dv.classList.add("hidden"); dv.classList.remove("active");
  iv.classList.remove("active");
  if (v === "donors") {
    dv.classList.remove("hidden");
    dv.classList.add("active");
  } else if (v === "insults") {
    iv.classList.add("active");
  } else {
    mg.classList.remove("hidden");
    mg.setAttribute("data-mobile-tab", v === "feed" ? "feed" : "ranking");
  }
}

document.querySelectorAll(".tab").forEach(b => b.addEventListener("click", () => setView(b.dataset.view)));
document.querySelectorAll(".s-pill").forEach(b => b.addEventListener("click", () => {
  statusFilter = b.dataset.status;
  document.querySelectorAll(".s-pill").forEach(x => x.classList.toggle("on", x.dataset.status === statusFilter));
  if (lastData) render(lastData);
}));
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

  const totalUsd = Number(d.total_usd_equiv != null ? d.total_usd_equiv : ((d.totals_by_currency && d.totals_by_currency.USD) || 0));
  const otherTot = Object.entries(d.totals_by_currency || {}).filter(([k]) => k !== "USD");
  const fxSrc = d.fx && d.fx.source ? d.fx.source : "fx";
  document.getElementById("totalUsd").textContent = money(totalUsd);
  document.getElementById("otherCurr").textContent = otherTot.length
    ? "Incl. " + otherTot.map(([k,v]) => `${k} ${v}`).join(" · ") + ` (FX: ${fxSrc})`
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

  const ins = d.alofoke_insults || { total: 0, chat: 0, superchat: 0, recent: [] };
  document.getElementById("insultTotal").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insultSub").textContent = `${ins.chat || 0} chat · ${ins.superchat || 0} SC`;
  document.getElementById("insStatAll").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insStatChat").textContent = Number(ins.chat || 0).toLocaleString("en-US");
  document.getElementById("insStatSc").textContent = Number(ins.superchat || 0).toLocaleString("en-US");

  const insList = (ins.recent || []).filter(it => {
    if (!q) return true;
    return (it.author || "").toLowerCase().includes(q)
      || (it.term || "").toLowerCase().includes(q)
      || (it.message || "").toLowerCase().includes(q);
  });
  document.getElementById("insultsList").innerHTML = insList.length
    ? insList.map(it => `
        <div class="insult-item">
          <div class="insult-top">
            <span style="display:inline-flex;align-items:center;gap:6px">
              <span class="insult-src">${esc(it.source)}</span>
              <span class="insult-term">${esc(it.term)}</span>
              <span style="color:var(--ink)">${esc(it.author)}</span>
            </span>
            <span class="feed-time">${fmtTime(it.timestamp)}</span>
          </div>
          <p class="feed-msg">${esc(it.message)}</p>
        </div>`).join("")
    : `<div class="empty">Aún no se han detectado insultos o críticas dirigidas a Alofoke / producción.</div>`;

  const maxUsd = Math.max(lead ? lead.usd : 0, 1);

  const filteredLb = lb.filter(x => {
    if (statusFilter === "active" && x.eliminated) return false;
    if (statusFilter === "out" && !x.eliminated) return false;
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
    const outTag = x.eliminated ? `<span class="out-badge">OUT</span>` : "";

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
      <div class="p-item ${isLeader ? "leader" : (isTop3 ? "top3" : "")} ${x.eliminated ? "elim" : ""} ${isOpen ? "open" : ""}">
        <button class="p-row" type="button" onclick="toggleRow('${esc(x.participant)}')" aria-expanded="${isOpen}">
          <span class="pos">${String(realIdx+1).padStart(2,"0")}</span>
          <span class="name-col">
            <span class="p-name">${esc(x.participant)}${outTag}<span class="chev">${isOpen ? "▾" : "▸"}</span></span>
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
  const reasonLabels = { team: "#team", apoyo: "apoyo", mencion_unica: "mención", multi_mencion: "múltiple", negativo: "negativo", vacio: "sin texto", sin_nombre: "general" };
  document.getElementById("feedList").innerHTML = recent.length
    ? recent.map(s => {
        const usdEq = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
        const isFx = (s.currency || "USD").toUpperCase() !== "USD" && usdEq > 0;
        const isBig = usdEq >= 25;
        const isLeadTag = lead && s.participant === lead.participant;
        const rTxt = reasonLabels[s.match_reason] || "";
        return `
          <div class="feed-item ${isBig ? "big" : ""}">
            <div class="feed-top">
              <span class="feed-amt">${esc(s.amount_text)}${isFx ? ` <span style="font-family:var(--font-mono);font-size:11px;font-weight:500;color:var(--muted)">≈ ${money(usdEq)} USD</span>` : ""}</span>
              <span class="feed-time" title="${esc(s.timestamp)}">${fmtTime(s.timestamp)}</span>
            </div>
            <div class="feed-mid">
              <span class="feed-author">${esc(s.author)}</span>
              <span style="display:inline-flex;align-items:center;gap:6px;flex-shrink:0">
                ${rTxt ? `<span style="font-family:var(--font-mono);font-size:9.5px;color:var(--muted)">${esc(rTxt)}</span>` : ""}
                <span class="feed-target ${isLeadTag ? "lead" : ""}">${esc(s.participant)}</span>
              </span>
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
