import collections
import csv
import datetime
import difflib
import gzip
import hashlib
import hmac
import http.server
import io
import json
import os
import queue
import re
import socketserver
import struct
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import zlib

CHANNEL_LIVE_URL = os.environ.get("YT_LIVE_URL", "https://www.youtube.com/@Alofokeradioshow/live")
CHANNEL_ID = os.environ.get("YT_CHANNEL_ID", "UCvDvBAOuJIHKWK59duvM0JQ")
FALLBACK_VIDEO_ID = os.environ.get("YT_VIDEO_ID", "Dxi1CRQMQZo")
OFFICIAL_TABLAS_URL = os.environ.get("OFFICIAL_TABLAS_URL", "https://miraquienva.com/tablas/")
PORT = int(os.environ.get("PORT", "8080"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
LOG_FILE = os.path.join(DATA_DIR, "superchats.jsonl")
SEED_FILE = os.path.join(BASE_DIR, "seed_superchats.jsonl")
RD_TZ = datetime.timezone(datetime.timedelta(hours=-4))  # Santo Domingo AST (no DST)

# Optional external integrations via env vars (no secrets in repo)
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
ALERT_MIN_USD = float(os.environ.get("ALERT_MIN_USD", "50"))
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
HOURLY_DIGEST = os.environ.get("HOURLY_DIGEST", "true").lower() in ("1", "true", "yes")

CURRENCY_REGIONS = {
    "USD": "EE. UU. / Intl", "DOP": "Rep. Dom.", "EUR": "Europa", "BRL": "Brasil",
    "ARS": "Argentina", "COP": "Colombia", "MXN": "México", "CLP": "Chile",
    "PEN": "Perú", "CAD": "Canadá", "GBP": "Reino Unido", "HNL": "Honduras",
    "GTQ": "Guatemala", "CRC": "Costa Rica", "NIO": "Nicaragua", "PAB": "Panamá",
    "PYG": "Paraguay", "UYU": "Uruguay", "BOB": "Bolivia", "AED": "Emiratos",
    "SAR": "Arabia Saudita", "QAR": "Qatar", "CHF": "Suiza", "AUD": "Australia",
    "NZD": "N. Zelanda", "JPY": "Japón", "KRW": "Corea", "HKD": "Hong Kong",
    "SGD": "Singapur", "TWD": "Taiwán", "CNY": "China", "PHP": "Filipinas",
    "INR": "India", "ILS": "Israel", "TRY": "Turquía", "PLN": "Polonia",
    "SEK": "Suecia", "NOK": "Noruega", "DKK": "Dinamarca", "ZAR": "Sudáfrica",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+999",
}

PARTICIPANTS = [
    (
        "Edward Cruz",
        [
            "edward", "eduard", "edwar", "eduar", "eduwar", "edwuar", "edwwrd", "edwyal", "edwad", "edual",
            "edwards", "eduards", "edwardcruz", "eduardcruz", "edwardmusic",
            "chucky33", "chucky", "chuki", "chuky", "team sal", "team salt",
        ],
        [
            "teamedward", "teameduard", "teamedwar", "teameduar", "teameduwar", "teamedwards",
            "teamchucky", "teamchuki", "teamedwardmusic", "edwardcruz", "edwardmusic",
            "teamsal", "teamsalt", "teensal", "sal",
        ],
    ),
    (
        "Pouzi",
        [
            "pouzi", "pouzii", "pouzzi", "pouzzy", "pozzi", "pozzy", "pousi", "pousii", "pousy", "pousie",
            "poussi", "pousey", "pouzy", "pouci", "pouce", "poisi", "pauzi", "pauci", "puizi",
            "ponzi", "ponci", "ponzy", "ponsi", "puzi", "pou", "pouziiuwu",
        ],
        [
            "teampou", "teampouzi", "teampouzii", "teampouzzi", "teampousy", "teampousi",
            "teampauzi", "teampauci", "teampau", "teampouziiuwu", "pouzii", "pouzi", "pouzzi",
            "pau",
        ],
    ),
    (
        "Bororo",
        ["bororo", "bororos", "boro", "vororo", "eltalbororo"],
        ["teambororo", "teamboro", "teameltalbororo", "veloahibororo"],
    ),
    (
        "Valu Valcarcel",
        ["valu", "vanessa", "valcarcel", "valucita", "valucarcel", "vanessavalcarcel", "valuvalcarcel", "leopardo", "leopardos"],
        ["teamleopardo", "teamleopardos", "teamvalu", "teamvanessa", "teamvalcarcel", "valuvalcarcel"],
    ),
    (
        "Placi",
        ["placi", "plasi", "placy", "placido", "placid", "placip", "placioficial"],
        ["teamplaci", "teamplasi", "teamplacy", "teamplacido", "teamplacioficial", "placioficial"],
    ),
    (
        "Davis Flow",
        [
            "davis", "davids", "daivis", "deivis", "dayvis", "dabis", "dabip",
            "david", "devid", "delvi", "davie", "daviz", "davy", "davi", "daivi", "daibi",
            "deivi", "deivy", "deibi", "devis", "deyvi", "deyvis", "deybi", "deybis", "deyby", "deiby",
            "davisflow", "davidsflow", "daivisflow", "deivisflow", "dayvisflow", "dabisflow", "davidflow",
            "david flow", "devis flow", "devid flow", "davi flow", "daivi flow", "deybi flow", "deyby flow",
            "deiby flow", "deivi flow", "deyvi flow", "dabip flow", "david flou", "david folw", "deiby flor",
            "eldavisflow", "leones", "leoncito", "leonsito", "leonsitos",
        ],
        [
            "teamdavisflow", "teamsdavisflow", "teamdavidsflow", "teamdaivisflow", "teamdeivisflow", "teamdayvisflow",
            "teamdavidflow", "teamdavidfow", "teamdaviflow", "teamdevisflow", "teamdeybi",
            "teamdavis", "teamdavids", "teamdavid", "teamdaivis", "teamdeivis", "teamdayvis",
            "teamleon", "teamleones", "teamleoncito", "davisflow", "davidsflow", "daivisflow",
            "deivisflow", "eldavisflow", "davidflow", "leon", "leoncito", "leonsitos",
        ],
    ),
    (
        "Kerry Kambell",
        ["kerry", "keri", "kambell", "kampbell", "campbell", "kerrykambell", "kerrycampbell"],
        ["teamkerry", "teamkambell", "kerrykambell"],
    ),
    (
        "Hector Poncelas",
        ["hector", "poncelas", "poncela", "ponce", "pomcelas", "ponccias", "ector", "hetor", "hectol", "hponcelas", "hectorponcelas", "team espana", "espana"],
        ["teamponcelas", "teampomcelas", "teamponce", "teamhector", "hectorponcelas", "hponcelas", "ponce", "teamespana", "espana"],
    ),
    (
        "Alondra Carvajal",
        ["alondra", "alondiri", "londy", "londi", "londyyu", "carvajal", "alondracarvajal"],
        ["teamlondy", "teamlondi", "teamalondra", "alondracarvajal"],
    ),
    (
        "Andrea Valdiri",
        ["valdiri", "valdiris", "valdi", "andrea", "andreavaldiri", "lavaldiri"],
        ["teamvaldiri", "teamvaldiris", "teamvaldi", "teamandrea", "andreavaldiri"],
    ),
    (
        "Nesi PR",
        ["nesi", "nesipr", "nessy", "nessi", "nesy", "necy", "neci"],
        ["teamnesi", "teamnesipr", "nesipr"],
    ),
    (
        "Genesis Escorihuela",
        ["genesis", "gennesis", "gennesise", "genesise", "genessie", "genesiscosculluela", "escorihuela", "genesisescorihuela"],
        ["teamgennesise", "teamgenesise", "teamgennesis", "teamgenesis", "teamescorihuela", "genesisescorihuela"],
    ),
    (
        "Serpiente Venenosa",
        ["serpiente", "venenosa", "serpientevenenosa"],
        ["teamserpiente", "teamvenenosa", "serpientevenenosa"],
    ),
    (
        "Masha",
        ["masha", "macha", "masaha", "lamasha"],
        ["teammasha", "teammacha", "teamlamasha", "lamasha"],
    ),
    (
        "Manuel Conet",
        ["manuel", "conet", "conett", "conect", "manuelconet"],
        ["teamconet", "teamconect", "teammanuel", "manuelconet"],
    ),
    (
        "Carlos Montesquieu",
        ["montesquieu", "montesquie", "montesquiu", "carlos", "carlo", "saltamontes", "saltamonte", "elsaltamontes"],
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

# Unambiguous team emojis verified empirically from 12,721 live Super Chats
PARTICIPANT_EMOJIS = [
    ("Edward Cruz", ("🧂", ":salt:")),
    ("Davis Flow", ("🦁",)),      # 499 vs 2 (99.4% precision)
    ("Pouzi", ("🦀",)),           # 46 vs 0 (100% precision)
    ("Hector Poncelas", ("🇪🇸",)), # 104 vs 7 (93.7% precision, user confirmed Team España = Hector)
]

# Precompiled high-speed regex tables (30x faster than per-call re.search/re.escape)
_ALNUM_RE = re.compile(r"[a-zA-Z0-9]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_SPLIT_ALPHA_NUM_RE = re.compile(r"([a-z])(\d)|(\d)([a-z])")
_HASHTAG_RE = re.compile(r"#([a-z0-9_]+)")
_SQUEEZE3_RE = re.compile(r"([a-z])\1{2,}")
_SQUEEZE2_RE = re.compile(r"([a-z])\1+")
_TEAM_PFX = r"(?:team+|teem+|tean+|tiam|tem+|tim+|tin|geam|teap|tea|teen|ten)"
_TEAM_STRIP_RE = re.compile(r"^(?:team+|teem+|tean+|tiam|tem+|tim+|tin|geam|teap|teen|tea)([a-z]{4,})$")
_ESPANA_ORIGIN_RE = re.compile(r"\b(?:desde|en|de)\s+$")
_ESPANA_TEAM_CTX_RE = re.compile(r"\b(?:team+|teem+|tean+|tiam|tem+|tim+|tin|geam|voy\s+a(?:\s+ti)?|activo|arriba|vamos|voto\s+por|fuerza|apoyo)\s+(?:a\s+|para\s+)?$")
_SUPP_PFX = (
    r"(?:para|arriba|apoyo(?:\s+\w+){0,2}\s+(?:a|para)|te\s+apoyo|firme\s+con|"
    r"fuerza|dale|gana|viva|aguante|contigo|estamos\s+contigo|te\s+amamos|te\s+queremos|"
    r"voto\s+(?:por|para)|todo\s+por|salud(?:os|a)\s+(?:a|para)|bendiciones\s+(?:a|para)|"
    r"vamos\s+(?:con|arriba)|mi\s+gallo(?:\s+es)?)\s+"
)
_SUPP_NEG_BEFORE_RE = re.compile(r"\b(?:no|nunca|ni|jamas)\s*(?:hay|es|le|la|lo|les)?\s*$")
_SUPP_NO_VERB_RE = re.compile(r"\bno\s+(?:apoy|vot|envi|crean|le\s+den)")
_NEG_BEFORE_RE = re.compile(
    r"\b(?:fuera|contra|saquen\s+a|eliminen\s+a|odian?\s+a|no\s+crean\s+(?:a|en)|no\s+apoyen\s+a|"
    r"no\s+voten\s+(?:por|a)|no\s+envien\s+(?:super\s*chats?\s+)?(?:a|para)|vamos\s+por|alejate\s+de|lejos\s+de)\s*$"
)
_NEG_AFTER_RE = re.compile(r"^\s*(?:es\s+fals[oa]|es\s+mal[oa]|es\s+hipocrita|me\s+cae\s+mal|no\s+sirve|no\s+merece|afuera|fuera|pa\s+fuera)\b")

# Spanish phonetic encoder + bounded Damerau-Levenshtein (catches misspellings, swaps, v/b, s/z/c, h, y/i, ch/sh)
_PH_GU_RE = re.compile(r"gu([ei])")
_PH_G_RE = re.compile(r"g([ei])")
_PH_CE_RE = re.compile(r"c([ei])")
_PH_TRANS = str.maketrans({"v": "b", "z": "s", "k": "c", "q": "c", "y": "i", "w": "u", "x": "s"})


def es_phonetic(word):
    w = _SQUEEZE2_RE.sub(r"\1", word.lower())
    w = w.replace("ph", "f").replace("qu", "c").replace("ll", "i").replace("ch", "x")
    w = _PH_GU_RE.sub(r"g\1", w)
    w = _PH_G_RE.sub(r"j\1", w)
    w = _PH_CE_RE.sub(r"s\1", w)
    w = w.replace("h", "")
    w = w.translate(_PH_TRANS)
    return _SQUEEZE2_RE.sub(r"\1", w)


def damerau_le(a, b, max_d=2):
    """Bounded Optimal String Alignment (Damerau-Levenshtein) distance; returns >max_d when exceeded."""
    la, lb = len(a), len(b)
    if abs(la - lb) > max_d:
        return max_d + 1
    if a == b:
        return 0
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev2 = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        ai = a[i - 1]
        row_min = i
        for j in range(1, lb + 1):
            bj = b[j - 1]
            cost = 0 if ai == bj else 1
            val = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and ai == b[j - 2] and a[i - 2] == bj:
                val = min(val, prev2[j - 2] + 1)
            curr[j] = val
            if val < row_min:
                row_min = val
        if row_min > max_d:
            return max_d + 1
        prev2 = prev
        prev = curr
    return prev[lb]


# Common Spanish / chat words that must never fuzzy-match a contestant name
_FUZZY_STOPWORDS = frozenset({
    "para", "pero", "peso", "piso", "paso", "pasa", "pase", "pozo", "pausa", "pavo", "pago", "palo", "pato",
    "poco", "poca", "poder", "podia", "podemos", "pobre", "poner", "ponte", "pongo", "punto", "puntos", "puede",
    "puedo", "pueblo", "puerta", "puerto", "puesto", "puro", "pura", "puso", "porfa", "porque", "prima", "primo",
    "prisa", "probar", "pronto", "prueba", "plaza", "plata", "playa", "plato", "placa", "plana", "plano", "pleito",
    "pluma", "plomo", "plazo", "planeta", "planes", "placer", "casa", "caso", "cosa", "casi", "cuba", "cola",
    "como", "cama", "cara", "caro", "cerca", "chico", "chica", "chile", "circo", "claro", "clases", "calle",
    "campo", "canta", "cargo", "carro", "corro", "corra", "correr", "gorro", "forro", "morro", "tarro", "borra",
    "borro", "borrar", "borracho", "borracha", "conos", "conoce", "conocer", "conecta", "conectar", "conectado",
    "cuenta", "cuentas", "cuento", "cuanto", "cuarto", "cuida", "cuidado", "culpa", "curso", "cuerpo", "dale",
    "dame", "dando", "dato", "dado", "dano", "debe", "deben", "deber", "debil", "decir", "deja", "deje", "dejes",
    "desde", "despues", "dime", "dile", "dios", "dice", "dije", "dias", "duda", "dudas", "duro", "dura", "dulce",
    "duena", "dueno", "donde", "dolar", "dolares", "edwin", "enero", "entra", "entre", "envio", "equipo", "eres",
    "error", "esta", "este", "esto", "estos", "estas", "estar", "estan", "estoy", "estilo", "estado", "espana",
    "espanol", "espanola", "europa", "falta", "falso", "falsa", "fama", "favor", "fecha", "feliz", "fiesta",
    "final", "firme", "flow", "foke", "foque", "fondo", "forma", "frente", "fuego", "fuera", "fuerza", "futuro",
    "ganar", "ganas", "gallo", "gente", "gordo", "gorda", "gracias", "grande", "grito", "grupo", "grinch", "guapo",
    "guapa", "habla", "hace", "hacen", "hacer", "hacia", "hasta", "hecho", "hechos", "hermano", "hermana", "hola",
    "hombre", "hora", "horas", "igual", "isla", "jamas", "jefe", "juego", "juega", "jugar", "junto", "junta",
    "lado", "largo", "larga", "lejos", "lento", "lenta", "libre", "linda", "lindo", "lista", "listo", "llama",
    "llega", "llego", "lleva", "llora", "loco", "loca", "lucha", "lugar", "lunes", "madre", "mala", "malo", "malas",
    "malos", "mami", "manda", "mando", "manos", "mano", "marca", "marco", "masa", "masas", "marcha", "mancha",
    "masha", "mayor", "mejor", "menor", "menos", "mente", "mesa", "miedo", "mierda", "mientras", "mira", "mismo",
    "misma", "modo", "momento", "monte", "mucha", "mucho", "mueble", "mujer", "mundo", "musica", "nacio", "nacion",
    "nada", "nadie", "nariz", "negra", "negro", "nena", "nene", "nina", "nino", "ninos", "noche", "nombre", "normal",
    "notas", "novia", "novio", "nueva", "nuevo", "nueve", "nunca", "otros", "otras", "padre", "pagar", "pais",
    "palos", "palomo", "paloma", "papa", "papi", "pares", "paris", "parte", "pasar", "patio", "patria", "pecho",
    "pedir", "pelea", "pelo", "pena", "peor", "perder", "perdon", "perro", "perra", "pieza", "piensa", "pierde",
    "pinta", "pista", "quedo", "queda", "quedan", "quema", "quien", "quiere", "quiero", "quita", "quito", "rabia",
    "radio", "rapido", "razon", "real", "recta", "regalo", "regia", "reina", "resto", "rico", "rica", "risa",
    "risas", "ritmo", "robar", "robo", "rompe", "ropa", "ruido", "sabe", "saben", "sabes", "sabor", "sacar", "saca",
    "saquen", "salen", "salir", "salio", "salsa", "salta", "salto", "salud", "saluda", "saludo", "saludos", "salva",
    "salve", "salvo", "sangre", "santo", "santa", "santos", "segun", "seguir", "selva", "semana", "senor", "senora",
    "sentir", "serio", "seria", "show", "siempre", "siete", "sigan", "sigue", "siguen", "silla", "simple", "sino",
    "sirve", "sitio", "sobre", "socio", "sola", "solo", "solita", "solos", "somos", "sonar", "sopa", "sube", "subir",
    "sucia", "sucio", "suelta", "suelo", "suena", "sueno", "suerte", "sufre", "super", "susto", "suya", "suyo",
    "tabla", "taco", "tapa", "tarde", "tarea", "tasa", "taza", "team", "techo", "tema", "temas", "tener", "tengo",
    "terco", "texto", "tiempo", "tienda", "tiene", "tienes", "tierra", "tigre", "tiran", "tirar", "tiro", "tocar",
    "toda", "todas", "todo", "todos", "toma", "tomar", "tonto", "toque", "toro", "torre", "trago", "trampa",
    "tranqui", "trato", "triste", "truco", "tuvo", "unico", "unica", "unido", "unir", "usar", "usted", "ustedes",
    "vaca", "vacio", "vago", "vaina", "vale", "valen", "valer", "vales", "valio", "valle", "valor", "vamos",
    "vario", "vaso", "vayan", "vean", "veces", "vecino", "vecina", "vela", "vemos", "venga", "vengan", "venir",
    "venta", "verdad", "verde", "vete", "viaje", "vicio", "vida", "video", "vieja", "viejo", "viene", "viento",
    "villa", "vista", "visto", "viva", "vive", "vivo", "vivos", "voces", "volar", "volver", "vota", "votar",
    "voten", "voto", "votos", "vuelve", "vuelvo", "yate", "zona", "zorro", "zorra", "alofoke", "alofoque",
    "santiago", "matias", "caravana", "aguinaldo", "burlado", "burlados", "navidad", "cuba", "cubano", "cubana",
    "honduras", "guatemala", "salvador", "nicaragua", "panama", "colombia", "argentina", "mexico", "peru",
    "ecuador", "venezuela", "miami", "bronx", "brooklyn", "jersey", "chicago", "texas", "boston", "america",
    "saludes", "salvame", "vales", "pausa", "pauta", "punto", "salga", "salgo", "saldo", "salon", "salto",
    "edito", "eduardo", "hectarea", "victoria", "andres", "carla", "karla", "maria", "marta", "martha", "carlos",
    "poncho", "ponte", "pones", "ponen", "ponga", "porche", "portal", "posta", "pollo", "pobre", "polvo",
    "necio", "necia", "negro", "negra", "nervio", "nieto", "nieve", "nivel", "norma", "notas", "nueva",
    "mesmo", "mismo", "metro", "mitad", "monchy", "mucha", "mucho", "mudos", "burla", "broma", "digna",
    "digno", "dicha", "dicho", "divas", "doble", "dulce", "edicion", "elena", "esposa", "falta", "farsa",
    "firma", "flora", "fobia", "fotos", "frase", "fruta", "gafas", "ganga", "garra", "gastos", "gatos",
    "genial", "genio", "gesto", "globo", "golpe", "gorda", "gordo", "gozar", "gracia", "grado", "grano",
    "grave", "grito", "guapa", "guapo", "guerra", "gusto", "habia", "hablo", "hijas", "hijos", "humor",
    "ideas", "imita", "indio", "india", "joven", "joyas", "juicio", "julio", "junto", "justo", "kilos",
    "labio", "ladra", "lagos", "lanza", "lavar", "lazo", "leche", "lecho", "legal", "letra", "leyes",
    "lidia", "limon", "linea", "lleno", "lloro", "logro", "lonja", "lucha", "lucir", "luces", "macho",
    "magia", "malla", "manga", "manta", "manto", "marcos", "marea", "mareo", "matan", "matar", "media",
    "medio", "melón", "melon", "menta", "mente", "metas", "micro", "miles", "mimar", "minas", "miran",
    "mirar", "modos", "mojar", "molde", "moler", "monas", "monos", "moral", "morir", "mosca", "motor",
    "mover", "mozo", "mudos", "muere", "mueve", "multa", "muro", "nadar", "natas", "naves", "nidos",
    "nina", "nino", "noble", "noite", "norte", "novia", "nubes", "nuevo", "obvio", "ocupa", "odian",
    "oficio", "oigan", "ojala", "ondas", "opina", "opino", "orden", "oreja", "otros", "oveja", "pacto",
    "pagan", "pague", "pajas", "palma", "pampa", "panel", "panes", "panza", "papas", "papel", "pared",
    "pardo", "pares", "parir", "parque", "parto", "pasas", "pasen", "pasto", "patas", "patea", "pausa",
    "peaje", "pecar", "pecas", "pegar", "peine", "pelar", "pelea", "pelis", "pelos", "penas", "peras",
    "perla", "pesar", "pesas", "pesca", "pesos", "peste", "peto", "piano", "picar", "piden", "pides",
    "piede", "pilas", "pilla", "pinos", "pinta", "pinto", "pisar", "pisos", "pitos", "pizca", "plaga",
    "plano", "plata", "plato", "playa", "plaza", "pleno", "pluma", "poder", "poema", "poeta", "polen",
    "pollo", "pomo", "ponte", "popa", "porra", "porte", "posar", "poses", "posta", "potro", "pozos",
    "prado", "presa", "preso", "prima", "primo", "prisa", "profe", "pulga", "pulpo", "pulso", "punta",
    "puros", "pusto", "putas", "putos", "queja", "quema", "queso", "quita", "racha", "raices", "ramos",
    "ranas", "rango", "rapaz", "rara", "raras", "raros", "rasca", "ratas", "ratos", "rayas", "rayos",
    "recto", "redes", "regla", "reino", "reloj", "remar", "remos", "renta", "reses", "resta", "retar",
    "retos", "reves", "rezar", "riego", "rifa", "rimas", "riñon", "ritmo", "rival", "robas", "roble",
    "rocas", "rodar", "rogar", "rollo", "rompa", "ronda", "ropas", "rosca", "rosas", "rotas", "rotos",
    "rubia", "rubio", "rueda", "ruido", "rumba", "rumbo", "rumor", "rutas", "sabio", "sabia", "sacos",
    "sacro", "sagas", "salas", "saldo", "salen", "salga", "salir", "salon", "salsa", "salta", "salto",
    "salva", "salvo", "sanas", "sanos", "santos", "sapos", "saque", "sarten", "satan", "secar", "secos",
    "sedas", "sello", "selva", "senda", "senos", "seres", "seria", "serio", "sesos", "setas", "sexos",
    "sidra", "sierra", "siete", "siglo", "signo", "silla", "simil", "sinos", "sitio", "sobra", "sobre",
    "socia", "socio", "sodas", "sogas", "soles", "solta", "sombra", "sonda", "sopa", "sopla", "sordo",
    "sorte", "suave", "suben", "subir", "sucio", "sudan", "sudor", "suela", "suelo", "sueno", "suero",
    "sufre", "suiza", "sumas", "sumar", "sumas", "susto", "sutil", "tabla", "tacos", "tacto", "talla",
    "talon", "tanda", "tanque", "tanto", "tapas", "tarde", "tarea", "tarro", "tasas", "tazas", "techo",
    "tejas", "telas", "temas", "temer", "temor", "tenis", "tenso", "terca", "terco", "texto", "tibia",
    "tibio", "tienta", "tigre", "timon", "tinta", "tipos", "tiran", "tirar", "tiros", "tiza", "toalla",
    "tocan", "tocar", "tomas", "tomar", "tonos", "tonta", "tonto", "topes", "toque", "toros", "torpe",
    "torre", "torta", "tosco", "total", "traba", "traen", "traer", "traga", "trago", "traje", "trama",
    "trapo", "trata", "trato", "traza", "trece", "trenes", "trepa", "tribu", "trigo", "tripa", "trono",
    "tropa", "trote", "trozo", "truco", "tubos", "tumba", "tunas", "turco", "turno", "tutor", "tuyas",
    "tuyos", "ubica", "ultim", "unida", "unido", "union", "untar", "urnas", "usado", "usura", "vacas",
    "vacia", "vacio", "vagar", "vagos", "vaina", "valer", "vales", "valia", "valle", "valor", "vamos",
    "vapor", "varas", "vario", "varon", "vasos", "vayas", "veces", "velar", "velas", "veloz", "vemos",
    "venas", "vence", "venda", "vende", "venga", "venia", "venir", "venta", "verbo", "verde", "verga",
    "verja", "verso", "verte", "vetar", "viaja", "viaje", "vicio", "vidas", "video", "vieja", "viejo",
    "vigas", "vigor", "villa", "vinos", "viral", "virus", "visas", "visor", "vista", "visto", "vital",
    "viuda", "viudo", "vivan", "vivir", "vivos", "vocal", "voces", "volar", "volca", "votos", "vuela",
    "vuelo", "yemas", "yerno", "yunta", "zafra", "zanja", "zarpa", "zebra", "zonas", "zorro", "zorra",
    "zurdo", "zurda", "misma", "dinos", "salud", "chato", "china", "chino", "chulo", "chula", "pobre",
    "pucha", "mucho", "mucha", "ducha", "fecha", "ficha", "hecha", "hecho", "leche", "lucha", "mecha",
    "pecho", "techo", "dicha", "bicho", "nicho", "cacho", "pacho", "tacho", "ancho", "gancho", "rancho",
    "cancha", "plancha", "ponche", "lonche", "broche", "coche", "noche", "hacha", "racha", "tacha",
    "facha", "gacha", "macha", "convct", "convicta", "deysi", # macha intentionally allowed!
}) - {"macha", "edward", "eduard", "hector", "carlos", "manuel", "victor", "vanessa", "andrea", "david", "davis", "pouzi", "valu", "nesi", "placi", "bororo", "salma", "elsa", "rony", "monchy", "kerry", "londy", "alondra", "genesis", "valdiri", "conet", "supremo", "ponce", "poncelas", "mellas", "espana"}

# Build canonical fuzzy/phonetic dictionaries (never include bare "espana"/"sal"/"pau"/"leon")
_EXCLUDE_FROM_FUZZY = {"espana", "sal", "pau", "leon", "team sal", "team salt", "team espana", "3030"}
FUZZY_TARGETS = sorted({
    (_SQUEEZE2_RE.sub(r"\1", _kw), _pname)
    for _pname, _wkws, _ in PARTICIPANTS
    for _kw in _wkws
    if " " not in _kw and len(_kw) >= 4 and _kw not in _EXCLUDE_FROM_FUZZY
})
# Keep phonetic map only for unambiguous codes (1 participant per phonetic code!)
_ph_buckets = {}
for _kw_sq, _pname in FUZZY_TARGETS:
    if len(_kw_sq) < 5:
        continue
    _ph = es_phonetic(_kw_sq)
    if len(_ph) >= 4:
        _ph_buckets.setdefault(_ph, set()).add(_pname)
_PHONETIC_MAP = {k: next(iter(v)) for k, v in _ph_buckets.items() if len(v) == 1}
_FUZZY_LONG = [(k, p) for k, p in FUZZY_TARGETS if len(k) >= 7]
_FUZZY_MED = [(k, p) for k, p in FUZZY_TARGETS if 5 <= len(k) <= 6]
_FUZZY_SHORT = [(k, p) for k, p in FUZZY_TARGETS if len(k) == 4]

_COMPILED_PARTICIPANTS = []
for _pname, _wkws, _tkws in PARTICIPANTS:
    _team_cores = sorted({
        (k[4:].strip() if k.startswith("team ") else k)
        for k in _wkws
        if (k[4:].strip() if k.startswith("team ") else k)
    } | {
        t[4:] for t in _tkws if t.startswith("team") and t[4:]
    }, key=len, reverse=True)
    # Match "sal+" specifically for elongated "#team salllll"
    _team_pats = [re.escape(c) for c in _team_cores]
    if _pname == "Edward Cruz":
        _team_pats.append(r"sal+")
    _team_re = re.compile(r"(?<![a-z0-9])" + _TEAM_PFX + r"\s*(?:" + "|".join(_team_pats) + r")(?![a-z0-9])")

    _supp_words = sorted({k for k in _wkws if not k.startswith("team ")}, key=len, reverse=True)
    _alt_words = "|".join(re.escape(k) for k in _supp_words)
    _supp_re = re.compile(_SUPP_PFX + r"(?:" + _alt_words + r")(?![a-z0-9])")
    _ment_re = re.compile(r"(?<![a-z0-9])(?:" + _alt_words + r")(?![a-z0-9])")
    _tag_set = set(_tkws) | {re.sub(r"[^a-z0-9]", "", k) for k in _wkws if not k.startswith("team ")}
    # Keep short ambiguous words out of bare hashtag lookup unless explicitly in _tkws
    _long_ment_words = sorted({k for k in _supp_words if len(k) >= 4}, key=len, reverse=True)
    _sq2_re = re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(_SQUEEZE2_RE.sub(r"\1", k)) for k in _long_ment_words) + r")(?![a-z0-9])") if _long_ment_words else None
    _COMPILED_PARTICIPANTS.append((_pname, _team_re, _supp_re, _ment_re, _sq2_re, _tag_set))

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
    "likes": None,
    "viewers": None,
    "viewers_peak": None,
    "marathon_start": None,
    "stream_title": None,
    "source": None,
    "is_estimate": True,
    "updated_at": None,
    "error": None,
    "last_persist_ts": 0.0,
    "last_meta_ts": 0.0,
    "last_daily_ts": 0.0,
    "daily_history": [],  # official daily rows since pre-show/Day 1 from SocialBlade tRPC
    "history": [],  # list of {"t": epoch, "count": int, "likes": int|None, "viewers": int|None}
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
    "last_poll_epoch": 0.0,
    "last_error": None,
    "total_chat_actions": 0,
    "started_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    "started_epoch": time.time(),
    "stream_history": [],
    "superchats": [],
    "seen_ids": set(),
    "seed_sigs": {},           # (author, amount_text, msg) -> list of epoch floats (dedup ticker on restart)
    "seen_chat_ids": BoundedSeenSet(50000),
    "seen_member_ids": BoundedSeenSet(15000),
    "seen_gift_ids": BoundedSeenSet(25000),
    "seen_insult_ids": BoundedSeenSet(10000),
    "overrides": {},  # superchat_id -> participant
    "donor_profiles": {},      # author_channel_id -> profile dict
    "donor_by_author": {},     # author handle -> author_channel_id
    "donor_queued": set(),     # channel IDs currently queued or checked this session
    "chat_mode": "—",
    "ticker_superchats": 0,
    "replay_superchats": 0,
    "gifts_total": 0,
    "gifts_by_type": {},
    "gifts_hourly": {},        # (bucket_hour, gift) -> count
    "gifts_dirty": set(),      # set of (bucket_hour, gift) pending Supabase upsert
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
    "events": [],              # leader changes / day switches / notable events
    "gaps": [],                # polling gaps > 60s
    "last_spike_key": {},
    "last_leader": None,
    "supabase_loaded": False,
    "supabase_last_error": None,
    "supabase_last_sync": None,
    "alerts_sent": 0,
    "backfill_status": None,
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
        _supabase_post_async(
            "official_cuts",
            {"cut_id": cut_id, "cut_title": cut_title, "total_pts": total_pts, "data": pts_map,
             "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
            prefer="resolution=merge-duplicates,return=minimal",
        )
    except Exception as exc:
        with OFFICIAL_LOCK:
            OFFICIAL_STATE["error"] = str(exc)
            OFFICIAL_STATE["last_fetch_ts"] = now - 1500


def classify_participant(message):
    if not message:
        return "Sin asignar", "vacio"

    has_alnum = bool(_ALNUM_RE.search(message))
    low = strip_accents(message.lower())
    spaced_raw = _NON_ALNUM_RE.sub(" ", low)
    spaced = _SPLIT_ALPHA_NUM_RE.sub(r"\1\3 \2\4", spaced_raw)
    sq3 = _SQUEEZE3_RE.sub(r"\1", spaced)
    sq2 = _SQUEEZE2_RE.sub(r"\1", spaced)
    hashtags = {re.sub(r"[^a-z0-9]", "", h) for h in _HASHTAG_RE.findall(low)}

    if has_alnum:
        # Pass 1a: Explicit #Team<name>, typo'd team prefix (tem/tim/teem/tiam/tin/teen/geam/tea), or direct #<name> hashtag
        team_hits = []
        for name, team_re, _, _, _, tag_set in _COMPILED_PARTICIPANTS:
            earliest = 10**9
            m = team_re.search(spaced)
            if m:
                earliest = m.start()
            elif sq3 != spaced:
                m3 = team_re.search(sq3)
                if m3:
                    earliest = m3.start()
            if hashtags:
                matched_tags = (hashtags & tag_set)
                if matched_tags:
                    for tk in matched_tags:
                        pos = low.find("#" + tk)
                        if pos < 0:
                            pos = low.find(tk)
                        if pos >= 0 and pos < earliest:
                            earliest = pos
                        elif earliest == 10**9:
                            earliest = 0
                else:
                    for h in hashtags:
                        hs3 = _SQUEEZE3_RE.sub(r"\1", h)
                        if hs3 in tag_set:
                            pos = low.find("#" + h)
                            if pos < 0:
                                pos = low.find(h)
                            earliest = min(earliest, pos if pos >= 0 else 0)
                            break
            if earliest < 10**9:
                team_hits.append((earliest, name))
        if team_hits:
            team_hits.sort(key=lambda x: x[0])
            return team_hits[0][1], "team"

        # Pass 1b: Positive support phrases (with tightened local negation guard)
        support_hits = []
        for name, _, supp_re, _, _, _ in _COMPILED_PARTICIPANTS:
            earliest = 10**9
            for text_src in ((spaced,) if sq3 == spaced else (spaced, sq3)):
                for m in supp_re.finditer(text_src):
                    ctx_before = text_src[max(0, m.start() - 18):m.start()]
                    if _SUPP_NEG_BEFORE_RE.search(ctx_before) or _SUPP_NO_VERB_RE.search(ctx_before):
                        continue
                    if name == "Hector Poncelas" and m.group(0).endswith("espana") and _ESPANA_ORIGIN_RE.search(ctx_before):
                        continue
                    if m.start() < earliest:
                        earliest = m.start()
                if earliest < 10**9:
                    break
            if earliest < 10**9:
                support_hits.append((earliest, name))
        if support_hits:
            support_hits.sort(key=lambda x: x[0])
            return support_hits[0][1], "apoyo"

        # Pass 2: General mentions with negative-context filtering, origin guard for "España", and multi-mention guard
        mentioned = {}
        negated = set()
        for name, _, _, ment_re, _, _ in _COMPILED_PARTICIPANTS:
            text_src = spaced
            positions = [(m.start(), m.end(), m.group(0)) for m in ment_re.finditer(text_src)]
            if not positions and sq3 != spaced:
                text_src = sq3
                positions = [(m.start(), m.end(), m.group(0)) for m in ment_re.finditer(text_src)]
            if not positions:
                continue
            valid_pos = []
            for st, en, grp in positions:
                before = text_src[max(0, st - 32):st]
                # Guard: "Saludos desde España" / "en España" must NOT auto-assign to Hector unless explicit team/support cue
                if name == "Hector Poncelas" and grp == "espana":
                    if _ESPANA_ORIGIN_RE.search(before) and not _ESPANA_TEAM_CTX_RE.search(before):
                        continue
                valid_pos.append((st, en))
            if not valid_pos:
                continue
            is_neg_all = True
            for st, en in valid_pos:
                before = text_src[max(0, st - 32):st]
                after = text_src[en:min(len(text_src), en + 32)]
                if not (_NEG_BEFORE_RE.search(before) or _NEG_AFTER_RE.search(after)):
                    is_neg_all = False
                    break
            if is_neg_all:
                negated.add(name)
            else:
                mentioned[name] = valid_pos[0][0]

        if len(mentioned) == 1:
            return next(iter(mentioned.keys())), "mencion_unica"
        if len(mentioned) >= 2:
            return "Sin asignar", "multi_mencion"
        if negated:
            return "Sin asignar", "negativo"

        # Pass 2a: Doubled-letter squeeze fallback (e.g. pouzzi -> pouzi, nesii -> nesi, valuu -> valu)
        if sq2 != spaced:
            sq_hits = [name for name, _, _, _, sq2_re, _ in _COMPILED_PARTICIPANTS if sq2_re and sq2_re.search(sq2)]
            if len(sq_hits) == 1:
                return sq_hits[0], "mencion_unica"

    # Pass 2b: Verified unambiguous team emojis (🧂 Edward Cruz, 🦁 Davis Flow, 🦀 Pouzi, 🇪🇸 Hector Poncelas)
    emoji_hits = {name for name, tokens in PARTICIPANT_EMOJIS if any(tok in low for tok in tokens)}
    if len(emoji_hits) == 1:
        # Don't credit 🇪🇸 alone when preceded by "desde España"
        only_name = next(iter(emoji_hits))
        if not (only_name == "Hector Poncelas" and "desde espana" in spaced):
            return only_name, "emoji"

    if not has_alnum:
        return "Sin asignar", "vacio"

    # Pass 3: Spanish Phonetic + Bounded Damerau-Levenshtein misspelling detector
    # (catches swaps like edwrad/dvaid/puozi, phonetic typos like posci/ponzu/devi, & glued #teapouziii)
    raw_toks = spaced.split()
    cands = []
    for idx, t in enumerate(raw_toks):
        if len(t) < 4 or t.isdigit():
            continue
        prev_t = raw_toks[idx - 1] if idx > 0 else ""
        explicit_ctx = prev_t in ("team", "teem", "tean", "tiam", "tem", "tim", "tin", "geam", "teap", "teen", "tea") or ("#" + t in low)
        tsq = _SQUEEZE2_RE.sub(r"\1", t)
        # Strip glued team prefix (#teapouziii -> pouziii -> pouzi)
        sm = _TEAM_STRIP_RE.match(tsq)
        if sm:
            cands.append((sm.group(1), True))
        if tsq not in _FUZZY_STOPWORDS:
            cands.append((tsq, explicit_ctx))

    ph_hits = {}
    for tok, is_ctx in cands:
        if len(tok) < 4 or tok in _FUZZY_STOPWORDS:
            continue
        # 3a: Exact Spanish phonetic match O(1)
        if len(tok) >= 5:
            p_ph = _PHONETIC_MAP.get(es_phonetic(tok))
            if p_ph:
                ph_hits[p_ph] = max(ph_hits.get(p_ph, 0), 3)
                continue
        # 3b: Bounded Damerau-Levenshtein OSA (transpositions = cost 1!)
        best_p, best_score = None, 0
        if len(tok) >= 6:
            for kw, pname in _FUZZY_LONG:
                d = damerau_le(tok, kw, 2)
                if d <= 2 and (d == 1 or len(kw) >= 8 or es_phonetic(tok) == es_phonetic(kw) or d * 4 <= len(kw)):
                    sc = 10 - d
                    if sc > best_score:
                        best_p, best_score = pname, sc
        if not best_p and len(tok) >= 4:
            for kw, pname in _FUZZY_MED:
                d = damerau_le(tok, kw, 1)
                if d <= 1:
                    sc = 9 - d
                    if sc > best_score:
                        best_p, best_score = pname, sc
        if not best_p and is_ctx and len(tok) >= 4:
            for kw, pname in _FUZZY_SHORT:
                d = damerau_le(tok, kw, 1)
                if d <= 1:
                    sc = 8 - d
                    if sc > best_score:
                        best_p, best_score = pname, sc
        if best_p:
            ph_hits[best_p] = max(ph_hits.get(best_p, 0), best_score)

    if len(ph_hits) == 1:
        return next(iter(ph_hits.keys())), "aproximado"
    if len(ph_hits) >= 2:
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


def _stable_id(prefix, *parts):
    h = hashlib.sha256("|".join(str(p or "") for p in parts).encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{h}"


def _to_iso_utc(ts_str):
    try:
        return datetime.datetime.fromtimestamp(_parse_ts(ts_str), tz=datetime.timezone.utc).isoformat()
    except Exception:
        return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _parse_any_ts(val):
    if not val:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    try:
        if s.endswith(" UTC"):
            return _parse_ts(s)
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def record_insult(source, author, message, term, timestamp=None, persist=True, item_id=None):
    ts = timestamp or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    iid = item_id or _stable_id("ins", source, author, ts[:16], message[:100])
    if iid in STATE["seen_insult_ids"]:
        return
    STATE["seen_insult_ids"].add(iid)
    if source == "SuperChat":
        STATE["alofoke_insults_sc"] += 1
    else:
        STATE["alofoke_insults_chat"] += 1
    STATE["alofoke_insults_recent"].append({
        "id": iid, "timestamp": ts, "source": source, "author": author or "Anónimo", "term": term, "message": message,
    })
    if len(STATE["alofoke_insults_recent"]) > 150:
        STATE["alofoke_insults_recent"] = STATE["alofoke_insults_recent"][-150:]
    if persist:
        _supabase_post_async(
            "alofoke_insults",
            {"id": iid, "ts": _to_iso_utc(ts), "source": source, "author": author or "Anónimo", "term": term, "message": message[:1000]},
            prefer="resolution=ignore-duplicates,return=minimal",
        )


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


def _supabase_headers(prefer=None):
    hdrs = {"apikey": SUPABASE_KEY}
    # Legacy JWT keys require Authorization: Bearer; new sb_secret_/sb_publishable_ keys
    # must NOT be sent in Authorization: Bearer or Supabase rejects them with "Invalid JWT".
    if SUPABASE_KEY and not SUPABASE_KEY.startswith(("sb_secret_", "sb_publishable_")):
        hdrs["Authorization"] = f"Bearer {SUPABASE_KEY}"
    if prefer:
        hdrs["Prefer"] = prefer
    return hdrs


def _http_request_json(url, payload, method="POST", extra_headers=None):
    hdrs = dict(HEADERS)
    hdrs["Content-Type"] = "application/json"
    if extra_headers:
        hdrs.update(extra_headers)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}


def _supabase_post_async(table, payload, prefer="resolution=ignore-duplicates,return=minimal", method="POST", query=""):
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    def _run():
        try:
            url = f"{SUPABASE_URL}/rest/v1/{table}{query}"
            _http_request_json(url, payload, method=method, extra_headers=_supabase_headers(prefer))
            with STATE_LOCK:
                STATE["supabase_last_sync"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                STATE["supabase_last_error"] = None
        except Exception as exc:
            with STATE_LOCK:
                STATE["supabase_last_error"] = f"{table}: {exc}"
    threading.Thread(target=_run, daemon=True).start()


def _supabase_fetch_all(path_query, page_size=1000, max_rows=50000):
    hdrs = _supabase_headers()
    out = []
    offset = 0
    sep = "&" if "?" in path_query else "?"
    while offset < max_rows:
        url = f"{SUPABASE_URL}/rest/v1/{path_query}{sep}limit={page_size}&offset={offset}"
        rows = json.loads(http_get(url, extra_headers=hdrs))
        if not isinstance(rows, list) or not rows:
            break
        out.extend(rows)
        if len(rows) < page_size:
            break
        offset += page_size
    return out


def supabase_load():
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    try:
        # 1. Manual overrides first so they apply on ingest
        try:
            ov_rows = _supabase_fetch_all("participant_overrides?select=*", max_rows=5000)
            with STATE_LOCK:
                for ov in ov_rows:
                    if ov.get("superchat_id") and ov.get("participant"):
                        STATE["overrides"][ov["superchat_id"]] = ov["participant"]
        except Exception:
            pass

        # 2. All Super Chats (paginated)
        sc_rows = _supabase_fetch_all("superchats?select=*&order=timestamp.asc", max_rows=50000)
        with STATE_LOCK:
            for item in sc_rows:
                _ingest_item(item, from_db=True)

        # 3. Last 24h channel telemetry (subscribers / likes / viewers)
        try:
            cutoff_iso = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
            cm_rows = _supabase_fetch_all(f"channel_metrics?select=*&ts=gte.{cutoff_iso}&order=ts.asc", max_rows=3000)
            if cm_rows:
                hist = []
                for r in cm_rows:
                    ep = _parse_any_ts(r.get("ts"))
                    if ep and r.get("subscribers"):
                        hist.append({
                            "t": int(ep),
                            "count": int(r["subscribers"]),
                            "likes": int(r["likes"]) if r.get("likes") is not None else None,
                            "viewers": int(r["viewers"]) if r.get("viewers") is not None else None,
                        })
                if hist:
                    with SUBS_LOCK:
                        SUBS_STATE["history"] = hist[-2880:]
                        SUBS_STATE["start_count"] = hist[0]["count"]
                        last_h = hist[-1]
                        if SUBS_STATE["count"] is None:
                            SUBS_STATE["count"] = last_h["count"]
                        if SUBS_STATE["likes"] is None and last_h.get("likes") is not None:
                            SUBS_STATE["likes"] = last_h["likes"]
                        peaks = [h["viewers"] for h in hist if h.get("viewers")]
                        if peaks:
                            SUBS_STATE["viewers_peak"] = max(peaks)
        except Exception:
            pass

        # 4. Recent insults, memberships, gift rollups, gaps, streams, latest official cut
        try:
            ins_rows = _supabase_fetch_all("alofoke_insults?select=*&order=ts.desc", max_rows=200)
            with STATE_LOCK:
                for r in reversed(ins_rows):
                    ep = _parse_any_ts(r.get("ts"))
                    ts_s = datetime.datetime.fromtimestamp(ep, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC") if ep else ""
                    record_insult(r.get("source", "Chat"), r.get("author", "Anónimo"), r.get("message", ""), r.get("term", ""), ts_s, persist=False, item_id=r.get("id"))
        except Exception:
            pass

        try:
            mem_rows = _supabase_fetch_all("memberships?select=*&order=ts.desc", max_rows=200)
            with STATE_LOCK:
                for r in reversed(mem_rows):
                    mid = r.get("id")
                    if not mid or mid in STATE["seen_member_ids"]:
                        continue
                    STATE["seen_member_ids"].add(mid)
                    ep = _parse_any_ts(r.get("ts"))
                    ts_s = datetime.datetime.fromtimestamp(ep, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC") if ep else ""
                    cnt = int(r.get("count") or 1)
                    if r.get("type") == "Regalo":
                        STATE["gifted_memberships_total"] += cnt
                    else:
                        STATE["memberships_total"] += cnt
                    STATE["memberships_recent"].append({
                        "timestamp": ts_s, "type": r.get("type", "Membresía"), "author": r.get("author", "Anónimo"), "text": r.get("text", ""),
                    })
                STATE["memberships_recent"] = STATE["memberships_recent"][-60:]
        except Exception:
            pass

        try:
            gr_rows = _supabase_fetch_all("gift_rollups?select=*&order=bucket_hour.desc", max_rows=2000)
            with STATE_LOCK:
                for r in gr_rows:
                    bh = r.get("bucket_hour")
                    gf = r.get("gift")
                    ct = int(r.get("count") or 0)
                    if bh and gf and ct > 0:
                        key = (bh, gf)
                        if key not in STATE["gifts_hourly"]:
                            STATE["gifts_hourly"][key] = ct
                            STATE["gifts_by_type"][gf] = STATE["gifts_by_type"].get(gf, 0) + ct
                            STATE["gifts_total"] += ct
        except Exception:
            pass

        try:
            gp_rows = _supabase_fetch_all("stream_gaps?select=*&order=started_at.desc", max_rows=50)
            with STATE_LOCK:
                STATE["gaps"] = [
                    {
                        "video_id": r.get("video_id"),
                        "started_at": r.get("started_at"),
                        "ended_at": r.get("ended_at"),
                        "duration_sec": int(r.get("duration_sec") or 0),
                        "reason": r.get("reason", ""),
                    }
                    for r in reversed(gp_rows)
                ]
        except Exception:
            pass

        try:
            st_rows = _supabase_fetch_all("streams?select=*&order=first_seen.asc", max_rows=100)
            with STATE_LOCK:
                STATE["stream_history"] = [
                    {
                        "video_id": r.get("video_id"),
                        "title": r.get("title"),
                        "detected_at": r.get("first_seen"),
                        "last_seen": r.get("last_seen"),
                        "started_at": r.get("started_at"),
                        "replay_backfilled": bool(r.get("replay_backfilled")),
                        "replay_sc_added": int(r.get("replay_sc_added") or 0),
                    }
                    for r in st_rows if r.get("video_id")
                ]
        except Exception:
            pass

        try:
            oc_rows = _supabase_fetch_all("official_cuts?select=*&order=fetched_at.desc", max_rows=1)
            if oc_rows:
                oc = oc_rows[0]
                data_pts = oc.get("data") or {}
                with OFFICIAL_LOCK:
                    if not OFFICIAL_STATE["points"] and data_pts:
                        OFFICIAL_STATE["cut_id"] = oc.get("cut_id")
                        OFFICIAL_STATE["cut_title"] = oc.get("cut_title")
                        OFFICIAL_STATE["total_pts"] = int(oc.get("total_pts") or 0)
                        OFFICIAL_STATE["points"] = data_pts
                        OFFICIAL_STATE["fetched_at"] = oc.get("fetched_at")
        except Exception:
            pass

        try:
            dp_rows = _supabase_fetch_all("donor_profiles?select=*", max_rows=5000)
            with STATE_LOCK:
                for dp in dp_rows:
                    cid = dp.get("author_channel_id")
                    if not cid:
                        continue
                    STATE["donor_profiles"][cid] = dp
                    if dp.get("author"):
                        STATE["donor_by_author"][dp["author"]] = cid
        except Exception:
            pass

        with STATE_LOCK:
            STATE["supabase_loaded"] = True
            STATE["supabase_last_sync"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            STATE["supabase_last_error"] = None
    except Exception as exc:
        with STATE_LOCK:
            STATE["supabase_last_error"] = str(exc)


def supabase_save_async(item):
    payload = {k: item.get(k) for k in ("id", "timestamp", "video_id", "type", "author", "author_channel_id", "amount_text", "amount_val", "currency", "participant", "match_reason", "message", "source")}
    if not payload.get("source"):
        payload["source"] = "chat"
    _supabase_post_async("superchats", payload, prefer="resolution=ignore-duplicates,return=minimal")


DONOR_QUEUE = queue.Queue(maxsize=400)


def _parse_int_metric(txt):
    if not txt:
        return None
    val = _parse_abbreviated_count(txt)
    return int(val) if val is not None else None


def _age_short(days):
    if days is None:
        return ""
    if days >= 365:
        return f"{days // 365}a"
    if days >= 30:
        return f"{days // 30}m"
    return f"{days}d"


def score_donor_profile(author, joined_date, age_days, subs_num, vids_num, views_num, badge_text):
    """Transparent 0-100 account-activity score using public YouTube signals ONLY."""
    score = 30
    signals = []
    if age_days is not None:
        if age_days >= 1825:
            score += 40
        elif age_days >= 730:
            score += 28
        elif age_days >= 365:
            score += 16
        elif age_days >= 90:
            score += 6
        elif age_days >= 30:
            score -= 12
        else:
            score -= 26
        signals.append(f"{joined_date} ({_age_short(age_days)})")
    else:
        signals.append("Fecha oculta")

    if vids_num is not None:
        if vids_num >= 10:
            score += 15
        elif vids_num >= 1:
            score += 8
        signals.append(f"{vids_num:,} vid")
    else:
        signals.append("0 vid públicos")

    if subs_num is not None:
        if subs_num >= 100:
            score += 10
        elif subs_num >= 1:
            score += 5
        signals.append(f"{subs_num:,} subs")

    if views_num is not None and views_num >= 1000:
        score += 5
        signals.append(f"{views_num:,} vistas")

    bl = (badge_text or "").lower()
    is_member = any(k in bl for k in ("member", "miembro"))
    if any(k in bl for k in ("moderator", "moderador", "verified", "verificado")):
        score += 20
        signals.append(badge_text)
    elif is_member:
        score += 10
        signals.append(badge_text)

    if author and (re.match(r"^@user-[a-z0-9]{6,}$", author.lower()) or re.search(r"-[a-z0-9]{3}$", author.lower())):
        score -= 6
        signals.append("handle auto")

    score = max(0, min(100, int(score)))
    if score >= 70:
        label = "ACTIVA"
    elif score >= 45:
        label = "ESTÁNDAR"
    elif score >= 25:
        label = "RECIENTE"
    else:
        label = "NUEVA/RIESGO"
    return score, label, is_member, " · ".join(signals)


def inspect_donor_channel(cid, author="", badge_text=""):
    """Fetch public YouTube /about metadata for a Super Chat sender and return scored profile."""
    if not cid or not cid.startswith("UC"):
        return None
    joined_date = None
    age_days = None
    subs_num = None
    vids_num = None
    views_num = None
    try:
        ab = http_get(f"https://www.youtube.com/channel/{cid}/about", extra_headers={"Accept-Language": "en-US,en;q=0.9"})
        jm = re.search(r'"joinedDateText":\{"content":"([^"]+)"\}', ab) or re.search(r'(Joined [A-Z][a-z]+ \d+, \d{4})', ab)
        if jm:
            raw_j = jm.group(1).strip()
            joined_date = raw_j.replace("Joined ", "Desde ")
            try:
                dt = datetime.datetime.strptime(raw_j.replace("Joined ", ""), "%b %d, %Y").replace(tzinfo=datetime.timezone.utc)
                age_days = max(0, (datetime.datetime.now(datetime.timezone.utc) - dt).days)
            except Exception:
                pass
        sm = re.search(r'"subscriberCountText":"([^"]+)"', ab)
        vm = re.search(r'"videoCountText":"([^"]+)"', ab)
        vwm = re.search(r'"viewCountText":"([^"]+)"', ab)
        if sm:
            subs_num = _parse_int_metric(sm.group(1))
        if vm:
            vids_num = _parse_int_metric(vm.group(1))
        if vwm:
            views_num = _parse_int_metric(vwm.group(1))
    except Exception:
        return None

    score, label, is_member, signals = score_donor_profile(author, joined_date, age_days, subs_num, vids_num, views_num, badge_text)
    prof = {
        "author_channel_id": cid,
        "author": author,
        "joined_date": joined_date,
        "account_age_days": age_days,
        "subscribers_num": subs_num,
        "videos_num": vids_num,
        "views_num": views_num,
        "is_member": is_member,
        "badge_text": badge_text,
        "trust_score": score,
        "trust_label": label,
        "signals": signals,
        "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    return prof


def enqueue_donor_check(cid, author="", badge_text=""):
    if not cid or not cid.startswith("UC"):
        return
    now_ep = time.time()
    with STATE_LOCK:
        existing = STATE["donor_profiles"].get(cid)
        if existing:
            chk_ep = _parse_any_ts(existing.get("checked_at")) or 0
            if (now_ep - chk_ep) < 604800:  # 7 days cache
                return
        if cid in STATE["donor_queued"]:
            return
        STATE["donor_queued"].add(cid)
    try:
        DONOR_QUEUE.put_nowait((cid, author, badge_text))
    except queue.Full:
        pass


def donor_worker_loop():
    while True:
        try:
            cid, author, badge_text = DONOR_QUEUE.get(timeout=5)
        except queue.Empty:
            continue
        try:
            prof = inspect_donor_channel(cid, author, badge_text)
            if prof:
                with STATE_LOCK:
                    STATE["donor_profiles"][cid] = prof
                    if author:
                        STATE["donor_by_author"][author] = cid
                _supabase_post_async("donor_profiles", prof, prefer="resolution=merge-duplicates,return=minimal")
                BROKER.publish("donor", prof)
        except Exception:
            pass
        time.sleep(1.8)  # polite rate limit to avoid YouTube 429


def flush_gift_rollups():
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    with STATE_LOCK:
        dirty = list(STATE["gifts_dirty"])
        if not dirty:
            return
        STATE["gifts_dirty"].clear()
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        batch = [
            {"bucket_hour": bh, "gift": gf, "count": STATE["gifts_hourly"].get((bh, gf), 0), "updated_at": now_iso}
            for bh, gf in dirty
        ]
    _supabase_post_async("gift_rollups", batch, prefer="resolution=merge-duplicates,return=minimal")


_TS_CACHE = {}
_SC_META_CACHE = {}  # sid -> (ep, rd_date, hour_key, norm_msg)


def _parse_ts(ts_str):
    if not ts_str:
        return time.time()
    cached = _TS_CACHE.get(ts_str)
    if cached is not None:
        return cached
    try:
        if len(ts_str) >= 19 and ts_str[4] == "-" and ts_str[7] == "-" and ts_str[13] == ":":
            ep = datetime.datetime(
                int(ts_str[0:4]), int(ts_str[5:7]), int(ts_str[8:10]),
                int(ts_str[11:13]), int(ts_str[14:16]), int(ts_str[17:19]),
                tzinfo=datetime.timezone.utc,
            ).timestamp()
        else:
            ep = datetime.datetime.strptime(ts_str.replace(" UTC", ""), "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp()
    except Exception:
        return time.time()
    if len(_TS_CACHE) > 80000:
        _TS_CACHE.clear()
    _TS_CACHE[ts_str] = ep
    return ep


def _get_sc_meta(s):
    sid = s.get("id")
    meta = _SC_META_CACHE.get(sid) if sid else None
    if meta is not None:
        return meta
    ts = s.get("timestamp", "")
    ep = _parse_ts(ts)
    rd_date = datetime.datetime.fromtimestamp(ep, tz=RD_TZ).strftime("%Y-%m-%d")
    hour_key = ts[:13] + ":00" if len(ts) >= 13 else "N/A"
    msg = s.get("message", "") or ""
    norm_m = _NON_ALNUM_RE.sub(" ", strip_accents(msg.lower())).strip() if msg else ""
    meta = (ep, rd_date, hour_key, norm_m)
    if sid:
        if len(_SC_META_CACHE) > 80000:
            _SC_META_CACHE.clear()
        _SC_META_CACHE[sid] = meta
    return meta


def _ingest_item(item, from_db=False):
    sid = item.get("id")
    if not sid or sid in STATE["seen_ids"]:
        return False
    val, curr = parse_amount(item.get("amount_text", ""))
    if val > 0:
        item["amount_val"] = val
        item["currency"] = curr
    if sid in STATE["overrides"]:
        item["participant"] = STATE["overrides"][sid]
        item["match_reason"] = "manual"
    else:
        p_name, p_reason = classify_participant(item.get("message", ""))
        item["participant"] = p_name
        item["match_reason"] = p_reason
    if not item.get("source"):
        item["source"] = "seed" if not from_db else "db"
    STATE["seen_ids"].add(sid)
    if item.get("source") == "seed" or sid.startswith("bak_"):
        ep = _parse_ts(item.get("timestamp", ""))
        sig_k = (item.get("author", ""), item.get("amount_text", ""), (item.get("message") or "").strip())
        if ep:
            STATE["seed_sigs"].setdefault(sig_k, []).append(ep)
    STATE["superchats"].append(item)
    ins_term = detect_alofoke_insult(item.get("message", ""))
    if ins_term:
        record_insult("SuperChat", item.get("author", ""), item.get("message", ""), ins_term, item.get("timestamp"), persist=not from_db)
    return True


def _supabase_sync_seed_async():
    if not (SUPABASE_URL and SUPABASE_KEY):
        return
    def _run():
        with STATE_LOCK:
            rows = list(STATE["superchats"])
        if not rows:
            return
        hdrs = _supabase_headers(prefer="resolution=ignore-duplicates,return=minimal")
        url = f"{SUPABASE_URL}/rest/v1/superchats"
        batch_sz = 400
        for i in range(0, len(rows), batch_sz):
            chunk = []
            for item in rows[i:i + batch_sz]:
                chunk.append({
                    "id": item.get("id"),
                    "timestamp": item.get("timestamp", ""),
                    "video_id": item.get("video_id") or FALLBACK_VIDEO_ID,
                    "type": item.get("type") or "SuperChat",
                    "author": item.get("author") or "",
                    "amount_text": item.get("amount_text") or "",
                    "amount_val": float(item.get("amount_val") or 0.0),
                    "currency": (item.get("currency") or "USD").upper(),
                    "participant": item.get("participant") or "Sin asignar",
                    "match_reason": item.get("match_reason"),
                    "message": item.get("message") or "",
                    "source": item.get("source") or "seed",
                    "author_channel_id": item.get("author_channel_id"),
                })
            try:
                _http_request_json(url, chunk, method="POST", extra_headers=hdrs)
            except Exception as exc:
                with STATE_LOCK:
                    STATE["supabase_last_error"] = str(exc)[:180]
                return
            time.sleep(0.08)
        with STATE_LOCK:
            STATE["supabase_last_sync"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    threading.Thread(target=_run, daemon=True).start()


def _load_jsonl(path, source_tag="seed"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                it = json.loads(line)
                if not it.get("source"):
                    it["source"] = source_tag
                _ingest_item(it, from_db=(source_tag == "seed"))
            except json.JSONDecodeError:
                pass


def load_existing():
    os.makedirs(DATA_DIR, exist_ok=True)
    # Load Supabase overrides & persisted rows first, then local seed/log (deduped by id)
    supabase_load()
    with STATE_LOCK:
        _load_jsonl(SEED_FILE, source_tag="seed")
        _load_jsonl(LOG_FILE, source_tag="chat")
    # Record initial leader without firing historical alerts
    st = build_stats()
    if st["leaderboard"] and st["leaderboard"][0]["usd"] > 0:
        with STATE_LOCK:
            STATE["last_leader"] = st["leaderboard"][0]["participant"]
    if SUPABASE_URL and SUPABASE_KEY:
        _supabase_sync_seed_async()


def append_superchat(item):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
    supabase_save_async(item)


class SSEBroker:
    """Thread-safe Server-Sent Events pub/sub broker (never blocks producers)."""
    def __init__(self, max_clients=120):
        self._lock = threading.Lock()
        self._clients = []
        self._max_clients = max_clients

    def subscribe(self):
        q = queue.Queue(maxsize=64)
        with self._lock:
            if len(self._clients) >= self._max_clients:
                try:
                    self._clients.pop(0)
                except IndexError:
                    pass
            self._clients.append(q)
        return q

    def unsubscribe(self, q):
        with self._lock:
            try:
                self._clients.remove(q)
            except ValueError:
                pass

    def publish(self, event_name, payload):
        _invalidate_stats_cache()
        msg = f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
        with self._lock:
            clients = list(self._clients)
        for q in clients:
            try:
                q.put_nowait(msg)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(msg)
                except Exception:
                    pass

    def count(self):
        with self._lock:
            return len(self._clients)


_STATS_CACHE_LOCK = threading.Lock()
_STATS_CACHE = {}
_STATS_VER = 0


def _invalidate_stats_cache():
    global _STATS_VER
    with _STATS_CACHE_LOCK:
        _STATS_VER += 1
        _STATS_CACHE.clear()


BROKER = SSEBroker()


def _make_png_icon(size):
    """Pure-stdlib RGBA PNG app icon (#080809 bg, #e10600 broadcast frame + pulsing live square)."""
    w = h = size
    border = max(2, size // 28)
    bar_h = max(6, size // 8)
    cx, cy = w // 2, h // 2 + bar_h // 4
    r_outer = int(size * 0.25)
    r_inner = int(size * 0.14)
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter type 0
        for x in range(w):
            # Default dark studio background
            r, g, b, a = 10, 10, 12, 255
            # Outer thin frame
            if x < border or x >= w - border or y < border or y >= h - border:
                r, g, b = 38, 38, 44
            # Signature crimson broadcast top bar
            if y < bar_h:
                r, g, b = 225, 6, 0
            # Center stylized F1/live beacon (crimson ring + white core)
            dx, dy = x - cx, y - cy
            d2 = dx * dx + dy * dy
            if d2 <= r_outer * r_outer:
                r, g, b = 225, 6, 0
            if d2 <= r_inner * r_inner:
                r, g, b = 243, 243, 241
            # Horizontal scan-bars (representing leaderboard timing tower)
            bw = int(size * 0.56)
            bx0 = (w - bw) // 2
            if bx0 <= x < bx0 + bw and int(size * 0.80) <= y < int(size * 0.84):
                r, g, b = 243, 243, 241
            elif bx0 <= x < bx0 + int(bw * 0.68) and int(size * 0.87) <= y < int(size * 0.90):
                r, g, b = 138, 138, 147
            raw.extend((r, g, b, a))

    def chunk(ctype, data):
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


_ICON_CACHE = {}


def get_icon_png(size):
    if size not in _ICON_CACHE:
        _ICON_CACHE[size] = _make_png_icon(size)
    return _ICON_CACHE[size]


ICON_SVG = r"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192"><rect width="192" height="192" fill="#0a0a0c"/><rect width="192" height="24" fill="#e10600"/><circle cx="96" cy="100" r="46" fill="#e10600"/><circle cx="96" cy="100" r="24" fill="#f3f3f1"/><rect x="42" y="156" width="108" height="8" fill="#f3f3f1"/><rect x="42" y="169" width="74" height="6" fill="#8a8a93"/></svg>"""

MANIFEST_JSON = json.dumps({
    "name": "La Casa de Alofoke 3 · Tracker 24/7",
    "short_name": "Alofoke 3",
    "description": "Auditoría en tiempo real de Super Chats, Reel en vivo y suscriptores de La Casa de Alofoke 3.",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "orientation": "portrait-primary",
    "background_color": "#080809",
    "theme_color": "#080809",
    "lang": "es",
    "icons": [
        {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
        {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"},
    ],
    "shortcuts": [
        {"name": "Reel en Vivo", "short_name": "Reel", "url": "/reel"},
        {"name": "Ranking", "short_name": "Ranking", "url": "/"},
        {"name": "Overlay OBS", "short_name": "OBS", "url": "/overlay"},
    ],
}, ensure_ascii=False, indent=2)

SW_JS = r"""const CACHE = "alofoke3-shell-v3";
const ASSETS = ["/manifest.json", "/icon.svg", "/icon-192.png", "/icon-512.png"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (ASSETS.includes(u.pathname)) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
  }
});
"""


def apply_manual_override(sc_id, participant, note=""):
    valid = set(PARTICIPANT_NAMES) | {"Sin asignar"}
    if participant not in valid:
        raise ValueError(f"Participante inválido: {participant}")
    found = False
    with STATE_LOCK:
        STATE["overrides"][sc_id] = participant
        for s in STATE["superchats"]:
            if s.get("id") == sc_id:
                s["participant"] = participant
                s["match_reason"] = "manual"
                found = True
                break
    _supabase_post_async(
        "participant_overrides",
        {"superchat_id": sc_id, "participant": participant, "note": note[:240], "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
        prefer="resolution=merge-duplicates,return=minimal",
    )
    _supabase_post_async(
        "superchats",
        {"participant": participant, "match_reason": "manual"},
        prefer="return=minimal",
        method="PATCH",
        query=f"?id=eq.{urllib.parse.quote(sc_id, safe='')}",
    )
    BROKER.publish("override", {"id": sc_id, "participant": participant})
    return found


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
                STATE["events"].append({"timestamp": entry["timestamp"], "kind": "spike", "text": f"{p}: {trigger}"})
                STATE["events"] = STATE["events"][-60:]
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
                msg_e = f"{new_leader} (${totals[new_leader]:.2f}) superó a {prev_leader}"
                STATE["events"].append({"timestamp": entry["timestamp"], "kind": "leader", "text": msg_e})
                STATE["events"] = STATE["events"][-60:]
                send_alert_async(f"[CAMBIO DE LÍDER] {msg_e}!")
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


def fetch_stream_meta(video_id):
    """Fetch live title (tracks DIA 29 -> DIA 30), likes, marathon startTimestamp, and viewers if exposed."""
    if not video_id:
        return {}
    meta = {}
    try:
        html = http_get(f"https://www.youtube.com/watch?v={video_id}", extra_headers={"Accept-Language": "en-US,en;q=0.9"})
        t_m = re.search(r'"title":\{"simpleText":"([^"]+)"\}', html)
        if not t_m:
            t_m = re.search(r'<title>(.*?)(?:\s*-\s*YouTube)?</title>', html)
        if t_m:
            meta["title"] = t_m.group(1).replace("\\u0026", "&").strip()
        lk_m = re.search(r'"likeCount":"?(\d+)"?', html)
        if lk_m:
            meta["likes"] = int(lk_m.group(1))
        st_m = re.search(r'"startTimestamp":"([^"]+)"', html)
        if st_m:
            meta["marathon_start"] = st_m.group(1)
        vw_m = re.search(r'"concurrentViewers":"?(\d+)"?', html)
        if vw_m:
            meta["viewers"] = int(vw_m.group(1))
    except Exception:
        pass
    return meta


def fetch_channel_subscribers():
    with SUBS_LOCK:
        cid = SUBS_STATE["channel_id"] or CHANNEL_ID
        need_meta = (time.time() - SUBS_STATE["last_meta_ts"]) >= 60 or not SUBS_STATE["stream_title"]
        last_persist_ts = SUBS_STATE["last_persist_ts"]
    with STATE_LOCK:
        vid = STATE["video_id"] or FALLBACK_VIDEO_ID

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

    meta = fetch_stream_meta(vid) if need_meta else {}
    persist_row = None
    stream_title_changed = None

    with SUBS_LOCK:
        if meta:
            SUBS_STATE["last_meta_ts"] = now_ts
            if meta.get("title"):
                if SUBS_STATE["stream_title"] and SUBS_STATE["stream_title"] != meta["title"]:
                    stream_title_changed = meta["title"]
                SUBS_STATE["stream_title"] = meta["title"]
            if meta.get("likes") is not None:
                SUBS_STATE["likes"] = meta["likes"]
            if meta.get("marathon_start"):
                SUBS_STATE["marathon_start"] = meta["marathon_start"]
            if meta.get("viewers") is not None:
                SUBS_STATE["viewers"] = meta["viewers"]
                prev_pk = SUBS_STATE["viewers_peak"] or 0
                if meta["viewers"] > prev_pk:
                    SUBS_STATE["viewers_peak"] = meta["viewers"]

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
            if not hist or (now_ts - hist[-1]["t"]) >= 25:
                hist.append({
                    "t": int(now_ts),
                    "count": result["count"],
                    "likes": SUBS_STATE["likes"],
                    "viewers": SUBS_STATE["viewers"],
                })
                if len(hist) > 2880:
                    SUBS_STATE["history"] = hist[-2880:]
            if (now_ts - last_persist_ts) >= 60:
                SUBS_STATE["last_persist_ts"] = now_ts
                persist_row = {
                    "ts": datetime.datetime.fromtimestamp(now_ts, tz=datetime.timezone.utc).isoformat(),
                    "video_id": vid,
                    "subscribers": result["count"],
                    "api_subscribers": result["api_count"],
                    "viewers": SUBS_STATE["viewers"],
                    "likes": SUBS_STATE["likes"],
                    "views": result["views"],
                    "videos": result["videos"],
                    "source": result["source"],
                }
        else:
            SUBS_STATE["error"] = last_err or "Sin datos de suscriptores"

    if meta.get("title"):
        with STATE_LOCK:
            STATE["title"] = meta["title"]
            if stream_title_changed:
                STATE["events"].append({
                    "timestamp": now_str, "kind": "day", "text": f"Título actualizado: {stream_title_changed}",
                })
                STATE["events"] = STATE["events"][-60:]
        _supabase_post_async(
            "streams",
            {
                "video_id": vid,
                "title": meta["title"],
                "last_seen": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "started_at": meta.get("marathon_start"),
            },
            prefer="resolution=merge-duplicates,return=minimal",
        )

    if persist_row:
        _supabase_post_async("channel_metrics", persist_row, prefer="return=minimal")
    if result:
        BROKER.publish("subs", _compute_subs_snapshot())
    flush_gift_rollups()


# Exact verified official SocialBlade/YouTube API daily snapshot (Nov 21 -> Dec 21, 2026).
# Used ONLY as initial fallback if Render's datacenter IP gets blocked by SocialBlade 403.
VERIFIED_DAILY_FALLBACK = [
    ("2026-11-21", 9100000, 2636651639, 8645), ("2026-11-22", 9100000, 2636777239, 8645),
    ("2026-11-23", 9120000, 2637169436, 8645), ("2026-11-24", 9220000, 2651949554, 8645),
    ("2026-11-25", 9250000, 2670773629, 8646), ("2026-11-26", 9290000, 2685003924, 8647),
    ("2026-11-27", 9310000, 2699040324, 8648), ("2026-11-28", 9330000, 2711585916, 8649),
    ("2026-11-29", 9350000, 2716672842, 8650), ("2026-11-30", 9390000, 2735905869, 8651),
    ("2026-12-01", 9410000, 2739972471, 8651), ("2026-12-02", 9430000, 2752175447, 8651),
    ("2026-12-03", 9450000, 2764980226, 8651), ("2026-12-04", 9470000, 2785871908, 8651),
    ("2026-12-05", 9500000, 2797327524, 8652), ("2026-12-06", 9520000, 2808411255, 8653),
    ("2026-12-07", 9530000, 2819075649, 8653), ("2026-12-08", 9550000, 2823466987, 8657),
    ("2026-12-09", 9560000, 2843665345, 8658), ("2026-12-10", 9580000, 2855943780, 8659),
    ("2026-12-11", 9590000, 2868766923, 8658), ("2026-12-12", 9610000, 2881318657, 8662),
    ("2026-12-13", 9620000, 2893415063, 8663), ("2026-12-14", 9630000, 2905789353, 8664),
    ("2026-12-15", 9640000, 2917978268, 8665), ("2026-12-16", 9700000, 2929453172, 8666),
    ("2026-12-17", 9720000, 2941190762, 8667), ("2026-12-18", 9770000, 2953098539, 8668),
    ("2026-12-19", 9780000, 2963506737, 8668), ("2026-12-20", 9790000, 2973057309, 8670),
    ("2026-12-21", 9690000, 2985039587, 8670),
]


def _build_daily_rows(raw_tuples):
    out, prev_s = [], None
    for dt_s, subs, views, vids in raw_tuples:
        delta = (subs - prev_s) if prev_s is not None else 0
        prev_s = subs
        day_num = None
        try:
            diff = (datetime.date.fromisoformat(dt_s) - datetime.date(2026, 11, 23)).days
            if diff >= 0:
                day_num = diff + 1
        except Exception:
            pass
        out.append({"date": dt_s, "day_num": day_num, "subscribers": subs, "delta": delta, "views": views, "videos": vids})
    return out


def fetch_daily_subscriber_history(force=False):
    """Fetch official daily YouTube subscriber history since Day 1 (Nov 23, 2026) via SocialBlade tRPC."""
    now_ts = time.time()
    with SUBS_LOCK:
        cid = SUBS_STATE["channel_id"] or CHANNEL_ID
        if not SUBS_STATE["daily_history"] and cid == "UCvDvBAOuJIHKWK59duvM0JQ":
            SUBS_STATE["daily_history"] = _build_daily_rows(VERIFIED_DAILY_FALLBACK)
        if not force and SUBS_STATE["last_daily_ts"] > 0 and (now_ts - SUBS_STATE["last_daily_ts"]) < 1800:
            return
    try:
        inp = json.dumps({"json": {"id": cid, "limit": 60}})
        url = f"https://socialblade.com/api/trpc/youtube.history?input={urllib.parse.quote(inp)}"
        hdrs = {
            "Referer": "https://socialblade.com/youtube/handle/alofokeradioshow",
            "Accept-Language": "en-US,en;q=0.9",
        }
        raw = json.loads(http_get(url, extra_headers=hdrs))
        rows = raw.get("result", {}).get("data", {}).get("json") or []
        tuples = []
        for r in rows:
            dt_s = str(r.get("date") or "")[:10]
            subs = int(r.get("subscribers") or 0)
            if dt_s and dt_s >= "2026-11-21" and subs > 0:
                tuples.append((dt_s, subs, int(r.get("views") or 0), int(r.get("videos") or 0)))
        if tuples:
            tuples.sort(key=lambda x: x[0])
            parsed = _build_daily_rows(tuples)
            with SUBS_LOCK:
                SUBS_STATE["daily_history"] = parsed
                SUBS_STATE["last_daily_ts"] = now_ts
    except Exception:
        with SUBS_LOCK:
            SUBS_STATE["last_daily_ts"] = now_ts - 1500


def subscriber_loop():
    while True:
        try:
            fetch_daily_subscriber_history(force=False)
            fetch_channel_subscribers()
        except Exception as exc:
            with SUBS_LOCK:
                SUBS_STATE["error"] = str(exc)
        time.sleep(20)


def backfill_replay(video_id, max_pages=40):
    """Attempt to recover historical Super Chats from a finished stream's live_chat_replay."""
    if not video_id:
        return {"ok": False, "video_id": video_id, "added": 0, "reason": "Sin video_id"}
    try:
        rh = http_get(f"https://www.youtube.com/live_chat_replay?v={video_id}")
        key_m = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', rh)
        ver_m = re.search(r'"clientVersion":"([^"]+)"', rh)
        cont_m = re.search(r'"continuation":"([^"]+)"', rh)
        if not key_m or not cont_m:
            res = {"ok": False, "video_id": video_id, "added": 0, "reason": "Replay no disponible aún"}
            with STATE_LOCK:
                STATE["backfill_status"] = res
            return res
        key = key_m.group(1)
        ver = ver_m.group(1) if ver_m else "2.20261217.11.00"
        cont = cont_m.group(1)
        added = 0
        for _ in range(max_pages):
            resp = http_post_json(
                f"https://www.youtube.com/youtubei/v1/live_chat/get_live_chat_replay?key={key}",
                {"context": {"client": {"clientName": "WEB", "clientVersion": ver}}, "continuation": cont},
            )
            lcc = resp.get("continuationContents", {}).get("liveChatContinuation", {})
            actions = lcc.get("actions", [])
            for act in actions:
                r_wrap = act.get("replayChatItemAction", {})
                sub_acts = r_wrap.get("actions", []) if r_wrap else [act]
                for sa in sub_acts:
                    it = sa.get("addChatItemAction", {}).get("item", {})
                    pm = it.get("liveChatPaidMessageRenderer")
                    if pm and _record_paid_item(pm, "SuperChat", video_id, from_ticker=False, source_override="replay"):
                        added += 1
                    ps = it.get("liveChatPaidStickerRenderer")
                    if ps and _record_paid_item(ps, "SuperSticker", video_id, from_ticker=False, source_override="replay"):
                        added += 1
            conts = lcc.get("continuations", [])
            if not conts:
                break
            c0 = conts[0]
            cd = c0.get("liveChatReplayContinuationData") or c0.get("timedContinuationData") or {}
            next_c = cd.get("continuation")
            if not next_c or next_c == cont:
                break
            cont = next_c
            time.sleep(0.4)
        res = {"ok": True, "video_id": video_id, "added": added, "reason": "Completado"}
        with STATE_LOCK:
            STATE["backfill_status"] = res
            STATE["replay_superchats"] += added
        _supabase_post_async(
            "streams",
            {"video_id": video_id, "replay_backfilled": True, "replay_sc_added": added, "last_seen": datetime.datetime.now(datetime.timezone.utc).isoformat()},
            prefer="resolution=merge-duplicates,return=minimal",
        )
        return res
    except Exception as exc:
        res = {"ok": False, "video_id": video_id, "added": 0, "reason": str(exc)[:180]}
        with STATE_LOCK:
            STATE["backfill_status"] = res
        return res


def digest_loop():
    """Optional hourly executive summary to Telegram/Discord when webhooks are configured."""
    if not HOURLY_DIGEST:
        return
    time.sleep(3600)
    while True:
        try:
            if DISCORD_WEBHOOK_URL or (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID):
                st1 = build_stats(window="1h")
                stA = build_stats(window="24h")
                top5 = "\n".join(
                    f"{i+1}. {r['participant']}: ${r['usd']:.2f} ({r['count']} SC)"
                    for i, r in enumerate(st1["leaderboard"][:5]) if r["usd"] > 0
                ) or "Sin SC asignados en la última hora."
                sub = stA["subscribers"]
                sub_line = f"{sub['count']:,} (Δ1h {sub['delta_1h']:+,})" if sub.get("count") and sub.get("delta_1h") is not None else (f"{sub['count']:,}" if sub.get("count") else "—")
                msg = (
                    f"[RESUMEN 1H] {st1['title']}\n"
                    f"Última hora: ${st1['total_usd_equiv']:.2f} ({st1['total_superchats']} SC) | 24h: ${stA['total_usd_equiv']:.2f}\n"
                    f"Suscriptores: {sub_line}\n"
                    f"Insultos Alofoke: {stA['alofoke_insults']['total']}\n"
                    f"Top 5 (1h):\n{top5}"
                )
                send_alert_async(msg)
        except Exception:
            pass
        time.sleep(3600)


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


def _record_paid_item(r, sc_type, vid, from_ticker=False, source_override=None):
    if not r:
        return False
    sid = r.get("id")
    if not sid:
        return False
    with STATE_LOCK:
        if sid in STATE["seen_ids"]:
            return False

    author = _extract_runs_text(r.get("authorName")) or "Anónimo"
    author_cid = r.get("authorExternalChannelId") or ""
    badges = [b.get("liveChatAuthorBadgeRenderer", {}).get("tooltip", "") for b in (r.get("authorBadges") or [])]
    badge_text = ", ".join(b for b in badges if b)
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
    src_tag = source_override or ("ticker" if from_ticker else "chat")

    entry = {
        "id": sid,
        "timestamp": ts_str,
        "video_id": vid,
        "type": sc_type,
        "author": author,
        "author_channel_id": author_cid,
        "badge_text": badge_text,
        "amount_text": amt_text,
        "amount_val": val,
        "currency": curr,
        "participant": participant,
        "match_reason": match_reason,
        "message": msg if msg else (sticker_note or ""),
        "source": src_tag,
    }
    with STATE_LOCK:
        if sid in STATE["seen_ids"]:
            return False
        # Avoid double-counting items restored from seed/backup when YouTube re-emits them in the live ticker
        if STATE["seed_sigs"]:
            sig_k = (author, amt_text, (entry["message"] or "").strip())
            eps = STATE["seed_sigs"].get(sig_k)
            if eps:
                cur_ep = _parse_ts(ts_str)
                if cur_ep and any(abs(cur_ep - e) <= 25 for e in eps):
                    STATE["seen_ids"].add(sid)
                    return False
        if sid in STATE["overrides"]:
            entry["participant"] = STATE["overrides"][sid]
            entry["match_reason"] = "manual"
        if author_cid and author:
            STATE["donor_by_author"][author] = author_cid
        STATE["seen_ids"].add(sid)
        STATE["superchats"].append(entry)
        if from_ticker:
            STATE["ticker_superchats"] += 1
        ins_term = detect_alofoke_insult(msg)
        if ins_term:
            record_insult("SuperChat", author, msg, ins_term, entry["timestamp"])
    append_superchat(entry)
    if author_cid:
        enqueue_donor_check(author_cid, author, badge_text)
    prof_now = STATE["donor_profiles"].get(author_cid) if author_cid else None
    BROKER.publish("superchat", {**entry, "usd_equiv": usd_eq, "donor_profile": prof_now})
    if not from_ticker and source_override != "replay":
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
            prev_vid = None
            with STATE_LOCK:
                if vid and STATE["video_id"] != vid:
                    prev_vid = STATE["video_id"]
                    if not any(x.get("video_id") == vid for x in STATE["stream_history"]):
                        STATE["stream_history"].append({
                            "video_id": vid,
                            "title": title,
                            "detected_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                        })
                        if len(STATE["stream_history"]) > 40:
                            STATE["stream_history"] = STATE["stream_history"][-40:]
                STATE["video_id"] = vid
                if not STATE["title"] or STATE["title"].startswith("La Casa de Alofoke 3 (En"):
                    STATE["title"] = title
                STATE["is_live"] = is_live
                STATE["last_error"] = None
            if vid:
                _supabase_post_async(
                    "streams",
                    {"video_id": vid, "title": STATE["title"], "last_seen": datetime.datetime.now(datetime.timezone.utc).isoformat()},
                    prefer="resolution=merge-duplicates,return=minimal",
                )
            if prev_vid and prev_vid != vid:
                threading.Thread(target=backfill_replay, args=(prev_vid,), daemon=True).start()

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
                # Periodically check if channel switched to a new stream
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
                now_ep = time.time()
                now_utc = datetime.datetime.fromtimestamp(now_ep, tz=datetime.timezone.utc)
                now_str = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")
                bucket_hour = now_utc.strftime("%Y-%m-%d %H:00")
                gap_to_save = None

                with STATE_LOCK:
                    prev_ep = STATE["last_poll_epoch"]
                    if prev_ep > 0 and (now_ep - prev_ep) > 60:
                        dur = int(now_ep - prev_ep)
                        gap_to_save = {
                            "video_id": vid,
                            "started_at": datetime.datetime.fromtimestamp(prev_ep, tz=datetime.timezone.utc).isoformat(),
                            "ended_at": now_utc.isoformat(),
                            "duration_sec": dur,
                            "reason": STATE["last_error"] or "poll_gap",
                        }
                        STATE["gaps"].append(gap_to_save)
                        STATE["gaps"] = STATE["gaps"][-60:]
                    STATE["last_poll_epoch"] = now_ep
                    STATE["last_poll"] = now_str
                    STATE["total_chat_actions"] += len(actions)
                if gap_to_save:
                    _supabase_post_async("stream_gaps", gap_to_save, prefer="return=minimal")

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

                    # 1b. YouTube Live Gifts / Jewels (hourly rollup in Supabase — keeps DB tiny!)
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
                                    gkey = (bucket_hour, g_name)
                                    STATE["gifts_hourly"][gkey] = STATE["gifts_hourly"].get(gkey, 0) + 1
                                    STATE["gifts_dirty"].add(gkey)
                                    STATE["gifts_recent"].append({
                                        "timestamp": now_str,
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
                            mem_save = None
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
                                    gift_cnt = 1
                                    STATE["memberships_total"] += 1
                                    m_type = "Membresía"
                                STATE["memberships_recent"].append({
                                    "timestamp": now_str, "type": m_type, "author": m_author, "text": m_text,
                                })
                                if len(STATE["memberships_recent"]) > 60:
                                    STATE["memberships_recent"] = STATE["memberships_recent"][-60:]
                                mem_save = {"id": mid, "ts": now_utc.isoformat(), "type": m_type, "author": m_author, "text": m_text[:500], "count": gift_cnt}
                            if mem_save:
                                _supabase_post_async("memberships", mem_save, prefer="resolution=ignore-duplicates,return=minimal")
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


def _downsample(points, max_pts=90):
    if len(points) <= max_pts:
        return points
    step = len(points) / float(max_pts)
    out = [points[int(i * step)] for i in range(max_pts - 1)]
    out.append(points[-1])
    return out


def _compute_subs_snapshot():
    now_ep = time.time()
    with SUBS_LOCK:
        hist = list(SUBS_STATE["history"])
        daily = list(SUBS_STATE["daily_history"])
        cur = SUBS_STATE["count"]
        cur_likes = SUBS_STATE["likes"]
        start_c = SUBS_STATE["start_count"]
        m_start = SUBS_STATE["marathon_start"]
        delta_1h = None
        delta_24h = None
        delta_24h_span_hours = None
        intraday_delta = None
        max_24h = None
        min_24h = None
        lost_from_peak_24h = None
        subs_per_hour = None
        likes_delta_1h = None
        likes_per_hour = None
        day1_count = None
        day1_delta = None
        daily_24h_delta = None
        daily_24h_label = None
        if daily:
            d1_rows = [r for r in daily if r["date"] == "2026-11-23"]
            day1_count = d1_rows[0]["subscribers"] if d1_rows else daily[0]["subscribers"]
            if cur is not None:
                day1_delta = cur - day1_count
            elif daily:
                day1_delta = daily[-1]["subscribers"] - day1_count
            if len(daily) >= 2:
                daily_24h_delta = daily[-1]["subscribers"] - daily[-2]["subscribers"]
                daily_24h_label = f"{daily[-2]['date']} → {daily[-1]['date']}"
        if cur is not None and hist:
            h1 = [p for p in hist if p["t"] <= now_ep - 3300]
            ref_1h = h1[-1] if h1 else (hist[0] if (now_ep - hist[0]["t"]) >= 180 else None)
            if ref_1h:
                dt_h = max((now_ep - ref_1h["t"]) / 3600.0, 0.05)
                d_val = cur - ref_1h["count"]
                if ref_1h in h1:
                    delta_1h = d_val
                subs_per_hour = int(round(d_val / dt_h))
                if cur_likes is not None and ref_1h.get("likes") is not None:
                    dl_val = cur_likes - ref_1h["likes"]
                    if ref_1h in h1:
                        likes_delta_1h = dl_val
                    likes_per_hour = int(round(dl_val / dt_h))
            h24 = [p for p in hist if p["t"] >= now_ep - 86400]
            if h24:
                counts_24 = [p["count"] for p in h24] + [cur]
                max_24h = max(counts_24)
                min_24h = min(counts_24)
                lost_from_peak_24h = cur - max_24h
                intraday_delta = cur - h24[0]["count"]
                delta_24h = daily_24h_delta if daily_24h_delta is not None else intraday_delta
                delta_24h_span_hours = 24.0 if daily_24h_delta is not None else round(max(now_ep - h24[0]["t"], 0.0) / 3600.0, 2)
        elif daily_24h_delta is not None:
            delta_24h = daily_24h_delta
            delta_24h_span_hours = 24.0

        marathon_hours = None
        marathon_day = None
        if m_start:
            ms_ep = _parse_any_ts(m_start)
            if ms_ep:
                marathon_hours = round((now_ep - ms_ep) / 3600.0, 1)
                marathon_day = int(marathon_hours // 24) + 1

        next_milestone = None
        eta_hours = None
        if cur and subs_per_hour:
            if subs_per_hour > 0:
                next_milestone = ((cur // 100_000) + 1) * 100_000
                eta_hours = round((next_milestone - cur) / float(subs_per_hour), 1)
            elif subs_per_hour < 0:
                next_milestone = (cur // 100_000) * 100_000
                eta_hours = round((cur - next_milestone) / float(abs(subs_per_hour)), 1)

        return {
            "channel_id": SUBS_STATE["channel_id"],
            "count": cur,
            "api_count": SUBS_STATE["api_count"],
            "start_count": start_c,
            "delta": SUBS_STATE["delta"],
            "delta_1h": delta_1h,
            "delta_24h": delta_24h,
            "delta_24h_span_hours": delta_24h_span_hours,
            "daily_24h_delta": daily_24h_delta,
            "daily_24h_label": daily_24h_label,
            "intraday_delta": intraday_delta,
            "day1_count": day1_count,
            "day1_delta": day1_delta,
            "daily_history": daily,
            "max_24h": max_24h,
            "min_24h": min_24h,
            "lost_from_peak_24h": lost_from_peak_24h,
            "subs_per_hour": subs_per_hour,
            "next_milestone": next_milestone,
            "milestone_eta_hours": eta_hours,
            "views": SUBS_STATE["views"],
            "videos": SUBS_STATE["videos"],
            "likes": cur_likes,
            "likes_delta_1h": likes_delta_1h,
            "likes_per_hour": likes_per_hour,
            "viewers": SUBS_STATE["viewers"],
            "viewers_peak": SUBS_STATE["viewers_peak"],
            "marathon_start": m_start,
            "marathon_hours": marathon_hours,
            "marathon_day": marathon_day,
            "source": SUBS_STATE["source"],
            "is_estimate": SUBS_STATE["is_estimate"],
            "updated_at": SUBS_STATE["updated_at"],
            "error": SUBS_STATE["error"],
            "history": _downsample(hist, 90),
        }


def build_stats(window="all", video_id=None):
    w_key = (window or "all").lower()
    if w_key not in ("1h", "6h", "24h", "today", "all"):
        w_key = "all"
    cache_key = (w_key, video_id or "")
    now_m = time.monotonic()
    with _STATS_CACHE_LOCK:
        hit = _STATS_CACHE.get(cache_key)
        if hit and hit[0] == _STATS_VER and (now_m - hit[1]) < 4.0:
            return hit[2]
        ver_snap = _STATS_VER
    data = _build_stats_uncached(window=w_key, video_id=video_id)
    with _STATS_CACHE_LOCK:
        if _STATS_VER == ver_snap:
            _STATS_CACHE[cache_key] = (ver_snap, time.monotonic(), data)
            if len(_STATS_CACHE) > 24:
                _STATS_CACHE.clear()
    return data


def _build_stats_uncached(window="all", video_id=None):
    window = (window or "all").lower()
    if window not in ("1h", "6h", "24h", "today", "all"):
        window = "all"
    now_ep = time.time()
    cutoff_ep = None
    window_hours = None
    if window == "1h":
        cutoff_ep = now_ep - 3600
        window_hours = 1.0
    elif window == "6h":
        cutoff_ep = now_ep - 21600
        window_hours = 6.0
    elif window == "24h":
        cutoff_ep = now_ep - 86400
        window_hours = 24.0
    elif window == "today":
        now_rd = datetime.datetime.fromtimestamp(now_ep, tz=RD_TZ)
        start_rd = now_rd.replace(hour=0, minute=0, second=0, microsecond=0)
        cutoff_ep = start_rd.timestamp()
        window_hours = max((now_ep - cutoff_ep) / 3600.0, 0.1)

    with FX_LOCK:
        fx_source = FX_STATE["source"]
        fx_updated = FX_STATE["updated_at"]
        fx_rates = dict(FX_STATE["rates"])
        fx_rates_preview = {k: round(fx_rates[k], 4) for k in ("EUR", "BRL", "GBP", "DOP", "MXN", "COP", "ARS", "AED") if k in fx_rates}

    with OFFICIAL_LOCK:
        off_title = OFFICIAL_STATE["cut_title"]
        off_fetched = OFFICIAL_STATE["fetched_at"]
        off_err = OFFICIAL_STATE["error"]
        off_pts = dict(OFFICIAL_STATE["points"])
        off_total = OFFICIAL_STATE["total_pts"]

    subs_snapshot = _compute_subs_snapshot()

    # Fast 0.1ms snapshot under STATE_LOCK; heavy aggregation runs lock-free!
    with STATE_LOCK:
        all_scs = list(STATE["superchats"])
        d_by_a = dict(STATE["donor_by_author"])
        d_prof = dict(STATE["donor_profiles"])

    if True:
        # Single-pass rollup for BOTH daily summary (RD UTC-4) and active window
        daily_map = {}
        scs = []
        totals_by_currency = {}
        currency_usd_equiv = {}
        total_usd_equiv = 0.0
        unconverted = {}
        hourly_map = {}
        reason_counts = {}
        unassigned_recent = collections.deque(maxlen=30)
        unassigned_with_text = 0
        msg_dups = {}
        by_participant = {
            name: {
                "count": 0, "usd": 0.0, "other": {}, "currencies": {}, "curr_usd": {},
                "donors": {}, "micro_count": 0, "times": [], "checked_usd": 0.0, "risk_usd": 0.0,
            }
            for name in PARTICIPANT_NAMES
        }
        unassigned = {
            "count": 0, "usd": 0.0, "other": {}, "currencies": {}, "curr_usd": {},
            "donors": {}, "micro_count": 0, "times": [], "checked_usd": 0.0, "risk_usd": 0.0,
        }
        forensic_totals = {"checked_usd": 0.0, "active_usd": 0.0, "standard_usd": 0.0, "risk_usd": 0.0}
        global_donors = {}
        recent_tail = collections.deque(maxlen=100)
        timestamps_in_win = []

        for s in all_scs:
            ep, d_key, hour_key, norm_m = _get_sc_meta(s)
            c = (s.get("currency") or "USD").upper()
            v = float(s.get("amount_val", 0.0))
            if c == "USD":
                fx_rate = 1.0
                usd_eq = v
            else:
                fx_rate = fx_rates.get(c)
                usd_eq = (v / fx_rate) if (fx_rate and fx_rate > 0) else 0.0
            p = s.get("participant", "Sin asignar")

            db = daily_map.get(d_key)
            if db is None:
                db = {"date": d_key, "usd": 0.0, "count": 0, "by_p": {}}
                daily_map[d_key] = db
            db["usd"] += usd_eq
            db["count"] += 1
            if p != "Sin asignar":
                db["by_p"][p] = db["by_p"].get(p, 0.0) + usd_eq

            if video_id and s.get("video_id") != video_id:
                continue
            if cutoff_ep is not None and ep < cutoff_ep:
                continue

            scs.append(s)
            timestamps_in_win.append(ep)
            author = s.get("author") or "Anónimo"
            ts = s.get("timestamp", "")
            msg = s.get("message", "") or ""
            reason = s.get("match_reason", "") or "sin_nombre"
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
            if p == "Sin asignar":
                if msg.strip():
                    unassigned_with_text += 1
                unassigned_recent.append((s, usd_eq, reason))

            if len(norm_m) >= 14:
                md = msg_dups.get(norm_m)
                if md is None:
                    md = {"msg": msg[:90], "count": 0, "authors": set(), "usd": 0.0, "participant": p}
                    msg_dups[norm_m] = md
                md["count"] += 1
                md["authors"].add(author)
                md["usd"] += usd_eq

            totals_by_currency[c] = totals_by_currency.get(c, 0.0) + v
            currency_usd_equiv[c] = currency_usd_equiv.get(c, 0.0) + usd_eq
            if usd_eq > 0 or c == "USD":
                total_usd_equiv += usd_eq
            else:
                unconverted[c] = unconverted.get(c, 0.0) + v

            hb = hourly_map.get(hour_key)
            if hb is None:
                hb = {"hour": hour_key, "usd": 0.0, "count": 0}
                hourly_map[hour_key] = hb
            hb["usd"] += usd_eq
            hb["count"] += 1

            bucket = by_participant[p] if p in by_participant else unassigned
            bucket["count"] += 1
            bucket["usd"] += usd_eq
            bucket["currencies"][c] = bucket["currencies"].get(c, 0.0) + v
            bucket["curr_usd"][c] = bucket["curr_usd"].get(c, 0.0) + usd_eq
            if c != "USD":
                bucket["other"][c] = bucket["other"].get(c, 0.0) + v

            d = bucket["donors"].get(author)
            if d is None:
                d = {"count": 0, "usd": 0.0, "other": {}, "last_time": ts}
                bucket["donors"][author] = d
            d["count"] += 1
            d["last_time"] = ts
            d["usd"] += usd_eq
            if c != "USD":
                d["other"][c] = d["other"].get(c, 0.0) + v

            gd = global_donors.get(author)
            if gd is None:
                gd = {"count": 0, "usd": 0.0, "other": {}, "last_time": ts, "by_p": {}}
                global_donors[author] = gd
            gd["count"] += 1
            gd["last_time"] = ts
            gd["usd"] += usd_eq
            gd["by_p"][p] = gd["by_p"].get(p, 0.0) + usd_eq
            if c != "USD":
                gd["other"][c] = gd["other"].get(c, 0.0) + v

            ac_id = s.get("author_channel_id") or d_by_a.get(author)
            dp_obj = d_prof.get(ac_id) if ac_id else None
            bucket["times"].append(ep)
            if 0 < usd_eq <= 5.50:
                bucket["micro_count"] += 1
            if dp_obj and usd_eq > 0:
                ts_sc = int(dp_obj.get("trust_score") or 50)
                bucket["checked_usd"] += usd_eq
                forensic_totals["checked_usd"] += usd_eq
                if ts_sc >= 70:
                    forensic_totals["active_usd"] += usd_eq
                elif ts_sc >= 45:
                    forensic_totals["standard_usd"] += usd_eq
                else:
                    bucket["risk_usd"] += usd_eq
                    forensic_totals["risk_usd"] += usd_eq
            recent_tail.append((s, usd_eq, fx_rate, reason, dp_obj))

        # Round once at output boundary (huge speedup vs 188k round() calls per request)
        daily_summary = []
        for dk in sorted(daily_map.keys(), reverse=True)[:14]:
            db = daily_map[dk]
            leader_p = max(db["by_p"], key=db["by_p"].get) if db["by_p"] else "—"
            leader_u = round(db["by_p"].get(leader_p, 0.0), 2) if leader_p != "—" else 0.0
            daily_summary.append({
                "date": dk, "usd": round(db["usd"], 2), "count": db["count"],
                "leader": leader_p, "leader_usd": leader_u,
            })

        totals_by_currency = {k: round(val, 2) for k, val in totals_by_currency.items()}
        currency_usd_equiv = {k: round(val, 2) for k, val in currency_usd_equiv.items()}
        unconverted = {k: round(val, 2) for k, val in unconverted.items()}
        for hb in hourly_map.values():
            hb["usd"] = round(hb["usd"], 2)
        for md in msg_dups.values():
            md["usd"] = round(md["usd"], 2)
        for bkt in (*by_participant.values(), unassigned):
            bkt["usd"] = round(bkt["usd"], 2)
            bkt["other"] = {k: round(val, 2) for k, val in bkt["other"].items()}
            bkt["currencies"] = {k: round(val, 2) for k, val in bkt["currencies"].items()}
            bkt["curr_usd"] = {k: round(val, 2) for k, val in bkt["curr_usd"].items()}
            for dn in bkt["donors"].values():
                dn["usd"] = round(dn["usd"], 2)
                dn["other"] = {k: round(val, 2) for k, val in dn["other"].items()}
        for gd in global_donors.values():
            gd["usd"] = round(gd["usd"], 2)
            gd["other"] = {k: round(val, 2) for k, val in gd["other"].items()}
            gd["by_p"] = {k: round(val, 2) for k, val in gd["by_p"].items()}

        enriched_recent = [
            {**s, "usd_equiv": round(eq, 2), "fx_rate_to_usd": (round(fr, 6) if fr else None), "match_reason": rsn, "donor_profile": dp}
            for s, eq, fr, rsn, dp in recent_tail
        ]
        unassigned_recent = [
            {
                "id": s.get("id"), "timestamp": s.get("timestamp", ""), "author": s.get("author") or "Anónimo",
                "amount_text": s.get("amount_text", ""), "usd_equiv": round(eq, 2),
                "reason": rsn, "message": s.get("message", "") or "",
            }
            for s, eq, rsn in unassigned_recent
        ]

        def _dp_for(auth):
            ac_id = d_by_a.get(auth)
            return d_prof.get(ac_id) if ac_id else None

        def format_donors(dmap, limit=10):
            items = sorted(dmap.items(), key=lambda kv: (kv[1]["usd"], kv[1]["count"], kv[0].lower()), reverse=True)
            return [
                {"author": a, "count": info["count"], "usd": info["usd"], "other": info["other"], "last_time": info["last_time"], "donor_profile": _dp_for(a)}
                for a, info in items[:limit]
            ]

        total_usd_all = round(total_usd_equiv, 2)
        if window_hours is None:
            if len(timestamps_in_win) >= 2:
                span_h = max((max(timestamps_in_win) - min(timestamps_in_win)) / 3600.0, 0.25)
            else:
                span_h = max((now_ep - STATE["started_epoch"]) / 3600.0, 0.25)
        else:
            span_h = window_hours
        usd_per_hour = round(total_usd_all / span_h, 2) if total_usd_all > 0 else 0.0
        sc_per_hour = round(len(scs) / span_h, 1) if scs else 0.0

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
            top_regions = sorted(
                [
                    {
                        "currency": cc, "region": CURRENCY_REGIONS.get(cc, cc), "usd": uu,
                        "pct": round(uu / info["usd"] * 100.0, 1) if info["usd"] > 0 else 0.0,
                    }
                    for cc, uu in info["curr_usd"].items() if uu > 0
                ],
                key=lambda x: -x["usd"],
            )[:4]

            # Objective forensic score (0-100): HHI diversity, donor age/activity, micro %, chat alignment, rhythm
            p_usd = info["usd"]
            p_cnt = info["count"]
            if p_usd > 0 and info["donors"]:
                hhi = round(sum((dn["usd"] / p_usd) ** 2 for dn in info["donors"].values()), 3)
            else:
                hhi = 0.0
            div_pts = round((1.0 - min(hhi, 1.0)) * 45.0)
            chk_u = info["checked_usd"]
            risk_pct = round(info["risk_usd"] / chk_u * 100.0, 1) if chk_u > 0 else None
            chk_cov_pct = round(min(100.0, chk_u / p_usd * 100.0), 1) if p_usd > 0 else 0.0
            acct_pts = round((1.0 - info["risk_usd"] / chk_u) * 25.0) if chk_u > 0 else 12
            micro_pct = round(info["micro_count"] / p_cnt * 100.0, 1) if p_cnt > 0 else 0.0
            micro_pts = round(min(micro_pct / 60.0, 1.0) * 15.0)
            gap_sc_chat = round(share - cm_share, 1) if total_mentions_all >= 20 else None
            gap_off_chat = round(off_share - cm_share, 1) if (total_mentions_all >= 20 and off_p > 0) else None
            if gap_sc_chat is not None:
                align_pts = int(round(max(0.0, 15.0 - max(0.0, gap_sc_chat - 15.0) * 0.5)))
            else:
                align_pts = 10
            mech_flag = False
            pts_times = sorted(info["times"])
            if len(pts_times) >= 4:
                dts = [pts_times[i] - pts_times[i - 1] for i in range(1, len(pts_times)) if pts_times[i] > pts_times[i - 1]]
                if len(dts) >= 3:
                    avg_dt = sum(dts) / len(dts)
                    if 3.0 <= avg_dt <= 600.0:
                        var_dt = sum((x - avg_dt) ** 2 for x in dts) / len(dts)
                        cv = (var_dt ** 0.5) / avg_dt
                        if cv < 0.25:
                            mech_flag = True
            if p_cnt > 0:
                org_score = max(0, min(100, div_pts + acct_pts + micro_pts + align_pts - (10 if mech_flag else 0)))
                org_label = "ORGÁNICO" if org_score >= 65 else ("MIXTO" if org_score >= 40 else "CONCENTRADO")
            else:
                org_score = None
                org_label = "SIN DATOS"

            ranked.append({
                "participant": name,
                "eliminated": name in ELIMINATED_NAMES,
                "count": info["count"],
                "usd": info["usd"],
                "other": info["other"],
                "currencies": info["currencies"],
                "top_regions": top_regions,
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
                "forensic": {
                    "organic_score": org_score,
                    "label": org_label,
                    "hhi": hhi,
                    "micro_pct": micro_pct,
                    "risk_pct": risk_pct,
                    "checked_cov_pct": chk_cov_pct,
                    "gap_sc_chat": gap_sc_chat,
                    "gap_off_chat": gap_off_chat,
                    "mechanical_rhythm": mech_flag,
                },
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
        cross_team = []
        for author, info in gd_sorted:
            by_p_sorted = sorted(info["by_p"].items(), key=lambda x: -x[1])
            real_teams = [k for k, _ in by_p_sorted if k != "Sin asignar"]
            obj = {
                "author": author,
                "count": info["count"],
                "usd": info["usd"],
                "other": info["other"],
                "last_time": info["last_time"],
                "primary_participant": by_p_sorted[0][0] if by_p_sorted else "Sin asignar",
                "breakdown": [{"participant": k, "usd": v} for k, v in by_p_sorted],
                "donor_profile": _dp_for(author),
            }
            if len(global_top) < 25:
                global_top.append(obj)
            if len(real_teams) >= 2 and len(cross_team) < 15:
                cross_team.append(obj)

        duplicate_bursts = sorted(
            [
                {"msg": v["msg"], "count": v["count"], "unique_authors": len(v["authors"]), "usd": v["usd"], "participant": v["participant"]}
                for v in msg_dups.values() if v["count"] >= 3
            ],
            key=lambda x: (-x["count"], -x["usd"]),
        )[:10]

        currency_breakdown = sorted(
            [
                {
                    "currency": c,
                    "region": CURRENCY_REGIONS.get(c, c),
                    "original": totals_by_currency[c],
                    "usd_equiv": currency_usd_equiv.get(c, 0.0),
                    "share_pct": round(currency_usd_equiv.get(c, 0.0) / total_usd_all * 100.0, 1) if total_usd_all > 0 else 0.0,
                }
                for c in totals_by_currency
            ],
            key=lambda x: -x["usd_equiv"],
        )

        hourly_series = sorted(hourly_map.values(), key=lambda x: x["hour"])[-24:]

        # Uptime calculation (24h window relative to running duration)
        gaps_24 = [g for g in STATE["gaps"] if (_parse_any_ts(g.get("ended_at")) or 0) >= now_ep - 86400]
        gap_secs = sum(int(g.get("duration_sec") or 0) for g in gaps_24)
        obs_secs = max(min(now_ep - STATE["started_epoch"], 86400.0), 60.0)
        uptime_pct = round(max(0.0, min(100.0, (obs_secs - min(gap_secs, obs_secs)) / obs_secs * 100.0)), 2)

        return {
            "window": window,
            "video_id": STATE["video_id"],
            "title": STATE["title"],
            "is_live": STATE["is_live"],
            "started_at": STATE["started_at"],
            "last_poll": STATE["last_poll"],
            "last_error": STATE["last_error"],
            "stream_history": list(STATE["stream_history"]),
            "daily_summary": daily_summary,
            "total_chat_actions": STATE["total_chat_actions"],
            "total_chat_mentions": total_mentions_all,
            "total_superchats": len(scs),
            "total_superchats_all": len(all_scs),
            "total_usd_equiv": total_usd_all,
            "velocity": {
                "usd_per_hour": usd_per_hour,
                "sc_per_hour": sc_per_hour,
                "net_est_70": round(total_usd_all * 0.70, 2),
                "net_est_50": round(total_usd_all * 0.50, 2),
                "span_hours": round(span_h, 2),
            },
            "totals_by_currency": totals_by_currency,
            "currency_breakdown": currency_breakdown,
            "unconverted_currencies": unconverted,
            "hourly_series": hourly_series,
            "spikes": list(reversed(STATE["spikes"][-25:])),
            "events": list(reversed(STATE["events"][-30:])),
            "anomalies": {
                "duplicate_bursts": duplicate_bursts,
                "cross_team_donors": cross_team,
                "forensic_summary": {
                    "checked_usd": round(forensic_totals["checked_usd"], 2),
                    "active_usd": round(forensic_totals["active_usd"], 2),
                    "standard_usd": round(forensic_totals["standard_usd"], 2),
                    "risk_usd": round(forensic_totals["risk_usd"], 2),
                    "profiles_checked": len(STATE["donor_profiles"]),
                    "profiles_risk": sum(1 for dp in STATE["donor_profiles"].values() if int(dp.get("trust_score") or 50) < 45),
                },
            },
            "uptime": {
                "pct_24h": uptime_pct,
                "gap_count_24h": len(gaps_24),
                "gap_sec_24h": gap_secs,
                "gaps_recent": list(reversed(STATE["gaps"][-15:])),
            },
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
                "replay_superchats": STATE["replay_superchats"],
                "overrides_count": len(STATE["overrides"]),
                "backfill_status": STATE["backfill_status"],
                "reason_counts": reason_counts,
                "unassigned_with_text": unassigned_with_text,
                "unassigned_recent": list(reversed(unassigned_recent)),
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
                "supabase_last_sync": STATE["supabase_last_sync"],
                "supabase_error": STATE["supabase_last_error"],
                "telegram": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
                "discord": bool(DISCORD_WEBHOOK_URL),
                "alerts_sent": STATE["alerts_sent"],
                "alert_min_usd": ALERT_MIN_USD,
                "hourly_digest": HOURLY_DIGEST,
                "admin_enabled": bool(ADMIN_TOKEN),
                "sse_clients": BROKER.count(),
            },
            "leaderboard": ranked,
            "unassigned": unassigned_summary,
            "global_top_donors": global_top,
            "alofoke_insults": {
                "total": STATE["alofoke_insults_chat"] + STATE["alofoke_insults_sc"],
                "chat": STATE["alofoke_insults_chat"],
                "superchat": STATE["alofoke_insults_sc"],
                "recent": list(reversed(STATE["alofoke_insults_recent"][-50:])),
            },
            "recent": list(reversed(enriched_recent[-100:])),
        }


def build_csv():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
        d_by_a = dict(STATE["donor_by_author"])
        d_prof = dict(STATE["donor_profiles"])
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf)
    w.writerow(["timestamp", "video_id", "source", "type", "author", "author_channel_id", "trust_score", "trust_label", "amount_text", "amount_val", "currency", "fx_rate_to_usd", "usd_equiv", "participant", "match_reason", "message", "id"])
    for s in scs:
        c = (s.get("currency") or "USD").upper()
        v = float(s.get("amount_val", 0.0))
        usd_eq, fx_rate = convert_to_usd(v, c)
        author = s.get("author", "")
        cid = s.get("author_channel_id") or d_by_a.get(author) or ""
        dp = d_prof.get(cid) if cid else None
        w.writerow([
            s.get("timestamp", ""), s.get("video_id", ""), s.get("source", ""), s.get("type", ""),
            author, cid, (dp.get("trust_score") if dp else ""), (dp.get("trust_label") if dp else ""),
            s.get("amount_text", ""), s.get("amount_val", 0),
            c, fx_rate, usd_eq, s.get("participant", ""), s.get("match_reason", ""), s.get("message", ""), s.get("id", ""),
        ])
    return buf.getvalue().encode("utf-8")


def build_jsonl():
    with STATE_LOCK:
        scs = list(STATE["superchats"])
    return ("\n".join(json.dumps(s, ensure_ascii=False) for s in scs) + ("\n" if scs else "")).encode("utf-8")


DASHBOARD_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover" />
<meta name="theme-color" content="#070709" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<meta name="apple-mobile-web-app-title" content="Alofoke 3" />
<link rel="manifest" href="/manifest.json" />
<link rel="icon" type="image/svg+xml" href="/icon.svg" />
<link rel="apple-touch-icon" href="/icon-192.png" />
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.1/dist/lightweight-charts.standalone.production.js"></script>
<title>La Casa de Alofoke 3 · Plataforma 24/7</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #08080b;
    --bg-deep: #060608;
    --surface: #101015;
    --surface-2: #15151c;
    --surface-row: #0d0d11;
    --surface-head: #0e0e13;
    --surface-lead: linear-gradient(90deg, rgba(225,6,0,0.12), rgba(16,16,21,0.92) 48%);
    --surface-open: #131319;
    --rule: rgba(255,255,255,0.085);
    --rule-strong: rgba(255,255,255,0.14);
    --rule-soft: rgba(255,255,255,0.045);
    --ink: #f5f5f4;
    --ink-soft: #d4d4d8;
    --muted: #8b8b96;
    --accent: #e10600;
    --accent-soft: rgba(225,6,0,0.16);
    --ok: #22c55e;
    --ok-bright: #4ade80;
    --warn: #fbbf24;
    --bad: #ef4444;
    --bad-bright: #f87171;
    --bar-top: #e4e4e7;
    --bar-rest: #52525b;
    --bar-track: rgba(255,255,255,0.065);
    --radius: 10px;
    --font-display: 'Barlow Condensed', system-ui, -apple-system, sans-serif;
    --font-body: 'Inter', system-ui, -apple-system, sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body {
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-body);
    -webkit-font-smoothing: antialiased;
    max-width: 100%;
    overflow-x: clip;
  }
  body {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    background:
      radial-gradient(980px 340px at 14% -80px, rgba(225,6,0,0.14), rgba(8,8,11,0) 68%),
      radial-gradient(760px 280px at 88% -90px, rgba(34,197,94,0.06), rgba(8,8,11,0) 70%),
      var(--bg);
  }
  button, a, input, select { font-family: inherit; color: inherit; }
  button:focus-visible, a:focus-visible, input:focus-visible, select:focus-visible, .p-row:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: -2px;
  }

  /* ---- Topbar ---- */
  .topbar {
    position: sticky; top: 0; z-index: 40;
    background: rgba(7,7,10,0.84);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-bottom: 1px solid var(--rule);
    box-shadow: inset 0 -2px 0 rgba(225,6,0,0.85);
    padding: 0 22px;
    height: 58px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
  }
  .brand { display: flex; align-items: center; gap: 11px; min-width: 0; }
  .live-tag {
    flex-shrink: 0;
    display: inline-flex; align-items: center; gap: 6px;
    background: var(--accent); color: #fff;
    font-family: var(--font-display); font-weight: 800; font-size: 13px; letter-spacing: 0.08em;
    padding: 4px 9px; border-radius: 5px; line-height: 1; text-transform: uppercase;
    box-shadow: 0 0 18px rgba(225,6,0,0.35);
  }
  .live-tag::before {
    content: ""; width: 6px; height: 6px; border-radius: 50%; background: #fff;
    animation: livePulse 1.5s ease-in-out infinite;
  }
  .live-tag.off { background: #3f3f46; color: #d4d4d8; box-shadow: none; }
  .live-tag.off::before { animation: none; background: #a1a1aa; }
  @keyframes livePulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.35; transform: scale(0.75); }
  }
  .brand h1 {
    font-family: var(--font-display); font-weight: 800; font-size: 24px;
    letter-spacing: 0.02em; line-height: 1; text-transform: uppercase;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .brand .vid {
    font-family: var(--font-mono); font-size: 10.5px; color: var(--muted);
    padding-left: 11px; border-left: 1px solid var(--rule); white-space: nowrap;
  }
  .topbar-right {
    display: flex; align-items: center; gap: 7px;
    font-family: var(--font-mono); font-size: 11px; color: var(--muted);
    font-variant-numeric: tabular-nums; flex-shrink: 0;
  }
  .poll-chip {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(255,255,255,0.035); border: 1px solid var(--rule);
    padding: 5px 10px; border-radius: 999px; font-size: 10.5px;
  }
  .btn-top {
    border: 1px solid var(--rule);
    background: rgba(255,255,255,0.04);
    color: var(--ink-soft);
    text-decoration: none;
    padding: 5px 11px;
    font-family: var(--font-mono); font-size: 11px; font-weight: 500;
    border-radius: 6px; min-height: 32px;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    white-space: nowrap; cursor: pointer;
    transition: background 0.16s ease, border-color 0.16s ease, color 0.16s ease, transform 0.12s ease;
  }
  .btn-top:hover { background: rgba(255,255,255,0.09); border-color: var(--rule-strong); color: #fff; }
  .btn-top:active { transform: translateY(1px); }
  .btn-top.reel {
    background: linear-gradient(135deg, #e10600, #b91c1c);
    border-color: rgba(255,255,255,0.16); color: #fff; font-weight: 600;
    box-shadow: 0 2px 14px rgba(225,6,0,0.32);
  }
  .btn-top.reel:hover { filter: brightness(1.08); }
  .btn-top.icon-btn { padding: 5px 8px; min-width: 32px; }
  .sse-dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #52525b; flex-shrink: 0; transition: all 0.25s ease; }
  .sse-dot.on { background: var(--ok-bright); box-shadow: 0 0 9px var(--ok); }

  /* ---- Flash animations for live ticks ---- */
  @keyframes flashUp {
    0% { color: #86efac; text-shadow: 0 0 18px rgba(34,197,94,0.65); }
    100% { color: inherit; text-shadow: none; }
  }
  @keyframes flashDown {
    0% { color: #fca5a5; text-shadow: 0 0 18px rgba(239,68,68,0.65); }
    100% { color: inherit; text-shadow: none; }
  }
  .flash-up { animation: flashUp 0.9s ease-out; }
  .flash-down { animation: flashDown 0.9s ease-out; }

  /* ---- Summary KPI Bento Strip ---- */
  .summary-strip {
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(275px, 1.55fr) minmax(0, 0.72fr) minmax(0, 0.92fr) minmax(0, 0.96fr) minmax(0, 0.74fr);
    gap: 10px;
    padding: 12px 20px;
    border-bottom: 1px solid var(--rule);
    width: 100%;
  }
  .sum-cell {
    background: linear-gradient(180deg, rgba(22,22,29,0.92), rgba(14,14,18,0.95));
    border: 1px solid var(--rule);
    border-radius: var(--radius);
    padding: 12px 15px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 4px;
    min-width: 0; overflow: hidden;
    position: relative;
    transition: border-color 0.16s ease, background 0.16s ease, transform 0.12s ease;
  }
  .sum-cell.sum-total {
    border-color: rgba(225,6,0,0.32);
    background: linear-gradient(135deg, rgba(225,6,0,0.13), rgba(16,16,22,0.96) 58%);
  }
  .sum-cell.sum-subs {
    border-color: rgba(255,255,255,0.11);
    background: linear-gradient(135deg, rgba(255,255,255,0.04), rgba(14,14,19,0.96) 65%);
  }
  .sum-cell.sum-click { cursor: pointer; text-align: left; }
  .sum-cell.sum-click:hover { border-color: var(--rule-strong); background: linear-gradient(180deg, rgba(30,30,39,0.96), rgba(17,17,23,0.98)); }
  .sum-cell.sum-click:active { transform: translateY(1px); }
  .sum-label {
    display: block;
    font-family: var(--font-mono); font-size: 9.5px; color: var(--muted);
    letter-spacing: 0.05em; text-transform: uppercase;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .sum-val {
    font-family: var(--font-display); font-weight: 800; font-size: 38px;
    line-height: 0.96; font-variant-numeric: tabular-nums; letter-spacing: -0.01em;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .sum-val.sm { font-size: 27px; line-height: 1.04; margin-top: 2px; }
  .sum-sub {
    display: block;
    font-family: var(--font-mono); font-size: 10px; color: var(--muted);
    font-variant-numeric: tabular-nums;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .sum-total-body { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
  .sum-total-side { display: none; }
  /* Dedicated overlap-proof grid for Subscribers + Tachometer cluster */
  .subs-inner {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 84px;
    align-items: center;
    gap: 10px;
    width: 100%;
    min-width: 0;
  }
  .subs-text { min-width: 0; overflow: hidden; display: flex; flex-direction: column; gap: 3px; }
  .mini-gauge-box {
    width: 84px; height: 54px;
    display: flex; align-items: center; justify-content: center;
    overflow: hidden; flex-shrink: 0;
    background: rgba(7,7,10,0.62);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 3px 4px 1px;
  }
  .mini-gauge-box svg { width: 100%; height: 100%; display: block; }
  .delta-pill {
    display: inline-flex; align-items: center; gap: 3px;
    font-family: var(--font-mono); font-size: 10px; font-weight: 600;
    padding: 1px 6px; border-radius: 999px; line-height: 1.4;
    border: 1px solid transparent;
  }
  .delta-pill.down { color: #fca5a5; background: rgba(239,68,68,0.14); border-color: rgba(239,68,68,0.32); }
  .delta-pill.up { color: #86efac; background: rgba(34,197,94,0.14); border-color: rgba(34,197,94,0.3); }
  .delta-pill.flat { color: var(--muted); background: rgba(255,255,255,0.05); border-color: var(--rule); }

  /* ---- Control Bar ---- */
  .control-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 0 20px; border-bottom: 1px solid var(--rule);
    background: rgba(12,12,16,0.9); min-height: 48px; flex-wrap: wrap;
  }
  .tabs { display: flex; align-items: stretch; gap: 4px; height: 48px; }
  .tab {
    background: transparent; border: none; border-bottom: 2px solid transparent;
    padding: 0 13px; font-family: var(--font-mono); font-size: 11px; font-weight: 500;
    color: var(--muted); cursor: pointer; letter-spacing: 0.03em;
    display: inline-flex; align-items: center; white-space: nowrap;
    transition: color 0.14s ease, border-color 0.14s ease;
  }
  .tab:hover { color: var(--ink); }
  .tab.active { color: #fff; border-bottom-color: var(--accent); font-weight: 600; }
  .tab.mobile-only { display: none; }
  .ctrl-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 6px 0; }
  .win-pills { display: inline-flex; align-items: center; gap: 2px; background: rgba(255,255,255,0.035); border: 1px solid var(--rule); padding: 2px; border-radius: 7px; }
  .w-pill {
    background: transparent; border: none; color: var(--muted);
    font-family: var(--font-mono); font-size: 10px; font-weight: 500;
    padding: 5px 9px; border-radius: 5px; cursor: pointer; white-space: nowrap;
    transition: all 0.14s ease;
  }
  .w-pill:hover { color: var(--ink); }
  .w-pill.on { background: var(--accent); color: #fff; font-weight: 600; box-shadow: 0 1px 8px rgba(225,6,0,0.35); }
  .search-wrap { position: relative; display: flex; align-items: center; }
  .search-input {
    background: rgba(7,7,10,0.85); border: 1px solid var(--rule); color: var(--ink);
    font-family: var(--font-mono); font-size: 11px;
    padding: 6px 28px 6px 11px; width: 230px; border-radius: 7px;
    transition: border-color 0.15s ease, width 0.2s ease;
  }
  .search-input:focus { border-color: rgba(225,6,0,0.55); outline: none; }
  .search-input::placeholder { color: #676772; }
  .kbd-hint {
    position: absolute; right: 7px; pointer-events: none;
    font-family: var(--font-mono); font-size: 9px; color: #6f6f7a;
    border: 1px solid var(--rule); padding: 1px 5px; border-radius: 4px;
  }

  .err-banner {
    display: none; background: rgba(225,6,0,0.12);
    border-bottom: 1px solid rgba(225,6,0,0.45); color: #fecaca;
    padding: 8px 22px; font-family: var(--font-mono); font-size: 11px;
  }
  .err-banner.show { display: block; }

  /* ---- Head-to-head Battle Bar (#1 vs #2) ---- */
  .battle-bar {
    padding: 12px 20px;
    border-bottom: 1px solid var(--rule);
    background: linear-gradient(180deg, rgba(225,6,0,0.06), rgba(14,14,19,0.7));
    display: none;
    flex-direction: column; gap: 7px;
  }
  .battle-bar.show { display: flex; }
  .battle-top {
    display: flex; align-items: baseline; justify-content: space-between; gap: 10px;
    font-family: var(--font-mono); font-size: 10.5px; flex-wrap: wrap;
  }
  .battle-side { display: flex; align-items: baseline; gap: 7px; min-width: 0; }
  .battle-name { font-family: var(--font-display); font-size: 19px; font-weight: 800; letter-spacing: 0.02em; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .battle-side.lead .battle-name { color: #fff; }
  .battle-side.chase .battle-name { color: var(--ink-soft); }
  .battle-mid { font-size: 10px; color: var(--muted); text-align: center; }
  .battle-mid b { color: #fca5a5; }
  .battle-track {
    width: 100%; height: 8px; border-radius: 999px;
    background: rgba(255,255,255,0.09); overflow: hidden; display: flex;
  }
  .battle-fill-a { height: 100%; background: linear-gradient(90deg, #e10600, #f97316); transition: width 0.55s cubic-bezier(0.22,1,0.36,1); }
  .battle-fill-b { height: 100%; background: linear-gradient(90deg, #52525b, #a1a1aa); transition: width 0.55s cubic-bezier(0.22,1,0.36,1); }

  /* ---- Main Grid ---- */
  .main-grid { flex: 1; display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(0, 1fr); min-height: 0; max-width: 100%; overflow-x: clip; }
  .col-left { border-right: 1px solid var(--rule); display: flex; flex-direction: column; min-width: 0; max-width: 100%; overflow-x: hidden; }
  .col-right { display: flex; flex-direction: column; background: rgba(14,14,19,0.65); min-width: 0; max-width: 100%; overflow-x: hidden; }
  #lbRows, #feedList, #globalDonors, #crossDonors, #participantDonors, #insultsList { min-width: 0; max-width: 100%; }
  .sec-head {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 11px 20px; border-bottom: 1px solid var(--rule);
    background: rgba(15,15,20,0.92);
    font-family: var(--font-mono); font-size: 10px; color: var(--muted); flex-wrap: wrap;
  }
  .sec-head strong { color: var(--ink); font-weight: 600; letter-spacing: 0.05em; }
  .head-tools { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .status-pills { display: inline-flex; align-items: center; gap: 3px; flex-wrap: wrap; }
  .s-pill {
    background: rgba(255,255,255,0.025); border: 1px solid var(--rule); color: var(--muted);
    font-family: var(--font-mono); font-size: 9.5px; padding: 3px 8px; border-radius: 999px; cursor: pointer;
    transition: all 0.14s ease;
  }
  .s-pill:hover { color: var(--ink); border-color: var(--rule-strong); }
  .s-pill.on { background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.28); color: #fff; font-weight: 600; }

  .lb-head {
    display: grid;
    grid-template-columns: 44px minmax(140px, 1.3fr) minmax(100px, 1.45fr) 44px 56px 76px 104px;
    align-items: center; gap: 10px;
    padding: 8px 20px; border-bottom: 1px solid var(--rule);
    background: rgba(9,9,12,0.85);
    font-family: var(--font-mono); font-size: 9.5px; color: var(--muted); letter-spacing: 0.06em;
  }
  .lb-head .r { text-align: right; }
  .p-item { border-bottom: 1px solid var(--rule-soft); background: transparent; transition: background 0.15s ease; min-width: 0; max-width: 100%; overflow: hidden; }
  .p-item:nth-child(even) { background: rgba(255,255,255,0.014); }
  .p-item.leader { background: var(--surface-lead); }
  .p-item.unassigned { background: rgba(255,255,255,0.02); border-top: 1px solid var(--rule); }
  .p-item.elim .p-name { color: #b5b5c0; }
  .p-item.elim .fill { background: #3f3f46; }
  .p-row {
    width: 100%; max-width: 100%; min-width: 0; background: transparent; border: none;
    display: grid;
    grid-template-columns: 44px minmax(140px, 1.3fr) minmax(100px, 1.45fr) 44px 56px 76px 104px;
    align-items: center; gap: 10px; padding: 10px 20px;
    text-align: left; cursor: pointer; position: relative; min-height: 48px;
    font-variant-numeric: tabular-nums; overflow: hidden;
  }
  .p-row:hover { background: rgba(255,255,255,0.035); }
  .p-item.leader .p-row::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3.5px;
    background: linear-gradient(180deg, #e10600, #f97316);
  }
  .pos { font-family: var(--font-display); font-weight: 800; font-size: 21px; color: var(--muted); line-height: 1; }
  .p-item.leader .pos { color: #fff; }
  .name-col { min-width: 0; max-width: 100%; display: flex; flex-direction: column; gap: 2px; overflow: hidden; }
  .p-name { display: flex; align-items: center; gap: 4px; font-size: 13.5px; font-weight: 600; color: var(--ink); min-width: 0; max-width: 100%; overflow: hidden; }
  .p-name-txt { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .out-badge { flex-shrink: 0; font-family: var(--font-mono); font-size: 8.5px; font-weight: 500; color: var(--muted); border: 1px solid rgba(255,255,255,0.14); padding: 1px 4px; border-radius: 3px; line-height: 1.25; }
  .whale-badge { flex-shrink: 0; font-family: var(--font-mono); font-size: 8.5px; font-weight: 600; color: #fca5a5; border: 1px solid rgba(225,6,0,0.6); background: rgba(225,6,0,0.12); padding: 1px 5px; border-radius: 3px; line-height: 1.25; }
  .chev { flex-shrink: 0; color: #7e7e8a; font-family: var(--font-mono); font-size: 11px; margin-left: auto; }
  .p-topdonor { font-family: var(--font-mono); font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .p-topdonor b { color: var(--ink-soft); font-weight: 500; }
  .track { width: 100%; height: 9px; background: var(--bar-track); border-radius: 999px; overflow: hidden; position: relative; min-width: 0; }
  .fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--bar-rest); border-radius: 999px; transition: width 0.5s cubic-bezier(0.22,1,0.36,1); }
  .p-item.leader .fill { background: linear-gradient(90deg, #e10600, #f97316); }
  .p-item.top3 .fill { background: linear-gradient(90deg, #a1a1aa, #f4f4f5); }
  .p-item.unassigned .fill { background: #3f3f46; }
  .num-sc, .num-pct, .num-gap { text-align: right; font-family: var(--font-mono); font-size: 11.5px; color: var(--muted); white-space: nowrap; }
  .num-usd { text-align: right; font-family: var(--font-mono); font-size: 13px; font-weight: 600; color: var(--ink); white-space: nowrap; min-width: 0; max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
  .num-other { display: block; font-size: 9px; font-weight: 400; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .donor-drawer { display: none; background: var(--surface-open); border-top: 1px solid var(--rule); padding: 12px 20px 14px 68px; }
  .p-item.open .donor-drawer { display: block; }
  .drawer-title { font-family: var(--font-mono); font-size: 9.5px; color: var(--muted); letter-spacing: 0.04em; margin-bottom: 8px; display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .region-chips { display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 8px; }
  .r-chip { font-family: var(--font-mono); font-size: 9.5px; color: var(--ink-soft); border: 1px solid var(--rule); background: rgba(255,255,255,0.03); padding: 2px 7px; border-radius: 999px; }
  .d-row { display: grid; grid-template-columns: 28px minmax(110px, 1fr) minmax(70px, 1.1fr) 44px 86px; align-items: center; gap: 10px; padding: 5px 0; border-bottom: 1px solid var(--rule-soft); font-family: var(--font-mono); font-size: 11.5px; font-variant-numeric: tabular-nums; }
  .d-row:last-child { border-bottom: none; }
  .d-rank { color: var(--muted); font-size: 10.5px; }
  .d-author { color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .d-track { height: 6px; background: var(--bar-track); border-radius: 999px; overflow: hidden; position: relative; }
  .d-fill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--ink-soft); border-radius: 999px; }
  .p-item.leader .d-row.d-first .d-fill { background: linear-gradient(90deg, #e10600, #f97316); }
  .d-sc { text-align: right; color: var(--muted); font-size: 10.5px; }
  .d-usd { text-align: right; color: var(--ink); font-weight: 600; }

  /* ---- Secondary Views ---- */
  .donors-view, .analysis-view, .audience-view, .insult-view { display: none; flex: 1; min-width: 0; max-width: 100%; overflow-x: clip; }
  .donors-view.active { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); }
  .analysis-view.active, .audience-view.active, .insult-view.active { display: flex; flex-direction: column; }

  .dsub-row { grid-template-columns: 138px 82px 98px minmax(0, 1fr) 62px; }
  .for-row { grid-template-columns: minmax(120px, 1.25fr) 118px 88px 82px 72px 86px; }
  .curr-row { grid-template-columns: 110px minmax(0, 1fr) 86px 52px; }
  .tbl-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
  .an-block { padding: 18px 20px; border-right: 1px solid var(--rule); border-bottom: 1px solid var(--rule); min-width: 0; max-width: 100%; overflow-x: hidden; }

  .kpi4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; padding: 12px 20px; border-bottom: 1px solid var(--rule); }
  .kpi4-cell { background: linear-gradient(180deg, rgba(20,20,27,0.9), rgba(13,13,18,0.94)); border: 1px solid var(--rule); border-radius: var(--radius); padding: 13px 16px; min-width: 0; }

  .an-grid { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); border-bottom: 1px solid var(--rule); }
  .aud-top-grid { display: grid; grid-template-columns: minmax(0, 0.72fr) minmax(0, 1.28fr); border-bottom: 1px solid var(--rule); }
  .tv-card {
    background: #0a0b0e; border: 1px solid rgba(255,255,255,0.09); border-radius: var(--radius);
    padding: 12px 14px 10px; position: relative;
    box-shadow: 0 12px 34px rgba(0,0,0,0.32);
  }
  .tv-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; font-family: var(--font-mono); font-size: 10.5px; }
  .tv-sym { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .tv-sym b { color: #f5f5f4; font-size: 13px; letter-spacing: 0.04em; }
  .tv-ohlc { font-family: var(--font-mono); font-size: 9.5px; color: var(--muted); margin-bottom: 8px; display: flex; gap: 10px; flex-wrap: wrap; }
  .an-block { padding: 18px 20px; border-right: 1px solid var(--rule); border-bottom: 1px solid var(--rule); min-width: 0; }
  .an-block:last-child { border-right: none; }
  .an-title { font-family: var(--font-mono); font-size: 10.5px; font-weight: 600; color: var(--ink); letter-spacing: 0.05em; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; }
  .an-title span { color: var(--muted); font-weight: 400; font-size: 10px; }

  .cmp-head, .cmp-row { display: grid; grid-template-columns: minmax(120px, 1.2fr) 74px 74px 86px 76px; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--rule-soft); font-family: var(--font-mono); font-size: 11px; font-variant-numeric: tabular-nums; }
  .cmp-head { color: var(--muted); font-size: 9.5px; border-bottom-color: var(--rule); }
  .cmp-head .r, .cmp-row .r { text-align: right; }
  .cmp-name { font-family: var(--font-body); font-size: 12.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .day-row { display: grid; grid-template-columns: 94px 52px 92px minmax(0, 1fr) 86px; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--rule-soft); font-family: var(--font-mono); font-size: 11px; font-variant-numeric: tabular-nums; }
  .day-row.head { color: var(--muted); font-size: 9.5px; border-bottom-color: var(--rule); }
  .day-row .r { text-align: right; }

  .status-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(158px, 1fr)); gap: 9px; }
  .st-tile { border: 1px solid var(--rule); background: rgba(255,255,255,0.025); border-radius: 8px; padding: 10px 12px; font-family: var(--font-mono); font-size: 11px; }
  .st-tile .k { color: var(--muted); font-size: 9px; letter-spacing: 0.04em; margin-bottom: 4px; }
  .st-tile .v { color: var(--ink); font-weight: 600; }
  .st-tile .v.off { color: var(--muted); }
  .st-tile .v.ok { color: var(--ok-bright); }
  .st-tile .v.bad { color: var(--bad-bright); }

  .p-donors-card { padding: 14px 20px; border-bottom: 1px solid var(--rule); }
  .p-donors-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 8px; gap: 8px; }
  .p-donors-head h3 { font-size: 14px; font-weight: 700; }
  .p-donors-head span { font-family: var(--font-mono); font-size: 11px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .g-row { display: grid; grid-template-columns: 34px minmax(130px, 1.2fr) minmax(80px, 1fr) 44px 92px; align-items: center; gap: 10px; padding: 10px 20px; border-bottom: 1px solid var(--rule-soft); font-variant-numeric: tabular-nums; }
  .g-row:nth-child(even) { background: rgba(255,255,255,0.015); }
  .g-who { min-width: 0; }
  .g-author { font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .g-break { font-family: var(--font-mono); font-size: 10px; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .insult-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; padding: 12px 20px; border-bottom: 1px solid var(--rule); }
  .insult-stat { background: rgba(20,20,27,0.9); border: 1px solid var(--rule); border-radius: var(--radius); padding: 13px 16px; }
  .insult-item { padding: 13px 20px; border-bottom: 1px solid var(--rule-soft); display: flex; flex-direction: column; gap: 5px; }
  .insult-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-family: var(--font-mono); font-size: 11px; flex-wrap: wrap; }
  .insult-term { border: 1px solid rgba(225,6,0,0.65); background: rgba(225,6,0,0.12); color: #fca5a5; padding: 1px 7px; border-radius: 999px; font-size: 9.5px; }
  .insult-src { border: 1px solid var(--rule-strong); color: var(--ink-soft); padding: 1px 7px; border-radius: 999px; font-size: 9.5px; }

  .feed-item { padding: 13px 18px; border-bottom: 1px solid var(--rule-soft); display: flex; flex-direction: column; gap: 5px; transition: background 0.14s ease; }
  .feed-item:hover { background: rgba(255,255,255,0.025); }
  .feed-item.big { border-left: 3px solid var(--accent); background: rgba(225,6,0,0.055); padding-left: 15px; }
  .feed-top { display: flex; align-items: baseline; justify-content: space-between; gap: 4px 10px; flex-wrap: wrap; }
  .feed-amt { font-family: var(--font-display); font-weight: 800; font-size: 25px; line-height: 1; font-variant-numeric: tabular-nums; color: #fff; }
  .feed-time { font-family: var(--font-mono); font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .feed-mid { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; flex-wrap: wrap; }
  .feed-author { font-family: var(--font-mono); font-size: 11.5px; color: var(--ink-soft); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
  .trust-pill { display: inline-flex; align-items: center; font-family: var(--font-mono); font-size: 9px; font-weight: 600; padding: 1px 6px; margin-left: 5px; border-radius: 999px; border: 1px solid var(--rule); color: var(--muted); vertical-align: middle; cursor: help; }
  .trust-pill.ok { border-color: rgba(34,197,94,0.45); color: #4ade80; background: rgba(74,222,128,0.09); }
  .trust-pill.mid { border-color: rgba(212,212,216,0.28); color: #d4d4d8; background: rgba(212,212,216,0.07); }
  .trust-pill.warn { border-color: rgba(251,191,36,0.45); color: #fbbf24; background: rgba(251,191,36,0.1); }
  .trust-pill.bad { border-color: rgba(239,68,68,0.65); color: #f87171; background: rgba(239,68,68,0.14); }
  .feed-target { flex-shrink: 0; font-family: var(--font-mono); font-size: 10px; color: var(--ink); border: 1px solid var(--rule-strong); padding: 2px 8px; border-radius: 999px; background: rgba(255,255,255,0.05); }
  .feed-target.lead { border-color: rgba(225,6,0,0.7); background: rgba(225,6,0,0.16); color: #fff; }
  .feed-msg { font-size: 13px; line-height: 1.44; color: #c4c4cc; word-break: break-word; }
  .btn-ovr { background: transparent; border: 1px solid var(--rule-strong); color: var(--muted); font-family: var(--font-mono); font-size: 9px; padding: 2px 6px; border-radius: 4px; cursor: pointer; }
  .btn-ovr:hover { border-color: var(--ink-soft); color: #fff; }
  .ovr-bar { display: flex; gap: 6px; margin-top: 4px; align-items: center; }
  .ovr-sel { background: var(--bg); border: 1px solid var(--rule); color: var(--ink); font-family: var(--font-mono); font-size: 10.5px; padding: 4px 7px; border-radius: 5px; }
  .empty { padding: 24px 20px; color: var(--muted); font-family: var(--font-mono); font-size: 12px; line-height: 1.5; }
  .main-grid.hidden { display: none; }

  /* ---- Live Super Chat Toast ---- */
  .toast-wrap {
    position: fixed; right: 16px; bottom: 48px; z-index: 55;
    display: flex; flex-direction: column; gap: 8px; pointer-events: none; max-width: 340px; width: calc(100vw - 32px);
  }
  .sc-toast {
    pointer-events: auto; cursor: pointer;
    background: rgba(16,16,22,0.95);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255,255,255,0.14);
    border-left: 4px solid var(--accent);
    border-radius: 10px;
    padding: 10px 13px;
    box-shadow: 0 18px 46px rgba(0,0,0,0.65);
    display: flex; flex-direction: column; gap: 3px;
    animation: toastIn 0.28s cubic-bezier(0.22,1,0.36,1);
  }
  @keyframes toastIn {
    from { opacity: 0; transform: translateY(16px) scale(0.96); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }
  .sc-toast-top { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .sc-toast-amt { font-family: var(--font-display); font-weight: 800; font-size: 22px; color: #fff; line-height: 1; }
  .sc-toast-tg { font-family: var(--font-mono); font-size: 9.5px; color: #fff; background: var(--accent); padding: 1px 7px; border-radius: 999px; font-weight: 600; }
  .sc-toast-msg { font-size: 11.5px; color: #d4d4d8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* ---- Share Card Modal ---- */
  .share-modal { position: fixed; inset: 0; z-index: 70; background: rgba(0,0,0,0.82); backdrop-filter: blur(8px); display: none; align-items: center; justify-content: center; padding: 16px; }
  .share-modal.open { display: flex; }
  .share-box { background: var(--surface); border: 1px solid var(--rule-strong); border-top: 3px solid var(--accent); border-radius: 12px; max-width: 460px; width: 100%; padding: 16px; display: flex; flex-direction: column; gap: 12px; max-height: 94vh; overflow-y: auto; box-shadow: 0 28px 80px rgba(0,0,0,0.7); }
  .share-box canvas { width: 100%; height: auto; max-height: 56vh; object-fit: contain; border: 1px solid var(--rule); border-radius: 8px; background: #080809; }
  .share-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: space-between; }

  /* ---- Footer Status Bar ---- */
  .app-foot {
    border-top: 1px solid var(--rule);
    background: rgba(7,7,10,0.92);
    padding: 8px 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    font-family: var(--font-mono); font-size: 10px; color: var(--muted);
  }
  .foot-grp { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .foot-dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #52525b; margin-right: 4px; vertical-align: middle; }
  .foot-dot.ok { background: var(--ok-bright); box-shadow: 0 0 6px var(--ok); }
  .foot-dot.warn { background: var(--warn); }
  .foot-dot.bad { background: var(--bad-bright); }

  /* ---- Mobile Native Bottom Nav ---- */
  .mobile-nav { display: none; }

  /* ---- Tablet Breakpoint ---- */
  @media (max-width: 1240px) {
    .summary-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .subs-inner { grid-template-columns: minmax(0, 1fr) 90px; }
    .mini-gauge-box { width: 90px; height: 56px; }
  }

  /* ---- Mobile Breakpoint ---- */
  @media (max-width: 960px) {
    body { padding-bottom: calc(64px + env(safe-area-inset-bottom)); }
    .topbar { padding: 0 12px; height: 52px; }
    .brand { gap: 7px; flex: 1; min-width: 0; }
    .brand .vid, .poll-chip, .hide-m, .kbd-hint { display: none; }
    .brand h1 { font-size: 17px; }
    .btn-top { padding: 4px 8px; font-size: 10.5px; min-height: 30px; }

    /* Overlap-proof mobile bento hero */
    .summary-strip {
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 8px;
      padding: 10px 10px;
    }
    .sum-cell { padding: 11px 12px; border-radius: 10px; }
    .sum-cell.sum-total {
      grid-column: 1 / -1;
      flex-direction: row; align-items: center; justify-content: space-between; gap: 10px;
      padding: 13px 14px;
    }
    .sum-total-side {
      display: flex; flex-direction: column; align-items: flex-end; gap: 2px;
      font-family: var(--font-mono); font-size: 10px; color: var(--muted); flex-shrink: 0;
    }
    .sum-total-side b { color: var(--ink); font-size: 12px; }
    .sum-cell.sum-subs {
      grid-column: 1 / -1;
      padding: 11px 13px 12px;
    }
    .subs-inner {
      grid-template-columns: minmax(0, 1fr) 104px;
      gap: 12px;
    }
    .mini-gauge-box {
      width: 104px; height: 64px;
      border-radius: 9px; padding: 3px 4px 1px;
    }
    .sum-val { font-size: 32px; }
    .sum-val.sm { font-size: 21px; }
    .sum-cell.sum-subs .sum-val.sm { font-size: 29px; line-height: 1; }

    .kpi4 { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; padding: 10px; }
    .kpi4-cell { padding: 11px 12px; }
    .insult-stats { gap: 8px; padding: 10px; }
    .insult-stat { padding: 11px 12px; }

    .control-bar { padding: 8px 10px; min-height: 0; }
    .tabs { display: none; }
    .ctrl-right { width: 100%; flex-direction: column; align-items: stretch; gap: 7px; padding: 0; }
    .win-pills { justify-content: space-between; width: 100%; }
    .w-pill { flex: 1; text-align: center; padding: 6px 4px; font-size: 10.5px; }
    .search-input { width: 100%; min-height: 38px; font-size: 13px; padding: 7px 12px; }

    .battle-bar { padding: 10px 12px; }
    .battle-top {
      display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 4px 10px; align-items: start;
    }
    .battle-side { flex-direction: column; gap: 1px; min-width: 0; overflow: hidden; }
    .battle-side.chase { align-items: flex-end; text-align: right; margin-left: 0 !important; }
    .battle-name { font-size: 16px; max-width: 100%; }
    .battle-side span:not(.battle-name) { font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
    .battle-mid { grid-column: 1 / -1; width: 100%; order: 3; text-align: center; padding-top: 2px; }

    .main-grid { grid-template-columns: minmax(0, 1fr); width: 100%; max-width: 100%; }
    .col-left, .col-right { border-right: none; width: 100%; min-width: 0; max-width: 100%; overflow-x: hidden; }
    .main-grid[data-mobile-tab="ranking"] .col-right { display: none; }
    .main-grid[data-mobile-tab="feed"] .col-left { display: none; }

    .sec-head { padding: 10px 12px; font-size: 9.5px; gap: 7px; }
    .sec-head .head-tools { width: 100%; justify-content: space-between; gap: 6px; }
    .s-pill { padding: 4px 8px; min-height: 26px; }
    .lb-head { display: none; }
    .p-row {
      width: 100%; max-width: 100%; min-width: 0;
      grid-template-columns: 26px minmax(0, 1fr) minmax(76px, auto);
      grid-template-areas: "pos name usd" "pos bar bar" "pos donor donor";
      gap: 5px 8px; padding: 11px 12px; overflow: hidden;
    }
    .p-row .pos { grid-area: pos; font-size: 19px; align-self: start; padding-top: 1px; }
    .p-row .name-col { grid-area: name; min-width: 0; max-width: 100%; overflow: hidden; }
    .p-row .p-topdonor, .p-row .num-sc, .p-row .num-pct, .p-row .num-gap { display: none; }
    .p-row .p-name { font-size: 14px; }
    .p-row .track { grid-area: bar; height: 8px; width: 100%; max-width: 100%; }
    .p-row .num-usd { grid-area: usd; font-size: 13px; text-align: right; max-width: 112px; }
    .p-row .m-donor-line {
      grid-area: donor; display: block; font-family: var(--font-mono); font-size: 10px; color: var(--muted);
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; max-width: 100%;
    }
    .p-row .m-donor-line b { color: var(--ink-soft); font-weight: 500; }

    .donor-drawer { padding: 10px 12px 12px; max-width: 100%; overflow-x: hidden; }
    .d-row { grid-template-columns: 22px minmax(0, 1fr) 40px 76px; gap: 6px; font-size: 11px; }
    .d-track { display: none; }

    .donors-view.active, .an-grid, .aud-top-grid { grid-template-columns: minmax(0, 1fr); }
    .an-block { border-right: none; padding: 14px 12px; }
    .cmp-head, .cmp-row { grid-template-columns: minmax(90px, 1fr) 54px 54px 66px; font-size: 10px; }
    .for-row { grid-template-columns: minmax(0, 1.3fr) 104px 72px; font-size: 10px; }
    .for-hide-m { display: none; }
    .cmp-hide-m { display: none; }
    .day-row { grid-template-columns: 80px 36px 74px minmax(0, 1fr); font-size: 10px; }
    .dsub-row { grid-template-columns: minmax(0, 1.3fr) 76px 90px; font-size: 10px; }
    .dsub-hide-m { display: none; }
    .curr-row { grid-template-columns: minmax(0, 1fr) 80px 46px; font-size: 10px; }
    .curr-hide-m { display: none; }
    .day-hide-m { display: none; }
    .g-row { grid-template-columns: 28px minmax(0, 1fr) 42px 78px; gap: 8px; padding: 10px 12px; }
    .g-row .pos { font-size: 17px; }
    .g-row .d-track { display: none; }
    .p-donors-card, .insult-item, .feed-item { padding: 11px 12px; }
    .feed-item.big { padding-left: 9px; }

    .app-foot { padding: 9px 12px; font-size: 9.5px; }
    .toast-wrap { right: 10px; left: 10px; bottom: calc(74px + env(safe-area-inset-bottom)); max-width: none; width: auto; }

    /* Native Bottom Nav Bar */
    .mobile-nav {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      position: fixed; left: 0; right: 0; bottom: 0; z-index: 50;
      background: rgba(8,8,11,0.92);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-top: 1px solid var(--rule-strong);
      padding: 4px 2px calc(5px + env(safe-area-inset-bottom));
    }
    .m-tab {
      background: transparent; border: none; color: var(--muted);
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
      padding: 6px 2px; min-height: 48px; cursor: pointer;
      font-family: var(--font-mono); font-size: 9px; font-weight: 500;
      position: relative; transition: color 0.14s ease;
    }
    .m-tab svg { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.9; stroke-linecap: round; stroke-linejoin: round; }
    .m-tab.active { color: #fff; font-weight: 600; }
    .m-tab.active::before {
      content: ""; position: absolute; top: -5px; left: 24%; right: 24%; height: 2.5px;
      border-radius: 999px; background: var(--accent); box-shadow: 0 0 10px var(--accent);
    }
  }
  @media (max-width: 360px) {
    .subs-inner { grid-template-columns: minmax(0, 1fr) 92px; gap: 8px; }
    .mini-gauge-box { width: 92px; height: 58px; }
    .sum-cell.sum-subs .sum-val.sm { font-size: 25px; }
  }
  @media (min-width: 961px) {
    .m-donor-line { display: none; }
  }
  @media (prefers-reduced-motion: reduce) {
    * { scroll-behavior: auto !important; animation: none !important; transition: none !important; }
  }
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="live-tag" id="liveBadge">EN VIVO</span>
      <h1 id="streamTitle">La Casa de Alofoke 3</h1>
      <span class="vid" id="vidInfo">Dxi1CRQMQZo · 24/7</span>
    </div>
    <div class="topbar-right">
      <span class="poll-chip"><span class="sse-dot" id="sseDot"></span><span id="pollTime">Conectando...</span></span>
      <button class="btn-top icon-btn" id="soundBtn" type="button" onclick="toggleSound()" title="Sonido al entrar nuevo Super Chat" aria-label="Sonido">🔇</button>
      <a class="btn-top reel" href="/reel">Reel</a>
      <button class="btn-top" type="button" onclick="openShareCard()">Tarjeta</button>
      <a class="btn-top hide-m" href="/overlay" target="_blank" title="Overlay OBS / pantalla completa">OBS</a>
      <a class="btn-top hide-m" href="/api/export.csv">CSV</a>
    </div>
  </header>

  <div class="err-banner" id="errBanner"></div>

  <section class="summary-strip" aria-label="Resumen en vivo">
    <div class="sum-cell sum-total">
      <div class="sum-total-body">
        <span class="sum-label" id="totalLabel">Total equiv. (USD)</span>
        <div class="sum-val" id="totalUsd">$0.00</div>
        <span class="sum-sub" id="otherCurr">Esperando envíos</span>
      </div>
      <div class="sum-total-side">
        <span>VELOCIDAD</span>
        <b id="totalRateM">$0/h</b>
        <span id="totalNetM">70% est.</span>
      </div>
    </div>

    <button class="sum-cell sum-click sum-subs" id="subsCell" type="button" onclick="setView('audience')">
      <span class="sum-label">Suscriptores canal (vivo)</span>
      <div class="subs-inner">
        <div class="subs-text">
          <div class="sum-val sm" id="subsVal">—</div>
          <span class="sum-sub" id="subsSub">Consultando...</span>
        </div>
        <div class="mini-gauge-box" id="miniGauge" aria-label="Aguja de suscriptores 24h"></div>
      </div>
    </button>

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

    <button class="sum-cell sum-click" type="button" onclick="setView('insults')">
      <span class="sum-label">Insultos a Alofoke</span>
      <div class="sum-val sm" id="insultTotal">0</div>
      <span class="sum-sub" id="insultSub">0 chat · 0 SC</span>
    </button>
  </section>

  <nav class="control-bar" aria-label="Vistas y ventanas">
    <div class="tabs">
      <button class="tab active" type="button" data-view="ranking">Ranking</button>
      <button class="tab" type="button" data-view="donors">Top Donadores</button>
      <button class="tab" type="button" data-view="audience">Audiencia &amp; Subs</button>
      <button class="tab" type="button" data-view="analysis">Análisis Forense</button>
      <button class="tab" type="button" data-view="insults">Alofoke</button>
      <button class="tab mobile-only" type="button" data-view="feed">En Vivo</button>
    </div>
    <div class="ctrl-right">
      <div class="win-pills" id="winPills" aria-label="Ventana de tiempo">
        <button class="w-pill on" type="button" data-win="all">Todo</button>
        <button class="w-pill" type="button" data-win="today">Hoy RD</button>
        <button class="w-pill" type="button" data-win="24h">24h</button>
        <button class="w-pill" type="button" data-win="6h">6h</button>
        <button class="w-pill" type="button" data-win="1h">1h</button>
      </div>
      <div class="search-wrap">
        <input class="search-input" id="filterInput" type="search" placeholder="Filtrar participante, @donador..." aria-label="Filtrar datos" />
        <span class="kbd-hint">/</span>
      </div>
    </div>
  </nav>

  <!-- Main Ranking + Feed -->
  <main class="main-grid" id="mainGrid" data-mobile-tab="ranking">
    <section class="col-left">
      <div class="battle-bar" id="battleBar" aria-label="Duelo por el liderazgo">
        <div class="battle-top">
          <div class="battle-side lead"><span class="battle-name" id="btNameA">—</span><span id="btValA">$0</span></div>
          <div class="battle-mid" id="btMid">—</div>
          <div class="battle-side chase" style="margin-left:auto"><span id="btValB">$0</span><span class="battle-name" id="btNameB">—</span></div>
        </div>
        <div class="battle-track">
          <div class="battle-fill-a" id="btFillA" style="width:50%"></div>
          <div class="battle-fill-b" id="btFillB" style="width:50%"></div>
        </div>
      </div>

      <div class="sec-head">
        <strong id="lbTitle">TABLA DE POSICIONES · SUPER CHATS</strong>
        <div class="head-tools">
          <div class="status-pills" id="sortPills" aria-label="Ordenar por">
            <button class="s-pill on" type="button" data-sort="usd">USD</button>
            <button class="s-pill" type="button" data-sort="count">SC</button>
            <button class="s-pill" type="button" data-sort="chat">Chat</button>
            <button class="s-pill" type="button" data-sort="organic">Orgánico</button>
            <button class="s-pill" type="button" data-sort="official">Oficial</button>
          </div>
          <div class="status-pills" id="statusPills">
            <button class="s-pill on" type="button" data-status="all">Todos 26</button>
            <button class="s-pill" type="button" data-status="active">Activos 16</button>
            <button class="s-pill" type="button" data-status="out">OUT 10</button>
          </div>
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
      <div class="sec-head" style="border-top:1px solid var(--rule)"><strong>CRUCES DE BANDOS</strong><span>Donaron a 2+ participantes</span></div>
      <div id="crossDonors"></div>
    </div>
    <aside class="col-right">
      <div class="sec-head"><strong>TOP DONADORES POR PARTICIPANTE</strong><span>Top 5 de cada concursante</span></div>
      <div id="participantDonors"></div>
    </aside>
  </section>

  <!-- 24/7 Audience & Marathon View -->
  <section class="audience-view" id="audienceView">
    <div class="kpi4">
      <div class="kpi4-cell"><div class="sum-label">Suscriptores en vivo</div><div class="sum-val sm" id="audSubs">—</div><div class="sum-sub" id="audSubsMeta">—</div></div>
      <div class="kpi4-cell"><div class="sum-label">Ritmo / Hito</div><div class="sum-val sm" id="audRate">—</div><div class="sum-sub" id="audMilestone">—</div></div>
      <div class="kpi4-cell"><div class="sum-label">Likes del directo</div><div class="sum-val sm" id="audLikes">—</div><div class="sum-sub" id="audLikesMeta">Espectadores ocultos por el canal</div></div>
      <div class="kpi4-cell"><div class="sum-label">Maratón 24/7 &amp; Uptime</div><div class="sum-val sm" id="audUptime">—</div><div class="sum-sub" id="audMarathon">—</div></div>
    </div>

    <div class="aud-top-grid">
      <div class="an-block" style="display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
        <div class="an-title" style="width:100%">AGUJA DE SUSCRIPTORES (24H) <span id="gaugeSpanLabel">Pérdida vs ganancia</span></div>
        <div id="bigGauge" style="width:100%;max-width:350px"></div>
        <div id="gaugeFoot" style="font-family:var(--font-mono);font-size:11px;color:var(--muted);margin-top:8px">—</div>
      </div>
      <div class="an-block" style="border-right:none">
        <div class="tv-card">
          <div class="tv-bar">
            <div class="tv-sym">
              <b>ALOFOKE / SUBS</b>
              <span id="tvLivePrice" style="font-weight:700;font-size:13px">—</span>
              <span id="tvLiveDelta" style="font-size:10.5px">—</span>
            </div>
            <div style="display:flex;gap:4px;align-items:center;flex-wrap:wrap">
              <button class="w-pill on" type="button" id="tvViewDaily" onclick="setTvView('daily')">Desde Día 1</button>
              <button class="w-pill" type="button" id="tvViewLive" onclick="setTvView('live')">En Vivo</button>
              <button class="w-pill" type="button" onclick="resetTvZoom()">Reset</button>
            </div>
          </div>
          <div class="tv-ohlc" id="tvOhlc">Cargando histórico oficial desde el Día 1 (23 Nov 2026)...</div>
          <div id="tvSubsContainer" style="width:100%;height:300px;position:relative"></div>
          <div style="font-family:var(--font-mono);font-size:9.5px;color:#6f7380;margin-top:7px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px">
            <span>Fuente: SocialBlade (API oficial diaria) + socialcounts.org (vivo)</span>
            <span>Rueda/pellizco para zoom · arrastra para mover</span>
          </div>
        </div>
        <div class="an-title" style="margin-top:14px">LIKES DEL DIRECTO (24H) <span id="likesChartMeta">TradingView Chart</span></div>
        <div id="tvLikesContainer" style="width:100%;height:160px;position:relative"></div>
      </div>
    </div>

    <div class="an-block" style="border-right:none">
      <div class="an-title">HISTORIAL OFICIAL DÍA POR DÍA (DESDE DÍA 1 · 23 NOV 2026) <span id="dailySubsMeta">SocialBlade / YouTube API</span></div>
      <div style="max-height:280px;overflow-y:auto" class="tbl-scroll">
        <div class="day-row head dsub-row"><span>DÍA / FECHA</span><span class="r">Δ DIARIO</span><span class="r">SUSCRIPTORES</span><span class="dsub-hide-m">VISTAS TOTALES</span><span class="r day-hide-m">VIDEOS</span></div>
        <div id="dailySubsRows"></div>
      </div>
    </div>

    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">RESUMEN POR DÍA (HORA RD · UTC-4) <span>Acumulado real</span></div>
        <div class="day-row head"><span>FECHA RD</span><span class="r">SC</span><span class="r">TOTAL USD</span><span>LÍDER</span><span class="r day-hide-m">LÍDER USD</span></div>
        <div id="dailyList"></div>
      </div>
      <div class="an-block">
        <div class="an-title">SALUD DEL RASTREO 24/7 &amp; HUECOS (&gt;60s) <span id="gapsMeta">Sin cortes</span></div>
        <div id="gapsList"></div>
      </div>
    </div>
  </section>

  <!-- Full Analytics View -->
  <section class="analysis-view" id="analysisView">
    <div class="an-block" style="border-right:none">
      <div class="an-title">AUDITORÍA FORENSE: ¿APOYO ORGÁNICO O CONCENTRADO? <span id="forMeta">Evaluando cuentas públicas...</span></div>
      <div style="font-family:var(--font-mono);font-size:10px;color:var(--muted);margin-bottom:10px;line-height:1.45">
        Indicadores estadísticos públicos (diversidad HHI, antigüedad de cuentas donadoras, micro-donaciones ≤$5, ritmo temporal y brecha chat vs SC vs oficial). <b>No prueba</b> quién paga ni fraude, solo evidencia patrones concentrados o inusuales.
      </div>
      <div class="status-row" id="forSummary" style="margin-bottom:12px"></div>
      <div class="cmp-head for-row">
        <span>PARTICIPANTE</span>
        <span class="r">ORGÁNICO</span>
        <span class="r">HHI / #1</span>
        <span class="r for-hide-m">$ RIESGO</span>
        <span class="r for-hide-m">≤$5</span>
        <span class="r for-hide-m">BRECHA</span>
      </div>
      <div id="forRows"></div>
    </div>

    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">USD POR HORA (UTC) <span id="hourlyMeta">Baseline 0</span></div>
        <div id="hourlyChart"></div>
      </div>
      <div class="an-block">
        <div class="an-title">TIMELINE VIRAL &amp; PICOS (5 MIN) <span>Rebases, picos y cambios</span></div>
        <div id="spikesList"></div>
      </div>
    </div>

    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">COMPARATIVA: CHAT vs SC VIVO vs TABLA OFICIAL <span id="offMeta">Cargando...</span></div>
        <div class="cmp-head">
          <span>PARTICIPANTE</span>
          <span class="r">CHAT %</span>
          <span class="r">SC VIVO %</span>
          <span class="r cmp-hide-m">OFICIAL %</span>
          <span class="r">OFIC. PTS</span>
        </div>
        <div id="cmpRows"></div>
      </div>
      <div class="an-block">
        <div class="an-title">ANOMALÍAS Y RÁFAGAS COORDINADAS <span>Mensajes repetidos ≥ 3×</span></div>
        <div id="anomList"></div>
        <div class="an-title" style="margin-top:16px">DESGLOSE POR PAÍS / MONEDA <span>FX en vivo</span></div>
        <div id="currList"></div>
      </div>
    </div>

    <div class="an-grid">
      <div class="an-block">
        <div class="an-title">MEMBRESÍAS Y LIVE GIFTS <span id="memMeta">0 nuevas · 0 regaladas</span></div>
        <div id="memList"></div>
      </div>
      <div class="an-block" style="border-right:none">
        <div class="an-title">AUDITORÍA, PERSISTENCIA Y ALERTAS <span>Render + Supabase 24/7</span></div>
        <div class="status-row" id="integGrid"></div>
        <div id="auditReasons" style="margin-top:12px;font-family:var(--font-mono);font-size:11px;color:var(--muted)"></div>
      </div>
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

  <footer class="app-foot">
    <div class="foot-grp">
      <span><span class="foot-dot" id="footSupaDot"></span><span id="footSupaTxt">Supabase: verificando...</span></span>
      <span id="footSse">SSE: 0 conectados</span>
    </div>
    <div class="foot-grp">
      <span id="footSync">Sync —</span>
      <span>UI v3 · Mobile Fix · Atajos: / · 1-5</span>
    </div>
  </footer>

  <!-- Live Toast Notification Stack -->
  <div class="toast-wrap" id="toastWrap" aria-live="polite"></div>

  <!-- Native Mobile Bottom Nav -->
  <nav class="mobile-nav" aria-label="Navegación móvil">
    <button class="m-tab active" type="button" data-view="ranking">
      <svg viewBox="0 0 24 24"><path d="M4 20h16M7 20V10M12 20V4M17 20v-7"/></svg>
      <span>Ranking</span>
    </button>
    <button class="m-tab" type="button" data-view="donors">
      <svg viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/></svg>
      <span>Top</span>
    </button>
    <button class="m-tab" type="button" data-view="audience">
      <svg viewBox="0 0 24 24"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>
      <span>Subs</span>
    </button>
    <button class="m-tab" type="button" data-view="analysis">
      <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>
      <span>Forense</span>
    </button>
    <button class="m-tab" type="button" data-view="insults">
      <svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
      <span>Alofoke</span>
    </button>
    <button class="m-tab" type="button" data-view="feed">
      <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="2"/><path d="M16.24 7.76a6 6 0 0 1 0 8.49M7.76 16.24a6 6 0 0 1 0-8.49"/></svg>
      <span>En Vivo</span>
    </button>
  </nav>

  <!-- PNG Share Card Modal (100% browser Canvas, zero server deps) -->
  <div class="share-modal" id="shareModal" onclick="if(event.target===this)closeShareCard()">
    <div class="share-box">
      <div style="display:flex;justify-content:space-between;align-items:center;font-family:var(--font-mono);font-size:11px">
        <strong>GENERAR TARJETA PNG</strong>
        <button class="btn-top" type="button" onclick="closeShareCard()">Cerrar</button>
      </div>
      <div style="display:flex;gap:6px">
        <button class="w-pill on" id="fmtStory" type="button" onclick="setCardFmt('story')">Story / Reel 9:16</button>
        <button class="w-pill" id="fmtSquare" type="button" onclick="setCardFmt('square')">Post X / IG 1:1</button>
      </div>
      <canvas id="shareCanvas" width="1080" height="1920"></canvas>
      <div class="share-actions">
        <button class="btn-top reel" type="button" onclick="downloadOrShareCard()">Compartir / Descargar PNG</button>
        <span style="font-family:var(--font-mono);font-size:10px;color:var(--muted);align-self:center" id="shareHint">Listo para IG, X o WhatsApp</span>
      </div>
    </div>
  </div>

<script>
let currentView = "ranking";
let currentWindow = "all";
let statusFilter = "all";
let sortMode = "usd";
let expanded = new Set();
let editingId = null;
let lastData = null;
let lastSubsCount = null;
let soundOn = false;
let audioCtx = null;

const PARTICIPANT_OPTIONS = [
  "Sin asignar", "Edward Cruz", "Pouzi", "Bororo", "Valu Valcarcel", "Placi", "Davis Flow",
  "Kerry Kambell", "Hector Poncelas", "Alondra Carvajal", "Andrea Valdiri", "Nesi PR",
  "Genesis Escorihuela", "Serpiente Venenosa", "Masha", "Manuel Conet", "Carlos Montesquieu",
  "Supremo", "Elsa Oseguera", "Rony Alca", "Salma Flores", "Monchy Cadena",
  "Ely La Bella", "Luis Vergel", "Kimberlyn Navarro", "Las Ocurrencias de Victor", "Las Mellas 3030"
];

const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = v => "$" + Number(v || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtOther = obj => Object.entries(obj || {}).map(([k,v]) => `${k} ${Number(v).toLocaleString("en-US",{maximumFractionDigits:2})}`).join(" · ");
const winLabels = { all: "Todo", today: "Hoy RD", "24h": "24h", "6h": "6h", "1h": "1h" };
const reasonLabels = { team: "#team", apoyo: "apoyo", mencion_unica: "mención", emoji: "emoji", aproximado: "aprox.", manual: "manual", multi_mencion: "múltiple", negativo: "negativo", vacio: "sin texto", sin_nombre: "general" };

function playChime(usd) {
  if (!soundOn) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const g = audioCtx.createGain();
    osc.type = "triangle";
    osc.frequency.value = usd >= 50 ? 660 : (usd >= 20 ? 554 : 440);
    g.gain.setValueAtTime(0.06, audioCtx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.28);
    osc.connect(g); g.connect(audioCtx.destination);
    osc.start(); osc.stop(audioCtx.currentTime + 0.3);
  } catch (_) {}
}

function toggleSound() {
  soundOn = !soundOn;
  const b = document.getElementById("soundBtn");
  if (b) b.textContent = soundOn ? "🔊" : "🔇";
  if (soundOn) playChime(25);
}

function showScToast(s) {
  const wrap = document.getElementById("toastWrap");
  if (!wrap || !s) return;
  const usd = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
  playChime(usd);
  const el = document.createElement("div");
  el.className = "sc-toast";
  el.onclick = () => { location.href = "/reel"; };
  el.innerHTML = `<div class="sc-toast-top"><span class="sc-toast-amt">${esc(s.amount_text || money(usd))}</span><span class="sc-toast-tg">${esc(s.participant || "Sin asignar")}</span></div><div class="sc-toast-msg"><b>${esc(s.author || "Anónimo")}</b>${s.message ? " · " + esc(s.message) : ""}</div>`;
  wrap.appendChild(el);
  while (wrap.children.length > 3) wrap.removeChild(wrap.firstChild);
  setTimeout(() => { if (el.parentNode) el.parentNode.removeChild(el); }, 6200);
}

function trustBadge(dp) {
  if (!dp || !dp.trust_label) return "";
  const sc = Number(dp.trust_score || 0);
  const cls = sc >= 70 ? "ok" : (sc >= 45 ? "mid" : (sc >= 25 ? "warn" : "bad"));
  const days = dp.account_age_days;
  const age = days == null ? "" : (days >= 365 ? `${Math.floor(days/365)}a ` : (days >= 30 ? `${Math.floor(days/30)}m ` : `${days}d `));
  const tip = `Score actividad: ${sc}/100 (${dp.trust_label}) · ${dp.signals || ""}\nNota: estima antigüedad y actividad pública en YouTube; no prueba con 100% si es persona real o cuenta secundaria.`;
  return `<span class="trust-pill ${cls}" title="${esc(tip)}">${esc(age + dp.trust_label)}</span>`;
}

function fmtTime(utcStr) {
  if (!utcStr) return "—";
  const d = new Date(utcStr.replace(" UTC", "Z").replace(" ", "T"));
  return isNaN(d) ? utcStr : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function flashEl(el, dir) {
  if (!el) return;
  el.classList.remove("flash-up", "flash-down");
  void el.offsetWidth;
  el.classList.add(dir > 0 ? "flash-up" : "flash-down");
}

function setView(v) {
  currentView = v;
  document.querySelectorAll(".tab, .m-tab").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  const mg = document.getElementById("mainGrid");
  const dv = document.getElementById("donorsView");
  const au = document.getElementById("audienceView");
  const av = document.getElementById("analysisView");
  const iv = document.getElementById("insultsView");
  mg.classList.add("hidden"); dv.classList.remove("active"); au.classList.remove("active"); av.classList.remove("active"); iv.classList.remove("active");
  if (v === "donors") dv.classList.add("active");
  else if (v === "audience") { au.classList.add("active"); setTimeout(() => { if (lastData && lastData.subscribers) drawTradingSubs(lastData.subscribers); }, 40); }
  else if (v === "analysis") av.classList.add("active");
  else if (v === "insults") iv.classList.add("active");
  else { mg.classList.remove("hidden"); mg.setAttribute("data-mobile-tab", v === "feed" ? "feed" : "ranking"); }
}

document.querySelectorAll(".tab, .m-tab").forEach(b => b.addEventListener("click", () => setView(b.dataset.view)));
document.querySelectorAll("#winPills .w-pill").forEach(b => b.addEventListener("click", () => {
  currentWindow = b.dataset.win;
  document.querySelectorAll("#winPills .w-pill").forEach(x => x.classList.toggle("on", x.dataset.win === currentWindow));
  refresh();
}));
document.querySelectorAll("#statusPills .s-pill").forEach(b => b.addEventListener("click", () => {
  statusFilter = b.dataset.status;
  document.querySelectorAll("#statusPills .s-pill").forEach(x => x.classList.toggle("on", x.dataset.status === statusFilter));
  if (lastData) render(lastData);
}));
document.querySelectorAll("#sortPills .s-pill").forEach(b => b.addEventListener("click", () => {
  sortMode = b.dataset.sort;
  document.querySelectorAll("#sortPills .s-pill").forEach(x => x.classList.toggle("on", x.dataset.sort === sortMode));
  if (lastData) render(lastData);
}));
document.getElementById("filterInput").addEventListener("input", () => { if (lastData) render(lastData); });

window.addEventListener("keydown", e => {
  const tag = (e.target && e.target.tagName) || "";
  if (e.key === "Escape") {
    closeShareCard();
    if (tag === "INPUT") e.target.blur();
    return;
  }
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
  if (e.key === "/") {
    e.preventDefault();
    document.getElementById("filterInput").focus();
  } else if (e.key === "1") setView("ranking");
  else if (e.key === "2") setView("donors");
  else if (e.key === "3") setView("audience");
  else if (e.key === "4") setView("analysis");
  else if (e.key === "5") setView("insults");
});

function toggleRow(name) {
  if (expanded.has(name)) expanded.delete(name);
  else expanded.add(name);
  if (lastData) render(lastData);
}

function startOverride(id) {
  editingId = (editingId === id) ? null : id;
  if (lastData) render(lastData);
}

async function saveOverride(id) {
  const sel = document.getElementById("ovr_" + id);
  if (!sel) return;
  let tok = sessionStorage.getItem("alofoke_admin_token") || "";
  if (!tok) {
    tok = prompt("Ingresa ADMIN_TOKEN (configurado en Render):") || "";
    if (!tok) return;
    sessionStorage.setItem("alofoke_admin_token", tok);
  }
  try {
    const r = await fetch("/api/admin/override", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Admin-Token": tok },
      body: JSON.stringify({ id, participant: sel.value }),
    });
    if (r.status === 403) {
      sessionStorage.removeItem("alofoke_admin_token");
      alert("ADMIN_TOKEN incorrecto o no configurado.");
      return;
    }
    if (!r.ok) throw new Error("HTTP " + r.status);
    editingId = null;
    refresh();
  } catch (e) {
    alert("Error al reasignar: " + e.message);
  }
}

function renderHourlyChart(series) {
  if (!series || !series.length) return `<div class="empty" style="padding:12px 0">Esperando datos horarios...</div>`;
  const maxV = Math.max(...series.map(x => x.usd), 1);
  const w = 640, h = 152, padB = 22, padT = 14, innerH = h - padB - padT;
  const gap = 4, bw = Math.max(8, (w - gap * series.length) / series.length);
  const bars = series.map((pt, i) => {
    const bh = Math.max(2, (pt.usd / maxV) * innerH);
    const x = i * (bw + gap);
    const y = padT + (innerH - bh);
    const fill = pt.usd === maxV ? "#e10600" : "#64646f";
    const lbl = pt.hour.slice(11, 13) + "h";
    return `<g><rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" fill="${fill}" rx="2"><title>${esc(pt.hour)} · ${money(pt.usd)} (${pt.count} SC)</title></rect>`
      + (series.length <= 16 || i % 2 === 0 ? `<text x="${(x + bw/2).toFixed(1)}" y="${h-6}" text-anchor="middle" fill="#8b8b96" font-family="IBM Plex Mono" font-size="9">${lbl}</text>` : "")
      + `</g>`;
  }).join("");
  document.getElementById("hourlyMeta").textContent = `Pico ${money(maxV)} · UTC`;
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" role="img" aria-label="USD por hora">
    <line x1="0" y1="${padT}" x2="${w}" y2="${padT}" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
    <line x1="0" y1="${padT + innerH/2}" x2="${w}" y2="${padT + innerH/2}" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
    <line x1="0" y1="${padT + innerH}" x2="${w}" y2="${padT + innerH}" stroke="rgba(255,255,255,0.12)" stroke-width="1"/>
    ${bars}
  </svg>`;
}

function gaugeScaleFor(val) {
  const a = Math.abs(Number(val || 0));
  for (const cap of [2000, 5000, 10000, 25000, 50000, 100000, 250000]) {
    if (a <= cap * 0.92) return cap;
  }
  return Math.max(500000, Math.ceil(a / 100000) * 100000);
}

function fmtShortK(n) {
  const a = Math.abs(n);
  const s = n < 0 ? "-" : (n > 0 ? "+" : "");
  return a >= 1000 ? `${s}${(a / 1000).toFixed(a % 1000 === 0 ? 0 : 1)}k` : `${s}${a}`;
}

function renderSubsGauge(subs, compact) {
  const raw = subs && subs.delta_24h != null ? Number(subs.delta_24h) : Number((subs && subs.delta) || 0);
  const maxAbs = gaugeScaleFor(raw);
  const clamped = Math.max(-maxAbs, Math.min(maxAbs, raw));
  const angle = (clamped / maxAbs) * 90;
  const color = raw < 0 ? "#ef4444" : (raw > 0 ? "#22c55e" : "#8b8b96");
  const spanH = subs && subs.delta_24h_span_hours != null ? Number(subs.delta_24h_span_hours) : null;
  const spanTxt = spanH == null ? "sesión" : (spanH >= 23 ? "24h" : (spanH >= 1 ? `${spanH.toFixed(1)}h` : `${Math.max(1, Math.round(spanH * 60))}m`));

  if (compact) {
    return `<svg viewBox="0 0 116 74" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Aguja ${raw}" style="display:block">
      <path d="M 16 51 A 42 42 0 0 1 58 9" fill="none" stroke="rgba(239,68,68,0.18)" stroke-width="10"/>
      <path d="M 58 9 A 42 42 0 0 1 100 51" fill="none" stroke="rgba(34,197,94,0.18)" stroke-width="10"/>
      <path d="M 16 51 A 42 42 0 0 1 31 20" fill="none" stroke="#ef4444" stroke-width="7"/>
      <path d="M 33 18 A 42 42 0 0 1 56 9" fill="none" stroke="#f97316" stroke-width="7"/>
      <path d="M 60 9 A 42 42 0 0 1 83 18" fill="none" stroke="#84cc16" stroke-width="7"/>
      <path d="M 85 20 A 42 42 0 0 1 100 51" fill="none" stroke="#22c55e" stroke-width="7"/>
      <g transform="rotate(${angle.toFixed(1)} 58 51)" style="transition:transform 0.7s cubic-bezier(0.22,1,0.36,1)">
        <polygon points="55.5,51 60.5,51 58,14" fill="#f5f5f4"/>
      </g>
      <circle cx="58" cy="51" r="5" fill="${color}" stroke="#08080b" stroke-width="1.8"/>
      <text x="58" y="69" text-anchor="middle" fill="${color}" font-family="IBM Plex Mono" font-size="10.5" font-weight="600">${raw>0?"+":""}${raw.toLocaleString("en-US")}</text>
    </svg>`;
  }

  const ticks = [-1, -0.5, 0, 0.5, 1].map(f => {
    const a = (f * 90 - 90) * Math.PI / 180;
    const x1 = 160 + Math.cos(a) * 105, y1 = 152 + Math.sin(a) * 105;
    const x2 = 160 + Math.cos(a) * 120, y2 = 152 + Math.sin(a) * 120;
    const lx = 160 + Math.cos(a) * 84, ly = 152 + Math.sin(a) * 84;
    return `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="rgba(255,255,255,0.28)" stroke-width="2"/>`
      + `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="middle" fill="#8b8b96" font-family="IBM Plex Mono" font-size="10.5">${fmtShortK(Math.round(f * maxAbs))}</text>`;
  }).join("");

  const label = raw < 0 ? "SUSCRIPTORES PERDIDOS" : (raw > 0 ? "SUSCRIPTORES GANADOS" : "SIN CAMBIO NETO");
  return `<svg viewBox="0 0 320 230" width="100%" role="img" aria-label="Aguja de cambio de suscriptores" style="display:block">
    <path d="M 42 152 A 118 118 0 0 1 160 34" fill="none" stroke="rgba(239,68,68,0.16)" stroke-width="22"/>
    <path d="M 160 34 A 118 118 0 0 1 278 152" fill="none" stroke="rgba(34,197,94,0.16)" stroke-width="22"/>
    <path d="M 42 152 A 118 118 0 0 1 78 67" fill="none" stroke="#ef4444" stroke-width="13"/>
    <path d="M 81 64 A 118 118 0 0 1 157 34" fill="none" stroke="#f97316" stroke-width="13"/>
    <path d="M 163 34 A 118 118 0 0 1 239 64" fill="none" stroke="#84cc16" stroke-width="13"/>
    <path d="M 242 67 A 118 118 0 0 1 278 152" fill="none" stroke="#22c55e" stroke-width="13"/>
    ${ticks}
    <g transform="rotate(${angle.toFixed(1)} 160 152)" style="transition:transform 0.8s cubic-bezier(0.22,1,0.36,1)">
      <polygon points="155.5,152 164.5,152 160,40" fill="#f5f5f4"/>
    </g>
    <circle cx="160" cy="152" r="12" fill="${color}" stroke="#0b0b0f" stroke-width="3.5"/>
    <circle cx="160" cy="152" r="4" fill="#f5f5f4" opacity="0.85"/>
    <text x="160" y="194" text-anchor="middle" fill="${color}" font-family="Barlow Condensed" font-weight="800" font-size="38">${raw > 0 ? "+" : ""}${raw.toLocaleString("en-US")}</text>
    <text x="160" y="216" text-anchor="middle" fill="#8b8b96" font-family="IBM Plex Mono" font-size="9.5" letter-spacing="1.2">${label} · ${spanTxt.toUpperCase()}</text>
  </svg>`;
}

function renderSubsReadout(subs) {
  const subsEl = document.getElementById("subsVal");
  const subsSub = document.getElementById("subsSub");
  if (!subs || !subs.count) {
    subsEl.textContent = "—";
    subsSub.textContent = subs && subs.error ? "Reintentando..." : "Consultando...";
    return;
  }
  const c = Number(subs.count);
  const prev = lastSubsCount;
  lastSubsCount = c;
  subsEl.textContent = c.toLocaleString("en-US");
  if (prev != null && c !== prev) flashEl(subsEl, c - prev);

  const dl = subs.delta_24h != null ? Number(subs.delta_24h) : Number(subs.delta || 0);
  const sp = subs.delta_24h_span_hours != null ? Number(subs.delta_24h_span_hours) : null;
  const dlLbl = sp == null ? "sesión" : (sp >= 23 ? "24h" : (sp >= 1 ? `${sp.toFixed(1)}h` : `${Math.max(1, Math.round(sp * 60))}m`));
  const cls = dl > 0 ? "up" : (dl < 0 ? "down" : "flat");
  const dlTxt = dl > 0 ? `▲ +${dl.toLocaleString("en-US")}` : (dl < 0 ? `▼ ${dl.toLocaleString("en-US")}` : "0");
  const apiTxt = subs.api_count ? `API ${(subs.api_count / 1e6).toFixed(2)}M` : "";
  const extra1h = subs.delta_1h != null ? ` · 1h: ${subs.delta_1h >= 0 ? "+" : ""}${Number(subs.delta_1h).toLocaleString("en-US")}` : "";
  subsSub.innerHTML = `<span class="delta-pill ${cls}">${esc(dlTxt)} ${esc(dlLbl)}</span> ${esc(apiTxt + extra1h)}`;
}

let tvView = "daily";
let tvSubsChart = null, tvSubsArea = null, tvSubsHist = null;
let tvLikesChart = null, tvLikesArea = null;
let tvLastSubs = null;
let tvNeedsFit = true;
let tvLikesFit = true;

function setTvView(v) {
  tvView = v;
  tvNeedsFit = true;
  document.getElementById("tvViewDaily").classList.toggle("on", v === "daily");
  document.getElementById("tvViewLive").classList.toggle("on", v === "live");
  drawTradingSubs(tvLastSubs);
}
function resetTvZoom() {
  if (tvSubsChart) tvSubsChart.timeScale().fitContent();
  if (tvLikesChart) tvLikesChart.timeScale().fitContent();
}

function _ensureTvSubsChart() {
  const el = document.getElementById("tvSubsContainer");
  if (!el || typeof LightweightCharts === "undefined") return false;
  if (!tvSubsChart) {
    tvSubsChart = LightweightCharts.createChart(el, {
      layout: { background: { color: "#0a0b0e" }, textColor: "#9ca3af", fontFamily: "IBM Plex Mono, monospace", fontSize: 10 },
      grid: { vertLines: { color: "#171922" }, horzLines: { color: "#171922" } },
      crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
      rightPriceScale: { borderColor: "#262833", scaleMargins: { top: 0.1, bottom: 0.28 } },
      timeScale: { borderColor: "#262833", timeVisible: true, secondsVisible: false },
      handleScroll: true,
      handleScale: true,
      autoSize: true,
    });
    tvSubsArea = tvSubsChart.addAreaSeries({
      lineWidth: 2,
      priceFormat: { type: "custom", formatter: v => Math.round(v).toLocaleString("en-US") },
    });
    tvSubsHist = tvSubsChart.addHistogramSeries({
      priceScaleId: "delta",
      base: 0,
      priceFormat: { type: "custom", formatter: v => (v >= 0 ? "+" : "") + Math.round(v).toLocaleString("en-US") },
    });
    tvSubsChart.priceScale("delta").applyOptions({ scaleMargins: { top: 0.76, bottom: 0.02 }, visible: false });
    tvSubsChart.subscribeCrosshairMove(param => {
      if (!param || !param.time || !param.seriesData) return;
      const a = param.seriesData.get(tvSubsArea);
      const h = param.seriesData.get(tvSubsHist);
      if (a && a.value != null) {
        const tm = typeof param.time === "string" ? param.time : new Date(param.time * 1000).toLocaleString("es-DO", { timeZone: "America/Santo_Domingo", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
        const dTxt = h && h.value != null ? ` · Δ ${h.value >= 0 ? "+" : ""}${Math.round(h.value).toLocaleString("en-US")}` : "";
        document.getElementById("tvOhlc").textContent = `${tm} · Suscriptores: ${Math.round(a.value).toLocaleString("en-US")}${dTxt}`;
      }
    });
  }
  return true;
}

function _ensureTvLikesChart() {
  const el = document.getElementById("tvLikesContainer");
  if (!el || typeof LightweightCharts === "undefined") return false;
  if (!tvLikesChart) {
    tvLikesChart = LightweightCharts.createChart(el, {
      layout: { background: { color: "#0a0b0e" }, textColor: "#9ca3af", fontFamily: "IBM Plex Mono, monospace", fontSize: 10 },
      grid: { vertLines: { color: "#171922" }, horzLines: { color: "#171922" } },
      rightPriceScale: { borderColor: "#262833" },
      timeScale: { borderColor: "#262833", timeVisible: true, secondsVisible: false },
      autoSize: true,
    });
    tvLikesArea = tvLikesChart.addAreaSeries({
      lineColor: "#d4d4d8", topColor: "rgba(212,212,216,0.2)", bottomColor: "rgba(10,11,14,0)", lineWidth: 2,
      priceFormat: { type: "custom", formatter: v => Math.round(v).toLocaleString("en-US") },
    });
  }
  return true;
}

function drawTradingSubs(subs) {
  if (!subs) return;
  tvLastSubs = subs;
  const el = document.getElementById("tvSubsContainer");
  if (!el) return;
  if (typeof LightweightCharts === "undefined") {
    el.innerHTML = `<div class="empty">No se pudo cargar TradingView Lightweight Charts (bloqueo de red/CDN).</div>`;
    return;
  }
  if (_ensureTvSubsChart()) {
    if (tvView === "daily" && (subs.daily_history || []).length) {
      const dh = subs.daily_history;
      const areaData = dh.map(r => ({ time: r.date, value: Number(r.subscribers) }));
      const histData = dh.map(r => ({
        time: r.date,
        value: Number(r.delta || 0),
        color: r.delta > 0 ? "rgba(34,197,94,0.75)" : (r.delta < 0 ? "rgba(239,68,68,0.88)" : "rgba(148,163,184,0.35)"),
      }));
      const lastD = dh[dh.length - 1];
      const net24 = dh.length >= 2 ? (lastD.subscribers - dh[dh.length - 2].subscribers) : 0;
      const isDown = net24 < 0;
      tvSubsArea.applyOptions({
        lineColor: isDown ? "#ef4444" : "#22c55e",
        topColor: isDown ? "rgba(239,68,68,0.25)" : "rgba(34,197,94,0.25)",
        bottomColor: "rgba(10,11,14,0)",
      });
      tvSubsArea.setData(areaData);
      tvSubsHist.setData(histData);
      tvSubsChart.timeScale().applyOptions({ timeVisible: false });
      if (tvNeedsFit) { tvSubsChart.timeScale().fitContent(); tvNeedsFit = false; }
      const d1 = subs.day1_count || dh[0].subscribers;
      const d1Diff = lastD.subscribers - d1;
      document.getElementById("tvLivePrice").textContent = (subs.count ? Number(subs.count) : lastD.subscribers).toLocaleString("en-US");
      document.getElementById("tvLivePrice").style.color = isDown ? "#ef4444" : "#22c55e";
      document.getElementById("tvLiveDelta").textContent = `24h: ${net24>=0?"+":""}${net24.toLocaleString("en-US")} · Día 1: ${d1Diff>=0?"+":""}${d1Diff.toLocaleString("en-US")}`;
      document.getElementById("tvLiveDelta").style.color = isDown ? "#ef4444" : "#22c55e";
      document.getElementById("tvOhlc").textContent = `Día 1 (23 nov): ${Number(d1).toLocaleString("en-US")} · Pico: ${Math.max(...dh.map(x=>x.subscribers)).toLocaleString("en-US")} · Hoy: ${lastD.subscribers.toLocaleString("en-US")} (${net24>=0?"+":""}${net24.toLocaleString("en-US")})`;
    } else {
      const h = (subs.history || []).filter(p => p && p.t && p.count != null);
      const dedup = [];
      let lastT = 0;
      for (const p of h) {
        const ts = Math.floor(Number(p.t));
        if (ts > lastT) { dedup.push({ time: ts, value: Number(p.count) }); lastT = ts; }
      }
      if (dedup.length) {
        const net = dedup[dedup.length - 1].value - dedup[0].value;
        const isDown = net < 0;
        const hData = dedup.map((p, i) => {
          const dv = i === 0 ? 0 : p.value - dedup[i - 1].value;
          return { time: p.time, value: dv, color: dv > 0 ? "rgba(34,197,94,0.7)" : (dv < 0 ? "rgba(239,68,68,0.8)" : "rgba(148,163,184,0.3)") };
        });
        tvSubsArea.applyOptions({
          lineColor: isDown ? "#ef4444" : "#22c55e",
          topColor: isDown ? "rgba(239,68,68,0.24)" : "rgba(34,197,94,0.24)",
          bottomColor: "rgba(10,11,14,0)",
        });
        tvSubsChart.timeScale().applyOptions({ timeVisible: true });
        tvSubsArea.setData(dedup);
        tvSubsHist.setData(hData);
        if (tvNeedsFit) { tvSubsChart.timeScale().fitContent(); tvNeedsFit = false; }
        document.getElementById("tvLivePrice").textContent = Math.round(dedup[dedup.length-1].value).toLocaleString("en-US");
        document.getElementById("tvLivePrice").style.color = isDown ? "#ef4444" : "#22c55e";
        document.getElementById("tvLiveDelta").textContent = `Intradía: ${net>=0?"+":""}${Math.round(net).toLocaleString("en-US")}`;
        document.getElementById("tvLiveDelta").style.color = isDown ? "#ef4444" : "#22c55e";
        document.getElementById("tvOhlc").textContent = `${dedup.length} ticks en vivo (socialcounts.org)`;
      }
    }
  }
  if (_ensureTvLikesChart()) {
    const lh = (subs.history || []).filter(p => p && p.t && p.likes != null);
    const lDedup = [];
    let lt = 0;
    for (const p of lh) {
      const ts = Math.floor(Number(p.t));
      if (ts > lt) { lDedup.push({ time: ts, value: Number(p.likes) }); lt = ts; }
    }
    if (lDedup.length >= 2) {
      tvLikesArea.setData(lDedup);
      if (tvLikesFit) { tvLikesChart.timeScale().fitContent(); tvLikesFit = false; }
    }
  }
}

function render(d) {
  lastData = d;
  const q = document.getElementById("filterInput").value.trim().toLowerCase();
  const vel = d.velocity || {};
  const subs = d.subscribers || {};
  const ig = d.integrations || {};
  const aud = d.audit || {};
  const up = d.uptime || {};

  const badge = document.getElementById("liveBadge");
  badge.textContent = d.is_live ? "EN VIVO" : "OFFLINE";
  badge.classList.toggle("off", !d.is_live);
  document.getElementById("streamTitle").textContent = d.title || "La Casa de Alofoke 3";
  document.getElementById("vidInfo").textContent = `${d.video_id || "—"}${subs.marathon_day ? " · Día " + subs.marathon_day : ""} · 24/7`;
  document.getElementById("pollTime").textContent = d.last_poll ? `${fmtTime(d.last_poll)} · ${d.total_chat_actions.toLocaleString("en-US")} msgs` : "Conectando...";

  const errB = document.getElementById("errBanner");
  if (d.last_error) { errB.textContent = `Aviso: ${d.last_error}`; errB.classList.add("show"); }
  else { errB.classList.remove("show"); }

  const wLbl = winLabels[d.window || currentWindow] || "Todo";
  const totalUsd = Number(d.total_usd_equiv != null ? d.total_usd_equiv : 0);
  document.getElementById("totalLabel").textContent = `Total USD (${wLbl})`;
  document.getElementById("totalUsd").textContent = money(totalUsd);
  document.getElementById("otherCurr").textContent = `Neto ~${money(vel.net_est_70)} (70%) · ${money(vel.usd_per_hour)}/h`;
  document.getElementById("totalRateM").textContent = `${money(vel.usd_per_hour)}/h`;
  document.getElementById("totalNetM").textContent = `Neto ${money(vel.net_est_70)}`;

  document.getElementById("totalSc").textContent = d.total_superchats.toLocaleString("en-US");
  document.getElementById("avgSc").textContent = `Prom ${money(d.total_superchats > 0 ? totalUsd / d.total_superchats : 0)} · ${Number(vel.sc_per_hour || 0).toFixed(1)}/h`;

  const lb = d.leaderboard || [];
  const lead = lb[0] && (lb[0].usd > 0 || lb[0].count > 0) ? lb[0] : null;
  document.getElementById("leaderName").textContent = lead ? lead.participant.toUpperCase() : "—";
  document.getElementById("leaderSub").textContent = (lead && lb[1]) ? `${money(lead.usd)} · +${money(lead.usd - lb[1].usd)} vs #2` : "Esperando envíos";

  const gTop = (d.global_top_donors || [])[0];
  document.getElementById("topDonorGlobal").textContent = gTop ? gTop.author : "—";
  document.getElementById("topDonorSub").textContent = gTop ? `${money(gTop.usd)} · ${gTop.count} SC · ${gTop.primary_participant}` : `${d.total_chat_actions.toLocaleString("en-US")} msgs`;

  // Consistent Subscribers Readout + Gauges
  renderSubsReadout(subs);
  document.getElementById("miniGauge").innerHTML = renderSubsGauge(subs, true);
  document.getElementById("bigGauge").innerHTML = renderSubsGauge(subs, false);

  const ins = d.alofoke_insults || { total: 0, chat: 0, superchat: 0, recent: [] };
  document.getElementById("insultTotal").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insultSub").textContent = `${ins.chat || 0} chat · ${ins.superchat || 0} SC`;
  document.getElementById("insStatAll").textContent = Number(ins.total || 0).toLocaleString("en-US");
  document.getElementById("insStatChat").textContent = Number(ins.chat || 0).toLocaleString("en-US");
  document.getElementById("insStatSc").textContent = Number(ins.superchat || 0).toLocaleString("en-US");

  const insList = (ins.recent || []).filter(it => !q || (it.author||"").toLowerCase().includes(q) || (it.term||"").toLowerCase().includes(q) || (it.message||"").toLowerCase().includes(q));
  document.getElementById("insultsList").innerHTML = insList.length
    ? insList.map(it => `<div class="insult-item"><div class="insult-top"><span style="display:inline-flex;align-items:center;gap:6px"><span class="insult-src">${esc(it.source)}</span><span class="insult-term">${esc(it.term)}</span><span style="color:var(--ink)">${esc(it.author)}</span></span><span class="feed-time">${fmtTime(it.timestamp)}</span></div><p class="feed-msg">${esc(it.message)}</p></div>`).join("")
    : `<div class="empty">Aún no se han detectado insultos o críticas dirigidas a Alofoke / producción.</div>`;

  // Battle #1 vs #2 tug-of-war card
  const btBar = document.getElementById("battleBar");
  const btPool = statusFilter === "active" ? lb.filter(x => !x.eliminated) : (statusFilter === "out" ? lb.filter(x => x.eliminated) : lb);
  if (btPool.length >= 2 && btPool[0].usd > 0) {
    const a = btPool[0], b = btPool[1];
    const sumAB = Math.max(a.usd + b.usd, 1);
    const pctA = Math.max(12, Math.min(88, (a.usd / sumAB) * 100));
    const gapAB = Math.max(0, a.usd - b.usd);
    const sc20 = Math.max(1, Math.ceil(gapAB / 20));
    btBar.classList.add("show");
    document.getElementById("btNameA").textContent = a.participant;
    document.getElementById("btValA").textContent = `${money(a.usd)} (${a.count} SC)`;
    document.getElementById("btNameB").textContent = b.participant;
    document.getElementById("btValB").textContent = `${money(b.usd)} (${b.count} SC)`;
    document.getElementById("btMid").innerHTML = gapAB > 0
      ? `Ventaja <b>+${money(gapAB)}</b> · ≈ ${sc20} SC de $20 para empatar`
      : `<b>¡EMPATE EN #1!</b>`;
    document.getElementById("btFillA").style.width = pctA.toFixed(1) + "%";
    document.getElementById("btFillB").style.width = (100 - pctA).toFixed(1) + "%";
  } else {
    btBar.classList.remove("show");
  }

  // Leaderboard with client-side sort mode
  const sortLabels = { usd: "USD", count: "SC", chat: "CHAT", organic: "ORGÁNICO", official: "OFICIAL" };
  document.getElementById("lbTitle").textContent = `POSICIONES · ${wLbl.toUpperCase()} · POR ${sortLabels[sortMode] || "USD"}`;
  const maxUsd = Math.max(lead ? lead.usd : 0, 1);
  const filteredLb = lb.filter(x => {
    if (statusFilter === "active" && x.eliminated) return false;
    if (statusFilter === "out" && !x.eliminated) return false;
    if (!q) return true;
    return x.participant.toLowerCase().includes(q) || (x.top_donors || []).some(dn => dn.author.toLowerCase().includes(q));
  }).sort((a, b) => {
    if (sortMode === "count") return (b.count - a.count) || (b.usd - a.usd);
    if (sortMode === "chat") return ((b.chat_mentions||0) - (a.chat_mentions||0)) || (b.usd - a.usd);
    if (sortMode === "organic") {
      const sa = (a.forensic && a.forensic.organic_score != null) ? a.forensic.organic_score : -1;
      const sb = (b.forensic && b.forensic.organic_score != null) ? b.forensic.organic_score : -1;
      return (sb - sa) || (b.usd - a.usd);
    }
    if (sortMode === "official") return ((b.official_pts||0) - (a.official_pts||0)) || (b.usd - a.usd);
    return (b.usd - a.usd) || (b.count - a.count);
  });

  const rowsHtml = filteredLb.map((x, viewIdx) => {
    const isLeader = viewIdx === 0 && (sortMode === "usd" ? x.usd > 0 : (x.usd > 0 || x.chat_mentions > 0 || x.official_pts > 0));
    const isTop3 = viewIdx < 3 && x.usd > 0;
    const isOpen = expanded.has(x.participant);
    const barW = x.usd > 0 ? Math.max(2.5, (x.usd / maxUsd * 100)).toFixed(1) : "0";
    const gap = (!lead || (sortMode === "usd" && (isLeader || x.usd === 0))) ? "—" : "-" + money(Math.max(0, lead.usd - x.usd)).replace(".00","");
    const otherEntries = Object.entries(x.other || {});
    const otherShort = otherEntries.length ? `+${otherEntries.length} div.` : "";
    const otherChips = otherEntries.length
      ? `<div class="region-chips">${otherEntries.map(([k, v]) => `<span class="r-chip">${esc(k)} ${Number(v).toLocaleString("en-US",{maximumFractionDigits:2})}</span>`).join("")}</div>`
      : "";
    const td = x.top_donor;
    const whalePct = Number(x.whale_pct || 0);
    const isWhale = whalePct >= 65 && x.usd >= 20;
    const orgTag = (sortMode === "organic" && x.forensic && x.forensic.organic_score != null)
      ? `<span class="r-chip" style="flex-shrink:0;padding:1px 5px;font-size:8.5px">${x.forensic.organic_score}/100</span>` : "";
    const tdText = td ? `Top: <b>${esc(td.author)}</b> · ${money(td.usd)} (${whalePct.toFixed(0)}%)` : (x.chat_mentions > 0 ? `${x.chat_mentions} menc. en chat` : "Sin donaciones");
    const dMax = td ? Math.max(td.usd, 1) : 1;
    const outTag = x.eliminated ? `<span class="out-badge">OUT</span>` : "";
    const whaleTag = isWhale ? `<span class="whale-badge">BALLENA</span>` : "";
    const regionHtml = (x.top_regions && x.top_regions.length)
      ? `<div class="region-chips">${x.top_regions.map(rg => `<span class="r-chip">${esc(rg.region)} · ${Number(rg.pct).toFixed(0)}%</span>`).join("")}</div>`
      : "";
    const drawerBody = (x.top_donors && x.top_donors.length)
      ? x.top_donors.map((dn, idx) => `<div class="d-row ${idx === 0 ? "d-first" : ""}"><span class="d-rank">${String(idx+1).padStart(2,"0")}</span><span class="d-author">${esc(dn.author)}</span><div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/dMax*100).toFixed(1):0}%"></div></div><span class="d-sc">${dn.count} SC</span><span class="d-usd">${money(dn.usd)}</span></div>`).join("")
      : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin Super Chats en ${esc(wLbl)} para ${esc(x.participant)}.</div>`;

    return `<div class="p-item ${isLeader?"leader":(isTop3?"top3":"")} ${x.eliminated?"elim":""} ${isOpen?"open":""}">
      <button class="p-row" type="button" onclick="toggleRow('${esc(x.participant)}')" aria-expanded="${isOpen}">
        <span class="pos">${String(viewIdx+1).padStart(2,"0")}</span>
        <span class="name-col">
          <span class="p-name"><span class="p-name-txt">${esc(x.participant)}</span>${outTag}${whaleTag}${orgTag}<span class="chev">${isOpen?"▾":"▸"}</span></span>
          <span class="p-topdonor">${tdText}</span>
        </span>
        <div class="track"><div class="fill" style="width:${barW}%"></div></div>
        <span class="num-sc">${x.count}</span>
        <span class="num-pct">${Number(x.share_pct||0).toFixed(1)}%</span>
        <span class="num-gap">${gap}</span>
        <span class="num-usd">${money(x.usd)}${otherShort?`<span class="num-other">${esc(otherShort)}</span>`:""}</span>
        <span class="m-donor-line">${x.count} SC · ${Number(x.share_pct||0).toFixed(1)}%${otherShort?" · "+esc(otherShort):""} · ${tdText}</span>
      </button>
      <div class="donor-drawer">
        <div class="drawer-title">
          <span>TOP DONADORES · ${esc(x.participant.toUpperCase())}</span>
          <span>Concentración #1: ${whalePct.toFixed(0)}% · ${x.unique_donors||0} cuentas · ${x.chat_mentions||0} menc. chat</span>
        </div>
        ${regionHtml}
        ${otherChips}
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
    uHtml = `<div class="p-item unassigned ${isOpen?"open":""}"><button class="p-row" type="button" onclick="toggleRow('Sin asignar')" aria-expanded="${isOpen}"><span class="pos">—</span><span class="name-col"><span class="p-name"><span class="p-name-txt">Sin asignar</span><span class="chev">${isOpen?"▾":"▸"}</span></span><span class="p-topdonor">Sin texto, múltiples o generales</span></span><div class="track"><div class="fill" style="width:${uBar}%"></div></div><span class="num-sc">${u.count}</span><span class="num-pct">${Number(u.share_pct||0).toFixed(1)}%</span><span class="num-gap">—</span><span class="num-usd">${money(u.usd)}</span><span class="m-donor-line">${u.count} SC · Generales / múltiples</span></button><div class="donor-drawer"><div class="drawer-title"><span>DONADORES SIN ASIGNAR</span><span>${(u.top_donors||[]).length} cuenta(s)</span></div>${uDrawer}</div></div>`;
  }
  document.getElementById("lbRows").innerHTML = rowsHtml + uHtml;

  // Live Feed
  const recent = (d.recent || []).filter(s => !q || (s.author||"").toLowerCase().includes(q) || (s.participant||"").toLowerCase().includes(q) || (s.message||"").toLowerCase().includes(q));
  document.getElementById("feedCount").textContent = `${recent.length} envíos · ${wLbl}`;
  document.getElementById("feedList").innerHTML = recent.length
    ? recent.map(s => {
        const usdEq = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
        const isFx = (s.currency || "USD").toUpperCase() !== "USD" && usdEq > 0;
        const isLeadTag = lead && s.participant === lead.participant;
        const rTxt = reasonLabels[s.match_reason] || "";
        const srcTxt = (s.source === "ticker" || s.source === "replay") ? ` · ${s.source}` : "";
        const isEdit = editingId === s.id;
        const ovrBtn = ig.admin_enabled ? `<button class="btn-ovr" type="button" onclick="startOverride('${esc(s.id)}')">${isEdit?"cerrar":"reasignar"}</button>` : "";
        const ovrForm = isEdit
          ? `<div class="ovr-bar"><select class="ovr-sel" id="ovr_${esc(s.id)}">${PARTICIPANT_OPTIONS.map(p => `<option value="${esc(p)}" ${p===s.participant?"selected":""}>${esc(p)}</option>`).join("")}</select><button class="btn-ovr" type="button" onclick="saveOverride('${esc(s.id)}')">Guardar</button></div>`
          : "";
        return `<div class="feed-item ${usdEq >= 25 ? "big" : ""}">
          <div class="feed-top">
            <span class="feed-amt">${esc(s.amount_text)}${isFx?` <span style="font-family:var(--font-mono);font-size:11px;font-weight:500;color:var(--muted)">≈ ${money(usdEq)} USD</span>`:""}</span>
            <span class="feed-time" title="${esc(s.timestamp)}">${fmtTime(s.timestamp)}${esc(srcTxt)}</span>
          </div>
          <div class="feed-mid">
            <span class="feed-author">${esc(s.author)}${trustBadge(s.donor_profile)}</span>
            <span style="display:inline-flex;align-items:center;gap:6px;flex-shrink:0">
              ${rTxt?`<span style="font-family:var(--font-mono);font-size:9.5px;color:var(--muted)">${esc(rTxt)}</span>`:""}
              <span class="feed-target ${isLeadTag?"lead":""}">${esc(s.participant)}</span>
              ${ovrBtn}
            </span>
          </div>
          ${s.message ? `<p class="feed-msg">${esc(s.message)}</p>` : ""}
          ${ovrForm}
        </div>`;
      }).join("")
    : `<div class="empty">Esperando Super Chats en esta ventana (${esc(wLbl)})...</div>`;

  // Top Donors + Cross-team
  const gList = (d.global_top_donors || []).filter(g => !q || g.author.toLowerCase().includes(q) || g.primary_participant.toLowerCase().includes(q));
  const gMax = gList[0] ? Math.max(gList[0].usd, 1) : 1;
  document.getElementById("globalDonors").innerHTML = gList.length
    ? gList.map((g, i) => `<div class="g-row"><span class="pos">${String(i+1).padStart(2,"0")}</span><div class="g-who"><div class="g-author">${esc(g.author)}${trustBadge(g.donor_profile)}</div><div class="g-break">${esc((g.breakdown||[]).map(b=>`${b.participant}: ${money(b.usd)}`).join(" · "))}</div></div><div class="d-track"><div class="d-fill" style="width:${g.usd>0?Math.max(4,g.usd/gMax*100).toFixed(1):0}%;background:${i===0?'var(--accent)':'var(--bar-top)'}"></div></div><span class="d-sc">${g.count} SC</span><span class="d-usd">${money(g.usd)}</span></div>`).join("")
    : `<div class="empty">Sin donadores registrados en esta ventana.</div>`;

  const cross = (d.anomalies && d.anomalies.cross_team_donors) || [];
  document.getElementById("crossDonors").innerHTML = cross.length
    ? cross.map(g => `<div style="padding:10px 20px;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><b>${esc(g.author)}</b> · ${money(g.usd)} (${g.count} SC)<div style="color:var(--muted);font-size:10px;margin-top:2px">${esc(g.breakdown.map(b=>`${b.participant}: ${money(b.usd)}`).join(" · "))}</div></div>`).join("")
    : `<div class="empty">No hay donadores con envíos a 2+ participantes distintos todavía.</div>`;

  const pCards = lb.filter(x => x.count > 0 && (!q || x.participant.toLowerCase().includes(q) || x.top_donors.some(dn => dn.author.toLowerCase().includes(q))));
  document.getElementById("participantDonors").innerHTML = pCards.length
    ? pCards.map(x => {
        const localMax = x.top_donor ? Math.max(x.top_donor.usd, 1) : 1;
        return `<div class="p-donors-card"><div class="p-donors-head"><h3>${esc(x.participant)}${x.eliminated?' <span class="out-badge">OUT</span>':''}</h3><span>${money(x.usd)} · #1: ${Number(x.whale_pct||0).toFixed(0)}%</span></div>${x.top_donors.slice(0,5).map((dn, idx) => `<div class="d-row"><span class="d-rank">${String(idx+1).padStart(2,"0")}</span><span class="d-author">${esc(dn.author)}</span><div class="d-track"><div class="d-fill" style="width:${dn.usd>0?Math.max(4,dn.usd/localMax*100).toFixed(1):0}%"></div></div><span class="d-sc">${dn.count} SC</span><span class="d-usd">${money(dn.usd)}</span></div>`).join("")}</div>`;
      }).join("")
    : `<div class="empty">Cuando lleguen Super Chats asignados aparecerán aquí.</div>`;

  // Audience 24/7 View
  document.getElementById("audSubs").textContent = subs.count ? Number(subs.count).toLocaleString("en-US") : "—";
  document.getElementById("audSubsMeta").textContent = `API ${subs.api_count ? (subs.api_count/1e6).toFixed(2)+"M" : "—"} · ${subs.source || "—"}`;
  const sph = subs.subs_per_hour;
  document.getElementById("audRate").textContent = sph != null ? `${sph>0?"+":""}${sph.toLocaleString("en-US")}/h` : "Calculando";
  document.getElementById("audMilestone").textContent = (subs.next_milestone && subs.milestone_eta_hours != null)
    ? `Rumbo a ${(subs.next_milestone/1e6).toFixed(2)}M en ~${subs.milestone_eta_hours}h · Δ24h ${subs.delta_24h!=null?(subs.delta_24h>=0?"+":"")+subs.delta_24h:"—"}`
    : `Δ sesión ${subs.delta>=0?"+":""}${subs.delta||0} · Δ1h ${subs.delta_1h!=null?(subs.delta_1h>=0?"+":"")+subs.delta_1h:"—"}`;
  document.getElementById("audLikes").textContent = subs.likes ? Number(subs.likes).toLocaleString("en-US") : "—";
  document.getElementById("audLikesMeta").textContent = subs.viewers
    ? `Viewers en vivo: ${Number(subs.viewers).toLocaleString("en-US")} (pico ${subs.viewers_peak || subs.viewers})`
    : `${subs.likes_per_hour!=null?(subs.likes_per_hour>=0?"+":"")+subs.likes_per_hour+"/h likes · ":""}Viewers ocultos por YouTube/canal`;
  document.getElementById("audUptime").textContent = `${Number(up.pct_24h != null ? up.pct_24h : 100).toFixed(2)}%`;
  document.getElementById("audMarathon").textContent = subs.marathon_hours
    ? `Día ${subs.marathon_day} · ${subs.marathon_hours}h continuas · ${up.gap_count_24h||0} corte(s)`
    : `${up.gap_count_24h||0} corte(s) >60s en 24h`;
  drawTradingSubs(subs);
  const gSpan = subs.delta_24h_span_hours != null ? Number(subs.delta_24h_span_hours) : null;
  document.getElementById("gaugeSpanLabel").textContent = subs.daily_24h_label ? `Oficial ${subs.daily_24h_label}` : (gSpan == null ? "Sesión actual" : (gSpan >= 23 ? "Ventana 24h" : `Acumulado ${gSpan.toFixed(1)}h`));
  const d1Txt = subs.day1_delta != null ? `Desde Día 1: ${subs.day1_delta >= 0 ? "+" : ""}${Number(subs.day1_delta).toLocaleString("en-US")}` : "";
  const idTxt = subs.intraday_delta != null ? `Intradía vivo: ${subs.intraday_delta >= 0 ? "+" : ""}${Number(subs.intraday_delta).toLocaleString("en-US")}` : "";
  document.getElementById("gaugeFoot").textContent = [d1Txt, idTxt].filter(Boolean).join(" · ") || "Cargando histórico...";
  const dRows = [...(subs.daily_history || [])].reverse();
  const dsEl = document.getElementById("dailySubsRows");
  if (dsEl) {
    dsEl.innerHTML = dRows.length
      ? dRows.map(r => {
          const dc = r.delta > 0 ? "var(--ok-bright)" : (r.delta < 0 ? "var(--bad-bright)" : "var(--muted)");
          const lbl = r.day_num ? `Día ${r.day_num} · ${r.date}` : `Pre · ${r.date}`;
          return `<div class="day-row dsub-row"><span>${esc(lbl)}</span><span class="r" style="color:${dc};font-weight:600">${r.delta>=0?"+":""}${Number(r.delta).toLocaleString("en-US")}</span><span class="r"><b>${Number(r.subscribers).toLocaleString("en-US")}</b></span><span class="dsub-hide-m">${Number(r.views||0).toLocaleString("en-US")}</span><span class="r day-hide-m" style="color:var(--muted)">${r.videos||"—"}</span></div>`;
        }).join("")
      : `<div class="empty" style="padding:12px 0">Cargando historial oficial desde el Día 1...</div>`;
  }
  const days = d.daily_summary || [];
  document.getElementById("dailyList").innerHTML = days.length
    ? days.map(dy => `<div class="day-row"><span>${esc(dy.date)}</span><span class="r">${dy.count}</span><span class="r"><b>${money(dy.usd)}</b></span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(dy.leader)}</span><span class="r day-hide-m" style="color:var(--muted)">${money(dy.leader_usd)}</span></div>`).join("")
    : `<div class="empty" style="padding:12px 0">Sin datos diarios todavía.</div>`;
  const gaps = up.gaps_recent || [];
  document.getElementById("gapsMeta").textContent = gaps.length ? `${gaps.length} corte(s) registrados` : "100% continuo";
  document.getElementById("gapsList").innerHTML = gaps.length
    ? gaps.slice(0, 10).map(g => `<div style="padding:7px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><b style="color:var(--bad-bright)">${g.duration_sec}s</b> · ${esc(String(g.ended_at||"").slice(11,19))} UTC · <span style="color:var(--muted)">${esc(g.reason)}</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--ok-bright);padding:10px 0">Sin huecos de conexión mayores a 60s.</div>`;

  // Analysis View
  document.getElementById("hourlyChart").innerHTML = renderHourlyChart(d.hourly_series || []);
  const timeline = [...(d.events || [])];
  if (!timeline.length && (d.spikes || []).length) {
    (d.spikes || []).forEach(sp => timeline.push({ timestamp: sp.timestamp, kind: "spike", text: `${sp.participant}: ${sp.reason}` }));
  }
  document.getElementById("spikesList").innerHTML = timeline.length
    ? timeline.slice(0, 14).map(ev => `<div style="padding:7px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><span class="insult-src">${esc(ev.kind||"evento")}</span> ${esc(ev.text)} <span style="color:var(--muted)">(${fmtTime(ev.timestamp)})</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin picos ni rebases detectados aún en ventanas de 5 min.</div>`;

  const fs = (d.anomalies && d.anomalies.forensic_summary) || {};
  document.getElementById("forMeta").textContent = `${fs.profiles_checked||0} cuenta(s) auditadas · ${fs.profiles_risk||0} recientes/riesgo`;
  document.getElementById("forSummary").innerHTML = `
    <div class="st-tile"><div class="k">$ DE CUENTAS ACTIVAS (≥70)</div><div class="v ok">${money(fs.active_usd)}</div></div>
    <div class="st-tile"><div class="k">$ DE CUENTAS ESTÁNDAR</div><div class="v">${money(fs.standard_usd)}</div></div>
    <div class="st-tile"><div class="k">$ DE CUENTAS NUEVAS/RIESGO</div><div class="v ${(fs.risk_usd||0)>0?'bad':'off'}">${money(fs.risk_usd)}</div></div>
    <div class="st-tile"><div class="k">TOTAL $ AUDITADO</div><div class="v">${money(fs.checked_usd)}</div></div>`;
  const forItems = lb.filter(x => x.count > 0 && x.forensic && x.forensic.organic_score != null);
  document.getElementById("forRows").innerHTML = forItems.length
    ? forItems.map(x => {
        const f = x.forensic;
        const sc = f.organic_score;
        const col = sc >= 65 ? "var(--ok-bright)" : (sc >= 40 ? "var(--warn)" : "var(--bad-bright)");
        const rTxt = f.risk_pct != null ? `${f.risk_pct.toFixed(0)}%` : "pend.";
        const gapVal = f.gap_sc_chat != null ? `${f.gap_sc_chat>0?"+":""}${f.gap_sc_chat.toFixed(0)}pp` : "—";
        const mech = f.mechanical_rhythm ? ` <span class="whale-badge" title="Intervalos muy uniformes entre SC seguidos">RITMO</span>` : "";
        return `<div class="cmp-row for-row">
          <span class="cmp-name">${esc(x.participant)}${mech}</span>
          <span class="r" style="color:${col};font-weight:600">${sc}/100 · ${esc(f.label)}</span>
          <span class="r">${Number(f.hhi||0).toFixed(2)} · ${Number(x.whale_pct||0).toFixed(0)}%</span>
          <span class="r for-hide-m">${esc(rTxt)}</span>
          <span class="r for-hide-m">${Number(f.micro_pct||0).toFixed(0)}%</span>
          <span class="r for-hide-m">${esc(gapVal)}</span>
        </div>`;
      }).join("")
    : `<div class="empty" style="padding:10px 0">Esperando Super Chats asignados en esta ventana para auditar.</div>`;

  const off = d.official || {};
  document.getElementById("offMeta").textContent = off.cut_title ? `Corte oficial: ${off.cut_title} · ${d.total_chat_mentions||0} menc.` : (off.error || "Cargando...");
  const cmpItems = [...lb].filter(x => x.usd > 0 || x.chat_mentions > 0 || x.official_pts > 0).sort((a,b) => (b.usd - a.usd) || (b.chat_mentions - a.chat_mentions) || (b.official_pts - a.official_pts));
  document.getElementById("cmpRows").innerHTML = cmpItems.slice(0, 26).map(x => `
    <div class="cmp-row">
      <span class="cmp-name">${esc(x.participant)}${x.eliminated?'<span class="out-badge">OUT</span>':''}</span>
      <span class="r">${Number(x.chat_share_pct||0).toFixed(1)}% <span style="color:var(--muted);font-size:9.5px">(${x.chat_mentions||0})</span></span>
      <span class="r">${Number(x.share_pct||0).toFixed(1)}%</span>
      <span class="r cmp-hide-m">${Number(x.official_share_pct||0).toFixed(1)}%</span>
      <span class="r">${x.official_pts ? x.official_pts.toLocaleString("en-US") : "—"}</span>
    </div>`).join("");

  const dups = (d.anomalies && d.anomalies.duplicate_bursts) || [];
  document.getElementById("anomList").innerHTML = dups.length
    ? dups.map(b => `<div style="padding:7px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><b style="color:var(--warn)">${b.count}×</b> (${b.unique_authors} cta · ${money(b.usd)} · ${esc(b.participant)})<div style="color:var(--muted);font-size:10px">${esc(b.msg)}</div></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin mensajes repetidos coordinados (≥3×) en esta ventana.</div>`;

  const cbs = d.currency_breakdown || [];
  document.getElementById("currList").innerHTML = cbs.length
    ? cbs.map(c => `<div class="d-row curr-row"><span class="d-rank" style="color:var(--ink)">${esc(c.currency)} · ${esc(c.region||"")}</span><span class="d-author curr-hide-m">${Number(c.original).toLocaleString("en-US",{maximumFractionDigits:2})}</span><span class="d-usd">${money(c.usd_equiv)}</span><span class="d-sc">${Number(c.share_pct).toFixed(1)}%</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted)">Sin monedas registradas.</div>`;

  const mem = d.memberships || { total: 0, gifted: 0, recent: [] };
  const gf = d.gifts || { total: 0, top_types: [], recent: [] };
  document.getElementById("memMeta").textContent = `${mem.total} nuevas · ${mem.gifted} regaladas · ${gf.total} gifts`;
  const memRows = (mem.recent && mem.recent.length)
    ? mem.recent.slice(0, 8).map(m => `<div style="padding:7px 0;border-bottom:1px solid var(--rule-soft);font-family:var(--font-mono);font-size:11px"><span class="insult-src">${esc(m.type)}</span> <b>${esc(m.author)}</b> · <span style="color:var(--muted)">${esc(m.text)}</span></div>`).join("")
    : `<div style="font-family:var(--font-mono);font-size:11px;color:var(--muted);padding-bottom:6px">Esperando compras o regalos de membresías en el chat en vivo...</div>`;
  const giftSummary = gf.total > 0
    ? `<div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--rule);font-family:var(--font-mono);font-size:10.5px;color:var(--muted)">LIVE GIFTS (${gf.total.toLocaleString("en-US")}): ${(gf.top_types||[]).map(t => `${esc(t.gift)} ×${t.count}`).join(" · ")}</div>`
    : "";
  document.getElementById("memList").innerHTML = memRows + giftSummary;

  const unconvKeys = Object.keys(aud.unconverted_currencies || {});
  document.getElementById("integGrid").innerHTML = `
    <div class="st-tile"><div class="k">SUPABASE 24/7</div><div class="v ${ig.supabase?(ig.supabase_error?'bad':'ok'):'off'}">${ig.supabase?(ig.supabase_error?'ERROR':'ACTIVO'):'Pendiente env var'}</div></div>
    <div class="st-tile"><div class="k">MODO DE CHAT</div><div class="v">${esc(aud.chat_mode || "—")}</div></div>
    <div class="st-tile"><div class="k">TICKER / REPLAY SC</div><div class="v">${Number(aud.ticker_superchats||0)} / ${Number(aud.replay_superchats||0)}</div></div>
    <div class="st-tile"><div class="k">UPTIME 24H</div><div class="v ${Number(up.pct_24h||100)>=98?'ok':'bad'}">${Number(up.pct_24h!=null?up.pct_24h:100).toFixed(2)}%</div></div>
    <div class="st-tile"><div class="k">TELEGRAM / DISCORD</div><div class="v ${(ig.telegram||ig.discord)?'ok':'off'}">${ig.telegram?'TG ':''}${ig.discord?'DC':''}${(!ig.telegram&&!ig.discord)?'Pendiente':''}</div></div>
    <div class="st-tile"><div class="k">ADMIN / OVERRIDES</div><div class="v">${ig.admin_enabled?'ACTIVO':'Bloqueado'} · ${Number(aud.overrides_count||0)}</div></div>
    <div class="st-tile"><div class="k">FX EN VIVO</div><div class="v">${esc((d.fx&&d.fx.source)||"—")}${unconvKeys.length?` · Sin conv: ${esc(unconvKeys.join(","))}`:''}</div></div>
    <div class="st-tile"><div class="k">ALERTAS / DIGEST 1H</div><div class="v">${Number(ig.alerts_sent||0)} env · ${ig.hourly_digest?'ON':'OFF'}</div></div>`;
  const rcEntries = Object.entries(aud.reason_counts || {}).sort((a,b) => b[1] - a[1]);
  document.getElementById("auditReasons").innerHTML = rcEntries.length
    ? `Clasificación (${wLbl}): ${rcEntries.map(([k,v]) => `<b style="color:var(--ink)">${esc(reasonLabels[k]||k)}</b> ${v}`).join(" · ")} · Sin asignar c/texto: <b style="color:${(aud.unassigned_with_text||0)>0?'#fca5a5':'var(--ink)'}">${aud.unassigned_with_text||0}</b> · <a href="/api/audit" target="_blank" style="color:var(--ink-soft);text-decoration:underline">/api/audit</a>`
    : "";

  // Footer live status bar
  const fsDot = document.getElementById("footSupaDot");
  const fsTxt = document.getElementById("footSupaTxt");
  if (fsDot && fsTxt) {
    fsDot.className = "foot-dot " + (ig.supabase ? (ig.supabase_error ? "bad" : "ok") : "warn");
    fsTxt.textContent = ig.supabase ? (ig.supabase_error ? "Supabase: error" : "Supabase 24/7: ACTIVO") : "Supabase: pendiente env var";
  }
  const fSse = document.getElementById("footSse");
  if (fSse) fSse.textContent = `SSE: ${Number(ig.sse_clients || 0)} conectado(s)`;
  const fSync = document.getElementById("footSync");
  if (fSync) fSync.textContent = `Sync ${new Date().toLocaleTimeString("es-DO", { timeZone: "America/Santo_Domingo", hour: "2-digit", minute: "2-digit", second: "2-digit" })} RD`;
}

let sseDebounce = null;
let cardFmt = "story";

function openShareCard() {
  document.getElementById("shareModal").classList.add("open");
  drawShareCard();
}
function closeShareCard() {
  document.getElementById("shareModal").classList.remove("open");
}
function setCardFmt(f) {
  cardFmt = f;
  document.getElementById("fmtStory").classList.toggle("on", f === "story");
  document.getElementById("fmtSquare").classList.toggle("on", f === "square");
  drawShareCard();
}
function drawShareCard() {
  if (!lastData) return;
  const d = lastData;
  const cv = document.getElementById("shareCanvas");
  const isStory = cardFmt === "story";
  const W = 1080, H = isStory ? 1920 : 1080;
  cv.width = W; cv.height = H;
  const ctx = cv.getContext("2d");

  ctx.fillStyle = "#08080b";
  ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "#e10600";
  ctx.fillRect(0, 0, W, 16);

  const grd = ctx.createRadialGradient(W / 2, 180, 40, W / 2, 180, 720);
  grd.addColorStop(0, "rgba(225,6,0,0.22)");
  grd.addColorStop(1, "rgba(8,8,11,0)");
  ctx.fillStyle = grd;
  ctx.fillRect(0, 16, W, 800);

  const pad = 72;
  let y = isStory ? 130 : 88;
  ctx.fillStyle = "#e10600";
  ctx.fillRect(pad, y, 165, 44);
  ctx.fillStyle = "#ffffff";
  ctx.font = "800 24px 'Barlow Condensed', system-ui, sans-serif";
  ctx.fillText(d.is_live ? "EN VIVO 24/7" : "RESUMEN", pad + 18, y + 30);

  const subs = d.subscribers || {};
  const rdNow = new Date().toLocaleString("es-DO", { timeZone: "America/Santo_Domingo", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "short" });
  ctx.fillStyle = "#a1a1aa";
  ctx.font = "500 24px 'IBM Plex Mono', monospace";
  const metaTxt = `${subs.marathon_day ? "DÍA " + subs.marathon_day + " · " : ""}${rdNow} RD`;
  ctx.textAlign = "right";
  ctx.fillText(metaTxt.toUpperCase(), W - pad, y + 31);
  ctx.textAlign = "left";

  y += isStory ? 120 : 94;
  ctx.fillStyle = "#f5f5f4";
  ctx.font = `800 ${isStory ? 84 : 62}px 'Barlow Condensed', system-ui, sans-serif`;
  ctx.fillText("LA CASA DE ALOFOKE 3", pad, y);
  y += isStory ? 52 : 40;
  ctx.fillStyle = "#a1a1aa";
  ctx.font = `500 ${isStory ? 28 : 22}px 'IBM Plex Mono', monospace`;
  const wLbl = winLabels[d.window || currentWindow] || "Todo";
  ctx.fillText(`TOP 5 SUPER CHATS · ${wLbl.toUpperCase()}`, pad, y);

  y += isStory ? 70 : 48;
  const kH = isStory ? 190 : 140;
  const kW = (W - pad * 2 - 28) / 2;
  ctx.fillStyle = "#131319";
  ctx.fillRect(pad, y, kW, kH);
  ctx.fillRect(pad + kW + 28, y, kW, kH);
  ctx.strokeStyle = "#2b2b35"; ctx.lineWidth = 2;
  ctx.strokeRect(pad, y, kW, kH);
  ctx.strokeRect(pad + kW + 28, y, kW, kH);

  ctx.fillStyle = "#8b8b96";
  ctx.font = "500 21px 'IBM Plex Mono', monospace";
  ctx.fillText("TOTAL USD", pad + 26, y + 42);
  ctx.fillText("SUSCRIPTORES (VIVO)", pad + kW + 54, y + 42);

  ctx.fillStyle = "#f5f5f4";
  ctx.font = `800 ${isStory ? 66 : 52}px 'Barlow Condensed', system-ui, sans-serif`;
  ctx.fillText(money(d.total_usd_equiv), pad + 26, y + (isStory ? 120 : 98));
  ctx.fillText(subs.count ? Number(subs.count).toLocaleString("en-US") : "—", pad + kW + 54, y + (isStory ? 120 : 98));

  ctx.font = "500 20px 'IBM Plex Mono', monospace";
  ctx.fillStyle = "#a1a1aa";
  ctx.fillText(`${d.total_superchats} SC · ${money((d.velocity||{}).usd_per_hour)}/h`, pad + 26, y + (isStory ? 162 : 126));
  const dl = subs.delta_24h != null ? Number(subs.delta_24h) : Number(subs.delta || 0);
  ctx.fillStyle = dl > 0 ? "#4ade80" : (dl < 0 ? "#f87171" : "#a1a1aa");
  const dlStr = dl > 0 ? `▲ +${dl.toLocaleString("en-US")}` : (dl < 0 ? `▼ ${dl.toLocaleString("en-US")}` : "0");
  ctx.fillText(`${dlStr} (24h)`, pad + kW + 54, y + (isStory ? 162 : 126));

  y += kH + (isStory ? 90 : 54);
  const top5 = (d.leaderboard || []).slice(0, 5);
  const maxU = Math.max(top5[0] ? top5[0].usd : 0, 1);
  const rowH = isStory ? 165 : 96;
  top5.forEach((p, i) => {
    const ry = y + i * rowH;
    ctx.fillStyle = i === 0 ? "#1b1012" : "#111116";
    ctx.fillRect(pad, ry, W - pad * 2, rowH - 18);
    if (i === 0) {
      ctx.fillStyle = "#e10600";
      ctx.fillRect(pad, ry, 10, rowH - 18);
    }
    ctx.fillStyle = i === 0 ? "#e10600" : "#8b8b96";
    ctx.font = `800 ${isStory ? 54 : 38}px 'Barlow Condensed', system-ui, sans-serif`;
    ctx.fillText(String(i + 1).padStart(2, "0"), pad + 28, ry + (isStory ? 68 : 48));

    ctx.fillStyle = "#f5f5f4";
    ctx.font = `700 ${isStory ? 44 : 32}px 'Inter', system-ui, sans-serif`;
    ctx.fillText(p.participant, pad + 104, ry + (isStory ? 64 : 46));

    ctx.textAlign = "right";
    ctx.font = `700 ${isStory ? 42 : 30}px 'IBM Plex Mono', monospace`;
    ctx.fillText(money(p.usd), W - pad - 28, ry + (isStory ? 64 : 46));
    ctx.fillStyle = "#8b8b96";
    ctx.font = `500 ${isStory ? 22 : 17}px 'IBM Plex Mono', monospace`;
    ctx.fillText(`${p.count} SC · ${Number(p.share_pct||0).toFixed(1)}%`, W - pad - 28, ry + (isStory ? 96 : 68));
    ctx.textAlign = "left";

    const bx = pad + 104, bw = W - pad * 2 - 132, by = ry + (isStory ? 114 : 62), bh = isStory ? 14 : 9;
    ctx.fillStyle = "#23232c";
    ctx.fillRect(bx, by, bw, bh);
    ctx.fillStyle = i === 0 ? "#e10600" : (i < 3 ? "#e4e4e7" : "#52525b");
    const fw = p.usd > 0 ? Math.max(8, (p.usd / maxU) * bw) : 0;
    ctx.fillRect(bx, by, fw, bh);
  });

  const fy = H - (isStory ? 110 : 58);
  ctx.fillStyle = "#25252d";
  ctx.fillRect(pad, fy - 34, W - pad * 2, 2);
  ctx.fillStyle = "#8b8b96";
  ctx.font = "500 22px 'IBM Plex Mono', monospace";
  ctx.fillText("ALOFOKE 3 · AUDITORÍA EN VIVO", pad, fy + 4);
  ctx.textAlign = "right";
  ctx.fillText(`LIKES ${subs.likes ? Number(subs.likes).toLocaleString("en-US") : "—"}`, W - pad, fy + 4);
  ctx.textAlign = "left";
}

function downloadOrShareCard() {
  const cv = document.getElementById("shareCanvas");
  const hint = document.getElementById("shareHint");
  cv.toBlob(async blob => {
    if (!blob) return;
    const fname = `alofoke3-${cardFmt}-${new Date().toISOString().slice(0,10)}.png`;
    const file = new File([blob], fname, { type: "image/png" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try {
        await navigator.share({ files: [file], title: "La Casa de Alofoke 3 · Super Chats" });
        hint.textContent = "Compartido";
        return;
      } catch (_) {}
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = fname;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    hint.textContent = "PNG descargado";
  }, "image/png");
}

function updateSubsUI(subs) {
  if (!subs) return;
  renderSubsReadout(subs);
  const mg = document.getElementById("miniGauge");
  if (mg) mg.innerHTML = renderSubsGauge(subs, true);
  const bg = document.getElementById("bigGauge");
  if (bg) bg.innerHTML = renderSubsGauge(subs, false);
  if (currentView === "audience") drawTradingSubs(subs);
}

async function refresh() {
  try {
    const r = await fetch(`/api/stats?window=${encodeURIComponent(currentWindow)}`, { cache: "no-store" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    render(await r.json());
  } catch (e) {
    const errB = document.getElementById("errBanner");
    errB.textContent = `Sin conexión momentánea: ${e.message}`;
    errB.classList.add("show");
  }
}

function connectSSE() {
  if (!("EventSource" in window)) return;
  const dot = document.getElementById("sseDot");
  const es = new EventSource("/api/stream");
  es.onopen = () => { if (dot) dot.classList.add("on"); };
  es.onerror = () => { if (dot) dot.classList.remove("on"); };
  es.addEventListener("subs", e => {
    try {
      const s = JSON.parse(e.data);
      updateSubsUI(s);
      if (lastData) { lastData.subscribers = s; }
    } catch (_) {}
  });
  es.addEventListener("superchat", e => {
    try { showScToast(JSON.parse(e.data)); } catch (_) {}
    clearTimeout(sseDebounce);
    sseDebounce = setTimeout(refresh, 250);
  });
  es.addEventListener("override", () => {
    clearTimeout(sseDebounce);
    sseDebounce = setTimeout(refresh, 150);
  });
  es.addEventListener("donor", () => {
    clearTimeout(sseDebounce);
    sseDebounce = setTimeout(refresh, 400);
  });
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

refresh();
connectSSE();
setInterval(refresh, 20000);
</script>
</body>
</html>
"""

OVERLAY_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta name="theme-color" content="#08080b" />
<link rel="manifest" href="/manifest.json" />
<title>Alofoke 3 · Overlay OBS</title>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700;800&family=IBM+Plex+Mono:wght@500;600&display=swap" rel="stylesheet" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: transparent; color: #f5f5f4; font-family: 'IBM Plex Mono', monospace; padding: 12px; }
  body.dark { background: #08080b; }
  .card {
    width: 348px;
    background: linear-gradient(180deg, rgba(16,16,22,0.92), rgba(10,10,14,0.94));
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255,255,255,0.12);
    border-top: 3px solid #e10600;
    border-radius: 10px;
    padding: 13px 15px;
    box-shadow: 0 18px 46px rgba(0,0,0,0.55);
  }
  .hd { display: flex; justify-content: space-between; align-items: center; margin-bottom: 9px; }
  .live { display: inline-flex; align-items: center; gap: 5px; background: #e10600; color: #fff; font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 13px; letter-spacing: 0.08em; padding: 3px 8px; border-radius: 4px; }
  .live::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: #fff; animation: p 1.4s infinite; }
  @keyframes p { 0%,100% { opacity: 1; } 50% { opacity: 0.35; } }
  .meta { font-size: 10px; color: #a1a1aa; }
  .kpis { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; border-bottom: 1px solid rgba(255,255,255,0.09); padding-bottom: 9px; margin-bottom: 9px; }
  .kl { font-size: 9px; color: #8b8b96; }
  .kv { font-family: 'Barlow Condensed', sans-serif; font-size: 27px; font-weight: 800; line-height: 1; font-variant-numeric: tabular-nums; }
  .row { display: grid; grid-template-columns: 20px 1fr 76px; gap: 6px; align-items: center; font-size: 11px; padding: 5px 0; border-bottom: 1px solid rgba(255,255,255,0.05); }
  .row:last-child { border-bottom: none; }
  .bar { height: 4px; background: rgba(255,255,255,0.08); border-radius: 999px; overflow: hidden; grid-column: 2 / -1; margin-top: 2px; }
  .fill { height: 100%; background: #a1a1aa; border-radius: 999px; transition: width 0.5s ease; }
  .row.first .fill { background: linear-gradient(90deg, #e10600, #f97316); }
  .pos { font-family: 'Barlow Condensed', sans-serif; font-weight: 800; font-size: 15px; color: #8b8b96; }
  .row.first .pos { color: #fff; }
  .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
  .usd { text-align: right; font-variant-numeric: tabular-nums; }
</style>
</head>
<body>
<div class="card">
  <div class="hd"><span class="live" id="ovLive">EN VIVO</span><span class="meta" id="ovTitle">ALOFOKE 3 · 24/7</span></div>
  <div class="kpis">
    <div><div class="kl">SUPER CHATS (USD)</div><div class="kv" id="ovUsd">$0.00</div></div>
    <div><div class="kl">SUSCRIPTORES</div><div class="kv" id="ovSubs">—</div></div>
  </div>
  <div id="ovRows"></div>
</div>
<script>
if (new URLSearchParams(location.search).get("bg") === "dark") document.body.classList.add("dark");
const esc = s => String(s==null?"":s).replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = v => "$" + Number(v||0).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
let ovDeb = null;
async function tick() {
  try {
    const d = await (await fetch("/api/stats?window=24h", { cache: "no-store" })).json();
    document.getElementById("ovLive").textContent = d.is_live ? "EN VIVO" : "OFFLINE";
    document.getElementById("ovTitle").textContent = (d.subscribers && d.subscribers.marathon_day ? "DÍA " + d.subscribers.marathon_day + " · " : "") + "24H";
    document.getElementById("ovUsd").textContent = money(d.total_usd_equiv);
    document.getElementById("ovSubs").textContent = d.subscribers && d.subscribers.count ? Number(d.subscribers.count).toLocaleString("en-US") : "—";
    const top = (d.leaderboard || []).slice(0, 5);
    const maxV = Math.max(top[0] ? top[0].usd : 0, 1);
    document.getElementById("ovRows").innerHTML = top.map((x, i) => `
      <div class="row ${i===0?"first":""}">
        <span class="pos">${i+1}</span>
        <span class="nm">${esc(x.participant)}</span>
        <span class="usd">${money(x.usd)}</span>
        <div class="bar"><div class="fill" style="width:${x.usd>0?Math.max(3,x.usd/maxV*100).toFixed(1):0}%"></div></div>
      </div>`).join("");
  } catch (_) {}
}
if ("EventSource" in window) {
  const es = new EventSource("/api/stream");
  es.addEventListener("subs", e => {
    try { const s = JSON.parse(e.data); if (s.count) document.getElementById("ovSubs").textContent = Number(s.count).toLocaleString("en-US"); } catch (_) {}
  });
  es.addEventListener("superchat", () => { clearTimeout(ovDeb); ovDeb = setTimeout(tick, 250); });
  es.addEventListener("override", () => { clearTimeout(ovDeb); ovDeb = setTimeout(tick, 150); });
}
tick();
setInterval(tick, 20000);
</script>
</body>
</html>
"""

REEL_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover" />
<meta name="theme-color" content="#060607" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<link rel="manifest" href="/manifest.json" />
<link rel="icon" type="image/svg+xml" href="/icon.svg" />
<link rel="apple-touch-icon" href="/icon-192.png" />
<title>Reel en Vivo · Super Chats Alofoke 3</title>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700;800&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #060607;
    --ink: #f3f3f1;
    --muted: #9898a2;
    --tier: #e10600;
    --tier-bg: rgba(225,6,0,0.16);
    --font-display: 'Barlow Condensed', system-ui, sans-serif;
    --font-body: 'Inter', system-ui, sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body { height: 100%; background: var(--bg); color: var(--ink); font-family: var(--font-body); overflow: hidden; }
  body {
    display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    height: 100dvh; position: relative;
    background: radial-gradient(circle at 50% 22%, var(--tier-bg), rgba(6,6,7,0) 58%), #060607;
    transition: background 0.45s ease;
  }
  .prog { position: fixed; top: 0; left: 0; right: 0; height: 3px; background: rgba(255,255,255,0.08); z-index: 20; }
  .prog-fill { height: 100%; width: 0%; background: var(--tier); transition: width 0.1s linear; }

  .hud-top {
    width: 100%; max-width: 520px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: calc(12px + env(safe-area-inset-top)) 14px 8px; z-index: 15;
  }
  .hud-left, .hud-right { display: flex; align-items: center; gap: 8px; }
  .pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px;
    background: rgba(18,18,22,0.88); border: 1px solid #2b2b33; border-radius: 999px;
    font-family: var(--font-mono); font-size: 10.5px; color: var(--ink); text-decoration: none; cursor: pointer;
  }
  .pill.live { background: #e10600; border-color: #e10600; font-weight: 600; }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: #52525b; }
  .dot.on { background: #4ade80; box-shadow: 0 0 8px #4ade80; }
  .queue-badge { display: none; background: #fbbf24; color: #09090b; font-family: var(--font-mono); font-size: 10px; font-weight: 700; padding: 4px 8px; border-radius: 999px; cursor: pointer; }
  .queue-badge.show { display: inline-flex; }

  .stage {
    flex: 1; width: 100%; max-width: 480px; display: flex; align-items: center; justify-content: center;
    padding: 8px 14px; min-height: 0; position: relative;
  }
  .reel-card {
    width: 100%; max-height: 100%;
    background: linear-gradient(180deg, rgba(22,22,29,0.94), rgba(10,10,14,0.97));
    backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.12); border-top: 5px solid var(--tier);
    box-shadow: 0 28px 80px rgba(0,0,0,0.72), 0 0 54px var(--tier-bg);
    padding: 24px 22px 20px; display: flex; flex-direction: column; gap: 14px;
    overflow-y: auto; border-radius: 14px;
    animation: slideUp 0.36s cubic-bezier(0.22, 1, 0.36, 1);
  }
  @keyframes slideUp {
    from { opacity: 0; transform: translateY(28px) scale(0.98); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }
  .card-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .tier-tag { font-family: var(--font-mono); font-size: 10px; font-weight: 600; letter-spacing: 0.08em; color: var(--tier); text-transform: uppercase; }
  .new-tag { background: #e10600; color: #fff; font-family: var(--font-mono); font-size: 9.5px; font-weight: 700; padding: 2px 7px; border-radius: 2px; animation: pulse 1s infinite alternate; }
  @keyframes pulse { from { opacity: 0.65; } to { opacity: 1; } }

  .amt-block { display: flex; flex-direction: column; gap: 2px; }
  .amt-big { font-family: var(--font-display); font-weight: 800; font-size: clamp(54px, 13vw, 76px); line-height: 0.92; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; color: #fff; }
  .amt-fx { font-family: var(--font-mono); font-size: 12px; color: var(--muted); }

  .who-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; border-top: 1px solid #23232a; border-bottom: 1px solid #23232a; padding: 10px 0; }
  .donor { font-family: var(--font-mono); font-size: 13px; font-weight: 600; color: #e4e4e7; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .when { font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); flex-shrink: 0; }

  .target-wrap { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .target-badge {
    background: var(--tier); color: #fff; font-family: var(--font-display); font-weight: 800;
    font-size: 22px; letter-spacing: 0.04em; text-transform: uppercase; padding: 4px 12px; line-height: 1.05; border-radius: 2px;
  }
  .reason-chip { font-family: var(--font-mono); font-size: 10px; color: var(--muted); border: 1px solid #32323c; padding: 3px 7px; border-radius: 2px; }

  .msg-body {
    font-size: clamp(19px, 4.8vw, 25px); line-height: 1.38; font-weight: 500;
    color: #f4f4f5; word-break: break-word; min-height: 64px;
    padding: 4px 0;
  }
  .msg-body.empty { color: var(--muted); font-family: var(--font-mono); font-size: 14px; font-style: italic; }

  .card-actions { display: grid; grid-template-columns: 1fr 1.3fr 1fr; gap: 8px; margin-top: 4px; }
  .act-btn {
    background: #17171c; border: 1px solid #2e2e38; color: var(--ink);
    font-family: var(--font-mono); font-size: 11px; padding: 10px 8px; border-radius: 3px; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  }
  .act-btn:hover { border-color: #6b6b78; }
  .act-btn.primary { background: var(--tier); border-color: var(--tier); color: #fff; font-weight: 600; }

  .hud-bot {
    width: 100%; max-width: 520px;
    padding: 10px 14px calc(12px + env(safe-area-inset-bottom));
    display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px;
    border-top: 1px solid #1f1f25; background: rgba(8,8,11,0.92); backdrop-filter: blur(16px); border-top-color: rgba(255,255,255,0.1); z-index: 15;
  }
  .tick-box { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .tick-k { font-family: var(--font-mono); font-size: 9px; color: var(--muted); letter-spacing: 0.04em; }
  .tick-v { font-family: var(--font-display); font-weight: 800; font-size: 22px; line-height: 1; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tick-d { font-family: var(--font-mono); font-size: 9.5px; color: var(--muted); }
  .hint-idx { text-align: center; font-family: var(--font-mono); font-size: 10px; color: #67676f; padding-bottom: 2px; }
  @media (prefers-reduced-motion: reduce) { .reel-card, .new-tag { animation: none; } }
</style>
</head>
<body>
  <div class="prog"><div class="prog-fill" id="progFill"></div></div>

  <header class="hud-top">
    <div class="hud-left">
      <a class="pill" href="/">← Panel</a>
      <span class="pill"><span class="dot" id="sseDot"></span><span id="liveTxt">VIVO</span></span>
    </div>
    <div class="hud-right">
      <span class="queue-badge" id="qBadge" onclick="jumpToNewest()">0 nuevos</span>
      <button class="pill" id="muteBtn" type="button" onclick="toggleSound()">🔇</button>
      <button class="pill" id="pauseBtn" type="button" onclick="togglePause()">⏸</button>
    </div>
  </header>

  <main class="stage" id="stage">
    <article class="reel-card" id="reelCard">
      <div class="card-top">
        <span class="tier-tag" id="rTier">CONECTANDO...</span>
        <span class="new-tag" id="rNew" style="display:none">NUEVO EN VIVO</span>
      </div>
      <div class="amt-block">
        <div class="amt-big" id="rAmt">$0.00</div>
        <div class="amt-fx" id="rFx">Esperando Super Chats...</div>
      </div>
      <div class="who-row">
        <span class="donor" id="rAuthor">@—</span>
        <span class="when" id="rTime">—</span>
      </div>
      <div class="target-wrap">
        <span class="target-badge" id="rTarget">ALOFOKE 3</span>
        <span class="reason-chip" id="rReason" style="display:none"></span>
      </div>
      <p class="msg-body empty" id="rMsg">Los Super Chats aparecerán aquí al instante conforme entren al directo.</p>
      <div class="hint-idx" id="rIdx">—</div>
      <div class="card-actions">
        <button class="act-btn" type="button" onclick="stepReel(1)">▲ Anterior</button>
        <button class="act-btn primary" type="button" onclick="exportReelPNG()">📸 PNG Story</button>
        <button class="act-btn" type="button" onclick="stepReel(-1)">▼ Siguiente</button>
      </div>
    </article>
  </main>

  <footer class="hud-bot">
    <div class="tick-box">
      <span class="tick-k">TOTAL 24H</span>
      <span class="tick-v" id="tUsd">$0.00</span>
      <span class="tick-d" id="tSc">0 SC</span>
    </div>
    <div class="tick-box">
      <span class="tick-k">LÍDER ACTUAL</span>
      <span class="tick-v" id="tLead">—</span>
      <span class="tick-d" id="tLeadUsd">—</span>
    </div>
    <div class="tick-box">
      <span class="tick-k">SUSCRIPTORES</span>
      <span class="tick-v" id="tSubs">—</span>
      <span class="tick-d" id="tSubsD">—</span>
    </div>
  </footer>

<canvas id="reelCanvas" width="1080" height="1920" style="display:none"></canvas>

<script>
const CYCLE_MS = 6500;
let items = [];       // newest first
let curIdx = 0;
let unseenCount = 0;
let paused = false;
let soundOn = false;
let audioCtx = null;
let elapsed = 0;
let lastTick = Date.now();
let touchY0 = null;
let stats24 = null;
const seenIds = new Set();

const esc = s => String(s==null?"":s).replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = v => "$" + Number(v||0).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
const reasonLabels = { team: "#team", apoyo: "apoyo", mencion_unica: "mención", emoji: "emoji", aproximado: "aprox.", manual: "manual", multi_mencion: "múltiple", negativo: "negativo", vacio: "sin texto", sin_nombre: "general" };

function tierFor(usd) {
  if (usd >= 100) return { label: "MEGA SUPER CHAT · $100+", color: "#e10600", bg: "rgba(225,6,0,0.24)" };
  if (usd >= 50) return { label: "SUPER CHAT ÉLITE · $50+", color: "#f97316", bg: "rgba(249,115,22,0.22)" };
  if (usd >= 20) return { label: "SUPER CHAT DESTACADO · $20+", color: "#eab308", bg: "rgba(234,179,8,0.18)" };
  if (usd >= 5) return { label: "SUPER CHAT", color: "#a1a1aa", bg: "rgba(161,161,170,0.14)" };
  return { label: "SUPER CHAT", color: "#52525b", bg: "rgba(82,82,91,0.14)" };
}

function fmtRD(utcStr) {
  if (!utcStr) return "—";
  const d = new Date(utcStr.replace(" UTC", "Z").replace(" ", "T"));
  return isNaN(d) ? utcStr : d.toLocaleTimeString("es-DO", { timeZone: "America/Santo_Domingo", hour: "2-digit", minute: "2-digit", second: "2-digit" }) + " RD";
}

function playChime(usd) {
  if (!soundOn) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = audioCtx.createOscillator();
    const g = audioCtx.createGain();
    osc.type = "triangle";
    osc.frequency.value = usd >= 50 ? 660 : (usd >= 20 ? 554 : 440);
    g.gain.setValueAtTime(0.08, audioCtx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.35);
    osc.connect(g); g.connect(audioCtx.destination);
    osc.start(); osc.stop(audioCtx.currentTime + 0.36);
  } catch (_) {}
}

function toggleSound() {
  soundOn = !soundOn;
  document.getElementById("muteBtn").textContent = soundOn ? "🔊" : "🔇";
  if (soundOn) playChime(25);
}

function togglePause() {
  paused = !paused;
  document.getElementById("pauseBtn").textContent = paused ? "▶" : "⏸";
}

function jumpToNewest() {
  curIdx = 0; unseenCount = 0; elapsed = 0;
  updateQueueBadge();
  showCurrent();
}

function updateQueueBadge() {
  const b = document.getElementById("qBadge");
  b.textContent = `${unseenCount} nuevo${unseenCount===1?"":"s"}`;
  b.classList.toggle("show", unseenCount > 0);
}

function stepReel(dir) {
  if (!items.length) return;
  curIdx = (curIdx + dir + items.length) % items.length;
  if (curIdx === 0) { unseenCount = 0; updateQueueBadge(); }
  elapsed = 0;
  showCurrent();
}

function showCurrent() {
  if (!items.length) return;
  const s = items[curIdx];
  const usd = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
  const tr = tierFor(usd);
  document.documentElement.style.setProperty("--tier", tr.color);
  document.documentElement.style.setProperty("--tier-bg", tr.bg);

  const card = document.getElementById("reelCard");
  card.style.animation = "none"; void card.offsetWidth; card.style.animation = "";

  document.getElementById("rTier").textContent = `${s.type === "SuperSticker" ? "SUPER STICKER" : tr.label}${s.source === "ticker" ? " · TICKER" : ""}`;
  document.getElementById("rNew").style.display = s._isNew ? "inline-flex" : "none";
  document.getElementById("rAmt").textContent = s.amount_text || money(usd);
  const isFx = (s.currency || "USD").toUpperCase() !== "USD" && usd > 0;
  document.getElementById("rFx").textContent = isFx ? `≈ ${money(usd)} USD (${s.currency})` : `${s.currency || "USD"}`;
  const dp = s.donor_profile;
  const dpTxt = dp && dp.trust_label ? ` · ${dp.account_age_days != null ? (dp.account_age_days >= 365 ? Math.floor(dp.account_age_days/365)+"a " : (dp.account_age_days >= 30 ? Math.floor(dp.account_age_days/30)+"m " : dp.account_age_days+"d ")) : ""}${dp.trust_label} (${dp.trust_score}/100)` : "";
  document.getElementById("rAuthor").textContent = (s.author || "Anónimo") + dpTxt;
  document.getElementById("rTime").textContent = fmtRD(s.timestamp);
  document.getElementById("rTarget").textContent = s.participant || "Sin asignar";
  const rLbl = reasonLabels[s.match_reason] || "";
  const rEl = document.getElementById("rReason");
  rEl.textContent = rLbl; rEl.style.display = rLbl ? "inline-flex" : "none";
  const mEl = document.getElementById("rMsg");
  if (s.message && s.message.trim()) {
    mEl.textContent = s.message;
    mEl.classList.remove("empty");
  } else {
    mEl.textContent = "(Super Chat sin mensaje)";
    mEl.classList.add("empty");
  }
  document.getElementById("rIdx").textContent = `${curIdx + 1} / ${items.length}`;
}

function updateBottomHUD(d) {
  if (!d) return;
  stats24 = d;
  document.getElementById("tUsd").textContent = money(d.total_usd_equiv);
  document.getElementById("tSc").textContent = `${d.total_superchats} SC`;
  const lead = (d.leaderboard || [])[0];
  document.getElementById("tLead").textContent = lead && lead.usd > 0 ? lead.participant.split(" ")[0].toUpperCase() : "—";
  document.getElementById("tLeadUsd").textContent = lead && lead.usd > 0 ? money(lead.usd) : "—";
  updateSubsTicker(d.subscribers);
}

function updateSubsTicker(subs) {
  if (!subs || !subs.count) return;
  document.getElementById("tSubs").textContent = Number(subs.count).toLocaleString("en-US");
  const dl = subs.delta_1h != null ? Number(subs.delta_1h) : Number(subs.delta || 0);
  const el = document.getElementById("tSubsD");
  el.textContent = (dl > 0 ? `▲ +${dl.toLocaleString("en-US")}` : (dl < 0 ? `▼ ${dl.toLocaleString("en-US")}` : "0")) + (subs.delta_1h != null ? " (1h)" : "");
  el.style.color = dl > 0 ? "#4ade80" : (dl < 0 ? "#f87171" : "#9898a2");
}

function wrapText(ctx, text, x, y, maxW, lineH, maxLines) {
  const words = String(text || "").split(/\s+/);
  let line = "", lines = [];
  for (const w of words) {
    const test = line ? line + " " + w : w;
    if (ctx.measureText(test).width > maxW && line) {
      lines.push(line);
      line = w;
      if (lines.length === maxLines) break;
    } else line = test;
  }
  if (line && lines.length < maxLines) lines.push(line);
  lines.forEach((ln, i) => ctx.fillText(ln, x, y + i * lineH));
}

function exportReelPNG() {
  if (!items.length) return;
  const s = items[curIdx];
  const usd = Number(s.usd_equiv != null ? s.usd_equiv : s.amount_val || 0);
  const tr = tierFor(usd);
  const cv = document.getElementById("reelCanvas");
  const ctx = cv.getContext("2d");
  const W = 1080, H = 1920, pad = 76;

  ctx.fillStyle = "#060607"; ctx.fillRect(0, 0, W, H);
  const grd = ctx.createRadialGradient(W/2, 420, 60, W/2, 420, 820);
  grd.addColorStop(0, tr.bg); grd.addColorStop(1, "rgba(6,6,7,0)");
  ctx.fillStyle = grd; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = tr.color; ctx.fillRect(0, 0, W, 20);

  // Header
  ctx.fillStyle = "#e10600"; ctx.fillRect(pad, 130, 175, 48);
  ctx.fillStyle = "#fff"; ctx.font = "800 26px 'Barlow Condensed', system-ui, sans-serif";
  ctx.fillText("EN VIVO 24/7", pad + 20, 163);
  ctx.textAlign = "right"; ctx.fillStyle = "#a1a1aa"; ctx.font = "500 24px 'IBM Plex Mono', monospace";
  ctx.fillText("LA CASA DE ALOFOKE 3", W - pad, 163);
  ctx.textAlign = "left";

  // Main Card
  const cy = 280, ch = 1280;
  ctx.fillStyle = "#121216"; ctx.fillRect(pad, cy, W - pad*2, ch);
  ctx.strokeStyle = "#2b2b34"; ctx.lineWidth = 3; ctx.strokeRect(pad, cy, W - pad*2, ch);
  ctx.fillStyle = tr.color; ctx.fillRect(pad, cy, W - pad*2, 16);

  ctx.fillStyle = tr.color; ctx.font = "600 26px 'IBM Plex Mono', monospace";
  ctx.fillText(tr.label, pad + 56, cy + 88);

  ctx.fillStyle = "#fff"; ctx.font = "800 164px 'Barlow Condensed', system-ui, sans-serif";
  ctx.fillText(s.amount_text || money(usd), pad + 56, cy + 258);

  if ((s.currency || "USD").toUpperCase() !== "USD" && usd > 0) {
    ctx.fillStyle = "#a1a1aa"; ctx.font = "500 30px 'IBM Plex Mono', monospace";
    ctx.fillText(`≈ ${money(usd)} USD`, pad + 56, cy + 314);
  }

  ctx.fillStyle = "#26262e"; ctx.fillRect(pad + 56, cy + 356, W - pad*2 - 112, 2);
  ctx.fillStyle = "#e4e4e7"; ctx.font = "600 34px 'IBM Plex Mono', monospace";
  ctx.fillText(s.author || "Anónimo", pad + 56, cy + 416);
  ctx.textAlign = "right"; ctx.fillStyle = "#9898a2"; ctx.font = "500 26px 'IBM Plex Mono', monospace";
  ctx.fillText(fmtRD(s.timestamp), W - pad - 56, cy + 416);
  ctx.textAlign = "left";
  ctx.fillStyle = "#26262e"; ctx.fillRect(pad + 56, cy + 450, W - pad*2 - 112, 2);

  // Target badge
  const tName = (s.participant || "Sin asignar").toUpperCase();
  ctx.font = "800 50px 'Barlow Condensed', system-ui, sans-serif";
  const tw = Math.min(ctx.measureText(tName).width + 52, W - pad*2 - 112);
  ctx.fillStyle = tr.color; ctx.fillRect(pad + 56, cy + 498, tw, 76);
  ctx.fillStyle = "#fff"; ctx.fillText(tName, pad + 82, cy + 554);

  // Message
  ctx.fillStyle = "#f4f4f5"; ctx.font = "500 48px 'Inter', system-ui, sans-serif";
  wrapText(ctx, s.message || "(Sin mensaje)", pad + 56, cy + 668, W - pad*2 - 112, 68, 8);

  // Footer ticker
  const subs = (stats24 && stats24.subscribers) || {};
  ctx.fillStyle = "#26262e"; ctx.fillRect(pad, 1690, W - pad*2, 2);
  ctx.fillStyle = "#a1a1aa"; ctx.font = "500 24px 'IBM Plex Mono', monospace";
  ctx.fillText(`TOTAL 24H: ${stats24 ? money(stats24.total_usd_equiv) : "—"}`, pad, 1748);
  ctx.textAlign = "right";
  ctx.fillText(`SUBS: ${subs.count ? Number(subs.count).toLocaleString("en-US") : "—"}`, W - pad, 1748);
  ctx.textAlign = "left";

  cv.toBlob(async blob => {
    if (!blob) return;
    const fname = `alofoke3-sc-${Date.now()}.png`;
    const file = new File([blob], fname, { type: "image/png" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try { await navigator.share({ files: [file], title: `${s.amount_text} → ${s.participant}` }); return; } catch (_) {}
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = fname; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }, "image/png");
}

async function bootstrap() {
  try {
    const d = await (await fetch("/api/stats?window=24h", { cache: "no-store" })).json();
    updateBottomHUD(d);
    const list = (d.recent || []);
    list.forEach(s => { if (s.id && !seenIds.has(s.id)) { seenIds.add(s.id); items.push(s); } });
    if (!items.length) {
      const dAll = await (await fetch("/api/stats?window=all", { cache: "no-store" })).json();
      updateBottomHUD(dAll);
      (dAll.recent || []).forEach(s => { if (s.id && !seenIds.has(s.id)) { seenIds.add(s.id); items.push(s); } });
    }
    showCurrent();
  } catch (_) {}
}

function connectSSE() {
  if (!("EventSource" in window)) return;
  const dot = document.getElementById("sseDot");
  const es = new EventSource("/api/stream");
  es.onopen = () => dot.classList.add("on");
  es.onerror = () => dot.classList.remove("on");
  es.addEventListener("subs", e => {
    try { updateSubsTicker(JSON.parse(e.data)); } catch (_) {}
  });
  es.addEventListener("superchat", e => {
    try {
      const s = JSON.parse(e.data);
      if (!s || !s.id || seenIds.has(s.id)) return;
      seenIds.add(s.id);
      s._isNew = true;
      items.unshift(s);
      if (items.length > 120) items = items.slice(0, 120);
      playChime(Number(s.usd_equiv || 0));
      if (!paused && curIdx === 0) {
        elapsed = 0; showCurrent();
      } else {
        unseenCount++; updateQueueBadge();
      }
      setTimeout(() => { s._isNew = false; }, 12000);
      fetch("/api/stats?window=24h", { cache: "no-store" }).then(r => r.json()).then(updateBottomHUD).catch(() => {});
    } catch (_) {}
  });
  es.addEventListener("override", () => {
    fetch("/api/stats?window=24h", { cache: "no-store" }).then(r => r.json()).then(d => {
      updateBottomHUD(d);
      (d.recent || []).forEach(nr => {
        const hit = items.find(x => x.id === nr.id);
        if (hit) { hit.participant = nr.participant; hit.match_reason = nr.match_reason; }
      });
      showCurrent();
    }).catch(() => {});
  });
}

// Progress loop
setInterval(() => {
  const now = Date.now();
  const dt = now - lastTick;
  lastTick = now;
  if (paused || items.length < 2) return;
  elapsed += dt;
  const pct = Math.min(100, (elapsed / CYCLE_MS) * 100);
  document.getElementById("progFill").style.width = pct.toFixed(1) + "%";
  if (elapsed >= CYCLE_MS) {
    elapsed = 0;
    curIdx = (curIdx + 1) % items.length;
    showCurrent();
  }
}, 100);

// Swipe & keyboard navigation
const stg = document.getElementById("stage");
stg.addEventListener("touchstart", e => { touchY0 = e.touches[0].clientY; }, { passive: true });
stg.addEventListener("touchend", e => {
  if (touchY0 == null) return;
  const dy = touchY0 - e.changedTouches[0].clientY;
  touchY0 = null;
  if (Math.abs(dy) > 48) stepReel(dy > 0 ? 1 : -1);
}, { passive: true });
window.addEventListener("keydown", e => {
  if (e.key === "ArrowDown" || e.key === "ArrowRight") stepReel(1);
  else if (e.key === "ArrowUp" || e.key === "ArrowLeft") stepReel(-1);
  else if (e.key === " ") { e.preventDefault(); togglePause(); }
});

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
bootstrap();
connectSSE();
setInterval(() => fetch("/api/stats?window=24h", { cache: "no-store" }).then(r => r.json()).then(updateBottomHUD).catch(() => {}), 25000);
</script>
</body>
</html>
"""


_STATIC_CACHE = {}


def _get_static_entry(key, raw_bytes):
    entry = _STATIC_CACHE.get(key)
    if entry is None:
        gz = gzip.compress(raw_bytes, compresslevel=5) if len(raw_bytes) >= 512 else raw_bytes
        etag = '"' + hashlib.sha256(raw_bytes).hexdigest()[:16] + '"'
        entry = (raw_bytes, gz, etag)
        _STATIC_CACHE[key] = entry
    return entry


class Handler(http.server.BaseHTTPRequestHandler):
    def _accepts_gzip(self):
        return "gzip" in (self.headers.get("Accept-Encoding") or "").lower()

    def _send_bytes(self, code, body, ctype, cache="no-store", extra_headers=None, gz_body=None, etag=None):
        if etag and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            return
        use_gz = False
        out = body
        if self._accepts_gzip() and len(body) >= 1024 and not ctype.startswith(("image/png", "text/event-stream")):
            out = gz_body if gz_body is not None else gzip.compress(body, compresslevel=5)
            use_gz = out is not body and len(out) < len(body)
            if not use_gz:
                out = body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if etag:
            self.send_header("ETag", etag)
        if not ctype.startswith(("image/png", "text/event-stream")):
            self.send_header("Vary", "Accept-Encoding")
        if use_gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(out)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(out)

    def _send_static(self, key, text_or_bytes, ctype, cache="no-cache"):
        raw = text_or_bytes if isinstance(text_or_bytes, (bytes, bytearray)) else text_or_bytes.encode("utf-8")
        body, gz, etag = _get_static_entry(key, bytes(raw))
        self._send_bytes(200, body, ctype, cache=cache, gz_body=gz, etag=etag)

    def _send_json(self, code, payload):
        self._send_bytes(code, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _is_admin(self):
        if not ADMIN_TOKEN:
            return False
        tok = self.headers.get("X-Admin-Token", "").strip()
        if not tok:
            auth = self.headers.get("Authorization", "")
            if auth.lower().startswith("bearer "):
                tok = auth[7:].strip()
        return bool(tok) and hmac.compare_digest(tok, ADMIN_TOKEN)

    def _serve_sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        q = BROKER.subscribe()
        try:
            init_payload = json.dumps({"subs": _compute_subs_snapshot(), "clients": BROKER.count()}, ensure_ascii=False)
            self.wfile.write(f"event: init\ndata: {init_payload}\n\n".encode("utf-8"))
            self.wfile.flush()
            while True:
                try:
                    msg = q.get(timeout=15)
                    self.wfile.write(msg)
                    self.wfile.flush()
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            BROKER.unsubscribe(q)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        window = (qs.get("window", ["all"])[0] or "all").lower()
        vid = (qs.get("video_id", [None])[0] or None)

        if path == "/api/stream":
            self._serve_sse()
        elif path == "/api/stats":
            self._send_json(200, build_stats(window=window, video_id=vid))
        elif path == "/api/audit":
            st = build_stats(window=window, video_id=vid)
            self._send_json(200, {
                "video_id": st["video_id"],
                "title": st["title"],
                "window": st["window"],
                "sse_clients": BROKER.count(),
                "total_superchats": st["total_superchats"],
                "total_superchats_all": st["total_superchats_all"],
                "total_usd_equiv": st["total_usd_equiv"],
                "velocity": st["velocity"],
                "subscribers": st["subscribers"],
                "uptime": st["uptime"],
                "anomalies": st["anomalies"],
                "daily_summary": st["daily_summary"],
                "audit": st["audit"],
                "gifts": st["gifts"],
                "integrations": st["integrations"],
                "fx": st["fx"],
            })
        elif path == "/api/export.csv":
            self._send_bytes(
                200, build_csv(), "text/csv; charset=utf-8",
                extra_headers={"Content-Disposition": 'attachment; filename="alofoke_superchats.csv"'},
            )
        elif path == "/api/export.jsonl":
            self._send_bytes(
                200, build_jsonl(), "application/x-ndjson; charset=utf-8",
                extra_headers={"Content-Disposition": 'attachment; filename="alofoke_superchats.jsonl"'},
            )
        elif path == "/reel":
            self._send_static("reel", REEL_HTML, "text/html; charset=utf-8", cache="no-cache")
        elif path == "/overlay":
            self._send_static("overlay", OVERLAY_HTML, "text/html; charset=utf-8", cache="no-cache")
        elif path == "/manifest.json":
            self._send_static("manifest", MANIFEST_JSON, "application/manifest+json; charset=utf-8", cache="public, max-age=3600")
        elif path == "/sw.js":
            self._send_static("sw", SW_JS, "application/javascript; charset=utf-8", cache="no-cache")
        elif path == "/icon.svg":
            self._send_static("icon_svg", ICON_SVG, "image/svg+xml", cache="public, max-age=86400")
        elif path == "/icon-192.png":
            self._send_bytes(200, get_icon_png(192), "image/png", cache="public, max-age=86400")
        elif path == "/icon-512.png":
            self._send_bytes(200, get_icon_png(512), "image/png", cache="public, max-age=86400")
        elif path == "/health":
            self._send_bytes(200, b"ok", "text/plain; charset=utf-8")
        else:
            self._send_static("dashboard", DASHBOARD_HTML, "text/html; charset=utf-8", cache="no-cache")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path not in ("/api/admin/override", "/api/admin/backfill"):
            self._send_json(404, {"error": "not_found"})
            return
        if not self._is_admin():
            self._send_json(403, {"error": "forbidden", "hint": "Configure ADMIN_TOKEN env var and pass X-Admin-Token header."})
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 16384)
            raw = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else "{}"
            body = json.loads(raw) if raw.strip() else {}
        except Exception:
            self._send_json(400, {"error": "invalid_json"})
            return

        if parsed.path == "/api/admin/override":
            sc_id = (body.get("id") or "").strip()
            participant = (body.get("participant") or "").strip()
            note = (body.get("note") or "").strip()
            if not sc_id or not participant:
                self._send_json(400, {"error": "id_and_participant_required"})
                return
            try:
                found = apply_manual_override(sc_id, participant, note)
                self._send_json(200, {"ok": True, "id": sc_id, "participant": participant, "updated_in_memory": found})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
        else:
            vid = (body.get("video_id") or "").strip()
            if not vid:
                with STATE_LOCK:
                    vid = STATE["video_id"] or FALLBACK_VIDEO_ID
            threading.Thread(target=backfill_replay, args=(vid,), daemon=True).start()
            self._send_json(202, {"ok": True, "video_id": vid, "status": "started"})

    def log_message(self, format, *args):
        return


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    t = threading.Thread(target=tracker_loop, daemon=True)
    t.start()
    ts = threading.Thread(target=subscriber_loop, daemon=True)
    ts.start()
    td = threading.Thread(target=digest_loop, daemon=True)
    td.start()
    tdw = threading.Thread(target=donor_worker_loop, daemon=True)
    tdw.start()
    with ThreadedTCPServer(("0.0.0.0", PORT), Handler) as httpd:
        print(f"Alofoke Super Chat Tracker 24/7 listening on port {PORT}", flush=True)
        httpd.serve_forever()
