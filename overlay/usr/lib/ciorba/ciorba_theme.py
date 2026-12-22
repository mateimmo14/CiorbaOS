# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""The CiorbaOS look outside our own windows: pure text generators + file writers, stdlib only.

Imported by ciorba_look.py (Bun venit, Gusturi) and by /usr/lib/ciorba/look-sync (the small login helper that
keeps everything in step when the look changes while neither app is open, e.g. the automatic day/night mode).
No gi import here on purpose: look-sync must stay small.

What follows the chosen accent ("Condimentul tău") and the look (Ciorbă caldă / Smântână):
* libadwaita / GTK4 apps: managed block in ~/.config/gtk-4.0/gtk.css + gtk-dark.css (@define-color accent_*);
* GTK3 apps: managed block in ~/.config/gtk-3.0/gtk.css. Yaru's GTK3 CSS (yaru-theme-gtk 24.04.2, the base of
  our Ciorba themes) bakes its red into ~80 rules as a literal colour and only EXPORTS named colours
  (theme_selected_bg_color, theme_unfocused_selected_bg_color, ...) for third-party apps, so the block sets
  those names AND re-colours the visible accent rules (selection, suggested buttons, switches, checks,
  progress, focus rings, tabs, links). GTK3 loads that file at USER priority, above the theme;
* Oala (kitty 0.32): ~/.config/kitty/ciorba-current.conf, included from /etc/xdg/kitty/kitty.conf (kitty always
  reads /etc/xdg/kitty/kitty.conf first, then ~/.config/kitty/kitty.conf), then running kitty windows are asked
  to reload with SIGUSR1 (what kitty's own `reload_conf_in_all_kitties` does).
"""
import os
import re
import signal
import tempfile

# id, Romanian name, bg (buttons, selection), fg (text on bg, picked for contrast), text on light, text on dark
ACCENTS = [
    ("tomato", "Roșie", "#E2552B", "#FFFFFF", "#C8431B", "#FF7A52"),
    ("parsley", "Pătrunjel", "#5B9A3C", "#2B1810", "#3F7A2A", "#8CC76A"),
    ("lemon", "Lămâie", "#F2C14E", "#2B1810", "#8A6100", "#F2C14E"),
    ("beet", "Sfeclă", "#A8366E", "#FFFFFF", "#A8366E", "#E08AB8"),
]
DEFAULT_ACCENT = "tomato"

# accent_id -> (light/day filename, dark/night filename)
ACCENT_WALLPAPERS = {
    "tomato": ("default-light.jpg", "default-dark.jpg"),
    "parsley": ("patrunjel-de-zi.jpg", "patrunjel-de-seara.jpg"),
    "lemon": ("lamaie-de-zi.jpg", "lamaie-de-seara.jpg"),
    "beet": ("sfecla-de-zi.jpg", "sfecla-de-seara.jpg"),
}

ACCENT_START = "/* >>> CiorbaOS accent (managed by Bun venit; write your own CSS outside these two marker lines) */"
GTK3_START = "/* >>> CiorbaOS accent (managed by Gusturi and Bun venit; write your own CSS outside these two marker lines) */"
ACCENT_END = "/* <<< CiorbaOS accent */"
_BLOCK_RE = re.compile(r"/\* >>> CiorbaOS accent[^\n]*\*/\n.*?/\* <<< CiorbaOS accent \*/[ \t]*\n?", re.S)
_STRAY_RE = re.compile(r"^[ \t]*/\* (?:>>>|<<<) CiorbaOS accent[^\n]*\*/[ \t]*\n?", re.M)
_ACCENT_ID_RE = re.compile(r"/\* ciorba-accent: ([a-z]+|custom-[0-9A-Fa-f]{6}) \*/")
_CUSTOM_HEX_RE = re.compile(r"^(?:#|custom:#|custom-)([0-9A-Fa-f]{6})$", re.IGNORECASE)
GTK4_FILES = (("gtk.css", False), ("gtk-dark.css", True))  # (file name, dark?)

KITTY_SYSTEM_DIR = "/etc/xdg/kitty"
KITTY_CURRENT = "ciorba-current.conf"
KITTY_LIGHT = "ciorba-light.conf"
# cursor text = the palette background, so the letter under the beam stays readable
KITTY_BG = {True: "#1B100C", False: "#FFF4DE"}


def wallpaper_dir():
    return os.environ.get("CIORBA_WALLPAPER_DIR") or "/usr/share/backgrounds/ciorba"


def accent_wallpaper_pair(accent_id):
    """(light_path, dark_path) for an accent when both wallpapers exist on disk, else None."""
    pair = ACCENT_WALLPAPERS.get(accent_id)
    if pair is None:
        return None
    wdir = wallpaper_dir()
    light_path = os.path.join(wdir, pair[0])
    dark_path = os.path.join(wdir, pair[1])
    if os.path.isfile(light_path) and os.path.isfile(dark_path):
        return (light_path, dark_path)
    return None


# --- colours --------------------------------------------------------------------------------------------------
def accent_by_id(accent_id):
    for a in ACCENTS:
        if a[0] == accent_id:
            return a
    return None


def normalize_custom_hex(value):
    if not isinstance(value, str):
        return None
    m = _CUSTOM_HEX_RE.match(value.strip())
    return f"#{m.group(1).upper()}" if m else None


def _mix_for_contrast(bg, target, against, min_contrast=4.5):
    for step in range(101):
        c = mix(bg, target, step / 100)
        if contrast(c, against) >= min_contrast:
            return c
    return target


def resolve_accent(accent_id):
    named = accent_by_id(accent_id)
    if named is not None:
        return named
    bg = normalize_custom_hex(accent_id)
    if bg is None:
        return accent_by_id(DEFAULT_ACCENT)
    fg = "#2B1810" if contrast(bg, "#2B1810") >= contrast(bg, "#FFFFFF") else "#FFFFFF"
    text_light = _mix_for_contrast(bg, "#1B100C", "#FFF4DE", 4.5)
    text_dark = _mix_for_contrast(bg, "#FFF4DE", "#1B100C", 4.5)
    return (f"custom-{bg[1:]}", f"Personalizat ({bg})", bg, fg, text_light, text_dark)


def _accent(accent_id):
    return resolve_accent(accent_id)


def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    """`a` moved a fraction `t` towards `b` (both #rrggbb), as #rrggbb."""
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ra, rb)).upper()


