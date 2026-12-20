# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Pure stdlib logic for DEX rapid: offline Romanian/CiorbaOS glossary, dexonline.ro parser, and diacritics helpers."""

from html.parser import HTMLParser
import json
import re
import unicodedata
import urllib.parse
import urllib.request

DEXONLINE_URL = "https://dexonline.ro/definitie/{word}/json"
DEFAULT_TIMEOUT = 8
RO_STD_SOURCE = ("xkb", "ro+std")

OFFLINE_GLOSSARY = {
    "ciorbă": (
        "Supă acră tradițională românească, preparată din legume și carne sau verdețuri, "
        "acrită cu borș, zeamă de varză ori lămâie."
    ),
    "borș": (
        "Lichid acru obținut prin fermentarea tărâțelor de grâu sau de secară cu apă și "
        "plante aromatice, folosit la acritul ciorbelor."
    ),
    "tarhon": (
        "Plantă erbacee aromatică (Artemisia dracunculus), cu frunze înguste și parfum "
        "dulceag-amărui, folosită mai ales la ciorba ardelenească."
    ),
    "leuștean": (
        "Plantă aromatică perenă cu miros intens și proaspăt, nelipsită din ciorbele "
        "românești, la care se adaugă la sfârșit."
    ),
    "smântână": (
        "Produs lactat gras obținut din grăsimea laptelui, folosit pentru a drege și a "
        "îndulci ciorbele fierbinți."
    ),
    "burtă": (
        "Stomacul vitelor folosit ca ingredient principal în ciorba de burtă, fiert îndelung "
        "și dres cu usturoi, smântână și oțet."
    ),
    "oală": (
        "Vas adânc de bucătărie, din metal, lut sau email, folosit pentru fierberea ciorbelor "
        "și a mâncărurilor."
    ),
    "cămară": (
        "Încăpere mică și răcoroasă într-o gospodărie, unde se păstrează proviziile, "
        "borcanele și verdețurile uscate."
    ),
    "gust": (
        "Simțul cu care se percepe aroma și savoarea mâncării; măsură și pricepere în "
        "potrivirea condimentelor."
    ),
    "mărar": (
        "Plantă aromatică cu frunze fine, folosită proaspătă sau uscată pentru a da parfum "
        "ciorbelor de legume și sosurilor."
    ),
    "pătrunjel": (
        "Plantă legumicolă cu rădăcină albă și frunze verzi aromate, întrebuințată la supe, "
        "ciorbe și mâncăruri gătite."
    ),
    "sfeclă": (
        "Plantă cu rădăcină cărnoasă, roșie sau albă, folosită în borșuri, salate și ciorbe "
        "colorate."
    ),
    "lingură": (
        "Ustensilă de masă formată dintr-o parte adâncă și o coadă, folosită pentru a mânca "
        "ciorba sau pentru a măsura ingrediente."
    ),
    "dor": (
        "Sentiment profund de nostalgie, dragoste sau așteptare față de cineva ori ceva drag, "
        "aflat departe."
    ),
    "mândru": (
        "Plin de demnitate, mulțumire și prețuire față de munca, locul sau originea sa; "
        "frumos, falnic."
    ),
    "a fierbe": (
        "A încălzi un lichid sau o mâncare până la punctul de clocot; a găti îndelung la foc "
        "potrivit."
    ),
    "harnic": (
        "Care muncește cu sârguință, pricepere și voie bună; activ, neobosit."
    ),
    "cuminte": (
        "Chibzuit, înțelept, liniștit și bine-crescut; care ascultă și păstrează măsura."
    ),
    "poftă": (
        "Dorință vie de a mânca ceva bun; elan și plăcere cu care cineva începe o masă sau o "
        "treabă."
    ),
    "gospodar": (
        "Persoană harnică și pricepută, care își îngrijește cu rânduială casa, masa și "
        "treburile."
    ),
    "cimbru": (
        "Plantă aromatică lemnoasă, cu miros cald și pătrunzător, nelipsită din ciorba de "
        "fasole și fripturi."
    ),
    "sare": (
        "Condiment mineral alb, esențial în bucătărie pentru a scoate în evidență gustul "
        "mâncărurilor."
    ),
    "piper": (
        "Condiment iute și aromat obținut din boabe uscate, folosit pentru a da tărie "
        "ciorbelor și fripturilor."
    ),
    "zarzavat": (
        "Amestec de legume și rădăcinoase proaspete (morcov, țelină, pătrunjel, ceapă) care "
        "formează baza unei ciorbe."
    ),
    "tihnă": (
        "Liniște sufletească, odihnă și răgaz bun, fără grabă, ca după o masă caldă."
    ),
    "colțunaș": (
        "Preparat din aluat subțire umplut cu brânză, carne sau fructe și fiert în apă ori "
        "supă."
    ),
}

ALTGR_TABLE = (
    ("AltGr + s", "ș", "Litera ș cu virgulă jos (cu Shift pentru Ș)"),
    ("AltGr + t", "ț", "Litera ț cu virgulă jos (cu Shift pentru Ț)"),
    ("AltGr + a", "ă", "Litera ă (cu Shift pentru Ă)"),
    ("AltGr + q", "â", "Litera â (cu Shift pentru Â)"),
    ("AltGr + i", "î", "Litera î (cu Shift pentru Î)"),
    ("AltGr + [", "„", "Ghilimele românești de deschidere (Română Programatori)"),
    ("AltGr + ]", "”", "Ghilimele românești de închidere (Română Programatori)"),
    ("AltGr + , / .", "« »", "Ghilimele unghiulare (tastatură Română)"),
)

