# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Offline unit, currency, kitchen measure and colour converter for CiorbaOS (stdlib only).

Used by both the GNOME Shell search provider (`ciorba-converter-provider`) and the Pipeta app
(`ciorba-pipeta`). Every user-visible string is in Romanian with comma-below ș/ț.
"""
import colorsys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
import re

# Reference rates relative to RON (offline fallback values)
CURRENCY_TO_RON = {
    "RON": Decimal("1"),
    "EUR": Decimal("4.97"),
    "USD": Decimal("4.60"),
}

CURRENCY_ALIASES = {
    "ron": "RON",
    "leu": "RON",
    "lei": "RON",
    "eur": "EUR",
    "euro": "EUR",
    "usd": "USD",
    "dolar": "USD",
    "dolari": "USD",
}

TEMP_ALIASES = {
    "c": "°C",
    "°c": "°C",
    "celsius": "°C",
    "f": "°F",
    "°f": "°F",
    "fahrenheit": "°F",
    "k": "K",
    "kelvin": "K",
}

# Kitchen measures in millilitres (water-equivalent: 1 ml = 1 g)
KITCHEN_TO_ML = {
    "ml": 1.0,
    "l": 1000.0,
    "lingura": 15.0,
    "lingurita": 5.0,
    "cana": 250.0,
    "g": 1.0,
}

KITCHEN_ALIASES = {
    "ml": "ml",
    "mililitru": "ml",
    "mililitri": "ml",
    "l": "l",
    "litru": "l",
    "litri": "l",
    "lingura": "lingura",
    "lingură": "lingura",
    "linguri": "lingura",
    "tbsp": "lingura",
    "lingurita": "lingurita",
    "lingurița": "lingurita",
    "linguriță": "lingurita",
    "lingurite": "lingurita",
    "lingurițe": "lingurita",
    "tsp": "lingurita",
    "cana": "cana",
    "cană": "cana",
    "cani": "cana",
    "căni": "cana",
    "cup": "cana",
    "cups": "cana",
    "g": "g",
    "gram": "g",
    "grame": "g",
}

LENGTH_TO_M = {
    "mm": 0.001,
    "cm": 0.01,
    "m": 1.0,
    "km": 1000.0,
    "inch": 0.0254,
    "ft": 0.3048,
    "mi": 1609.344,
}

LENGTH_ALIASES = {
    "mm": "mm",
    "cm": "cm",
    "m": "m",
    "km": "km",
    "in": "inch",
    "inch": "inch",
    "inches": "inch",
    "ft": "ft",
    "foot": "ft",
    "feet": "ft",
    "mi": "mi",
    "mile": "mi",
    "miles": "mi",
}

MASS_TO_G = {
    "mg": 0.001,
    "g": 1.0,
    "kg": 1000.0,
    "lb": 453.59237,
    "oz": 28.349523125,
}

MASS_ALIASES = {
    "mg": "mg",
    "g": "g",
    "gram": "g",
    "grame": "g",
    "kg": "kg",
    "lb": "lb",
    "lbs": "lb",
    "oz": "oz",
}

_HEX_RE = re.compile(
    r"^\s*#([0-9a-fA-F]{6})(?:\s+(?:in|în|to)\s+(rgb|hsl)|\s*->\s*(rgb|hsl))?\s*$",
    re.IGNORECASE,
)
_RGB_RE = re.compile(
    r"^\s*rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)"
    r"(?:\s+(?:in|în|to)\s+(hex|hsl)|\s*->\s*(hex|hsl))?\s*$",
    re.IGNORECASE,
)
_DEGREE_SPACE_RE = re.compile(r"°\s+([cfCF])\b")
_UNIT_QUERY_RE = re.compile(
    r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*([^\s\d]+)(?:\s+(?:in|în|to)\s+|\s*->\s*)([^\s\d]+)\s*$",
    re.IGNORECASE,
)


def _format_ro_number(value, decimals=None):
    """Format a float using Romanian decimal comma without ugly float noise."""
    if abs(value) < 1e-12:
        value = 0.0
    if decimals is not None:
        return f"{value:.{decimals}f}".replace(".", ",")
    abs_val = abs(value)
    if abs_val == 0.0:
        return "0"
    if abs_val < 0.0001:
        text = f"{value:.8f}".rstrip("0").rstrip(".")
    elif abs_val < 0.01:
        text = f"{value:.6f}".rstrip("0").rstrip(".")
    else:
        text = f"{value:.4f}".rstrip("0").rstrip(".")
    if text == "-0":
        text = "0"
    return text.replace(".", ",")


def _kitchen_label(unit, value):
    """Return Romanian singular/plural kitchen unit name."""
    is_one = math.isclose(abs(value), 1.0, rel_tol=0.0, abs_tol=1e-9)
    if unit == "lingura":
        return "lingură" if is_one else "linguri"
    if unit == "lingurita":
        return "linguriță" if is_one else "lingurițe"
    if unit == "cana":
        return "cană" if is_one else "căni"
    return unit


def _rgb_to_hsl_tuple(r, g, b):
    """Convert 0..255 RGB to integer (h_deg, s_pct, l_pct)."""
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    return (round(h * 360) % 360, round(s * 100), round(l * 100))


def _color_results_from_rgb(r, g, b, source_label, target=None, include_hex=False, include_rgb=False):
    hex_val = f"#{r:02X}{g:02X}{b:02X}"
    rgb_val = f"rgb({r}, {g}, {b})"
    h_deg, s_pct, l_pct = _rgb_to_hsl_tuple(r, g, b)
    hsl_val = f"hsl({h_deg}, {s_pct}%, {l_pct}%)"

    out = []
    if include_hex and target in (None, "hex"):
        out.append({
            "id": f"color:hex:{hex_val}",
            "title": hex_val,
            "subtitle": f"Cod HEX pentru {source_label}",
            "value": hex_val,
        })
    if include_rgb and target in (None, "rgb"):
        out.append({
            "id": f"color:rgb:{hex_val}",
            "title": rgb_val,
            "subtitle": f"Culoare RGB pentru {source_label}",
            "value": rgb_val,
        })
    if target in (None, "hsl"):
        out.append({
            "id": f"color:hsl:{hex_val}",
            "title": hsl_val,
            "subtitle": f"Culoare HSL pentru {source_label}",
            "value": hsl_val,
        })
    return out


def _convert_temperature(value, src, dst):
    if src == "°C":
        celsius = value
    elif src == "°F":
        celsius = (value - 32.0) * 5.0 / 9.0
    else:
        celsius = value - 273.15

    if dst == "°C":
        return celsius
    if dst == "°F":
        return celsius * 9.0 / 5.0 + 32.0
    return celsius + 273.15


def convert_query(text):
    """Parse a conversion query and return matching conversion result dicts."""
    if not isinstance(text, str):
        return []
    stripped = text.strip()
    if not stripped:
        return []

    m_hex = _HEX_RE.match(stripped)
    if m_hex:
        hex_digits = m_hex.group(1).upper()
        target = (m_hex.group(2) or m_hex.group(3) or "").lower() or None
        r = int(hex_digits[0:2], 16)
        g = int(hex_digits[2:4], 16)
        b = int(hex_digits[4:6], 16)
        return _color_results_from_rgb(
            r, g, b, f"#{hex_digits}", target=target, include_hex=False, include_rgb=True
        )

    m_rgb = _RGB_RE.match(stripped)
    if m_rgb:
        r, g, b = int(m_rgb.group(1)), int(m_rgb.group(2)), int(m_rgb.group(3))
        if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
            return []
        target = (m_rgb.group(4) or m_rgb.group(5) or "").lower() or None
        return _color_results_from_rgb(
            r, g, b, f"rgb({r}, {g}, {b})", target=target, include_hex=True, include_rgb=False
        )

    normalized = _DEGREE_SPACE_RE.sub(r"°\1", stripped)
    m = _UNIT_QUERY_RE.match(normalized)
    if not m:
        return []

    raw_num, raw_src, raw_dst = m.group(1), m.group(2).lower(), m.group(3).lower()
    try:
        amount = float(raw_num.replace(",", "."))
    except ValueError:
        return []

    if not math.isfinite(amount):
        return []

    # 1. Currency
    if raw_src in CURRENCY_ALIASES and raw_dst in CURRENCY_ALIASES:
        src = CURRENCY_ALIASES[raw_src]
        dst = CURRENCY_ALIASES[raw_dst]
        try:
            dec_amount = Decimal(raw_num.replace(",", "."))
        except InvalidOperation:
            return []
        dec_res = (dec_amount * CURRENCY_TO_RON[src] / CURRENCY_TO_RON[dst]).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        value_str = f"{str(dec_res).replace('.', ',')} {dst}"
        return [{
            "id": f"currency:{src}:{dst}:{amount}",
            "title": value_str,
            "subtitle": f"{_format_ro_number(amount)} {src} = {value_str} · curs orientativ offline",
            "value": value_str,
        }]

    # 2. Temperature
    if raw_src in TEMP_ALIASES and raw_dst in TEMP_ALIASES:
        src = TEMP_ALIASES[raw_src]
        dst = TEMP_ALIASES[raw_dst]
        result = _convert_temperature(amount, src, dst)
        value_str = f"{_format_ro_number(result)} {dst}"
        return [{
            "id": f"temp:{src}:{dst}:{amount}",
            "title": value_str,
            "subtitle": f"Temperatură: {_format_ro_number(amount)} {src} = {value_str}",
            "value": value_str,
        }]

    # 3. Mass (checked before Kitchen when both sides are pure mass, e.g. g <-> kg)
    if raw_src in MASS_ALIASES and raw_dst in MASS_ALIASES:
        src = MASS_ALIASES[raw_src]
        dst = MASS_ALIASES[raw_dst]
        result = amount * MASS_TO_G[src] / MASS_TO_G[dst]
        value_str = f"{_format_ro_number(result)} {dst}"
        return [{
            "id": f"mass:{src}:{dst}:{amount}",
            "title": value_str,
            "subtitle": f"Masă: {_format_ro_number(amount)} {src} = {value_str}",
            "value": value_str,
        }]

    # 4. Kitchen measures (including ml <-> g water equivalent)
    if raw_src in KITCHEN_ALIASES and raw_dst in KITCHEN_ALIASES:
        src = KITCHEN_ALIASES[raw_src]
        dst = KITCHEN_ALIASES[raw_dst]
        result = amount * KITCHEN_TO_ML[src] / KITCHEN_TO_ML[dst]
        src_label = _kitchen_label(src, amount)
        dst_label = _kitchen_label(dst, result)
        value_str = f"{_format_ro_number(result)} {dst_label}"
        water_note = " · echivalent apă (1 ml = 1 g)" if ("g" in (src, dst)) else ""
        return [{
            "id": f"kitchen:{src}:{dst}:{amount}",
            "title": value_str,
            "subtitle": f"Măsură de bucătărie: {_format_ro_number(amount)} {src_label} = {value_str}{water_note}",
            "value": value_str,
        }]

    # 5. Length
    if raw_src in LENGTH_ALIASES and raw_dst in LENGTH_ALIASES:
        src = LENGTH_ALIASES[raw_src]
        dst = LENGTH_ALIASES[raw_dst]
        result = amount * LENGTH_TO_M[src] / LENGTH_TO_M[dst]
        value_str = f"{_format_ro_number(result)} {dst}"
        return [{
            "id": f"length:{src}:{dst}:{amount}",
            "title": value_str,
            "subtitle": f"Lungime: {_format_ro_number(amount)} {src} = {value_str}",
            "value": value_str,
        }]

    return []