def rgba(hex_colour, alpha):
    r, g, b = _rgb(hex_colour)
    return f"rgba({r}, {g}, {b}, {alpha})"


def luminance(hex_colour):
    c = [v / 255 for v in _rgb(hex_colour)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# --- managed blocks (shared by the GTK4 and GTK3 files) --------------------------------------------------------
def apply_block(text, block):
    """Return `text` with the managed block replaced by `block` (or removed when `block` is empty).
    Everything outside the markers is kept; duplicate blocks and orphaned marker lines are dropped."""
    m = _BLOCK_RE.search(text)
    if m:
        rest = _BLOCK_RE.sub("", text[m.end():])
        out = text[:m.start()] + block + rest
        if not block:
            out = re.sub(r"\n{3,}", "\n\n", out)
            out = "" if not out.strip() else out.rstrip("\n") + "\n"
        return out
    text = _STRAY_RE.sub("", text)
    if not block:
        return text
    if text.strip():
        return text.rstrip("\n") + "\n\n" + block
    return block


def accent_css(accent_id, dark):
    """The three libadwaita colour definitions of an accent, for the light or the dark file."""
    _id, _name, bg, fg, text_light, text_dark = _accent(accent_id)
    return (f"@define-color accent_color {text_dark if dark else text_light};\n"
            f"@define-color accent_bg_color {bg};\n"
            f"@define-color accent_fg_color {fg};\n")


def accent_block(accent_id, dark):
    accent_id = resolve_accent(accent_id)[0]
    return f"{ACCENT_START}\n/* ciorba-accent: {accent_id} */\n{accent_css(accent_id, dark)}{ACCENT_END}\n"


def apply_accent_block(text, accent_id, dark):
    """GTK4: `text` with the managed block set to `accent_id`; everything outside the markers is kept."""
    return apply_block(text, accent_block(accent_id, dark))


def read_accent_id(text):
    """The accent stored in a managed block, or DEFAULT_ACCENT when there is none (older profiles)."""
    m = _BLOCK_RE.search(text or "")
    if not m:
        return DEFAULT_ACCENT
    found = _ACCENT_ID_RE.search(m.group(0))
    if found:
        raw_id = found.group(1)
        if accent_by_id(raw_id):
            return raw_id
        custom_hex = normalize_custom_hex(raw_id)
        if custom_hex:
            return f"custom-{custom_hex[1:]}"
    bg = re.search(r"@define-color accent_bg_color\s+(#[0-9A-Fa-f]{6})", m.group(0))
    if bg:
        for a in ACCENTS:
            if a[2].lower() == bg.group(1).lower():
                return a[0]
    return DEFAULT_ACCENT


# --- GTK3 ------------------------------------------------------------------------------------------------------
def gtk3_css(accent_id, dark):
    """User-priority GTK3 rules that move Yaru's accent places to `accent_id`. Selectors and properties are the
    ones Yaru 24.04 paints with its accent; `:not(:disabled)` keeps the theme's grey for insensitive widgets
    (USER priority beats the theme whatever the specificity)."""
    _id, _name, bg, fg, text_light, text_dark = _accent(accent_id)
    text = text_dark if dark else text_light
    hover = mix(bg, "#FFFFFF", 0.12)
    active = mix(bg, "#000000", 0.16)
    border = mix(bg, "#000000", 0.25)
    focus = rgba(mix(bg, "#FFFFFF", 0.25), 0.7)
    return f"""/* ciorba-accent: {_id} ({'dark' if dark else 'light'}) */
@define-color theme_selected_bg_color {bg};
@define-color theme_selected_fg_color {fg};
@define-color theme_unfocused_selected_bg_color {bg};
@define-color theme_unfocused_selected_fg_color {fg};
* {{ -gtk-secondary-caret-color: {bg}; }}
selection, label selection, entry selection, spinbutton:not(.vertical) selection, textview text selection,
.view:selected, .view text:selected, textview text:selected, .view text selection, treeview.view:selected,
iconview:selected, flowbox flowboxchild:selected, row:selected, row.activatable:selected:backdrop, calendar:selected,
modelbutton.flat:selected, .menuitem.button.flat:selected, menu menuitem:hover, .menu menuitem:hover,
.context-menu menuitem:hover, .content-view .tile:selected, .nautilus-window flowboxchild:selected .icon-ui-labels-box,
.nautilus-window .nautilus-canvas-item:selected {{ background-color: {bg}; color: {fg}; }}
.sidebar row:selected, .sidebar row:selected:backdrop, placessidebar row:selected, placessidebar row:selected:backdrop,
stacksidebar row:selected, stacksidebar row:selected:backdrop {{
  background-color: mix(@theme_bg_color, {bg}, 0.22); color: @theme_fg_color; }}
button.suggested-action:not(:disabled):not(.flat) {{ background-image: image({bg}); border-color: {border}; color: {fg};
  outline-color: {focus}; text-shadow: none; -gtk-icon-shadow: none; }}
button.suggested-action:hover:not(:disabled):not(.flat) {{ background-image: image({hover}); }}
button.suggested-action:active:not(:disabled):not(.flat), button.suggested-action:checked:not(:disabled):not(.flat) {{
  background-image: image({active}); }}
button.suggested-action.flat:not(:disabled) {{ color: {text}; }}
switch:checked:not(:disabled) {{ background-color: {bg}; background-image: none; border-color: {border}; }}
check:checked:not(:disabled), radio:checked:not(:disabled), check:indeterminate:not(:disabled),
radio:indeterminate:not(:disabled) {{ background-image: image({bg}); border-color: {border}; color: {fg}; }}
progressbar:not(:disabled) progress, scale:not(:disabled) highlight, treeview.view.progressbar {{
  background-color: {bg}; background-image: none; border-color: {border}; }}
levelbar block.high:not(.empty), levelbar block.full:not(.empty) {{ background-color: {bg}; border-color: {bg}; }}
spinbutton:focus:not(.vertical), entry:focus {{ border-color: {focus}; box-shadow: inset 0 0 0 1px {focus}; }}
notebook > header.top > tabs > tab:checked {{ box-shadow: inset 0 -3px {bg}; }}
notebook > header.bottom > tabs > tab:checked {{ box-shadow: inset 0 3px {bg}; }}
notebook > header.left > tabs > tab:checked {{ box-shadow: inset -3px 0 {bg}; }}
notebook > header.right > tabs > tab:checked {{ box-shadow: inset 3px 0 {bg}; }}
menubar > menuitem:hover, .menubar > menuitem:hover {{ box-shadow: inset 0 -3px {bg}; }}
*:link:not(:disabled), button:link:not(:disabled), button:visited:not(:disabled), button:link > label:not(:disabled),
button:visited > label:not(:disabled), placessidebar row.sidebar-new-bookmark-row {{ color: {text}; }}
"""


def gtk3_block(accent_id, dark):
    """The GTK3 managed block; empty for the default tomato, which the Ciorba themes already carry."""
    accent_id = resolve_accent(accent_id)[0]
    if accent_id == DEFAULT_ACCENT:
        return ""
    return f"{GTK3_START}\n{gtk3_css(accent_id, dark)}{ACCENT_END}\n"


def apply_gtk3_block(text, accent_id, dark):
    return apply_block(text, gtk3_block(accent_id, dark))


# --- Oala (kitty) -----------------------------------------------------------------------------------------------
def kitty_look_conf(accent_id, dark, system_dir=KITTY_SYSTEM_DIR):
    """~/.config/kitty/ciorba-current.conf: the light palette for Smântână, plus the accent on the cursor,
    the selection, the active tab and the active window border. Options kitty 0.32 knows."""
    accent_id = resolve_accent(accent_id)[0]
    _id, _name, bg, fg, text_light, _text_dark = _accent(accent_id)
    lines = [
        "# Managed by CiorbaOS (Gusturi, Bun venit, look-sync): Oala follows the desktop look and the accent.",
        "# Rewritten whenever they change. Put your own settings in ~/.config/kitty/kitty.conf: it is read after",
        "# this file, so it always wins.",
        f"# ciorba-look: {'dark' if dark else 'light'}",
        f"# ciorba-accent: {accent_id}",
    ]
    if not dark:
        lines.append(f"include {system_dir.rstrip('/')}/{KITTY_LIGHT}")
    lines += [
        f"selection_background {bg}",
        f"selection_foreground {fg}",
        f"cursor {bg if dark else text_light}",
        f"cursor_text_color {KITTY_BG[dark]}",
        f"active_tab_background {bg}",
        f"active_tab_foreground {fg}",
        f"active_border_color {bg}",
    ]
    return "\n".join(lines) + "\n"


def kitty_preview_colours(accent_id, dark):
    """The colours a small Oala sample needs, the same ones kitty_look_conf + the palettes give kitty."""
    _id, _name, bg, fg, text_light, _text_dark = _accent(accent_id)
    if dark:  # /etc/xdg/kitty/kitty.conf
        base = {"background": "#1B100C", "foreground": "#FFF4DE", "green": "#7BB661", "blue": "#6FA8DC"}
    else:  # /etc/xdg/kitty/ciorba-light.conf
        base = {"background": "#FFF4DE", "foreground": "#2B1810", "green": "#3F7A2A", "blue": "#2F6199"}
    base.update({"selection_background": bg, "selection_foreground": fg,
                 "cursor": bg if dark else text_light, "cursor_text_color": KITTY_BG[dark]})
    return base


def dock_dots_colour(accent_hex, dark):
    """Python twin of dotsColor() in the Bors extension's look-logic.js: the accent on the dark dock; on the
    light dock a too-bright accent is mixed with Broth (20 % per step, at most 12 steps) until its relative
    luminance is <= 0.35, so the running-app dots stay visible."""
    hex_ = accent_hex.upper()
    if dark:
        return hex_

    def lin(c):
        v = c / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    def lum(rgb):
        return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2])

    rgb = list(_rgb(hex_))
    broth = (0x2B, 0x18, 0x10)
    for _ in range(12):
        if lum(rgb) <= 0.35:
            break
        rgb = [int(c * 0.8 + broth[k] * 0.2 + 0.5) for k, c in enumerate(rgb)]  # JS Math.round (all positive)
    return "#" + "".join(f"{c:02X}" for c in rgb)