_DIACRITIC_FOLD = str.maketrans({
    "ă": "a", "â": "a", "î": "i", "ș": "s", "ş": "s", "ț": "t", "ţ": "t",
    "Ă": "a", "Â": "a", "Î": "i", "Ș": "s", "Ş": "s", "Ț": "t", "Ţ": "t",
})

_CEDILLA_MAP = {
    "\u015f": "\u0219",  # ş -> ș
    "\u015e": "\u0218",  # Ş -> Ș
    "\u0163": "\u021b",  # ţ -> ț
    "\u0162": "\u021a",  # Ţ -> Ț
}
_CEDILLA_TRANS = str.maketrans(_CEDILLA_MAP)

_BLOCK_TAGS = frozenset({"br", "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6"})
_SKIP_TAGS = frozenset({"script", "style"})


class _PlainTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._chunks = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in _SKIP_TAGS:
            self._skip_depth += 1
        elif t in _BLOCK_TAGS:
            self._chunks.append(" ")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t in _BLOCK_TAGS:
            self._chunks.append(" ")

    def handle_startendtag(self, tag, attrs):
        if tag.lower() in _BLOCK_TAGS:
            self._chunks.append(" ")

    def handle_data(self, data):
        if self._skip_depth == 0 and data:
            self._chunks.append(data)

    def get_text(self):
        return re.sub(r"\s+", " ", "".join(self._chunks)).strip()


def strip_html_tags(raw):
    """Strip HTML tags and decode entities into clean normalized plain text."""
    if not isinstance(raw, str) or not raw.strip():
        return ""
    parser = _PlainTextParser()
    parser.feed(raw)
    parser.close()
    return parser.get_text()


def _fold(text):
    if not isinstance(text, str):
        return ""
    folded = text.strip().translate(_DIACRITIC_FOLD).casefold()
    nfd = unicodedata.normalize("NFD", folded)
    cleaned = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", cleaned).strip()


def lookup_offline(word):
    """Case-insensitive, diacritic-tolerant lookup in OFFLINE_GLOSSARY."""
    query = _fold(word)
    if not query:
        return []

    exact = []
    prefix_or_word = []
    substring = []

    for key, definition in OFFLINE_GLOSSARY.items():
        folded_key = _fold(key)
        if folded_key == query or (not query.startswith("a ") and folded_key == f"a {query}"):
            exact.append({"word": key, "definition": definition, "source": "local"})
        elif len(query) >= 2:
            tokens = folded_key.split()
            if folded_key.startswith(query) or any(tok.startswith(query) for tok in tokens):
                prefix_or_word.append({"word": key, "definition": definition, "source": "local"})
            elif query in folded_key:
                substring.append({"word": key, "definition": definition, "source": "local"})

    if exact:
        return exact
    return prefix_or_word + substring


def parse_dexonline_json(payload):
    """Safely parse a dexonline.ro JSON payload into clean plain-text definition dicts."""
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8", errors="replace")
    if isinstance(payload, str):
        if not payload.strip():
            return []
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return []
    elif isinstance(payload, dict):
        data = payload
    else:
        return []

    if not isinstance(data, dict):
        return []
    definitions = data.get("definitions")
    if not isinstance(definitions, list):
        return []

    base_word = str(data.get("word") or "").strip()
    results = []
    for item in definitions:
        if not isinstance(item, dict):
            continue
        raw_rep = item.get("htmlRep")
        if not isinstance(raw_rep, str) or not raw_rep.strip():
            raw_rep = item.get("internalRep")
        if not isinstance(raw_rep, str) or not raw_rep.strip():
            continue
        clean = strip_html_tags(raw_rep)
        if not clean:
            continue
        source = str(item.get("sourceName") or "dexonline.ro").strip() or "dexonline.ro"
        results.append({
            "word": base_word,
            "definition": clean,
            "source": source,
        })
    return results


def fetch_dexonline(word, timeout=DEFAULT_TIMEOUT):
    """Fetch definitions for `word` from dexonline.ro JSON endpoint."""
    query = word.strip() if isinstance(word, str) else ""
    if not query:
        return []
    url = DEXONLINE_URL.format(word=urllib.parse.quote(query, safe=""))
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "CiorbaOS-DEX/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8", errors="replace")
    return parse_dexonline_json(raw)


def fix_cedillas(text):
    """Replace Turkish-style cedillas ş/Ş/ţ/Ţ with proper Romanian comma-below ș/Ș/ț/Ț."""
    if not isinstance(text, str) or not text:
        return ("" if text is None else text), 0
    count = sum(text.count(ch) for ch in _CEDILLA_MAP)
    if count == 0:
        return text, 0
    return text.translate(_CEDILLA_TRANS), count


def format_cedilla_count(count):
    """Format cedilla replacement count using Romanian plural rules."""
    if count == 0:
        return "0 sedile înlocuite"
    if count == 1:
        return "1 sedilă înlocuită"
    if 0 < count % 100 < 20:
        return f"{count} sedile înlocuite"
    return f"{count} de sedile înlocuite"


def merge_romanian_standard_sources(sources):
    """Ensure ('xkb', 'ro+std') is present in GNOME input-sources without dropping existing layouts."""
    merged = []
    for entry in sources or ():
        if isinstance(entry, (tuple, list)) and len(entry) == 2:
            merged.append((str(entry[0]), str(entry[1])))
    added = RO_STD_SOURCE not in merged
    if added:
        merged.append(RO_STD_SOURCE)
    return merged, added
