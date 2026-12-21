import collections
import csv
import datetime
import difflib
import http.server
import io
import json
import os
import re
import socketserver
import threading
import time
import unicodedata
import urllib.parse
import urllib.request

CHANNEL_LIVE_URL = os.environ.get("YT_LIVE_URL", "https://www.youtube.com/@Alofokeradioshow/live")
CHANNEL_ID = os.environ.get("YT_CHANNEL_ID", "UCvDvBAOuJIHKWK59duvM0JQ")
FALLBACK_VIDEO_ID = os.environ.get("YT_VIDEO_ID", "Dxi1CRQMQZo")
OFFICIAL_TABLAS_URL = os.environ.get("OFFICIAL_TABLAS_URL", "https://miraquienva.com/tablas/")
PORT = int(os.environ.get("PORT", "8080"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
LOG_FILE = os.path.join(DATA_DIR, "superchats.jsonl")
SEED_FILE = os.path.join(BASE_DIR, "seed_superchats.jsonl")

# Optional external integrations via env vars (no secrets in repo)
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
ALERT_MIN_USD = float(os.environ.get("ALERT_MIN_USD", "50"))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+999",
}

PARTICIPANTS = [
    (
        "Edward Cruz",
        ["edward", "eduard", "edwar", "eduar", "eduwar", "edwards", "eduards", "edwardcruz", "eduardcruz", "edwardmusic", "chucky33", "chucky", "chuki", "chuky", "team sal", "team salt"],
        ["teamedward", "teameduard", "teamedwar", "teameduar", "teameduwar", "teamedwards", "teamchucky", "teamchuki", "teamedwardmusic", "edwardcruz", "edwardmusic", "teamsal", "teamsalt"],
    ),
    (
        "Pouzi",
        ["pouzi", "pouzii", "pousi", "pousii", "pouzy", "pou", "pouziiuwu"],
        ["teampou", "teampouzi", "teampouzii", "teampousi", "teampouziiuwu", "pouzii", "pouzi"],
    ),
    (
        "Bororo",
        ["bororo", "bororos", "eltalbororo"],
        ["teambororo", "teameltalbororo", "veloahibororo"],
    ),
    (
        "Valu Valcarcel",
        ["valu", "vanessa", "valcarcel", "valucita", "valucarcel", "vanessavalcarcel", "valuvalcarcel", "leopardo", "leopardos"],
        ["teamleopardo", "teamleopardos", "teamvalu", "teamvanessa", "teamvalcarcel", "valuvalcarcel"],
    ),
    (
        "Placi",
        ["placi", "plasi", "placy", "placioficial"],
        ["teamplaci", "teamplasi", "teamplacy", "teamplacioficial", "placioficial"],
    ),
    (
        "Davis Flow",
        ["davis", "davids", "daivis", "deivis", "dayvis", "dabis", "davisflow", "davidsflow", "daivisflow", "deivisflow", "dayvisflow", "dabisflow", "davidflow", "david flow", "eldavisflow", "leones"],
        ["teamdavisflow", "teamdavidsflow", "teamdaivisflow", "teamdeivisflow", "teamdayvisflow", "teamdavidflow", "teamdavis", "teamdavids", "teamdaivis", "teamdeivis", "teamdayvis", "teamleon", "teamleones", "davisflow", "davidsflow", "daivisflow", "deivisflow", "eldavisflow"],
    ),
    (
        "Kerry Kambell",
        ["kerry", "keri", "kambell", "kampbell", "campbell", "kerrykambell", "kerrycampbell"],
        ["teamkerry", "teamkambell", "kerrykambell"],
    ),
    (
        "Hector Poncelas",
        ["hector", "poncelas", "poncela", "hponcelas", "hectorponcelas"],
        ["teamponcelas", "teamhector", "hectorponcelas", "hponcelas"],
    ),
    (
        "Alondra Carvajal",
        ["alondra", "londy", "londi", "carvajal", "alondracarvajal"],
        ["teamlondy", "teamlondi", "teamalondra", "alondracarvajal"],
    ),
    (
        "Andrea Valdiri",
        ["valdiri", "valdiris", "valdi", "andrea", "andreavaldiri", "lavaldiri"],
        ["teamvaldiri", "teamvaldiris", "teamvaldi", "teamandrea", "andreavaldiri"],
    ),
    (
        "Nesi PR",
        ["nesi", "nesipr", "nessy", "nessi"],
        ["teamnesi", "teamnesipr", "nesipr"],
    ),
    (
        "Genesis Escorihuela",
        ["genesis", "gennesis", "gennesise", "escorihuela", "genesisescorihuela"],
        ["teamgennesise", "teamgennesis", "teamgenesis", "teamescorihuela", "genesisescorihuela"],
    ),
    (
        "Serpiente Venenosa",
        ["serpiente", "venenosa", "serpientevenenosa"],
        ["teamserpiente", "teamvenenosa", "serpientevenenosa"],
    ),
    (
        "Masha",
        ["masha", "lamasha"],
        ["teammasha", "teamlamasha", "lamasha"],
    ),
    (
        "Manuel Conet",
        ["manuel", "conet", "conett", "manuelconet"],
        ["teamconet", "teammanuel", "manuelconet"],
    ),
    (
        "Carlos Montesquieu",
        ["montesquieu", "montesquie", "montesquiu", "carlos", "saltamontes", "saltamonte", "elsaltamontes"],
        ["teamsaltamontes", "teamsaltamonte", "teammontesquieu", "teamcarlos", "carlosmontesquieu", "elsaltamontes"],
    ),
    # Eliminated / outside (10)
    (
        "Supremo",
        ["supremo", "suprem", "pinguinos", "pinguino", "principedehonduras"],
        ["teamsupremo", "teampinguinos", "teampinguino", "lospinguinos"],
    ),
    (
        "Elsa Oseguera",
        ["elsa", "oseguera", "osegera", "elsaoseguera"],
        ["teamelsa", "teamoseguera", "teamelsaoseguera", "elsaoseguera"],
    ),
    (
        "Rony Alca",
        ["rony", "ronny", "ronie", "alca", "ronyalca", "ronnyalca"],
        ["teamrony", "teamronny", "teamalca", "teamronyalca", "teamronnyalca"],
    ),
    (
        "Salma Flores",
        ["salma", "salmaflores"],
        ["teamsalma", "teamsalmaflores", "salmaflores"],
    ),
    (
        "Monchy Cadena",
        ["monchy", "monchi", "monchis", "cadena", "monchycadena"],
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
        ["teamkimberlyn", "teamkimberly", "teamkimberli", "teamnavarro", "teamkim"],
    ),
    (
        "Las Ocurrencias de Victor",
        ["ocurrenciasdevictor", "baujour", "victorbaujour", "victor"],
        ["teamvictor", "teambaujour", "teamvictorbaujour", "lasocurrenciasdevictor", "teamnariz"],
    ),
    (
        "Las Mellas 3030",
        ["mellas", "lasmellas", "mellas3030", "3030"],
        ["teammellas", "teamlasmellas", "teammellas3030", "lasmellas3030"],
    ),
]

# Unambiguous team emojis verified from live Super Chats
PARTICIPANT_EMOJIS = [
    ("Edward Cruz", ("🧂", ":salt:")),
]

# Long-word fuzzy dictionary (length >= 7 only to prevent short-word false positives)
FUZZY_TARGETS = []
for _pname, _wkws, _ in PARTICIPANTS:
    for _kw in _wkws:
        if " " not in _kw and len(_kw) >= 7:
            FUZZY_TARGETS.append((_kw, _pname))

ELIMINATED_NAMES = {
    "Supremo", "Elsa Oseguera", "Rony Alca", "Salma Flores", "Monchy Cadena",
    "Ely La Bella", "Luis Vergel", "Kimberlyn Navarro", "Las Ocurrencias de Victor", "Las Mellas 3030",
}

PARTICIPANT_NAMES = [p[0] for p in PARTICIPANTS]

ALOFOKE_TARGET_RE = re.compile(
    r"(?<![a-z0-9])(?:alofoke|alofoque|foke|foque|santiago(?:\s+matias)?|matias|el\s+jefe|la\s+produccion|produccion)(?![a-z0-9])"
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
    ("farsa/circo/tongo", r"\b(?:farsa|tongo|arreglad[oa]|amanad[oa])\b"),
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
        "USD": 1.0, "EUR": 0.936, "BRL": 5.68, "GBP": 0.782,
        "DOP": 61.46, "MXN": 20.10, "COP": 3459.0,
        "CAD": 1.43, "ARS": 1623.0, "CLP": 990.0, "PEN": 3.73,
        "AED": 3.6725, "SAR": 3.75, "QAR": 3.64, "CHF": 0.88,
        "GTQ": 7.67, "HNL": 26.92, "CRC": 442.94, "PYG": 6256.40,
        "UYU": 41.79, "BOB": 6.91, "NIO": 36.8, "PAB": 1.0,
        "AUD": 1.56, "NZD": 1.72, "JPY": 155.0, "KRW": 1440.0,
        "HKD": 7.78, "SGD": 1.35, "TWD": 32.5, "TRY": 35.0,
        "PLN": 4.05, "SEK": 10.9, "NOK": 11.2, "DKK": 6.98,
        "ILS": 3.65, "INR": 84.8, "PHP": 58.5, "ZAR": 18.2,
    },
    "source": "static-fallback",
    "updated_at": None,
    "last_fetch_ts": 0.0,
}

SUBS_LOCK = threading.Lock()
SUBS_STATE = {
    "channel_id": CHANNEL_ID,
    "count": None,
    "api_count": None,
    "start_count": None,
    "delta": 0,
    "views": None,
    "videos": None,
    "source": None,
    "is_estimate": True,
    "updated_at": None,
    "error": None,
    "history": [],  # list of {"t": epoch, "count": int}
}


class BoundedSeenSet:
    """Memory-bounded FIFO deduplication set (never clears all items at once)."""
    def __init__(self, maxlen=30000):
        self._set = set()
        self._dq = collections.deque()
        self._maxlen = maxlen

    def __contains__(self, key):
        return key in self._set

    def add(self, key):
        if key in self._set:
            return
        self._set.add(key)
        self._dq.append(key)
        while len(self._dq) > self._maxlen:
            old = self._dq.popleft()
            self._set.discard(old)

OFFICIAL_LOCK = threading.Lock()
OFFICIAL_STATE = {
    "cut_title": None,
    "cut_id": None,
    "fetched_at": None,
    "last_fetch_ts": 0.0,
    "error": None,
    "points": {},   # participant -> {"pts": int, "delta": int|None, "rank": int}
    "total_pts": 0,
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
    "stream_history": [],
    "superchats": [],
    "seen_ids": set(),
    "seen_chat_ids": BoundedSeenSet(30000),
    "seen_member_ids": BoundedSeenSet(10000),
    "seen_gift_ids": BoundedSeenSet(15000),
    "chat_mode": "—",
    "ticker_superchats": 0,
    "gifts_total": 0,
    "gifts_by_type": {},
    "gifts_recent": [],
    "alofoke_insults_chat": 0,
    "alofoke_insults_sc": 0,
    "alofoke_insults_recent": [],
    "chat_mentions": {name: {"total": 0, "support": 0, "negative": 0} for name in PARTICIPANT_NAMES},
    "total_chat_mentions": 0,
    "memberships_total": 0,
    "gifted_memberships_total": 0,
    "memberships_recent": [],
    "spikes": [],
    "last_spike_key": {},
    "last_leader": None,
    "supabase_loaded": False,
    "supabase_last_error": None,
    "alerts_sent": 0,
}


def strip_accents(text):
    if not text:
        return ""
    norm = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")


def http_get(url, extra_headers=None):
    hdrs = dict(HEADERS)
    if extra_headers:
        hdrs.update(extra_headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def http_post_json(url, payload, extra_headers=None):
    hdrs = dict(HEADERS)
    hdrs["Content-Type"] = "application/json"
    if extra_headers:
        hdrs.update(extra_headers)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}