def dock_preview_colours(accent_id, dark):
    """Dock background + running-dot colour as the Bors extension paints the Ubuntu dock (broth / smântână at
    0.85 opacity, dots via dock_dots_colour)."""
    bg = _accent(accent_id)[2]
    return {"background": rgba("#2B1810" if dark else "#FFF4DE", 0.85), "dot": dock_dots_colour(bg, dark)}


def is_kitty_gui_cmdline(argv):
    """Same rule as kitty's own utils.is_kitty_gui_cmdline (0.32): `kitty` itself, not `kitty @ ...` remote
    control or `kitty +kitten ...` helpers."""
    if not argv or os.path.basename(argv[0]) != "kitty":
        return False
    if len(argv) == 1:
        return True
    first = argv[1][:1]
    if first == "@":
        return False
    if first == "+":
        return argv[1] == "+" and len(argv) > 2 and argv[2] == "open"
    return True


def kitty_gui_pids(proc_dir="/proc", uid=None):
    """PIDs of the kitty windows of this user (other users' processes are never touched)."""
    uid = os.getuid() if uid is None else uid
    out = []
    try:
        names = os.listdir(proc_dir)
    except OSError:
        return out
    for name in names:
        if not name.isdigit() or int(name) == os.getpid():
            continue
        path = os.path.join(proc_dir, name)
        try:
            if os.stat(path).st_uid != uid:
                continue
            with open(os.path.join(path, "cmdline"), "rb") as f:
                argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if is_kitty_gui_cmdline(argv):
            out.append(int(name))
    return sorted(out)


def reload_kitty():
    """Ask running kitty windows to re-read their config (SIGUSR1). CIORBA_KITTY_RELOAD=0 turns it off (tests)."""
    if os.environ.get("CIORBA_KITTY_RELOAD") == "0":
        return 0
    n = 0
    for pid in kitty_gui_pids():
        try:
            os.kill(pid, signal.SIGUSR1)
            n += 1
        except OSError:
            pass
    return n


# --- files ------------------------------------------------------------------------------------------------------
def config_home():
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return xdg if xdg and os.path.isabs(xdg) else os.path.expanduser("~/.config")


def gtk4_user_dir():
    return os.environ.get("CIORBA_GTK4_CONFIG_DIR") or os.path.join(config_home(), "gtk-4.0")


def gtk4_skel_dir():
    return os.environ.get("CIORBA_SKEL_GTK4_DIR") or "/etc/skel/.config/gtk-4.0"


def gtk3_user_dir():
    return os.environ.get("CIORBA_GTK3_CONFIG_DIR") or os.path.join(config_home(), "gtk-3.0")


def kitty_user_dir():
    # /etc/xdg/kitty/kitty.conf includes ~/.config/kitty/ciorba-current.conf literally, so not XDG_CONFIG_HOME
    return os.environ.get("CIORBA_KITTY_CONFIG_DIR") or os.path.expanduser("~/.config/kitty")


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def atomic_write(path, text):
    """Write next to the target and rename over it, so a crash never leaves a half-written file."""
    target = os.path.realpath(path)  # a symlinked file (dotfile managers) keeps pointing where it did
    directory = os.path.dirname(target)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".ciorba-accent-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _write_if_changed(path, new, old):
    if new == (old or ""):
        return False
    if old is None and not new:
        return False  # nothing to remove from a file that does not exist
    atomic_write(path, new)
    return True