def parse_amount(amount_str):
    if not amount_str:
        return 0.0, "UNK"
    s = amount_str.replace("\xa0", " ").replace("\u202f", " ").strip()
    up = s.upper()
    if "DOP" in up or re.search(r"(?<![A-Z])RD\$", up):
        currency = "DOP"
    elif "MXN" in up or re.search(r"(?<![A-Z])MX\$", up):
        currency = "MXN"
    elif "CAD" in up or re.search(r"(?<![A-Z])CA\$", up):
        currency = "CAD"
    elif "AUD" in up or re.search(r"(?<![A-Z])AU?\$", up):
        currency = "AUD"
    elif "NZD" in up or re.search(r"(?<![A-Z])NZ\$", up):
        currency = "NZD"
    elif "HKD" in up or re.search(r"(?<![A-Z])HK\$", up):
        currency = "HKD"
    elif "TWD" in up or re.search(r"(?<![A-Z])NT\$", up):
        currency = "TWD"
    elif "SGD" in up or re.search(r"(?<![A-Z])SG?\$", up):
        currency = "SGD"
    elif "COP" in up or re.search(r"(?<![A-Z])COL?\$", up):
        currency = "COP"
    elif "ARS" in up or re.search(r"(?<![A-Z])AR\$", up):
        currency = "ARS"
    elif "CLP" in up or re.search(r"(?<![A-Z])CL\$", up):
        currency = "CLP"
    elif "BRL" in up or re.search(r"(?<![A-Z])R\$", up):
        currency = "BRL"
    elif "UYU" in up or "$U" in up or re.search(r"(?<![A-Z])U\$", up):
        currency = "UYU"
    elif "NIO" in up or re.search(r"(?<![A-Z])C\$", up):
        currency = "NIO"
    elif "S/" in up or "PEN" in up:
        currency = "PEN"
    elif "B/." in up or "PAB" in up:
        currency = "PAB"
    elif "BS." in up or "BOB" in up:
        currency = "BOB"
    elif "CRC" in up or "₡" in s:
        currency = "CRC"
    elif "PYG" in up or "₲" in s:
        currency = "PYG"
    elif "GTQ" in up or re.match(r"^Q[\s.]*\d", up):
        currency = "GTQ"
    elif "HNL" in up or re.match(r"^L[\s.]*\d", up):
        currency = "HNL"
    elif "EUR" in up or "€" in s:
        currency = "EUR"
    elif "GBP" in up or "£" in s:
        currency = "GBP"
    elif "CNY" in up or "CN¥" in up or "CN￥" in up:
        currency = "CNY"
    elif "JPY" in up or "¥" in s or "￥" in s:
        currency = "JPY"
    elif "KRW" in up or "₩" in s:
        currency = "KRW"
    elif "INR" in up or "₹" in s:
        currency = "INR"
    elif "PHP" in up or "₱" in s:
        currency = "PHP"
    elif "ILS" in up or "₪" in s:
        currency = "ILS"
    elif "TRY" in up or "₺" in s:
        currency = "TRY"
    elif "VND" in up or "₫" in s:
        currency = "VND"
    elif "USD" in up or re.search(r"(?<![A-Z])US\$", up) or "$" in s:
        currency = "USD"
    else:
        m = re.match(r"([A-Z]{3})(?:[\s\d]|$)", up)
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
        if len(parts) == 2 and len(parts[-1]) in (1, 2):
            num_str = num_str.replace(",", ".")
        elif len(parts) == 2 and len(parts[-1]) == 3 and currency in ("KWD", "BHD", "OMR", "JOD", "TND"):
            num_str = num_str.replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
    elif "." in num_str:
        parts = num_str.split(".")
        if len(parts) > 2:
            num_str = num_str.replace(".", "")
        elif len(parts) == 2 and len(parts[-1]) == 3 and currency not in ("KWD", "BHD", "OMR", "JOD", "TND"):
            num_str = num_str.replace(".", "")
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
            data = json.loads(http_get(url))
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
        FX_STATE["last_fetch_ts"] = now - 3300


def convert_to_usd(amount_val, currency):
    if amount_val is None:
        return 0.0, 0.0
    curr = (currency or "USD").upper()
    if curr == "USD":
        return round(float(amount_val), 2), 1.0
    with FX_LOCK:
        rate_per_usd = FX_STATE["rates"].get(curr)
    if rate_per_usd and rate_per_usd > 0:
        return round(float(amount_val) / float(rate_per_usd), 2), round(1.0 / float(rate_per_usd), 6)
    return 0.0, 0.0


def _map_official_name(raw):
    clean = strip_accents(raw.lower()).strip()
    mapping = {
        "edward cruz": "Edward Cruz",
        "pouzi": "Pouzi", "pouzii": "Pouzi",
        "bororo": "Bororo",
        "valu valcarcel": "Valu Valcarcel", "vanessa valcarcel": "Valu Valcarcel",
        "placi oficial": "Placi", "placi": "Placi",
        "davis flow": "Davis Flow",
        "kerry kambell": "Kerry Kambell",
        "hector poncelas": "Hector Poncelas",
        "alondra carvajal": "Alondra Carvajal",
        "andrea valdiri": "Andrea Valdiri", "andrea valdiris": "Andrea Valdiri",
        "nesi pr": "Nesi PR", "nesi": "Nesi PR",
        "genesis escorihuela": "Genesis Escorihuela",
        "serpiente venenosa": "Serpiente Venenosa",
        "masha": "Masha", "la masha": "Masha",
        "manuel conet": "Manuel Conet",
        "carlos montesquieu": "Carlos Montesquieu",
        "supremo": "Supremo",
        "elsa oseguera": "Elsa Oseguera",
        "rony alca": "Rony Alca",
        "salma flores": "Salma Flores",
        "monchy cadena": "Monchy Cadena",
        "ely la bella": "Ely La Bella",
        "luis vergel": "Luis Vergel",
        "kimberlyn navarro": "Kimberlyn Navarro",
        "victor baujour": "Las Ocurrencias de Victor",
        "las ocurrencias de victor": "Las Ocurrencias de Victor",
        "las mellas": "Las Mellas 3030", "las mellas 3030": "Las Mellas 3030",
    }
    return mapping.get(clean)


def refresh_official_cut(force=False):
    now = time.time()
    with OFFICIAL_LOCK:
        if not force and (now - OFFICIAL_STATE["last_fetch_ts"]) < 1800 and OFFICIAL_STATE["cut_id"]:
            return
    try:
        html = http_get(OFFICIAL_TABLAS_URL)
        panels = re.findall(r'<article class="tb-panel" id="([^"]+)"[^>]*>(.*?)</article>', html, re.S)
        if not panels:
            raise ValueError("No se encontraron cortes en miraquienva.com/tablas/")
        cut_id, body = panels[-1]
        t_m = re.search(r'<h2><span data-nosnippet>(.*?)</span></h2>', body)
        cut_title = t_m.group(1).strip() if t_m else cut_id
        rows = re.findall(r'<tr class="pt-row"[^>]*>(.*?)</tr>', body, re.S)
        pts_map = {}
        total_pts = 0
        for rb in rows:
            rank_m = re.search(r'<span class="pt-rank">([^<]+)</span>', rb)
            name_m = re.search(r'<span class="pt-name">([^<]+)</span>', rb)
            total_m = re.search(r'<span class="pt-total">(.*?)</span>\s*</td>', rb, re.S)
            delta_m = re.search(r'<span class="pt-delta">([^<]+)</span>', rb)
            if not name_m or not total_m:
                continue
            raw_name = re.sub(r"&[a-z#0-9]+;", "", name_m.group(1)).strip()
            mapped = _map_official_name(raw_name) or _map_official_name(
                name_m.group(1).replace("&aacute;", "a").replace("&eacute;", "e").replace("&iacute;", "i").replace("&oacute;", "o").replace("&uacute;", "u").replace("&quot;", "")
            )
            if not mapped:
                continue
            clean_tot = re.sub(r'<span class="tb-trend.*?</span>', "", total_m.group(1), flags=re.S)
            clean_tot = re.sub(r'<span class="pt-delta">.*?</span>', "", clean_tot, flags=re.S)
            clean_tot = re.sub(r"<[^>]+>", "", clean_tot).strip()
            digits = re.sub(r"[^\d]", "", clean_tot)
            pts = int(digits) if digits else 0
            delta = None
            if delta_m:
                dd = re.sub(r"[^\d\-]", "", delta_m.group(1))
                if dd:
                    delta = int(dd)
            rank_num = int(re.sub(r"[^\d]", "", rank_m.group(1))) if rank_m and re.search(r"\d", rank_m.group(1)) else 0
            pts_map[mapped] = {"pts": pts, "delta": delta, "rank": rank_num}
            total_pts += pts
        with OFFICIAL_LOCK:
            OFFICIAL_STATE["cut_title"] = cut_title
            OFFICIAL_STATE["cut_id"] = cut_id
            OFFICIAL_STATE["fetched_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            OFFICIAL_STATE["last_fetch_ts"] = now
            OFFICIAL_STATE["error"] = None
            OFFICIAL_STATE["points"] = pts_map
            OFFICIAL_STATE["total_pts"] = total_pts
    except Exception as exc:
        with OFFICIAL_LOCK:
            OFFICIAL_STATE["error"] = str(exc)
            OFFICIAL_STATE["last_fetch_ts"] = now - 1500


def classify_participant(message):
    if not message:
        return "Sin asignar", "vacio"

    has_alnum = bool(re.search(r"[a-zA-Z0-9]", message))
    low = strip_accents(message.lower())
    spaced = re.sub(r"[^a-z0-9]+", " ", low)
    # Extract exact hashtags (boundary-safe, prevents #teamsal stealing #teamsalma / #teamsaltamontes)
    hashtags = {re.sub(r"[^a-z0-9]", "", h) for h in re.findall(r"#([a-z0-9_]+)", low)}

    if has_alnum:
        # Pass 1a: Explicit #Team<name> or "team <name>" (strict token boundaries)
        team_hits = []
        for name, word_kws, tag_kws in PARTICIPANTS:
            earliest = 10**9
            for kw in word_kws:
                kw_core = kw[4:].strip() if kw.startswith("team ") else kw
                if not kw_core:
                    continue
                m = re.search(r"(?<![a-z0-9])team\s*" + re.escape(kw_core) + r"(?![a-z0-9])", spaced)
                if m and m.start() < earliest:
                    earliest = m.start()
            for tk in tag_kws:
                if tk in hashtags:
                    pos = low.find(tk[:6])
                    earliest = min(earliest, pos if pos >= 0 else 0)
                if tk.startswith("team"):
                    rest = tk[4:]
                    if rest:
                        m = re.search(r"(?<![a-z0-9])team\s*" + re.escape(rest) + r"(?![a-z0-9])", spaced)
                        if m and m.start() < earliest:
                            earliest = m.start()
            if earliest < 10**9:
                team_hits.append((earliest, name))
        if team_hits:
            team_hits.sort(key=lambda x: x[0])
            return team_hits[0][1], "team"

        # Pass 1b: Positive support phrases (with tightened local negation guard)
        support_hits = []
        for name, word_kws, _ in PARTICIPANTS:
            earliest = 10**9
            for kw in word_kws:
                if kw.startswith("team "):
                    continue
                kw_re = r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])"
                pat = (
                    r"(?:(?:para|arriba|apoyo(?:\s+\w+){0,2}\s+(?:a|para)|te\s+apoyo|firme\s+con|"
                    r"fuerza|dale|gana|viva|aguante|contigo|estamos\s+contigo|te\s+amamos|te\s+queremos|"
                    r"voto\s+(?:por|para)|todo\s+por|salud(?:os|a)\s+(?:a|para)|bendiciones\s+(?:a|para)|"
                    r"vamos\s+(?:con|arriba)|mi\s+gallo(?:\s+es)?)\s+)"
                    + kw_re
                )
                for m in re.finditer(pat, spaced):
                    ctx_before = spaced[max(0, m.start() - 18):m.start()]
                    if re.search(r"\b(?:no|nunca|ni|jamas)\s*(?:hay|es|le|la|lo|les)?\s*$", ctx_before):
                        continue
                    if re.search(r"\bno\s+(?:apoy|vot|envi|crean|le\s+den)", ctx_before):
                        continue
                    if m.start() < earliest:
                        earliest = m.start()
            if earliest < 10**9:
                support_hits.append((earliest, name))
        if support_hits:
            support_hits.sort(key=lambda x: x[0])
            return support_hits[0][1], "apoyo"

        # Pass 2: General mentions with negative-context filtering and multi-mention guard
        mentioned = {}
        negated = set()
        for name, word_kws, _ in PARTICIPANTS:
            positions = []
            for kw in word_kws:
                if kw.startswith("team "):
                    continue
                for m in re.finditer(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", spaced):
                    positions.append((m.start(), m.end()))
            if not positions:
                continue
            is_neg_all = True
            for st, en in positions:
                before = spaced[max(0, st - 32):st]
                after = spaced[en:min(len(spaced), en + 32)]
                neg_hit = bool(
                    re.search(r"\b(?:fuera|contra|saquen\s+a|eliminen\s+a|odian?\s+a|no\s+crean\s+(?:a|en)|no\s+apoyen\s+a|no\s+voten\s+(?:por|a)|no\s+envien\s+(?:super\s*chats?\s+)?(?:a|para)|vamos\s+por|alejate\s+de|lejos\s+de)\s*$", before)
                    or re.search(r"^\s*(?:es\s+fals[oa]|es\s+mal[oa]|es\s+hipocrita|me\s+cae\s+mal|no\s+sirve|no\s+merece|afuera|fuera|pa\s+fuera)\b", after)
                )
                if not neg_hit:
                    is_neg_all = False
            if is_neg_all:
                negated.add(name)
            else:
                mentioned[name] = min(p[0] for p in positions)

        if len(mentioned) == 1:
            return next(iter(mentioned.keys())), "mencion_unica"
        if len(mentioned) >= 2:
            return "Sin asignar", "multi_mencion"
        if negated:
            return "Sin asignar", "negativo"

    # Pass 2b: Verified unambiguous team emojis (e.g. 🧂 / :salt: -> Edward Cruz / Team Sal)
    emoji_hits = set()
    low_raw = message.lower()
    for name, tokens in PARTICIPANT_EMOJIS:
        if any(tok in low_raw for tok in tokens):
            emoji_hits.add(name)
    if len(emoji_hits) == 1:
        return next(iter(emoji_hits)), "emoji"

    if not has_alnum:
        return "Sin asignar", "vacio"

    # Pass 3: Safe fuzzy matching on long tokens (len >= 7, high similarity >= 0.84)
    tokens = [t for t in spaced.split() if len(t) >= 7]
    fuzzy_hits = {}
    for tok in tokens:
        best_p, best_r = None, 0.0
        for kw, pname in FUZZY_TARGETS:
            if abs(len(tok) - len(kw)) > 2:
                continue
            r = difflib.SequenceMatcher(None, tok, kw).ratio()
            if r >= 0.84 and r > best_r:
                best_p, best_r = pname, r
        if best_p:
            fuzzy_hits[best_p] = max(fuzzy_hits.get(best_p, 0.0), best_r)
    if len(fuzzy_hits) == 1:
        return next(iter(fuzzy_hits.keys())), "aproximado"
    if len(fuzzy_hits) >= 2:
        return "Sin asignar", "multi_mencion"

    return "Sin asignar", "sin_nombre"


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
        "timestamp": ts, "source": source, "author": author or "Anónimo", "term": term, "message": message,
    })
    if len(STATE["alofoke_insults_recent"]) > 60:
        STATE["alofoke_insults_recent"] = STATE["alofoke_insults_recent"][-60:]


def send_alert_async(text):
    if not (DISCORD_WEBHOOK_URL or (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)):
        return
    def _send():
        try:
            if DISCORD_WEBHOOK_URL:
                http_post_json(DISCORD_WEBHOOK_URL, {"content": text[:1900]})
            if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                http_post_json(url, {"chat_id": TELEGRAM_CHAT_ID, "text": text[:3900]})
            with STATE_LOCK:
                STATE["alerts_sent"] += 1
        except Exception:
            pass
    threading.Thread(target=_send, daemon=True).start()


def supabase_load():
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    try:
        hdrs = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}
        offset = 0
        page_size = 1000
        while offset < 50000:
            url = f"{SUPABASE_URL}/rest/v1/superchats?select=*&order=timestamp.asc&limit={page_size}&offset={offset}"
            rows = json.loads(http_get(url, extra_headers=hdrs))
            if not isinstance(rows, list) or not rows:
                break
            with STATE_LOCK:
                for item in rows:
                    _ingest_item(item)
            if len(rows) < page_size:
                break
            offset += page_size
        with STATE_LOCK:
            STATE["supabase_loaded"] = True
            STATE["supabase_last_error"] = None
    except Exception as exc:
        with STATE_LOCK:
            STATE["supabase_last_error"] = str(exc)


def supabase_save_async(item):
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    def _save():
        try:
            url = f"{SUPABASE_URL}/rest/v1/superchats"
            hdrs = {
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {SUPABASE_KEY}",
                "Prefer": "resolution=ignore-duplicates,return=minimal",
            }
            payload = {k: item.get(k) for k in ("id", "timestamp", "video_id", "type", "author", "amount_text", "amount_val", "currency", "participant", "match_reason", "message")}
            http_post_json(url, payload, extra_headers=hdrs)
        except Exception as exc:
            with STATE_LOCK:
                STATE["supabase_last_error"] = str(exc)
    threading.Thread(target=_save, daemon=True).start()


def _parse_ts(ts_str):
    try:
        return datetime.datetime.strptime(ts_str.replace(" UTC", ""), "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp()
    except Exception:
        return time.time()


def _ingest_item(item):
    sid = item.get("id")
    if not sid or sid in STATE["seen_ids"]:
        return False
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
    return True


def _load_jsonl(path):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                _ingest_item(json.loads(line))
            except json.JSONDecodeError:
                pass


def load_existing():
    os.makedirs(DATA_DIR, exist_ok=True)
    with STATE_LOCK:
        _load_jsonl(SEED_FILE)
        _load_jsonl(LOG_FILE)
    supabase_load()
    # Record initial leader without firing historical alerts
    st = build_stats()
    if st["leaderboard"] and st["leaderboard"][0]["usd"] > 0:
        with STATE_LOCK:
            STATE["last_leader"] = st["leaderboard"][0]["participant"]


def append_superchat(item):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
    supabase_save_async(item)


def check_live_alerts_and_spikes(entry, usd_eq):
    now_ts = _parse_ts(entry["timestamp"])
    p = entry["participant"]
    author = entry["author"]

    # Large Super Chat alert
    if usd_eq >= ALERT_MIN_USD:
        send_alert_async(
            f"[SC GRANDE] {entry['amount_text']} (≈${usd_eq:.2f} USD)\n"
            f"De: {author} -> {p}\n"
            f"Msg: {entry['message'][:220]}"
        )

    # 5-minute rolling spike detection for this participant
    with STATE_LOCK:
        cutoff = now_ts - 300
        recent_p = [
            s for s in STATE["superchats"]
            if s.get("participant") == p and _parse_ts(s.get("timestamp", "")) >= cutoff
        ]
        sum_usd = 0.0
        by_auth = {}
        for s in recent_p:
            eq, _ = convert_to_usd(s.get("amount_val", 0), s.get("currency", "USD"))
            sum_usd += eq
            by_auth[s.get("author", "Anónimo")] = by_auth.get(s.get("author", "Anónimo"), 0) + 1
        max_same_auth = max(by_auth.values()) if by_auth else 0
        trigger = None
        if p != "Sin asignar" and sum_usd >= 50 and len(recent_p) >= 2:
            trigger = f"${sum_usd:.2f} en 5 min ({len(recent_p)} SC)"
        elif p != "Sin asignar" and max_same_auth >= 4:
            top_a = max(by_auth, key=by_auth.get)
            trigger = f"{max_same_auth} SC seguidos de {top_a} en 5 min"

        if trigger:
            last_t = STATE["last_spike_key"].get(p, 0)
            if (now_ts - last_t) > 300:
                STATE["last_spike_key"][p] = now_ts
                spike_obj = {
                    "timestamp": entry["timestamp"],
                    "participant": p,
                    "usd_5m": round(sum_usd, 2),
                    "count_5m": len(recent_p),
                    "reason": trigger,
                }
                STATE["spikes"].append(spike_obj)
                if len(STATE["spikes"]) > 40:
                    STATE["spikes"] = STATE["spikes"][-40:]
                send_alert_async(f"[PICO DETECTADO] {p}: {trigger}")

        # Leader change / OUT overtaking alert
        totals = {}
        for s in STATE["superchats"]:
            pn = s.get("participant", "Sin asignar")
            if pn == "Sin asignar":
                continue
            eq, _ = convert_to_usd(s.get("amount_val", 0), s.get("currency", "USD"))
            totals[pn] = round(totals.get(pn, 0.0) + eq, 2)
        if totals:
            new_leader = max(totals, key=totals.get)
            prev_leader = STATE["last_leader"]
            if prev_leader and new_leader != prev_leader and totals[new_leader] > 0:
                STATE["last_leader"] = new_leader
                send_alert_async(f"[CAMBIO DE LÍDER] {new_leader} (${totals[new_leader]:.2f}) superó a {prev_leader}!")
            elif not prev_leader:
                STATE["last_leader"] = new_leader

            # Eliminated (OUT) surpassing an active participant
            if p in ELIMINATED_NAMES:
                active_below = [k for k, v in totals.items() if k not in ELIMINATED_NAMES and v < totals[p]]
                if active_below and (now_ts - STATE["last_spike_key"].get(f"out_{p}", 0)) > 1800:
                    STATE["last_spike_key"][f"out_{p}"] = now_ts
                    send_alert_async(f"[ELIMINADO ARRIBA] {p} (OUT) lleva ${totals[p]:.2f} USD y supera a {len(active_below)} activo(s).")


def discover_live():
    try:
        html = http_get(CHANNEL_LIVE_URL)
        cid_m = re.search(r'"externalId":"(UC[a-zA-Z0-9_-]{20,26})"', html)
        if not cid_m:
            cid_m = re.search(r'"channelId":"(UC[a-zA-Z0-9_-]{20,26})"', html)
        if cid_m:
            with SUBS_LOCK:
                if not os.environ.get("YT_CHANNEL_ID"):
                    SUBS_STATE["channel_id"] = cid_m.group(1)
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


def _parse_abbreviated_count(txt):
    if not txt:
        return None
    s = txt.replace("\xa0", " ").strip().lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|m|b|mil|millon(?:es)?)", s)
    if not m:
        digits = re.sub(r"[^\d]", "", s)
        return int(digits) if digits else None
    val = float(m.group(1).replace(",", "."))
    unit = m.group(2)
    if unit in ("k", "mil"):
        return int(round(val * 1_000))
    if unit == "m" or unit.startswith("millon"):
        return int(round(val * 1_000_000))
    if unit == "b":
        return int(round(val * 1_000_000_000))
    return int(round(val))