def write_accent(accent_id, user_dir=None, skel_dir=None):
    """GTK4: store the accent in gtk.css and gtk-dark.css (created from /etc/skel when missing)."""
    if accent_by_id(accent_id) is not None:
        resolved_id = accent_id
    else:
        custom_hex = normalize_custom_hex(accent_id)
        if custom_hex is None:
            raise ValueError(accent_id)
        resolved_id = f"custom-{custom_hex[1:]}"
    user_dir = user_dir or gtk4_user_dir()
    skel_dir = skel_dir or gtk4_skel_dir()
    for name, dark in GTK4_FILES:
        text = read_text(os.path.join(user_dir, name))
        if text is None:
            text = read_text(os.path.join(skel_dir, name)) or ""
        atomic_write(os.path.join(user_dir, name), apply_accent_block(text, resolved_id, dark))


def read_accent(user_dir=None):
    text = read_text(os.path.join(user_dir or gtk4_user_dir(), "gtk.css"))
    return read_accent_id(text) if text else DEFAULT_ACCENT


def write_gtk3_accent(accent_id, dark, user_dir=None):
    """GTK3: set (or, for tomato, remove) the managed block in ~/.config/gtk-3.0/gtk.css. True when changed."""
    path = os.path.join(user_dir or gtk3_user_dir(), "gtk.css")
    old = read_text(path)
    return _write_if_changed(path, apply_gtk3_block(old or "", accent_id, dark), old)


def write_kitty_look(accent_id, dark, user_dir=None):
    """Oala: rewrite ciorba-current.conf. True when the file changed (then running kittys need a reload)."""
    path = os.path.join(user_dir or kitty_user_dir(), KITTY_CURRENT)
    old = read_text(path)
    return _write_if_changed(path, kitty_look_conf(accent_id, dark), old)


def sync_followers(dark, accent_id=None):
    """Bring GTK3 and Oala in line with the look (`dark`) and the accent (default: the one saved in the GTK4
    file). Reloads running kittys only when their file really changed. Returns the list of what changed."""
    accent_id = accent_id or read_accent()
    changed = []
    if write_gtk3_accent(accent_id, dark):
        changed.append("gtk3")
    if write_kitty_look(accent_id, dark):
        changed.append("kitty")
        reload_kitty()
    return changed