def fetch_channel_subscribers():
    with SUBS_LOCK:
        cid = SUBS_STATE["channel_id"] or CHANNEL_ID
    now_ts = time.time()
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    result = None
    last_err = None

    # 1. Primary: socialcounts.org live estimation + official API rounded count
    try:
        data = json.loads(http_get(f"https://api.socialcounts.org/youtube-live-subscriber-count/{cid}"))
        ctrs = data.get("counters", {})
        est = ctrs.get("estimation", {})
        api = ctrs.get("api", {})
        sub_est = est.get("subscriberCount")
        sub_api = api.get("subscriberCount")
        if isinstance(sub_est, (int, float)) and sub_est > 0:
            result = {
                "count": int(sub_est),
                "api_count": int(sub_api) if isinstance(sub_api, (int, float)) else None,
                "views": int(est.get("viewCount") or api.get("viewCount") or 0) or None,
                "videos": int(est.get("videoCount") or api.get("videoCount") or 0) or None,
                "source": "socialcounts.org",
                "is_estimate": True,
            }
    except Exception as exc:
        last_err = f"socialcounts: {exc}"

    # 2. Fallback 1: backend.mixerno.space
    if not result:
        try:
            data = json.loads(http_get(f"https://backend.mixerno.space/api/youtube/estv3/{cid}"))
            items = data.get("items") or []
            st = items[0].get("statistics", {}) if items else {}
            sub_est = st.get("subscriberCount")
            sub_api = st.get("subscriberCountAPI")
            if isinstance(sub_est, (int, float)) and sub_est > 0:
                result = {
                    "count": int(sub_est),
                    "api_count": int(sub_api) if isinstance(sub_api, (int, float)) else None,
                    "views": int(st.get("viewCount") or 0) or None,
                    "videos": int(st.get("videoCount") or 0) or None,
                    "source": "mixerno.space",
                    "is_estimate": True,
                }
        except Exception as exc:
            last_err = f"mixerno: {exc}"

    # 3. Fallback 2: YouTube channel page official abbreviated count
    if not result:
        try:
            html = http_get(f"https://www.youtube.com/channel/{cid}", extra_headers={"Accept-Language": "en-US,en;q=0.9"})
            m = re.search(r'"accessibilityLabel":"([\d.,]+\s*(?:million|thousand|billion|[KMB])\s*subscribers)', html, re.I)
            if not m:
                m = re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([^"]*subscribers?)"', html, re.I)
            if m:
                parsed = _parse_abbreviated_count(m.group(1))
                if parsed and parsed > 0:
                    result = {
                        "count": parsed,
                        "api_count": parsed,
                        "views": None,
                        "videos": None,
                        "source": "youtube (oficial)",
                        "is_estimate": False,
                    }
        except Exception as exc:
            last_err = f"youtube: {exc}"

    with SUBS_LOCK:
        if result:
            SUBS_STATE["count"] = result["count"]
            SUBS_STATE["api_count"] = result["api_count"]
            SUBS_STATE["views"] = result["views"]
            SUBS_STATE["videos"] = result["videos"]
            SUBS_STATE["source"] = result["source"]
            SUBS_STATE["is_estimate"] = result["is_estimate"]
            SUBS_STATE["updated_at"] = now_str
            SUBS_STATE["error"] = None
            if SUBS_STATE["start_count"] is None:
                SUBS_STATE["start_count"] = result["count"]
            SUBS_STATE["delta"] = result["count"] - SUBS_STATE["start_count"]
            hist = SUBS_STATE["history"]
            if not hist or (now_ts - hist[-1]["t"]) >= 12:
                hist.append({"t": int(now_ts), "count": result["count"]})
                if len(hist) > 60:
                    SUBS_STATE["history"] = hist[-60:]
        else:
            SUBS_STATE["error"] = last_err or "Sin datos de suscriptores"


def subscriber_loop():
    while True:
        try:
            fetch_channel_subscribers()
        except Exception as exc:
            with SUBS_LOCK:
                SUBS_STATE["error"] = str(exc)
        time.sleep(15)


def get_chat_init(video_id):
    html = http_get(f"https://www.youtube.com/live_chat?v={video_id}")
    key_m = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
    ver_m = re.search(r'"clientVersion":"([^"]+)"', html)
    if not key_m:
        return None, None, None, "—"
    ver = ver_m.group(1) if ver_m else "2.20261217.11.00"

    # ALWAYS prefer "Live chat" / "Chat en directo" (ALL unfiltered messages & Super Chats)
    # instead of "Top chat" / "Chat destacado" which silently drops items!
    sub_conts = re.findall(
        r'"title":"([^"]+)","selected":(true|false),"continuation":\{"reloadContinuationData":\{"continuation":"([^"]+)"',
        html,
    )
    chosen_cont = None
    chosen_mode = "Top chat"
    if sub_conts:
        for title, sel, ctok in sub_conts:
            tl = strip_accents(title.lower())
            if any(k in tl for k in ("live chat", "chat en directo", "chat en vivo", "todos", "all messages")):
                chosen_cont = ctok
                chosen_mode = title
                break
        if not chosen_cont:
            # Fallback: pick the non-selected option (normally Live chat)
            unselected = [(t, c) for t, s, c in sub_conts if s == "false"]
            if unselected:
                chosen_mode, chosen_cont = unselected[-1]
            else:
                chosen_mode, _, chosen_cont = sub_conts[0]

    if not chosen_cont:
        cont_m = re.search(r'"continuation":"([^"]+)"', html)
        if not cont_m:
            return None, None, None, "—"
        chosen_cont = cont_m.group(1)
        chosen_mode = "Default"
    return key_m.group(1), ver, chosen_cont, chosen_mode


def _extract_runs_text(node):
    if not node:
        return ""
    if "simpleText" in node:
        return node["simpleText"]
    if "runs" in node:
        parts = []
        for r in node["runs"]:
            if "text" in r:
                parts.append(r["text"])
            elif "emoji" in r:
                em = r["emoji"]
                eid = em.get("emojiId", "")
                shortcuts = em.get("shortcuts") or []
                if not em.get("isCustomEmoji") and eid and not eid.isascii():
                    parts.append(eid)
                elif shortcuts:
                    parts.append(shortcuts[0])
                elif eid:
                    parts.append(eid)
        return "".join(parts)
    return ""


def _ts_from_usec(usec_val):
    if usec_val:
        try:
            sec = int(usec_val) / 1_000_000.0
            if sec > 1_500_000_000:
                return datetime.datetime.fromtimestamp(sec, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        except Exception:
            pass
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _record_paid_item(r, sc_type, vid, from_ticker=False):
    if not r:
        return False
    sid = r.get("id")
    if not sid:
        return False
    with STATE_LOCK:
        if sid in STATE["seen_ids"]:
            return False

    author = _extract_runs_text(r.get("authorName")) or "Anónimo"
    amt_text = _extract_runs_text(r.get("purchaseAmountText")) or "$0"
    msg = _extract_runs_text(r.get("message"))
    if not msg and sc_type == "SuperSticker":
        lbl = (
            r.get("sticker", {}).get("accessibility", {}).get("accessibilityData", {}).get("label")
            or r.get("stickerTooltip", "")
        )
        sticker_note = f"[Sticker: {lbl}]" if lbl else "[Super Sticker]"
    else:
        sticker_note = None

    val, curr = parse_amount(amt_text)
    usd_eq, _ = convert_to_usd(val, curr)
    participant, match_reason = classify_participant(msg)
    ts_str = _ts_from_usec(r.get("timestampUsec"))

    entry = {
        "id": sid,
        "timestamp": ts_str,
        "video_id": vid,
        "type": sc_type,
        "author": author,
        "amount_text": amt_text,
        "amount_val": val,
        "currency": curr,
        "participant": participant,
        "match_reason": match_reason,
        "message": msg if msg else (sticker_note or ""),
        "source": "ticker" if from_ticker else "chat",
    }
    with STATE_LOCK:
        if sid in STATE["seen_ids"]:
            return False
        STATE["seen_ids"].add(sid)
        STATE["superchats"].append(entry)
        if from_ticker:
            STATE["ticker_superchats"] += 1
        ins_term = detect_alofoke_insult(msg)
        if ins_term:
            record_insult("SuperChat", author, msg, ins_term, entry["timestamp"])
    append_superchat(entry)
    if not from_ticker:
        check_live_alerts_and_spikes(entry, usd_eq)
    return True


def tracker_loop():
    refresh_fx_rates(force=True)
    refresh_official_cut(force=True)
    load_existing()
    last_discover_ts = 0.0

    while True:
        try:
            refresh_fx_rates(force=False)
            refresh_official_cut(force=False)
            vid, title, is_live = discover_live()
            last_discover_ts = time.time()
            with STATE_LOCK:
                if vid and STATE["video_id"] != vid:
                    STATE["stream_history"].append({
                        "video_id": vid,
                        "detected_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                    })
                    if len(STATE["stream_history"]) > 20:
                        STATE["stream_history"] = STATE["stream_history"][-20:]
                STATE["video_id"] = vid
                STATE["title"] = title
                STATE["is_live"] = is_live
                STATE["last_error"] = None

            if not vid or not is_live:
                time.sleep(30)
                continue

            api_key, client_ver, cont, chat_mode = get_chat_init(vid)
            if not api_key or not cont:
                with STATE_LOCK:
                    STATE["last_error"] = "No se pudo obtener el token de live chat."
                time.sleep(20)
                continue
            with STATE_LOCK:
                STATE["chat_mode"] = chat_mode

            while True:
                # Periodically check if channel switched to a new stream (e.g. Día 29 -> Día 30)
                if (time.time() - last_discover_ts) > 240:
                    last_discover_ts = time.time()
                    new_vid, _, new_live = discover_live()
                    if new_live and new_vid and new_vid != vid:
                        break

                refresh_fx_rates(force=False)
                refresh_official_cut(force=False)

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
                    # 0. Pinned Super Chat / Super Sticker ticker (recovers active paid items on start/reconnect!)
                    ticker_item = act.get("addLiveChatTickerItemAction", {}).get("item", {})
                    if ticker_item:
                        tpm = ticker_item.get("liveChatTickerPaidMessageItemRenderer")
                        if tpm:
                            inner = tpm.get("showItemEndpoint", {}).get("showLiveChatItemEndpoint", {}).get("renderer", {})
                            pm = inner.get("liveChatPaidMessageRenderer")
                            if pm:
                                _record_paid_item(pm, "SuperChat", vid, from_ticker=True)
                        tps = ticker_item.get("liveChatTickerPaidStickerItemRenderer")
                        if tps:
                            inner = tps.get("showItemEndpoint", {}).get("showLiveChatItemEndpoint", {}).get("renderer", {})
                            ps = inner.get("liveChatPaidStickerRenderer")
                            if ps:
                                _record_paid_item(ps, "SuperSticker", vid, from_ticker=True)
                        continue

                    item = act.get("addChatItemAction", {}).get("item", {})
                    if not item:
                        continue

                    # 1. Normal live chat -> organic mentions + Alofoke insult counter
                    txt_r = item.get("liveChatTextMessageRenderer")
                    if txt_r:
                        cid = txt_r.get("id")
                        if cid:
                            with STATE_LOCK:
                                is_new_chat = cid not in STATE["seen_chat_ids"]
                                if is_new_chat:
                                    STATE["seen_chat_ids"].add(cid)
                            if is_new_chat:
                                c_msg = _extract_runs_text(txt_r.get("message"))
                                c_author = _extract_runs_text(txt_r.get("authorName")) or "Anónimo"
                                ins_term = detect_alofoke_insult(c_msg)
                                cp, creason = classify_participant(c_msg)
                                with STATE_LOCK:
                                    if ins_term:
                                        record_insult("Chat", c_author, c_msg, ins_term)
                                    if cp in STATE["chat_mentions"]:
                                        STATE["chat_mentions"][cp]["total"] += 1
                                        STATE["total_chat_mentions"] += 1
                                        if creason in ("team", "apoyo"):
                                            STATE["chat_mentions"][cp]["support"] += 1
                        continue

                    # 1b. YouTube Live Gifts / Jewels (tracked separately — no USD price exposed in payload)
                    gift_vm = item.get("giftMessageViewModel")
                    if gift_vm:
                        gid = gift_vm.get("id")
                        if gid:
                            with STATE_LOCK:
                                if gid not in STATE["seen_gift_ids"]:
                                    STATE["seen_gift_ids"].add(gid)
                                    g_author = (gift_vm.get("authorName", {}).get("content") or "Anónimo").strip()
                                    g_text = (gift_vm.get("text", {}).get("content") or "Regalo").strip()
                                    g_name = re.sub(r"^sent\s+", "", g_text, flags=re.I).strip() or g_text
                                    STATE["gifts_total"] += 1
                                    STATE["gifts_by_type"][g_name] = STATE["gifts_by_type"].get(g_name, 0) + 1
                                    STATE["gifts_recent"].append({
                                        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                                        "author": g_author,
                                        "gift": g_name,
                                    })
                                    if len(STATE["gifts_recent"]) > 40:
                                        STATE["gifts_recent"] = STATE["gifts_recent"][-40:]
                        continue

                    # 2. Memberships & gifted memberships
                    mem_r = item.get("liveChatMembershipItemRenderer")
                    gift_r = item.get("liveChatSponsorshipsGiftPurchaseAnnouncementRenderer")
                    if mem_r or gift_r:
                        mr = mem_r or gift_r
                        mid = mr.get("id")
                        if mid:
                            with STATE_LOCK:
                                if mid in STATE["seen_member_ids"]:
                                    continue
                                STATE["seen_member_ids"].add(mid)
                                if gift_r:
                                    hdr = gift_r.get("header", {}).get("liveChatSponsorshipsHeaderRenderer", {})
                                    m_author = _extract_runs_text(hdr.get("authorName")) or "Anónimo"
                                    m_text = _extract_runs_text(hdr.get("primaryText")) or "Regaló membresías"
                                    cnt_m = re.search(r"(\d+)", m_text)
                                    gift_cnt = int(cnt_m.group(1)) if cnt_m else 1
                                    STATE["gifted_memberships_total"] += gift_cnt
                                    m_type = "Regalo"
                                else:
                                    m_author = _extract_runs_text(mem_r.get("authorName")) or "Anónimo"
                                    m_text = _extract_runs_text(mem_r.get("headerSubtext")) or _extract_runs_text(mem_r.get("message")) or "Nueva membresía"
                                    STATE["memberships_total"] += 1
                                    m_type = "Membresía"
                                STATE["memberships_recent"].append({
                                    "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                                    "type": m_type,
                                    "author": m_author,
                                    "text": m_text,
                                })
                                if len(STATE["memberships_recent"]) > 40:
                                    STATE["memberships_recent"] = STATE["memberships_recent"][-40:]
                        continue

                    # 3. Super Chats & Super Stickers
                    r = item.get("liveChatPaidMessageRenderer")
                    sc_type = "SuperChat"
                    if not r:
                        r = item.get("liveChatPaidStickerRenderer")
                        sc_type = "SuperSticker"
                    if r:
                        _record_paid_item(r, sc_type, vid, from_ticker=False)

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

    with OFFICIAL_LOCK:
        off_title = OFFICIAL_STATE["cut_title"]
        off_fetched = OFFICIAL_STATE["fetched_at"]
        off_err = OFFICIAL_STATE["error"]
        off_pts = dict(OFFICIAL_STATE["points"])
        off_total = OFFICIAL_STATE["total_pts"]

    with SUBS_LOCK:
        subs_snapshot = {
            "channel_id": SUBS_STATE["channel_id"],
            "count": SUBS_STATE["count"],
            "api_count": SUBS_STATE["api_count"],
            "start_count": SUBS_STATE["start_count"],
            "delta": SUBS_STATE["delta"],
            "views": SUBS_STATE["views"],
            "videos": SUBS_STATE["videos"],
            "source": SUBS_STATE["source"],
            "is_estimate": SUBS_STATE["is_estimate"],
            "updated_at": SUBS_STATE["updated_at"],
            "error": SUBS_STATE["error"],
            "history": list(SUBS_STATE["history"][-40:]),
        }

    with STATE_LOCK:
        scs = list(STATE["superchats"])
        totals_by_currency = {}
        currency_usd_equiv = {}
        total_usd_equiv = 0.0
        unconverted = {}
        hourly_map = {}
        reason_counts = {}
        unassigned_recent = []
        by_participant = {
            name: {"count": 0, "usd": 0.0, "other": {}, "currencies": {}, "donors": {}}
            for name in PARTICIPANT_NAMES
        }
        unassigned = {"count": 0, "usd": 0.0, "other": {}, "currencies": {}, "donors": {}}
        global_donors = {}
        enriched_recent = []

        for s in scs:
            p = s.get("participant", "Sin asignar")
            author = s.get("author") or "Anónimo"
            c = (s.get("currency") or "USD").upper()
            v = float(s.get("amount_val", 0.0))
            ts = s.get("timestamp", "")
            usd_eq, fx_rate = convert_to_usd(v, c)
            reason = s.get("match_reason", "") or "sin_nombre"
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
            if p == "Sin asignar":
                unassigned_recent.append({
                    "timestamp": ts, "author": author, "amount_text": s.get("amount_text", ""),
                    "usd_equiv": usd_eq, "reason": reason, "message": s.get("message", ""),
                })

            totals_by_currency[c] = round(totals_by_currency.get(c, 0.0) + v, 2)
            currency_usd_equiv[c] = round(currency_usd_equiv.get(c, 0.0) + usd_eq, 2)
            if usd_eq > 0 or c == "USD":
                total_usd_equiv = round(total_usd_equiv + usd_eq, 2)
            else:
                unconverted[c] = round(unconverted.get(c, 0.0) + v, 2)

            hour_key = ts[:13] + ":00" if len(ts) >= 13 else "N/A"
            hb = hourly_map.setdefault(hour_key, {"hour": hour_key, "usd": 0.0, "count": 0})
            hb["usd"] = round(hb["usd"] + usd_eq, 2)
            hb["count"] += 1

            bucket = by_participant[p] if p in by_participant else unassigned
            bucket["count"] += 1
            bucket["usd"] = round(bucket["usd"] + usd_eq, 2)
            bucket["currencies"][c] = round(bucket["currencies"].get(c, 0.0) + v, 2)
            if c != "USD":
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
                **s, "usd_equiv": usd_eq, "fx_rate_to_usd": fx_rate, "match_reason": reason,
            })

        def format_donors(dmap, limit=10):
            items = sorted(dmap.items(), key=lambda kv: (kv[1]["usd"], kv[1]["count"], kv[0].lower()), reverse=True)
            return [
                {"author": a, "count": info["count"], "usd": info["usd"], "other": info["other"], "last_time": info["last_time"]}
                for a, info in items[:limit]
            ]

        total_usd_all = round(total_usd_equiv, 2)
        total_mentions_all = max(STATE["total_chat_mentions"], 0)
        ranked = []
        for name, info in by_participant.items():
            donors_list = format_donors(info["donors"], limit=10)
            top_d = donors_list[0] if donors_list else None
            whale_pct = round((top_d["usd"] / info["usd"] * 100.0), 1) if (top_d and info["usd"] > 0) else 0.0
            share = round((info["usd"] / total_usd_all * 100.0), 1) if total_usd_all > 0 else 0.0
            cm = STATE["chat_mentions"].get(name, {"total": 0, "support": 0, "negative": 0})
            cm_share = round((cm["total"] / total_mentions_all * 100.0), 1) if total_mentions_all > 0 else 0.0
            off_info = off_pts.get(name, {})
            off_p = off_info.get("pts", 0)
            off_share = round((off_p / off_total * 100.0), 1) if (off_total > 0 and off_p > 0) else 0.0

            ranked.append({
                "participant": name,
                "eliminated": name in ELIMINATED_NAMES,
                "count": info["count"],
                "usd": info["usd"],
                "other": info["other"],
                "currencies": info["currencies"],
                "share_pct": share,
                "unique_donors": len(info["donors"]),
                "whale_pct": whale_pct,
                "top_donor": top_d,
                "top_donors": donors_list,
                "chat_mentions": cm["total"],
                "chat_support": cm["support"],
                "chat_share_pct": cm_share,
                "official_pts": off_p,
                "official_delta": off_info.get("delta"),
                "official_rank": off_info.get("rank"),
                "official_share_pct": off_share,
            })

        ranked.sort(key=lambda x: (-x["usd"], -x["count"], -x["chat_mentions"], x["participant"]))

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

        currency_breakdown = sorted(
            [
                {
                    "currency": c,
                    "original": totals_by_currency[c],
                    "usd_equiv": currency_usd_equiv.get(c, 0.0),
                    "share_pct": round(currency_usd_equiv.get(c, 0.0) / total_usd_all * 100.0, 1) if total_usd_all > 0 else 0.0,
                }
                for c in totals_by_currency
            ],
            key=lambda x: -x["usd_equiv"],
        )

        hourly_series = sorted(hourly_map.values(), key=lambda x: x["hour"])[-24:]

        return {
            "video_id": STATE["video_id"],
            "title": STATE["title"],
            "is_live": STATE["is_live"],
            "started_at": STATE["started_at"],
            "last_poll": STATE["last_poll"],
            "last_error": STATE["last_error"],
            "stream_history": list(STATE["stream_history"]),
            "total_chat_actions": STATE["total_chat_actions"],
            "total_chat_mentions": total_mentions_all,
            "total_superchats": len(scs),
            "total_usd_equiv": total_usd_all,
            "totals_by_currency": totals_by_currency,
            "currency_breakdown": currency_breakdown,
            "unconverted_currencies": unconverted,
            "hourly_series": hourly_series,
            "spikes": list(reversed(STATE["spikes"][-25:])),
            "memberships": {
                "total": STATE["memberships_total"],
                "gifted": STATE["gifted_memberships_total"],
                "recent": list(reversed(STATE["memberships_recent"][-25:])),
            },
            "gifts": {
                "total": STATE["gifts_total"],
                "top_types": [
                    {"gift": k, "count": v}
                    for k, v in sorted(STATE["gifts_by_type"].items(), key=lambda kv: -kv[1])[:8]
                ],
                "recent": list(reversed(STATE["gifts_recent"][-15:])),
            },
            "subscribers": subs_snapshot,
            "audit": {
                "chat_mode": STATE["chat_mode"],
                "ticker_superchats": STATE["ticker_superchats"],
                "reason_counts": reason_counts,
                "unassigned_with_text": sum(1 for x in unassigned_recent if (x["message"] or "").strip()),
                "unassigned_recent": list(reversed(unassigned_recent[-30:])),
                "unconverted_currencies": unconverted,
            },
            "official": {
                "cut_title": off_title,
                "fetched_at": off_fetched,
                "total_pts": off_total,
                "error": off_err,
            },
            "fx": {"source": fx_source, "updated_at": fx_updated, "rates_per_usd": fx_rates_preview},
            "integrations": {
                "supabase": bool(SUPABASE_URL and SUPABASE_KEY),
                "supabase_loaded": STATE["supabase_loaded"],
                "supabase_error": STATE["supabase_last_error"],
                "telegram": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
                "discord": bool(DISCORD_WEBHOOK_URL),
                "alerts_sent": STATE["alerts_sent"],
                "alert_min_usd": ALERT_MIN_USD,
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
            s.get("timestamp", ""), s.get("video_id", ""), s.get("type", ""),
            s.get("author", ""), s.get("amount_text", ""), s.get("amount_val", 0),
            c, fx_rate, usd_eq, s.get("participant", ""), s.get("match_reason", ""), s.get("message", ""),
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
  html, body { background: var(--bg); color: var(--ink); font-family: var(--font-body); -webkit-font-smoothing: antialiased; overflow-x: clip; }
  body { min-height: 100vh; display: flex; flex-direction: column; }
  button, a, input { font-family: inherit; color: inherit; }
  button:focus-visible, a:focus-visible, input:focus-visible, .p-row:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }

  .topbar {
    position: sticky; top: 0; z-index: 30;
    border-bottom: 2px solid var(--accent); background: var(--bg-deep);
    padding: 0 24px; height: 54px; display: flex; align-items: center; justify-content: space-between; gap: 12px;
  }
  .brand { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .live-tag { flex-shrink: 0; background: var(--accent); color: #fff; font-family: var(--font-display); font-weight: 800; font-size: 13px; letter-spacing: 0.08em; padding: 3px 8px; border-radius: 1px; line-height: 1; text-transform: uppercase; }
  .live-tag.off { background: #3f3f46; color: #d4d4d8; }
  .brand h1 { font-family: var(--font-display); font-weight: 800; font-size: 25px; letter-spacing: 0.02em; line-height: 1; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .brand .vid { font-family: var(--font-mono); font-size: 11px; color: var(--muted); padding-left: 12px; border-left: 1px solid var(--rule); white-space: nowrap; }
  .topbar-right { display: flex; align-items: center; gap: 14px; font-family: var(--font-mono); font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; flex-shrink: 0; }
  .btn-csv { border: 1px solid var(--rule); background: var(--surface); color: var(--ink-soft); text-decoration: none; padding: 5px 10px; font-family: var(--font-mono); font-size: 11px; border-radius: 2px; min-height: 30px; display: inline-flex; align-items: center; white-space: nowrap; }
  .btn-csv:hover { border-color: var(--ink-soft); color: #fff; }

  .summary-strip {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.7fr) minmax(0, 0.95fr) minmax(0, 0.95fr) minmax(0, 1.05fr) minmax(0, 0.8fr);
    border-bottom: 1px solid var(--rule); background: var(--surface); width: 100%;
  }
  .sum-cell { padding: 16px 22px; border-right: 1px solid var(--rule); display: flex; flex-direction: column; gap: 3px; min-width: 0; }
  .sum-cell:last-child { border-right: none; }
  .sum-cell.sum-click { cursor: pointer; background: transparent; border-top: none; border-bottom: none; border-left: none; text-align: left; }
  .sum-cell.sum-click:hover { background: #191213; }
  .sum-label { font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); letter-spacing: 0.03em; }
  .sum-val { font-family: var(--font-display); font-weight: 800; font-size: 44px; line-height: 0.96; font-variant-numeric: tabular-nums; letter-spacing: -0.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sum-val.sm { font-size: 30px; margin-top: 6px; }
  .sum-sub { font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); margin-top: 2px; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .control-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 0 24px; border-bottom: 1px solid var(--rule); background: var(--surface-head); min-height: 44px; }
  .tabs { display: flex; align-items: stretch; gap: 4px; height: 44px; }
  .tab { background: transparent; border: none; border-bottom: 2px solid transparent; padding: 0 13px; font-family: var(--font-mono); font-size: 11.5px; font-weight: 500; color: var(--muted); cursor: pointer; letter-spacing: 0.03em; display: inline-flex; align-items: center; white-space: nowrap; }
  .tab:hover { color: var(--ink); }
  .tab.active { color: var(--ink); border-bottom-color: var(--accent); font-weight: 600; }
  .tab.mobile-only { display: none; }
  .search-wrap { display: flex; align-items: center; gap: 8px; }
  .search-input { background: var(--bg); border: 1px solid var(--rule); color: var(--ink); font-family: var(--font-mono); font-size: 11.5px; padding: 6px 10px; width: 240px; border-radius: 2px; }
  .search-input::placeholder { color: #67676f; }

  .err-banner { display: none; background: #231113; border-bottom: 1px solid var(--accent); color: #fca5a5; padding: 8px 24px; font-family: var(--font-mono); font-size: 11px; }
  .err-banner.show { display: block; }

  .main-grid { flex: 1; display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(0, 1fr); min-height: 0; }
  .col-left { border-right: 1px solid var(--rule); display: flex; flex-direction: column; min-width: 0; }
  .col-right { display: flex; flex-direction: column; background: var(--surface); min-width: 0; }
  .sec-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 11px 22px; border-bottom: 1px solid var(--rule); background: var(--surface-head); font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); }
  .sec-head strong { color: var(--ink); font-weight: 600; letter-spacing: 0.04em; }

  .status-pills { display: inline-flex; align-items: center; gap: 4px; flex-wrap: wrap; }
  .s-pill { background: transparent; border: 1px solid var(--rule); color: var(--muted); font-family: var(--font-mono); font-size: 10px; padding: 3px 7px; border-radius: 1px; cursor: pointer; }
  .s-pill.on { background: #1a1a1f; border-color: #4b4b55; color: var(--ink); }

  .lb-head { display: grid; grid-template-columns: 50px minmax(150px, 1.3fr) minmax(110px, 1.45fr) 40px 56px 76px 96px; align-items: center; gap: 10px; padding: 9px 22px; border-bottom: 1px solid var(--rule); background: var(--bg); font-family: var(--font-mono); font-size: 10px; color: var(--muted); letter-spacing: 0.05em; }
  .lb-head .r { text-align: right; }
  .p-item { border-bottom: 1px solid var(--rule-soft); background: var(--bg); }
  .p-item:nth-child(even) { background: var(--surface-row); }
  .p-item.leader { background: var(--surface-lead); }
  .p-item.unassigned { background: #101012; border-top: 1px solid var(--rule); }
  .p-item.elim .p-name { color: #b8b8c2; }
  .p-item.elim .fill { background: #3f3f46; }
  .p-row { width: 100%; background: transparent; border: none; display: grid; grid-template-columns: 50px minmax(150px, 1.3fr) minmax(110px, 1.45fr) 40px 56px 76px 96px; align-items: center; gap: 10px; padding: 9px 22px; text-align: left; cursor: pointer; position: relative; min-height: 46px; font-variant-numeric: tabular-nums; }
  .p-row:hover { background: rgba(255,255,255,0.03); }
  .p-item.leader .p-row::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent); }
  .pos { font-family: var(--font-display); font-weight: 800; font-size: 20px; color: var(--muted); line-height: 1; }
  .p-item.leader .pos { color: var(--ink); }
  .name-col { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .p-name { font-size: 13.5px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .out-badge { font-family: var(--font-mono); font-size: 9px; font-weight: 500; color: var(--muted); border: 1px solid #35353c; padding: 1px 4px; margin-left: 5px; border-radius: 1px; vertical-align: middle; }
  .whale-badge { font-family: var(--font-mono); font-size: 9px; font-weight: 600; color: #fca5a5; border: 1px solid var(--accent); padding: 1px 4px; margin-left: 5px; border-radius: 1px; vertical-align: middle; }
  .chev { color: #8a8a93; font-family: var(--font-mono); font-size: 11px; margin-left: 5px; }
  .p-topdonor { font-family: var(--font-mono); font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .p-topdonor b { color: var(--ink-soft); font-weight: 500; }
  .track { width: 100%; height: 10px; background: var(--bar-track); position: relative; }
  .fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--bar-rest); }
  .p-item.leader .fill { background: var(--accent); }
  .p-item.top3 .fill { background: var(--bar-top); }
  .p-item.unassigned .fill { background: #3f3f46; }
  .num-sc, .num-pct, .num-gap { text-align: right; font-family: var(--font-mono); font-size: 11.5px; color: var(--muted); white-space: nowrap; }
  .num-usd { text-align: right; font-family: var(--font-mono); font-size: 13px; font-weight: 600; color: var(--ink); white-space: nowrap; }
  .num-other { display: block; font-size: 9.5px; font-weight: 400; color: var(--muted); }

  .donor-drawer { display: none; background: var(--surface-open); border-top: 1px solid var(--rule); padding: 12px 22px 14px 72px; }
  .p-item.open .donor-drawer { display: block; }
  .drawer-title { font-family: var(--font-mono); font-size: 10px; color: var(--muted); letter-spacing: 0.04em; margin-bottom: 8px; display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .d-row { display: grid; grid-template-columns: 28px minmax(110px, 1fr) minmax(70px, 1.1fr) 44px 86px; align-items: center; gap: 10px; padding: 5px 0; border-bottom: 1px solid #222228; font-family: var(--font-mono); font-size: 11.5px; font-variant-numeric: tabular-nums; }
  .d-row:last-child { border-bottom: none; }
  .d-rank { color: var(--muted); font-size: 10.5px; }
  .d-author { color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .d-track { height: 6px; background: #232329; position: relative; }
  .d-fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink-soft); }
  .p-item.leader .d-row.d-first .d-fill { background: var(--accent); }
  .d-sc { text-align: right; color: var(--muted); font-size: 10.5px; }
  .d-usd { text-align: right; color: var(--ink); font-weight: 600; }

  .donors-view, .analysis-view, .insult-view { display: none; flex: 1; min-width: 0; }
  .donors-view.active { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); }
  .analysis-view.active { display: flex; flex-direction: column; }
  .insult-view.active { display: flex; flex-direction: column; }

  .an-grid { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); border-bottom: 1px solid var(--rule); }
  .an-block { padding: 18px 22px; border-right: 1px solid var(--rule); border-bottom: 1px solid var(--rule); min-width: 0; }
  .an-block:last-child { border-right: none; }
  .an-title { font-family: var(--font-mono); font-size: 10.5px; font-weight: 600; color: var(--ink); letter-spacing: 0.04em; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .an-title span { color: var(--muted); font-weight: 400; font-size: 10px; }

  .cmp-head, .cmp-row { display: grid; grid-template-columns: minmax(120px, 1.2fr) 74px 74px 86px 76px; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--rule-soft); font-family: var(--font-mono); font-size: 11px; font-variant-numeric: tabular-nums; }
  .cmp-head { color: var(--muted); font-size: 10px; border-bottom-color: var(--rule); }
  .cmp-head .r, .cmp-row .r { text-align: right; }
  .cmp-name { font-family: var(--font-body); font-size: 12.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .status-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; }
  .st-tile { border: 1px solid var(--rule); background: var(--surface); padding: 10px 12px; font-family: var(--font-mono); font-size: 11px; }
  .st-tile .k { color: var(--muted); font-size: 9.5px; margin-bottom: 4px; }
  .st-tile .v { color: var(--ink); font-weight: 600; }
  .st-tile .v.off { color: var(--muted); }

  .p-donors-card { padding: 14px 22px; border-bottom: 1px solid var(--rule); }
  .p-donors-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; gap: 8px; }
  .p-donors-head h3 { font-size: 14px; font-weight: 700; }
  .p-donors-head span { font-family: var(--font-mono); font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .g-row { display: grid; grid-template-columns: 34px minmax(130px, 1.2fr) minmax(80px, 1fr) 44px 92px; align-items: center; gap: 10px; padding: 10px 22px; border-bottom: 1px solid var(--rule-soft); font-variant-numeric: tabular-nums; }
  .g-row:nth-child(even) { background: var(--surface-row); }
  .g-who { min-width: 0; }
  .g-author { font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .g-break { font-family: var(--font-mono); font-size: 10px; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .insult-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border-bottom: 1px solid var(--rule); background: var(--surface); }
  .insult-stat { padding: 16px 22px; border-right: 1px solid var(--rule); }
  .insult-stat:last-child { border-right: none; }
  .insult-item { padding: 13px 22px; border-bottom: 1px solid var(--rule-soft); display: flex; flex-direction: column; gap: 5px; }
  .insult-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-family: var(--font-mono); font-size: 11px; flex-wrap: wrap; }
  .insult-term { border: 1px solid var(--accent); color: #fca5a5; padding: 1px 6px; font-size: 10px; }
  .insult-src { border: 1px solid #35353c; color: var(--ink-soft); padding: 1px 6px; font-size: 10px; }

  .feed-item { padding: 13px 20px; border-bottom: 1px solid var(--rule); display: flex; flex-direction: column; gap: 5px; }
  .feed-item.big { border-left: 3px solid var(--accent); padding-left: 17px; }
  .feed-top { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
  .feed-amt { font-family: var(--font-display); font-weight: 800; font-size: 24px; line-height: 1; font-variant-numeric: tabular-nums; color: var(--ink); }
  .feed-time { font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .feed-mid { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; }
  .feed-author { font-family: var(--font-mono); font-size: 11.5px; color: var(--ink-soft); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .feed-target { flex-shrink: 0; font-family: var(--font-mono); font-size: 10px; color: var(--ink); border: 1px solid #35353c; padding: 2px 6px; background: #1c1c20; }
  .feed-target.lead { border-color: var(--accent); color: #fff; }
  .feed-msg { font-size: 13px; line-height: 1.42; color: #b8b8c0; word-break: break-word; }
  .empty { padding: 24px 22px; color: var(--muted); font-family: var(--font-mono); font-size: 12px; line-height: 1.5; }

  .main-grid.hidden { display: none; }

  @media (max-width: 960px) {
    .topbar { padding: 0 12px; height: 50px; width: 100%; }
    .brand { gap: 8px; flex: 1; min-width: 0; }
    .brand .vid, .topbar-right .poll-txt { display: none; }
    .brand h1 { font-size: 18px; }
    .btn-csv { padding: 4px 8px; font-size: 10px; }

    .summary-strip { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); width: 100%; }
    .sum-cell { padding: 10px 12px; border-bottom: 1px solid var(--rule); min-width: 0; overflow: hidden; }
    .sum-cell:nth-child(2n) { border-right: none; }
    .sum-cell:nth-child(5), .sum-cell:nth-child(6) { border-bottom: none; }
    .sum-val { font-size: 26px; }
    .sum-val.sm { font-size: 18px; margin-top: 3px; }
    .sum-label { font-size: 9.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .sum-sub { font-size: 9.5px; }

    .control-bar { padding: 0 8px 8px; flex-wrap: wrap; gap: 6px; width: 100%; }
    .tabs { width: 100%; height: 42px; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0; }
    .tab { justify-content: center; padding: 0 2px; font-size: 10px; letter-spacing: 0; }
    .tab.mobile-only { display: inline-flex; }
    .tab .d-lbl { display: none; }
    .search-wrap { width: 100%; }
    .search-input { width: 100%; min-height: 36px; font-size: 12.5px; }

    .main-grid { grid-template-columns: minmax(0, 1fr); width: 100%; }
    .col-left, .col-right, .p-item { border-right: none; width: 100%; min-width: 0; max-width: 100%; }
    .main-grid[data-mobile-tab="ranking"] .col-right { display: none; }
    .main-grid[data-mobile-tab="feed"] .col-left { display: none; }

    .sec-head { padding: 9px 12px; font-size: 9.5px; flex-wrap: wrap; gap: 6px; }
    .lb-head { display: none; }

    .p-row { width: 100%; max-width: 100%; grid-template-columns: 28px minmax(0, 1fr) auto; grid-template-areas: "pos name usd" "pos bar bar" "pos donor donor"; gap: 6px 8px; padding: 11px 12px; overflow: hidden; }
    .p-row .pos { grid-area: pos; font-size: 20px; align-self: start; padding-top: 1px; }
    .p-row .name-col { grid-area: name; min-width: 0; }
    .p-row .p-topdonor, .p-row .num-sc, .p-row .num-pct, .p-row .num-gap { display: none; }
    .p-row .p-name { font-size: 14px; }
    .p-row .track { grid-area: bar; height: 8px; width: 100%; }
    .p-row .num-usd { grid-area: usd; font-size: 13px; text-align: right; }
    .p-row .m-donor-line { grid-area: donor; font-family: var(--font-mono); font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
    .p-row .m-donor-line b { color: var(--ink-soft); font-weight: 500; }

    .donor-drawer { padding: 10px 12px 12px 12px; width: 100%; overflow: hidden; }
    .d-row { grid-template-columns: 22px minmax(0, 1fr) 36px 72px; gap: 6px; font-size: 11px; }
    .d-track { display: none; }

    .donors-view.active { grid-template-columns: minmax(0, 1fr); }
    .an-grid { grid-template-columns: minmax(0, 1fr); }
    .an-block { border-right: none; padding: 14px 12px; }
    .cmp-head, .cmp-row { grid-template-columns: minmax(90px, 1fr) 54px 54px 66px; font-size: 10px; }
    .cmp-hide-m { display: none; }
    .g-row { grid-template-columns: 28px minmax(0, 1fr) 42px 78px; gap: 8px; padding: 10px 12px; }
    .g-row .pos { font-size: 17px; }
    .g-row .d-track { display: none; }
    .p-donors-card, .insult-stat, .insult-item, .feed-item { padding: 11px 12px; }
    .feed-item.big { padding-left: 9px; }
  }
  @media (min-width: 961px) {
    .m-donor-line { display: none; }
  }
  @media (prefers-reduced-motion: reduce) { * { scroll-behavior: auto !important; } }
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
      <span class="sum-label">Super Chats</span>
      <div class="sum-val sm" id="totalSc">0</div>
      <span class="sum-sub" id="avgSc">Promedio $0.00</span>
    </div>
    <div class="sum-cell">
      <span class="sum-label">Líder actual</span>
      <div class="sum-val sm" id="leaderName">—</div>
      <span class="sum-sub" id="leaderSub">Sin donaciones asignadas</span>
    </div>
    <div class="sum-cell">
      <span class="sum-label">Mayor donador</span>
      <div class="sum-val sm" id="topDonorGlobal">—</div>
      <span class="sum-sub" id="topDonorSub">0 mensajes leídos</span>
    </div>
    <div class="sum-cell" id="subsCell">
      <span class="sum-label">Suscriptores canal (vivo)</span>
      <div class="sum-val sm" id="subsVal">—</div>
      <span class="sum-sub" id="subsSub">Consultando...</span>
    </div>
    <button class="sum-cell sum-click" type="button" onclick="setView('insults')">
      <span class="sum-label">Insultos a Alofoke</span>
      <div class="sum-val sm" id="insultTotal">0</div>
      <span class="sum-sub" id="insultSub">0 chat · 0 SC</span>
    </button>
  </section>

  <nav class="control-bar" aria-label="Vistas">
    <div class="tabs">
      <button class="tab active" type="button" data-view="ranking">Ranking</button>
      <button class="tab" type="button" data-view="donors"><span class="d-lbl">Top&nbsp;</span>Donadores</button>
      <button class="tab" type="button" data-view="analysis">Análisis</button>
      <button class="tab" type="button" data-view="insults">Alofoke</button>
      <button class="tab mobile-only" type="button" data-view="feed">En Vivo</button>
    </div>
    <div class="search-wrap">
      <input class="search-input" id="filterInput" type="search" placeholder="Filtrar participante, @donador o texto..." aria-label="Filtrar datos" />
    </div>
  </nav>

  <!-- Main Ranking + Feed -->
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
        <span>POS</span><span>PARTICIPANTE</span><span>DISTRIBUCIÓN</span>
        <span class="r">SC</span><span class="r">CUOTA</span><span class="r">DIF.</span><span class="r">USD</span>
      </div>
      <div id="lbRows"></div>
    </section>

    <aside class="col-right">
      <div class="sec-head"><strong>REGISTRO EN VIVO</strong><span id="feedCount">0 envíos</span></div>
      <div id="feedList"></div>
    </aside>
  </main>

  <!-- Top Donors View -->
  <section class="donors-view" id="donorsView">
    <div class="col-left">
      <div class="sec-head"><strong>TOP 25 DONADORES GLOBALES</strong><span>Suma equivalente en USD</span></div>
      <div id="globalDonors"></div>
    </div>
    <aside class="col-right">
      <div class="sec-head"><strong>TOP DONADORES POR PARTICIPANTE</strong><span>Top 5 de cada concursante</span></div>
      <div id="participantDonors"></div>
    </aside>
  </section>

  <!-- Full Analytics View -->
  <section class="analysis-view" id="analysisView">
    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">USD POR HORA (UTC) <span id="hourlyMeta">Baseline 0</span></div>
        <div id="hourlyChart"></div>
      </div>
      <div class="an-block">
        <div class="an-title">DETECTOR DE PICOS (VENTANA 5 MIN) <span>≥ $50 o ≥ 4 SC de una cuenta</span></div>
        <div id="spikesList"></div>
      </div>
    </div>

    <div class="an-block" style="border-right:none">
      <div class="an-title">COMPARATIVA: CHAT ORGÁNICO vs SUPER CHATS EN VIVO vs TABLA OFICIAL <span id="offMeta">Cargando corte oficial...</span></div>
      <div class="cmp-head">
        <span>PARTICIPANTE</span>
        <span class="r">CHAT %</span>
        <span class="r">SC VIVO %</span>
        <span class="r cmp-hide-m">OFICIAL %</span>
        <span class="r">OFIC. PTS</span>
      </div>
      <div id="cmpRows"></div>
    </div>

    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">DESGLOSE POR MONEDA / PAÍS <span>Convertido con FX en vivo</span></div>
        <div id="currList"></div>
      </div>
      <div class="an-block">
        <div class="an-title">MEMBRESÍAS Y REGALOS <span id="memMeta">0 nuevas · 0 regaladas</span></div>
        <div id="memList"></div>
      </div>
    </div>

    <div class="an-block" style="border-right:none;border-bottom:none">
      <div class="an-title">ESTADO DE ALERTAS, AUDITORÍA Y DIRECTOS <span>Configurables vía env vars en Render</span></div>
      <div class="status-row" id="integGrid"></div>
      <div id="auditReasons" style="margin-top:12px;font-family:var(--font-mono);font-size:11px;color:var(--muted)"></div>
    </div>
  </section>

  <!-- Alofoke Insults View -->
  <section class="insult-view" id="insultsView">
    <div class="insult-stats">
      <div class="insult-stat"><div class="sum-label">Total detectados</div><div class="sum-val sm" id="insStatAll">0</div></div>
      <div class="insult-stat"><div class="sum-label">Chat en vivo</div><div class="sum-val sm" id="insStatChat">0</div></div>
      <div class="insult-stat"><div class="sum-label">Super Chats</div><div class="sum-val sm" id="insStatSc">0</div></div>
    </div>
    <div class="sec-head"><strong>REGISTRO DE INSULTOS / CRÍTICAS A ALOFOKE</strong><span>Ataques a Alofoke, Foke, Santiago Matías o producción</span></div>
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
  const d = new Date(utcStr.replace(" UTC", "Z").replace(" ", "T"));
  return isNaN(d) ? utcStr : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function setView(v) {
  currentView = v;
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  const mg = document.getElementById("mainGrid");
  const dv = document.getElementById("donorsView");
  const av = document.getElementById("analysisView");
  const iv = document.getElementById("insultsView");
  mg.classList.add("hidden"); dv.classList.remove("active"); av.classList.remove("active"); iv.classList.remove("active");
  if (v === "donors") dv.classList.add("active");
  else if (v === "analysis") av.classList.add("active");
  else if (v === "insults") iv.classList.add("active");
  else { mg.classList.remove("hidden"); mg.setAttribute("data-mobile-tab", v === "feed" ? "feed" : "ranking"); }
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

function renderHourlyChart(series) {
  if (!series || !series.length) return `<div class="empty" style="padding:12px 0">Esperando datos horarios...</div>`;
  const maxV = Math.max(...series.map(x => x.usd), 1);
  const w = 640, h = 150, padB = 22, padT = 14, innerH = h - padB - padT;
  const gap = 4, bw = Math.max(8, (w - gap * series.length) / series.length);
  const bars = series.map((pt, i) => {
    const bh = Math.max(2, (pt.usd / maxV) * innerH);
    const x = i * (bw + gap);
    const y = padT + (innerH - bh);
    const fill = pt.usd === maxV ? "#e10600" : "#71717a";
    const lbl = pt.hour.slice(11, 13) + "h";
    return `<g><rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" fill="${fill}" rx="1"/>`
      + (series.length <= 16 || i % 2 === 0 ? `<text x="${(x + bw/2).toFixed(1)}" y="${h-6}" text-anchor="middle" fill="#8a8a93" font-family="IBM Plex Mono" font-size="9">${lbl}</text>` : "")
      + `</g>`;
  }).join("");
  document.getElementById("hourlyMeta").textContent = `Pico $${maxV.toFixed(2)} · Baseline 0`;
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" role="img" aria-label="USD por hora">
    <line x1="0" y1="${padT}" x2="${w}" y2="${padT}" stroke="#252529" stroke-width="1"/>
    <line x1="0" y1="${padT + innerH/2}" x2="${w}" y2="${padT + innerH/2}" stroke="#1b1b1f" stroke-width="1"/>
    <line x1="0" y1="${padT + innerH}" x2="${w}" y2="${padT + innerH}" stroke="#252529" stroke-width="1"/>
    ${bars}
  </svg>`;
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

  const totalUsd = Number(d.total_usd_equiv != null ? d.total_usd_equiv : 0);
  const otherTot = Object.entries(d.totals_by_currency || {}).filter(([k]) => k !== "USD");
  const fxSrc = d.fx && d.fx.source ? d.fx.source : "fx";
  document.getElementById("totalUsd").textContent = money(totalUsd);
  document.getElementById("otherCurr").textContent = otherTot.length
    ? "Incl. " + otherTot.map(([k,v]) => `${k} ${v}`).join(" · ") + ` (${fxSrc})`
    : `${d.total_chat_actions.toLocaleString("en-US")} mensajes leídos`;

  document.getElementById("totalSc").textContent = d.total_superchats.toLocaleString("en-US");
  document.getElementById("avgSc").textContent = `Promedio ${money(d.total_superchats > 0 ? totalUsd / d.total_superchats : 0)}`;

  const lb = d.leaderboard || [];
  const lead = lb[0] && (lb[0].usd > 0 || lb[0].count > 0) ? lb[0] : null;
  document.getElementById("leaderName").textContent = lead ? lead.participant.toUpperCase() : "—";
  document.getElementById("leaderSub").textContent = (lead && lb[1]) ? `${money(lead.usd)} · +${money(lead.usd - lb[1].usd)} vs #2` : "Esperando envíos";

  const gTop = (d.global_top_donors || [])[0];
  document.getElementById("topDonorGlobal").textContent = gTop ? gTop.author : "—";
  document.getElementById("topDonorSub").textContent = gTop ? `${money(gTop.usd)} · ${gTop.count} SC · ${gTop.primary_participant}` : `${d.total_chat_actions.toLocaleString("en-US")} msgs`;

  const ins = d.alofoke_insults || { total: 0, chat: 0, superchat: 0, recent: [] };
  document.getElementById("insultTotal").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insultSub").textContent = `${ins.chat || 0} chat · ${ins.superchat || 0} SC`;

  const subs = d.subscribers || {};
  const subsEl = document.getElementById("subsVal");
  const subsSub = document.getElementById("subsSub");
  const subsCell = document.getElementById("subsCell");
  if (subs.count) {
    subsEl.textContent = Number(subs.count).toLocaleString("en-US");
    const dl = Number(subs.delta || 0);
    const dlTxt = dl > 0 ? `▲ +${dl.toLocaleString("en-US")}` : (dl < 0 ? `▼ ${dl.toLocaleString("en-US")}` : "0");
    const dlColor = dl > 0 ? "#4ade80" : (dl < 0 ? "#f87171" : "var(--muted)");
    const apiTxt = subs.api_count ? `API ${(subs.api_count / 1e6).toFixed(2)}M` : "";
    const tag = subs.is_estimate ? "est." : "oficial";
    subsSub.innerHTML = `<span style="color:${dlColor}">${esc(dlTxt)}</span> · ${esc(apiTxt)} ${esc(tag)}`;
    subsCell.title = `Fuente: ${subs.source || "—"} | Vistas: ${subs.views ? Number(subs.views).toLocaleString("en-US") : "—"} | Videos: ${subs.videos || "—"} | Actualizado: ${subs.updated_at || "—"}`;
  } else {
    subsEl.textContent = "—";
    subsSub.textContent = subs.error ? "Reintentando..." : "Consultando...";
  }
  document.getElementById("insStatAll").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insStatChat").textContent = Number(ins.chat || 0).toLocaleString("en-US");
  document.getElementById("insStatSc").textContent = Number(ins.superchat || 0).toLocaleString("en-US");

  const insList = (ins.recent || []).filter(it => !q || (it.author||"").toLowerCase().includes(q) || (it.term||"").toLowerCase().includes(q) || (it.message||"").toLowerCase().includes(q));
  document.getElementById("insultsList").innerHTML = insList.length
    ? insList.map(it => `<div class="insult-item"><div class="insult-top"><span style="display:inline-flex;align-items:center;gap:6px"><span class="insult-src">${esc(it.source)}</span><span class="insult-term">${esc(it.term)}</span><span style="color:var(--ink)">${esc(it.author)}</span></span><span class="feed-time">${fmtTime(it.timestamp)}</span></div><p class="feed-msg">${esc(it.message)}</p></div>`).join("")
    : `<div class="empty">Aún no se han detectado insultos o críticas dirigidas a Alofoke / producción.</div>`;

  // Leaderboard
  const maxUsd = Math.max(lead ? lead.usd : 0, 1);
  const filteredLb = lb.filter(x => {
    if (statusFilter === "active" && x.eliminated) return false;
    if (statusFilter === "out" && !x.eliminated) return false;
    if (!q) return true;
    return x.participant.toLowerCase().includes(q) || (x.top_donors || []).some(dn => dn.author.toLowerCase().includes(q));
  });

  const rowsHtml = filteredLb.map(x => {
    const realIdx = lb.indexOf(x);
    const isLeader = realIdx === 0 && x.usd > 0;
    const isTop3 = realIdx < 3 && x.usd > 0;
    const isOpen = expanded.has(x.participant);
    const barW = x.usd > 0 ? Math.max(2, (x.usd / maxUsd * 100)).toFixed(1) : "0";
    const gap = isLeader || x.usd === 0 ? "—" : "-" + money(lead.usd - x.usd).replace(".00","");
    const otherStr = fmtOther(x.other);
    const td = x.top_donor;
    const whalePct = Number(x.whale_pct || 0);
    const isWhale = whalePct >= 65 && x.usd >= 20;
    const tdText = td ? `Top: <b>${esc(td.author)}</b> · ${money(td.usd)} (${whalePct.toFixed(0)}%)` : (x.chat_mentions > 0 ? `${x.chat_mentions} menc. en chat` : "Sin donaciones");
    const dMax = td ? Math.max(td.usd, 1) : 1;
    const outTag = x.eliminated ? `<span class="out-badge">OUT</span>` : "";
    const whaleTag = isWhale ? `<span class="whale-badge">BALLENA</span>` : "";

    const drawerBody = (x.top_donors && x.top_donors.length)
      ? x.top_donors.map((dn, idx) => `<div class="d-row ${idx === 0 ? "d-first" : ""}"><span class="d-rank">${String(idx+1).padStart(2,"0")}</span><span class="d-author">${esc(dn.author)}</span><div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/dMax*100).toFixed(1):0}%"></div></div><span class="d-sc">${dn.count} SC</span><span class="d-usd">${money(dn.usd)}</span></div>`).join("")
      : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Aún no hay Super Chats registrados para ${esc(x.participant)}.</div>`;

    return `<div class="p-item ${isLeader?"leader":(isTop3?"top3":"")} ${x.eliminated?"elim":""} ${isOpen?"open":""}">
      <button class="p-row" type="button" onclick="toggleRow('${esc(x.participant)}')" aria-expanded="${isOpen}">
        <span class="pos">${String(realIdx+1).padStart(2,"0")}</span>
        <span class="name-col">
          <span class="p-name">${esc(x.participant)}${outTag}${whaleTag}<span class="chev">${isOpen?"▾":"▸"}</span></span>
          <span class="p-topdonor">${tdText}</span>
        </span>
        <div class="track"><div class="fill" style="width:${barW}%"></div></div>
        <span class="num-sc">${x.count}</span>
        <span class="num-pct">${Number(x.share_pct||0).toFixed(1)}%</span>
        <span class="num-gap">${gap}</span>
        <span class="num-usd">${money(x.usd)}${otherStr?`<span class="num-other">${esc(otherStr)}</span>`:""}</span>
        <span class="m-donor-line">${x.count} SC · ${Number(x.share_pct||0).toFixed(1)}% · ${tdText}</span>
      </button>
      <div class="donor-drawer">
        <div class="drawer-title">
          <span>TOP DONADORES · ${esc(x.participant.toUpperCase())}</span>
          <span>Concentración #1: ${whalePct.toFixed(0)}% · ${x.unique_donors||0} cuentas · ${x.chat_mentions||0} menc. chat</span>
        </div>
        ${drawerBody}
      </div>
    </div>`;
  }).join("");

  const u = d.unassigned;
  let uHtml = "";
  if (u && u.count > 0 && statusFilter === "all" && (!q || "sin asignar".includes(q) || (u.top_donors||[]).some(dn => dn.author.toLowerCase().includes(q)))) {
    const isOpen = expanded.has("Sin asignar");
    const uBar = u.usd > 0 ? Math.max(2, (u.usd / maxUsd * 100)).toFixed(1) : "0";
    const uMax = u.top_donor ? Math.max(u.top_donor.usd, 1) : 1;
    const uDrawer = (u.top_donors||[]).map((dn, idx) => `<div class="d-row"><span class="d-rank">${String(idx+1).padStart(2,"0")}</span><span class="d-author">${esc(dn.author)}</span><div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/uMax*100).toFixed(1):0}%"></div></div><span class="d-sc">${dn.count} SC</span><span class="d-usd">${money(dn.usd)}</span></div>`).join("");
    uHtml = `<div class="p-item unassigned ${isOpen?"open":""}"><button class="p-row" type="button" onclick="toggleRow('Sin asignar')" aria-expanded="${isOpen}"><span class="pos">—</span><span class="name-col"><span class="p-name">Sin asignar<span class="chev">${isOpen?"▾":"▸"}</span></span><span class="p-topdonor">Sin texto, múltiples o generales</span></span><div class="track"><div class="fill" style="width:${uBar}%"></div></div><span class="num-sc">${u.count}</span><span class="num-pct">${Number(u.share_pct||0).toFixed(1)}%</span><span class="num-gap">—</span><span class="num-usd">${money(u.usd)}</span><span class="m-donor-line">${u.count} SC · Generales / múltiples</span></button><div class="donor-drawer"><div class="drawer-title"><span>DONADORES SIN ASIGNAR</span><span>${(u.top_donors||[]).length} cuenta(s)</span></div>${uDrawer}</div></div>`;
  }
  document.getElementById("lbRows").innerHTML = rowsHtml + uHtml;

  // Live Feed
  const reasonLabels = { team: "#team", apoyo: "apoyo", mencion_unica: "mención", emoji: "emoji", aproximado: "aprox.", multi_mencion: "múltiple", negativo: "negativo", vacio: "sin texto", sin_nombre: "general" };
  const recent = (d.recent || []).filter(s => !q || (s.author||"").toLowerCase().includes(q) || (s.participant||"").toLowerCase().includes(q) || (s.message||"").toLowerCase().includes(q));
  document.getElementById("feedCount").textContent = `${recent.length} envíos`;
  document.getElementById("feedList").innerHTML = recent.length
    ? recent.map(s => {
        const usdEq = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
        const isFx = (s.currency || "USD").toUpperCase() !== "USD" && usdEq > 0;
        const isLeadTag = lead && s.participant === lead.participant;
        const rTxt = reasonLabels[s.match_reason] || "";
        return `<div class="feed-item ${usdEq >= 25 ? "big" : ""}">
          <div class="feed-top">
            <span class="feed-amt">${esc(s.amount_text)}${isFx?` <span style="font-family:var(--font-mono);font-size:11px;font-weight:500;color:var(--muted)">≈ ${money(usdEq)} USD</span>`:""}</span>
            <span class="feed-time" title="${esc(s.timestamp)}">${fmtTime(s.timestamp)}</span>
          </div>
          <div class="feed-mid">
            <span class="feed-author">${esc(s.author)}</span>
            <span style="display:inline-flex;align-items:center;gap:6px;flex-shrink:0">
              ${rTxt?`<span style="font-family:var(--font-mono);font-size:9.5px;color:var(--muted)">${esc(rTxt)}</span>`:""}
              <span class="feed-target ${isLeadTag?"lead":""}">${esc(s.participant)}</span>
            </span>
          </div>
          ${s.message ? `<p class="feed-msg">${esc(s.message)}</p>` : ""}
        </div>`;
      }).join("")
    : `<div class="empty">Esperando Super Chats en el directo actual...</div>`;

  // Top Donors
  const gList = (d.global_top_donors || []).filter(g => !q || g.author.toLowerCase().includes(q) || g.primary_participant.toLowerCase().includes(q));
  const gMax = gList[0] ? Math.max(gList[0].usd, 1) : 1;
  document.getElementById("globalDonors").innerHTML = gList.length
    ? gList.map((g, i) => `<div class="g-row"><span class="pos">${String(i+1).padStart(2,"0")}</span><div class="g-who"><div class="g-author">${esc(g.author)}</div><div class="g-break">${esc((g.breakdown||[]).map(b=>`${b.participant}: ${money(b.usd)}`).join(" · "))}</div></div><div class="d-track"><div class="d-fill" style="width:${g.usd>0?Math.max(4,g.usd/gMax*100).toFixed(1):0}%;background:${i===0?'var(--accent)':'var(--bar-top)'}"></div></div><span class="d-sc">${g.count} SC</span><span class="d-usd">${money(g.usd)}</span></div>`).join("")
    : `<div class="empty">Sin donadores registrados todavía.</div>`;

  const pCards = lb.filter(x => x.count > 0 && (!q || x.participant.toLowerCase().includes(q) || x.top_donors.some(dn => dn.author.toLowerCase().includes(q))));
  document.getElementById("participantDonors").innerHTML = pCards.length
    ? pCards.map(x => {
        const localMax = x.top_donor ? Math.max(x.top_donor.usd, 1) : 1;
        return `<div class="p-donors-card"><div class="p-donors-head"><h3>${esc(x.participant)}${x.eliminated?' <span class="out-badge">OUT</span>':''}</h3><span>${money(x.usd)} · #1: ${Number(x.whale_pct||0).toFixed(0)}%</span></div>${x.top_donors.slice(0,5).map((dn, idx) => `<div class="d-row"><span class="d-rank">${String(idx+1).padStart(2,"0")}</span><span class="d-author">${esc(dn.author)}</span><div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/localMax*100).toFixed(1):0}%"></div></div><span class="d-sc">${dn.count} SC</span><span class="d-usd">${money(dn.usd)}</span></div>`).join("")}</div>`;
      }).join("")
    : `<div class="empty">Cuando lleguen Super Chats asignados aparecerán aquí.</div>`;

  // Analysis View
  document.getElementById("hourlyChart").innerHTML = renderHourlyChart(d.hourly_series || []);
  const spikes = d.spikes || [];
  document.getElementById("spikesList").innerHTML = spikes.length
    ? spikes.map(sp => `<div style="padding:8px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><b style="color:#fca5a5">${esc(sp.participant)}</b> · ${esc(sp.reason)} <span style="color:var(--muted)">(${fmtTime(sp.timestamp)})</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin picos bruscos detectados en ventanas de 5 minutos.</div>`;

  const off = d.official || {};
  document.getElementById("offMeta").textContent = off.cut_title ? `Corte oficial: ${off.cut_title} · ${d.total_chat_mentions||0} menc. chat gratis` : (off.error || "Cargando...");
  const cmpItems = [...lb].filter(x => x.usd > 0 || x.chat_mentions > 0 || x.official_pts > 0).sort((a,b) => (b.usd - a.usd) || (b.chat_mentions - a.chat_mentions) || (b.official_pts - a.official_pts));
  document.getElementById("cmpRows").innerHTML = cmpItems.slice(0, 26).map(x => `
    <div class="cmp-row">
      <span class="cmp-name">${esc(x.participant)}${x.eliminated?'<span class="out-badge">OUT</span>':''}</span>
      <span class="r">${Number(x.chat_share_pct||0).toFixed(1)}% <span style="color:var(--muted);font-size:9.5px">(${x.chat_mentions||0})</span></span>
      <span class="r">${Number(x.share_pct||0).toFixed(1)}%</span>
      <span class="r cmp-hide-m">${Number(x.official_share_pct||0).toFixed(1)}%</span>
      <span class="r">${x.official_pts ? x.official_pts.toLocaleString("en-US") : "—"}</span>
    </div>`).join("");

  const cbs = d.currency_breakdown || [];
  document.getElementById("currList").innerHTML = cbs.length
    ? cbs.map(c => `<div class="d-row" style="grid-template-columns:52px minmax(0,1fr) 90px 58px"><span class="d-rank" style="color:var(--ink)">${esc(c.currency)}</span><span class="d-author">${Number(c.original).toLocaleString("en-US",{maximumFractionDigits:2})}</span><span class="d-usd">${money(c.usd_equiv)}</span><span class="d-sc">${Number(c.share_pct).toFixed(1)}%</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin monedas registradas.</div>`;

  const mem = d.memberships || { total: 0, gifted: 0, recent: [] };
  const gf = d.gifts || { total: 0, top_types: [], recent: [] };
  document.getElementById("memMeta").textContent = `${mem.total} nuevas · ${mem.gifted} regaladas · ${gf.total} gifts`;
  const memRows = (mem.recent && mem.recent.length)
    ? mem.recent.slice(0, 8).map(m => `<div style="padding:7px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><span class="insult-src">${esc(m.type)}</span> <b>${esc(m.author)}</b> · <span style="color:var(--muted)">${esc(m.text)}</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted);padding-bottom:6px">Esperando compras o regalos de membresías en el chat en vivo...</div>`;
  const giftSummary = gf.total > 0
    ? `<div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--rule);font-family:var(--font-mono);font-size:10.5px;color:var(--muted)">LIVE GIFTS (${gf.total}): ${(gf.top_types||[]).map(t => `${esc(t.gift)} ×${t.count}`).join(" · ")}</div>`
    : "";
  document.getElementById("memList").innerHTML = memRows + giftSummary;

  const ig = d.integrations || {};
  const aud = d.audit || {};
  const unconvKeys = Object.keys(aud.unconverted_currencies || {});
  document.getElementById("integGrid").innerHTML = `
    <div class="st-tile"><div class="k">MODO DE CHAT</div><div class="v">${esc(aud.chat_mode || "—")}</div></div>
    <div class="st-tile"><div class="k">TICKER SC RECUPERADOS</div><div class="v">${Number(aud.ticker_superchats || 0)}</div></div>
    <div class="st-tile"><div class="k">SUSCRIPTORES (FUENTE)</div><div class="v">${esc(subs.source || "—")}</div></div>
    <div class="st-tile"><div class="k">SUPABASE (POSTGRES)</div><div class="v ${ig.supabase?'':'off'}">${ig.supabase ? 'ACTIVO' : 'Pendiente (env var)'}</div></div>
    <div class="st-tile"><div class="k">TELEGRAM / DISCORD</div><div class="v ${(ig.telegram||ig.discord)?'':'off'}">${ig.telegram?'TG ':''}${ig.discord?'DC':''}${(!ig.telegram&&!ig.discord)?'Pendiente':''}</div></div>
    <div class="st-tile"><div class="k">AUTO-CAMBIO DIRECTO</div><div class="v">${(d.stream_history||[]).length} stream(s) · c/4 min</div></div>
    <div class="st-tile"><div class="k">ALERTA MONTO MÍN.</div><div class="v">$${Number(ig.alert_min_usd||50).toFixed(0)} USD · ${ig.alerts_sent||0} enviadas</div></div>
    <div class="st-tile"><div class="k">FX EN VIVO</div><div class="v">${esc(fxSrc)}${unconvKeys.length?` · Sin conv: ${esc(unconvKeys.join(","))}`:''}</div></div>`;
  const rcEntries = Object.entries(aud.reason_counts || {}).sort((a,b) => b[1] - a[1]);
  document.getElementById("auditReasons").innerHTML = rcEntries.length
    ? `Auditoría de clasificación: ${rcEntries.map(([k,v]) => `<b style="color:var(--ink)">${esc(reasonLabels[k]||k)}</b> ${v}`).join(" · ")} · Sin asignar c/texto: <b style="color:${(aud.unassigned_with_text||0)>0?'#fca5a5':'var(--ink)'}">${aud.unassigned_with_text||0}</b> · <a href="/api/audit" target="_blank" style="color:var(--ink-soft);text-decoration:underline">/api/audit</a>`
    : "";
}

async function refresh() {
  try {
    const r = await fetch("/api/stats", { cache: "no-store" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    render(await r.json());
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
        elif self.path.startswith("/api/audit"):
            st = build_stats()
            audit_payload = {
                "video_id": st["video_id"],
                "total_superchats": st["total_superchats"],
                "total_usd_equiv": st["total_usd_equiv"],
                "subscribers": st["subscribers"],
                "audit": st["audit"],
                "gifts": st["gifts"],
                "fx": st["fx"],
            }
            body = json.dumps(audit_payload, ensure_ascii=False, indent=2).encode("utf-8")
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
    ts = threading.Thread(target=subscriber_loop, daemon=True)
    ts.start()
    with ThreadedTCPServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"Alofoke Super Chat Tracker listening on port {PORT}", flush=True)
        httpd.serve_forever()
