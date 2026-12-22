# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Shared "how it looks" logic and building blocks of Bun venit (ciorba-welcome) and Gusturi (ciorba-gusturi).

Both apps import this module (`sys.path.insert(0, CIORBA_LIB_DIR or /usr/lib/ciorba)`), so the look picker
("Alege-ți zeama"), the accent picker ("Condimentul tău") and the shell-extension switches ("Mai multă
ciorbă") behave the same in both. Only stdlib + gi.

* pure parts (no display needed): LOOKS, ACCENTS, the managed gtk.css block helpers, minutes_ro,
  wallpaper helpers, the gsettings lookups (every one returns None / skips when a schema or key is absent);
  on Polonic Desktop the theme and wallpaper writers also tell xfconf (ciorba_session), which never reads gsettings;
* widgets (need Gtk 4 + libadwaita): LookPicker, AccentPicker, WallpaperPicker, more_switches_group, ...
"""
import json
import os
import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

import ciorba_session  # noqa: E402

PREVIEW_DIR = os.environ.get("CIORBA_PREVIEW_DIR", "/usr/share/ciorba-welcome/previews")
ICON_THEME = "Ciorba"

# (title, subtitle, colour-scheme, gtk-theme, preview file)
LOOKS = [
    ("Ciorbă caldă", "Întunecat", "prefer-dark", "Ciorba-dark", "default-dark.jpg"),
    ("Smântână", "Luminos", "prefer-light", "Ciorba", "default-light.jpg"),
]
AUTO_LOOK = ("Automat", "Zi și noapte")

# --- "Condimentul tău": the accent colour --------------------------------------------------------------
# The pure parts (accent table, managed blocks for GTK4 + GTK3, the Oala/kitty file, the writers) live in
# ciorba_theme.py (stdlib only, shared with the look-sync login helper). Re-exported here so both apps keep
# using `look.<name>`.
# NOTE (checked under xvfb with libadwaita 1.5): libadwaita reads ONLY ~/.config/gtk-4.0/gtk.css, in both looks;
# gtk-dark.css is ignored, so the per-look palette lives in gtk.css (see artwork/gtk4palette.py). The accent block
# is still written to both files, which is harmless.
# Every libadwaita/GTK4 app reads ~/.config/gtk-4.0/gtk.css at USER priority,
# which beats the application CSS of the app itself (checked on GTK 4.14: the USER define-color wins whatever
# the insertion order). So one managed block in those two files recolours all of them the next time they start.
from ciorba_theme import (  # noqa: E402,F401
    ACCENT_END, ACCENT_START, ACCENT_WALLPAPERS, ACCENTS, DEFAULT_ACCENT, GTK4_FILES, accent_block, accent_by_id,
    accent_css, apply_accent_block, apply_gtk3_block, contrast, dock_preview_colours, gtk3_block, gtk4_skel_dir,
    gtk4_user_dir, kitty_look_conf, kitty_preview_colours, normalize_custom_hex,
    read_accent, read_accent_id, resolve_accent, sync_followers, write_accent, write_gtk3_accent, write_kitty_look)
from ciorba_theme import atomic_write as _atomic_write, read_text as _read_text  # noqa: E402,F401


# --- gsettings helpers (a missing schema or key is never an error: the feature just hides) --------------
BORS_SCHEMA = "org.gnome.shell.extensions.bors"
BORS_SCHEMA_DIR = "/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/schemas"
BORS_ACCENT_KEY = "accent-color"  # hex #rrggbb of the chosen accent's button colour, read by the shell extension
BORS_AUTO_KEY = "auto-theme-enabled"
BORS_DAY_KEY = "day-starts-hour"
BORS_NIGHT_KEY = "night-starts-hour"


def on_polonic():
    """True in a Polonic Desktop session, whatever else is installed."""
    return ciorba_session.session() == "polonic"


def bors_settings():
    """Gio.Settings of the extension, or None when it is not installed (the section then stays hidden).
    Also None on Polonic Desktop: there the schema can be installed, but nothing reads it."""
    if on_polonic():
        return None
    directory = os.environ.get("CIORBA_BORS_SCHEMA_DIR") or BORS_SCHEMA_DIR
    default = Gio.SettingsSchemaSource.get_default()
    schema = None
    try:
        schema = Gio.SettingsSchemaSource.new_from_directory(directory, default, False).lookup(BORS_SCHEMA, False)
    except GLib.Error:
        pass
    if schema is None and default is not None:  # installed system-wide some day
        schema = default.lookup(BORS_SCHEMA, True)
    return Gio.Settings.new_full(schema, None, None) if schema is not None else None


def schema_settings(schema_id):
    """Gio.Settings for a system schema, or None when that schema is not installed."""
    src = Gio.SettingsSchemaSource.get_default()
    if src is None or src.lookup(schema_id, True) is None:
        return None
    return Gio.Settings.new(schema_id)


def has_key(settings, key):
    return settings is not None and settings.props.settings_schema.has_key(key)


def interface_settings():
    return schema_settings("org.gnome.desktop.interface")


def set_bors_accent(bors, accent_id):
    """Write the accent's button colour into the extension's `accent-color` key, when the schema has it."""
    accent = accent_by_id(accent_id)
    if accent is None:
        if normalize_custom_hex(accent_id) is None:
            return False
        accent = resolve_accent(accent_id)
    if not has_key(bors, BORS_ACCENT_KEY):
        return False
    bors.set_string(BORS_ACCENT_KEY, accent[2].lower())
    return True


def minutes_ro(n):
    """Romanian plural of 'minute': 1 minut, 2-19 minute, 20+ de minute."""
    if n == 1:
        return "1 minut"
    return f"{n} minute" if 0 < n % 100 < 20 else f"{n} de minute"


def hour_ro(n):
    """'7:00' style hour for the day/night rows."""
    return f"{int(n)}:00"


# --- apps ---------------------------------------------------------------------------------------------
def desktop_info(desktop_id):
    """Gio.DesktopAppInfo or None (PyGObject raises TypeError when the .desktop file does not exist)."""
    try:
        return Gio.DesktopAppInfo.new(desktop_id)
    except TypeError:
        return None


def launch_desktop(desktop_id, fallback_cmd=None):
    info = desktop_info(desktop_id)
    if info is not None:
        try:
            info.launch([], None)
            return True
        except GLib.Error:
            pass
    if fallback_cmd:
        try:
            subprocess.Popen(fallback_cmd, start_new_session=True)
            return True
        except OSError:
            pass
    return False


# --- the look: colour scheme + shell/GTK theme + icon theme ----------------------------------------------
def apply_look(settings, scheme, theme):
    """The three keys of a look, exactly what Bun venit has always written (plus the icon theme)."""
    if settings is None:
        return
    if on_polonic():  # before gsettings: its "changed" handlers read the wallpaper back from xfconf
        ciorba_session.apply_theme(theme, ICON_THEME, scheme == "prefer-dark")
        _show_wallpaper_of_look(scheme == "prefer-dark")
    if has_key(settings, "gtk-theme"):
        settings.set_string("gtk-theme", theme)
    if has_key(settings, "color-scheme"):
        settings.set_string("color-scheme", scheme)
    if has_key(settings, "icon-theme"):
        settings.set_string("icon-theme", ICON_THEME)


def current_scheme_is_dark(settings):
    return settings is not None and has_key(settings, "color-scheme") and settings.get_string("color-scheme") == "prefer-dark"


def desktop_is_dark():
    """Dark look right now: the desktop's colour-scheme key, else what libadwaita shows this window in."""
    settings = interface_settings()
    if has_key(settings, "color-scheme"):
        return current_scheme_is_dark(settings)
    return Adw.StyleManager.get_default().get_dark()


def follow_look(dark, accent_id=None):
    """GTK3 apps and Oala (kitty) follow the look and the accent (ciorba_theme.sync_followers). Never raises:
    a home folder that cannot be written only loses this extra, the main choice is already saved."""
    try:
        return sync_followers(dark, accent_id)
    except (OSError, ValueError):
        return None


# --- user hook directories & wallpapers --------------------------------------------------------------------
USER_WALLPAPER_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MAX_USER_RECIPE_BYTES = 256 * 1024
USER_RECIPE_LAYOUTS = ("clasic", "traditional", "compact")


def user_dir(sub):
    """Return ~/.local/share/ciorba/<sub> (respecting XDG_DATA_HOME)."""
    xdg = os.environ.get("XDG_DATA_HOME")
    data_home = xdg if xdg and os.path.isabs(xdg) else os.path.expanduser("~/.local/share")
    base = os.path.join(data_home, "ciorba")
    if sub is None:
        return base
    cleaned = str(sub).strip().strip("/\\")
    if not cleaned or ".." in cleaned.replace("\\", "/").split("/"):
        return base
    return os.path.join(base, cleaned)


def _readable_stem_title(stem):
    cleaned = " ".join(stem.replace("_", " ").replace("-", " ").split())
    if not cleaned:
        return stem
    return cleaned[0].upper() + cleaned[1:]


def wallpaper_dir():
    return os.environ.get("CIORBA_WALLPAPER_DIR") or "/usr/share/backgrounds/ciorba"


def wallpapers():
    """[(title, absolute path, preview file name)] of the shipped and custom user wallpapers."""
    out = []
    seen = set()
    wdir = wallpaper_dir()
    for title, name in (
        ("Perișoare de Seară", "perisoare-de-seara.jpg"), ("Perișoare de Zi", "perisoare-de-zi.jpg"),
        ("Ciorbă de Seară", "ciorba-de-seara.jpg"), ("Smântână", "smantana.jpg"),
        ("Pătrunjel de Seară", "patrunjel-de-seara.jpg"), ("Pătrunjel de Zi", "patrunjel-de-zi.jpg"),
        ("Lămâie de Seară", "lamaie-de-seara.jpg"), ("Lămâie de Zi", "lamaie-de-zi.jpg"),
        ("Sfeclă de Seară", "sfecla-de-seara.jpg"), ("Sfeclă de Zi", "sfecla-de-zi.jpg"),
        ("Primăvară", "primavara.jpg"), ("Vară", "vara.jpg"),
        ("Toamnă", "toamna.jpg"), ("Iarnă", "iarna.jpg"),
    ):
        path = os.path.join(wdir, name)
        if os.path.exists(path):
            out.append((title, path, name))
            seen.add(os.path.realpath(path))
    custom_dir = user_dir("wallpapers")
    if os.path.isdir(custom_dir):
        try:
            names = sorted(os.listdir(custom_dir), key=str.lower)
        except OSError:
            names = []
        for name in names:
            if name.startswith("."):
                continue
            stem, ext = os.path.splitext(name)
            if ext.lower() not in USER_WALLPAPER_EXTS or not stem:
                continue
            path = os.path.join(custom_dir, name)
            try:
                if not os.path.isfile(path) or os.path.getsize(path) <= 0:
                    continue
                real = os.path.realpath(path)
            except OSError:
                continue
            if real in seen:
                continue
            seen.add(real)
            out.append((_readable_stem_title(stem), path, name))
    return out


def load_user_recipes(recipes_dir=None):
    """Read valid *.json desktop recipes from ~/.local/share/ciorba/recipes/ (or `recipes_dir`)."""
    directory = os.fspath(recipes_dir) if recipes_dir is not None else user_dir("recipes")
    if not directory or not os.path.isdir(directory):
        return []
    try:
        names = sorted(os.listdir(directory), key=str.lower)
    except OSError:
        return []
    out = []
    for name in names:
        if name.startswith(".") or not name.lower().endswith(".json"):
            continue
        path = os.path.join(directory, name)
        try:
            if not os.path.isfile(path):
                continue
            size = os.path.getsize(path)
            if size <= 0 or size > MAX_USER_RECIPE_BYTES:
                continue
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        raw_name = data.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        recipe_name = " ".join(raw_name.split())
        raw_desc = data.get("description")
        if raw_desc is None:
            desc = ""
        elif isinstance(raw_desc, str):
            desc = " ".join(raw_desc.split())
        else:
            continue
        raw_look = data.get("look")
        if raw_look is None:
            look_val = None
        elif isinstance(raw_look, str):
            lk = {"prefer-dark": "dark", "prefer-light": "light"}.get(raw_look.strip().lower(), raw_look.strip().lower())
            if lk not in ("dark", "light", "auto"):
                continue
            look_val = lk
        else:
            continue
        raw_accent = data.get("accent")
        if raw_accent is None:
            accent_val = None
        elif isinstance(raw_accent, str):
            ac = raw_accent.strip()
            if accent_by_id(ac) is not None:
                accent_val = ac
            else:
                hex_val = normalize_custom_hex(ac)
                if hex_val is None:
                    continue
                accent_val = hex_val
        else:
            continue
        raw_layout = data.get("layout")
        if raw_layout is None:
            layout_val = None
        elif isinstance(raw_layout, str):
            ly = raw_layout.strip().lower()
            if ly not in USER_RECIPE_LAYOUTS:
                continue
            layout_val = ly
        else:
            continue
        out.append({
            "name": recipe_name,
            "description": desc,
            "look": look_val,
            "accent": accent_val,
            "layout": layout_val,
        })
    return out


def list_user_screensavers(screensavers_dir=None):
    """Return [(stem, path), ...] for valid non-empty .mp4 files in ~/.local/share/ciorba/screensavers/."""
    directory = os.fspath(screensavers_dir) if screensavers_dir is not None else user_dir("screensavers")
    if not directory or not os.path.isdir(directory):
        return []
    try:
        names = sorted(os.listdir(directory), key=str.lower)
    except OSError:
        return []
    out = []
    for name in names:
        if name.startswith("."):
            continue
        stem, ext = os.path.splitext(name)
        if ext.lower() != ".mp4" or not stem:
            continue
        path = os.path.join(directory, name)
        try:
            if not os.path.isfile(path) or os.path.getsize(path) <= 0:
                continue
        except OSError:
            continue
        out.append((stem, path))
    return out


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


def background_settings():
    return schema_settings("org.gnome.desktop.background")


def _picture_path(settings, key):
    uri = settings.get_string(key) if has_key(settings, key) else ""
    return Gio.File.new_for_uri(uri).get_path() if uri else None


def _show_wallpaper_of_look(dark):
    """Polonic shows a single wallpaper and gsettings remembers the light/dark pair: show the one for `dark`.
    A picture chosen elsewhere (the desktop's own settings) is in neither pair and stays."""
    settings = background_settings()
    pair = [_picture_path(settings, "picture-uri"), _picture_path(settings, "picture-uri-dark")]
    shown = ciorba_session.current_wallpaper()
    known = pair + list(accent_wallpaper_pair(DEFAULT_ACCENT) or ())  # a new profile shows the default one
    if shown is None or any(same_file(shown, path) for path in known):
        ciorba_session.apply_wallpaper(pair[1 if dark else 0])


def set_wallpaper(settings, path):
    """Set the desktop picture for the light AND the dark look to `path`. Returns False when impossible."""
    return set_wallpaper_pair(settings, path, path)


def set_wallpaper_pair(settings, light_path, dark_path, dark=None):
    """Set picture-uri to light_path and picture-uri-dark to dark_path (respecting the current look if only
    picture-uri exists). On Polonic the one for the current look is shown right away. Returns False when impossible."""
    if not has_key(settings, "picture-uri"):
        return False
    if has_key(settings, "picture-uri-dark"):
        pictures = {"picture-uri": light_path, "picture-uri-dark": dark_path}
    else:
        is_dark = desktop_is_dark() if dark is None else dark
        pictures = {"picture-uri": dark_path if is_dark else light_path}
    if not all(settings.is_writable(key) and os.path.isfile(path) for key, path in pictures.items()):
        return False
    if on_polonic():  # before gsettings, see apply_look
        is_dark = desktop_is_dark() if dark is None else dark
        if not ciorba_session.apply_wallpaper(dark_path if is_dark else light_path):
            return False
    return all(settings.set_string(key, Gio.File.new_for_path(path).get_uri()) for key, path in pictures.items())


def same_file(a, b):
    """True when two paths name the same file, following symlinks (default-*.jpg -> the release pair).
    None on either side never matches."""
    if not a or not b:
        return False
    return os.path.realpath(a) == os.path.realpath(b)


def current_wallpaper_path(settings, dark):
    """The file the desktop currently shows (None when unknown / not a local file)."""
    if settings is None:
        return None
    if on_polonic() and dark == desktop_is_dark():
        shown = ciorba_session.current_wallpaper()
        if shown is not None:
            return shown
    key = "picture-uri-dark" if dark and has_key(settings, "picture-uri-dark") else "picture-uri"
    return _picture_path(settings, key)


# --- widgets -----------------------------------------------------------------------------------------------
def load_app_css(ui_css):
    """Our shared stylesheet + the extra icon search path (tests), for apps started with Adw.Application."""
    prov = Gtk.CssProvider()
    try:
        prov.load_from_path(ui_css)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    except GLib.Error:
        pass
    extra = os.environ.get("CIORBA_ICON_PATH")
    if extra:
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(extra)


def section_header(title, sub):
    """Joke headline + plain line, for Bun venit's own layout (Gusturi uses Adw.PreferencesGroup titles)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    t = Gtk.Label(label=title, xalign=0)
    t.add_css_class("section-title")
    box.append(t)
    s = Gtk.Label(label=sub, xalign=0, wrap=True)
    s.add_css_class("section-sub")
    box.append(s)
    return box


def _picture_card(content, title, sub):
    """A toggle button (CSS class wallpaper-choice) with a picture on top and a heading + small line below."""
    btn = Gtk.ToggleButton()
    btn.add_css_class("wallpaper-choice")
    inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    inner.append(content)
    lab = Gtk.Label(label=title, wrap=True, max_width_chars=14, justify=Gtk.Justification.CENTER)
    lab.add_css_class("heading")
    inner.append(lab)
    if sub:
        d = Gtk.Label(label=sub, wrap=True, max_width_chars=16, justify=Gtk.Justification.CENTER)
        d.add_css_class("section-sub")
        inner.append(d)
    btn.set_child(inner)
    return btn


class _Thumb(Gtk.Picture):
    """A preview picture whose natural size is a small fixed one, not the size of the image file.
    (A Gtk.FlowBox sizes its columns by the natural width; with a 3840 px wallpaper in it every card
    would claim the whole window and the cards would stack one under the other.)"""

    def __init__(self, path, width, height):
        super().__init__()
        self._thumb_size = (width, height)
        self.set_filename(path)
        self.set_content_fit(Gtk.ContentFit.COVER)
        self.set_can_shrink(True)

    def do_measure(self, orientation, for_size):
        size = self._thumb_size[0 if orientation == Gtk.Orientation.HORIZONTAL else 1]
        return (size, size, -1, -1)


def _preview_picture(path, height=120, width=120):
    return _Thumb(path, width, height)


def recipe_thumbnail(wallpaper):
    """Use the small copy shipped with the desktop, even for full-resolution photos."""
    path = os.path.join(PREVIEW_DIR, wallpaper + ".jpg")
    if os.path.isfile(path):
        thumb = _preview_picture(path, height=36, width=64)
        thumb.add_css_class("recipe-thumbnail")
        return thumb
    icon = Gtk.Image.new_from_icon_name("preferences-desktop-wallpaper-symbolic")
    icon.add_css_class("dim-label")
    icon.set_size_request(64, 36)
    return icon


class LookPicker(Gtk.FlowBox):
    """"Alege-ți zeama": the two looks as preview cards, optionally a third "Automat (zi/noapte)" card.

    The third card appears only when `bors` (the extension settings) has `auto-theme-enabled`. Choosing a look
    writes gtk-theme + color-scheme (+ icon-theme) and turns the automatic mode off; choosing "Automat" only
    turns it on and leaves the two keys to the extension. The cards follow outside changes of the keys."""

    def __init__(self, settings, preview_dir=None, bors=None):
        with_auto = has_key(bors, BORS_AUTO_KEY)
        super().__init__(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=14, row_spacing=14,
                         min_children_per_line=1, max_children_per_line=3 if with_auto else 2, valign=Gtk.Align.START)
        self._with_auto = with_auto
        self.settings = settings
        self.bors = bors if self._with_auto else None
        self._guard = False
        self.buttons = {}
        preview_dir = preview_dir or PREVIEW_DIR
        group = None
        for name, desc, scheme, theme, preview in LOOKS:
            key = "dark" if scheme == "prefer-dark" else "light"
            btn = _picture_card(_preview_picture(os.path.join(preview_dir, preview), height=76), name, desc)
            group = self._add(key, btn, group)
            btn.connect("toggled", self._look_toggled, scheme, theme)
        if self._with_auto:
            half = Gtk.Box(homogeneous=True)
            for preview in ("default-light.jpg", "default-dark.jpg"):  # day on the left, night on the right
                half.append(_preview_picture(os.path.join(preview_dir, preview), 76, 60))
            over = Gtk.Overlay(child=half)
            for icon, align in (("weather-clear-symbolic", Gtk.Align.START), ("weather-clear-night-symbolic", Gtk.Align.END)):
                badge = Gtk.Image.new_from_icon_name(icon)
                badge.add_css_class("look-badge")
                badge.set_halign(align)
                badge.set_valign(Gtk.Align.END)
                over.add_overlay(badge)
            btn = _picture_card(over, AUTO_LOOK[0], AUTO_LOOK[1])
            self._add("auto", btn, group)
            btn.connect("toggled", self._auto_toggled)
        self._sync()
        if settings is not None and has_key(settings, "color-scheme"):
            settings.connect("changed::color-scheme", lambda *_: self._sync())
        if self.bors is not None:
            self.bors.connect(f"changed::{BORS_AUTO_KEY}", lambda *_: self._sync())

    def _add(self, key, btn, group):
        if group is not None:
            btn.set_group(group)
        self.buttons[key] = btn
        self.append(btn)
        return group or btn

    def current(self):
        if self.bors is not None and self.bors.get_boolean(BORS_AUTO_KEY):
            return "auto"
        return "dark" if current_scheme_is_dark(self.settings) else "light"

    def _sync(self):
        self._guard = True
        try:
            self.buttons[self.current()].set_active(True)
        finally:
            self._guard = False

    def _look_toggled(self, btn, scheme, theme):
        if self._guard or not btn.get_active() or self.settings is None:
            return
        if self.bors is not None:
            self.bors.set_boolean(BORS_AUTO_KEY, False)
        apply_look(self.settings, scheme, theme)
        follow_look(scheme == "prefer-dark")
        refresh_previews(dark=scheme == "prefer-dark")

    def _auto_toggled(self, btn):
        if self._guard or not btn.get_active():
            return
        self.bors.set_boolean(BORS_AUTO_KEY, True)


def accent_note(dock_follows):
    """The plain line under the swatches: what follows the accent and what stays tomato (honest limits)."""
    if on_polonic():
        return ("Se schimbă imediat aici și în Oala (terminalul). Celelalte aplicații, noi și vechi (GTK4 și GTK3), "
                "o iau când le deschizi din nou. Bara de jos, ramele ferestrelor, ecranul de autentificare și unele "
                "aplicații Flatpak rămân roșii-tomată.")
    where = "aici, în Oala (terminalul) și în dock" if dock_follows else "aici și în Oala (terminalul)"
    stays = "Bara de sus" if dock_follows else "Bara de sus, dock-ul"
    return (f"Se schimbă imediat {where}. Celelalte aplicații, noi și vechi (GTK4 și GTK3), o iau când le "
            f"deschizi din nou. {stays}, ecranul de autentificare și unele aplicații Flatpak rămân roșii-tomată.")


class AccentPicker(Gtk.Box):
    """"Condimentul tău": swatches + custom hex + the honest note. Writes gtk.css/gtk-dark.css (and the extension's
    `accent-color` key when the schema has it) and recolours the window it is in right away."""

    def __init__(self, toasts, bors=None, background=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.toasts = toasts
        self.bors = bors
        self.background = background if background is not None else background_settings()
        self.interface = interface_settings()
        self._with_key = has_key(bors, BORS_ACCENT_KEY)
        row = Gtk.Box(spacing=20, halign=Gtk.Align.START)
        current = self._saved_accent = read_accent()
        self._accent_reverting = False
        self._custom_syncing = False
        self._accent_buttons = {}
        group = None
        for accent_id, name, *_rest in ACCENTS:
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.CENTER)
            btn = Gtk.ToggleButton(halign=Gtk.Align.CENTER, tooltip_text=name)
            btn.add_css_class("accent-swatch")
            btn.add_css_class(f"swatch-{accent_id}")
            btn.set_child(Gtk.Image.new_from_icon_name("object-select-symbolic"))
            btn.update_property([Gtk.AccessibleProperty.LABEL], [f"Condiment: {name}"])
            if group is None:
                group = btn
            else:
                btn.set_group(group)
            btn.set_active(accent_id == current)
            btn.connect("toggled", self._accent_toggled, accent_id)
            self._accent_buttons[accent_id] = btn
            cell.append(btn)
            cell.append(Gtk.Label(label=name, css_classes=["caption"]))
            row.append(cell)
        self.append(row)

        custom_group = Adw.PreferencesGroup()
        self.custom_row = Adw.PreferencesRow(title="Culoare personalizată", activatable=False)
        custom_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=8,
            margin_top=10, margin_bottom=10, margin_start=12, margin_end=12,
        )
        custom_head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        custom_head.append(Gtk.Label(label="Culoare personalizată", xalign=0, css_classes=["heading"]))
        custom_head.append(Gtk.Label(
            label="Alege din paletă sau scrie un cod hex (#RRGGBB)",
            xalign=0, wrap=True, css_classes=["caption", "dim-label"],
        ))
        custom_box.append(custom_head)

        controls = Gtk.Box(spacing=8, valign=Gtk.Align.CENTER)
        self._color_dialog = Gtk.ColorDialog(title="Culoare personalizată", with_alpha=False)
        self.custom_color_button = Gtk.ColorDialogButton(dialog=self._color_dialog, valign=Gtk.Align.CENTER)
        self.custom_color_button.update_property([Gtk.AccessibleProperty.LABEL], ["Alege o culoare personalizată"])
        self.custom_hex_entry = Gtk.Entry(
            placeholder_text="#E2552B",
            max_length=7,
            width_chars=8,
            hexpand=True,
            valign=Gtk.Align.CENTER,
        )
        self.custom_hex_entry.update_property([Gtk.AccessibleProperty.LABEL], ["Cod hex culoare personalizată"])
        self.custom_apply_button = Gtk.Button(label="Aplică", valign=Gtk.Align.CENTER, css_classes=["suggested-action"])
        controls.append(self.custom_color_button)
        controls.append(self.custom_hex_entry)
        controls.append(self.custom_apply_button)
        custom_box.append(controls)
        self.custom_row.set_child(custom_box)
        custom_group.add(self.custom_row)
        self.append(custom_group)
        self._sync_custom_controls(current)
        self.custom_color_button.connect("notify::rgba", self._on_custom_color_picked)
        self.custom_hex_entry.connect("changed", lambda e: e.remove_css_class("error"))
        self.custom_hex_entry.connect("activate", lambda *_: self._apply_custom_from_entry())
        self.custom_apply_button.connect("clicked", lambda *_: self._apply_custom_from_entry())

        # Honest about the limits: what follows the accent, and what cannot (the shell theme is one fixed file).
        self.note = Gtk.Label(label=accent_note(self._with_key), xalign=0, wrap=True, css_classes=["caption", "section-sub"])
        self.append(self.note)
        if has_key(self.background, "picture-uri"):
            self.wallpaper_button = Gtk.Button(label="Aplică fundalurile", valign=Gtk.Align.CENTER)
            self.wallpaper_button.connect("clicked", self._apply_matching_wallpaper)
            self.wallpaper_row = Adw.ActionRow(title="Fundaluri pentru culoarea aleasă",
                                              activatable_widget=self.wallpaper_button)
            self.wallpaper_row.add_suffix(self.wallpaper_button)
            self._wallpaper_group = Adw.PreferencesGroup()
            self._wallpaper_group.add(self.wallpaper_row)
            self.append(self._wallpaper_group)
            for key in ("picture-uri", "picture-uri-dark"):
                if has_key(self.background, key):
                    self.background.connect(f"changed::{key}", self._refresh_wallpaper_action)
            if has_key(self.interface, "color-scheme"):
                self.interface.connect("changed::color-scheme", self._refresh_wallpaper_action)
            self._refresh_wallpaper_action()
        self._runtime_accent = None
        self._accent_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self._accent_provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        Adw.StyleManager.get_default().connect("notify::dark", lambda *_: self._refresh_accent_provider())

    @staticmethod
    def _rgba_to_hex(rgba):
        r = max(0, min(255, round(rgba.red * 255)))
        g = max(0, min(255, round(rgba.green * 255)))
        b = max(0, min(255, round(rgba.blue * 255)))
        return f"#{r:02X}{g:02X}{b:02X}"

    def _sync_custom_controls(self, accent_id):
        hex_val = resolve_accent(accent_id)[2]
        self._custom_syncing = True
        try:
            rgba = Gdk.RGBA()
            if rgba.parse(hex_val):
                self.custom_color_button.set_rgba(rgba)
            self.custom_hex_entry.set_text(hex_val)
            self.custom_hex_entry.remove_css_class("error")
        finally:
            self._custom_syncing = False

    def _sync_buttons_to(self, target_id):
        self._accent_reverting = True
        try:
            if target_id in self._accent_buttons:
                self._accent_buttons[target_id].set_active(True)
            else:
                for b in self._accent_buttons.values():
                    b.set_active(False)
        finally:
            self._accent_reverting = False

    def _refresh_accent_provider(self):
        if self._runtime_accent is None:
            return  # nothing chosen in this window: GTK already loaded the user's files at startup
        css = accent_css(self._runtime_accent, Adw.StyleManager.get_default().get_dark())
        if hasattr(self._accent_provider, "load_from_string"):
            self._accent_provider.load_from_string(css)
        else:
            self._accent_provider.load_from_data(css.encode())

    def _apply_accent(self, accent_id):
        if accent_by_id(accent_id) is None and normalize_custom_hex(accent_id) is None:
            return False
        target_id = resolve_accent(accent_id)[0]
        try:
            write_accent(target_id)
        except OSError:
            if self.toasts is not None:
                self.toasts.add_toast(Adw.Toast(title="Nu am putut salva culoarea. Verifică dacă îți poți scrie în folderul personal."))
            self._sync_buttons_to(self._saved_accent)
            self._sync_custom_controls(self._saved_accent)
            return False
        self._sync_buttons_to(target_id)
        set_bors_accent(self.bors, target_id)
        follow_look(desktop_is_dark(), target_id)  # GTK3 apps + Oala (reloaded on the spot)
        self._saved_accent = target_id
        self._runtime_accent = target_id  # recolour this window right away, same colours as the files now hold
        self._refresh_accent_provider()
        refresh_previews(target_id)
        self._refresh_wallpaper_action()
        self._sync_custom_controls(target_id)
        return True

    def set_accent(self, accent_id):
        """Apply either a preset accent ID or a custom hex accent (#RRGGBB / custom-RRGGBB)."""
        if accent_id in self._accent_buttons:
            btn = self._accent_buttons[accent_id]
            if not btn.get_active():
                btn.set_active(True)
            else:
                self._apply_accent(accent_id)
            return True
        return self._apply_accent(accent_id)

    def _on_custom_color_picked(self, _btn, _pspec):
        if self._custom_syncing or self._accent_reverting:
            return
        hex_val = self._rgba_to_hex(self.custom_color_button.get_rgba())
        self.custom_hex_entry.set_text(hex_val)
        self.custom_hex_entry.remove_css_class("error")
        self._apply_accent(hex_val)

    def _apply_custom_from_entry(self):
        raw = (self.custom_hex_entry.get_text() or "").strip()
        if len(raw) == 6 and all(c in "0123456789abcdefABCDEF" for c in raw):
            raw = f"#{raw}"
        hex_val = normalize_custom_hex(raw)
        if hex_val is None:
            self.custom_hex_entry.add_css_class("error")
            if self.toasts is not None:
                self.toasts.add_toast(Adw.Toast(title="Cod de culoare invalid. Folosește formatul #RRGGBB."))
            return False
        return self._apply_accent(hex_val)

    def _accent_toggled(self, btn, accent_id):
        if not btn.get_active() or self._accent_reverting:
            return
        self._apply_accent(accent_id)

    def _refresh_wallpaper_action(self, *_):
        if not has_key(self.background, "picture-uri"):
            return
        pair = accent_wallpaper_pair(self._saved_accent)
        self.wallpaper_row.set_visible(pair is not None)
        self._wallpaper_group.set_visible(pair is not None)
        if pair is None:
            return
        light_path, dark_path = pair
        if has_key(self.background, "picture-uri-dark"):
            applied = (same_file(current_wallpaper_path(self.background, False), light_path)
                       and same_file(current_wallpaper_path(self.background, True), dark_path))
        else:
            path = dark_path if desktop_is_dark() else light_path
            applied = same_file(current_wallpaper_path(self.background, False), path)
        name = accent_by_id(self._saved_accent)[1]
        self.wallpaper_row.set_subtitle(f"{name} · fundalurile de zi și de seară")
        self.wallpaper_button.set_label("Aplicate" if applied else "Aplică fundalurile")
        self.wallpaper_button.set_sensitive(not applied)

    def _apply_matching_wallpaper(self, _button):
        pair = accent_wallpaper_pair(self._saved_accent)
        if (pair is None or not set_wallpaper_pair(self.background, *pair)) and self.toasts is not None:
            self.toasts.add_toast(Adw.Toast(title="Nu am putut schimba fundalul."))
        self._refresh_wallpaper_action()


# --- "Previzualizare": what the accent and the look change outside this window ---------------------------------
_PREVIEWS = []  # live AccentPreview widgets (removed on destroy)
_PREVIEW_PROVIDER = None
_PREVIEW_STATE = {"accent": None, "dark": None}
PREVIEW_DOCK_ICONS = ("os.ciorba.Store", "org.gnome.Nautilus", "kitty", "os.ciorba.Gusturi")


def _preview_css(accent_id, dark):
    dock = dock_preview_colours(accent_id, dark)
    term = kitty_preview_colours(accent_id, dark)
    return (f".ciorba-preview-dock {{ background-color: {dock['background']}; border-radius: 8px; padding: 6px 10px; }}\n"
            f".ciorba-preview-dot {{ background-color: {dock['dot']}; border-radius: 2px; min-width: 8px; min-height: 3px; }}\n"
            f".ciorba-preview-term {{ background-color: {term['background']}; color: {term['foreground']}; border-radius: 6px;"
            f" padding: 10px 12px; font-family: monospace; }}\n")


def refresh_previews(accent_id=None, dark=None):
    """Recolour every preview: `accent_id` (default: the saved one) on the look `dark` (default: the current)."""
    global _PREVIEW_PROVIDER
    accent_id = accent_id or _PREVIEW_STATE["accent"] or read_accent()
    if dark is None:
        dark = desktop_is_dark()
    _PREVIEW_STATE.update(accent=accent_id, dark=dark)
    display = Gdk.Display.get_default()
    if display is None:
        return
    if _PREVIEW_PROVIDER is None:
        _PREVIEW_PROVIDER = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(display, _PREVIEW_PROVIDER, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        # the look changed elsewhere (the other app, the automatic day/night mode, Settings): follow it
        iface = interface_settings()
        if has_key(iface, "color-scheme"):
            iface.connect("changed::color-scheme", lambda *_: refresh_previews(dark=current_scheme_is_dark(iface)))
            _PREVIEW_STATE["settings"] = iface  # keep the object (and its signal) alive
    css = _preview_css(accent_id, dark)
    if hasattr(_PREVIEW_PROVIDER, "load_from_string"):
        _PREVIEW_PROVIDER.load_from_string(css)
    else:
        _PREVIEW_PROVIDER.load_from_data(css.encode())
    for p in list(_PREVIEWS):
        p.update(accent_id, dark)


class AccentPreview(Gtk.FlowBox):
    """A small live sample: app controls (in this window's accent), the dock (not on Polonic, which has none)
    and Oala as they will look. Purely visual; the controls do nothing."""

    def __init__(self):
        super().__init__(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, column_spacing=12, row_spacing=12,
                         min_children_per_line=1, max_children_per_line=3, valign=Gtk.Align.START)
        self.add_css_class("ciorba-preview")
        # apps: the window already wears the chosen accent, so stock widgets show it
        apps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        buttons = Gtk.Box(spacing=8)
        buttons.append(Gtk.Button(label="Instalează", css_classes=["suggested-action"], can_focus=False))
        buttons.append(Gtk.Button(label="Anulează", can_focus=False))
        apps.append(buttons)
        toggles = Gtk.Box(spacing=12)
        self.switch = Gtk.Switch(active=True, valign=Gtk.Align.CENTER, can_focus=False)
        toggles.append(self.switch)
        toggles.append(Gtk.CheckButton(label="Cu smântână", active=True, can_focus=False))
        apps.append(toggles)
        bar = Gtk.ProgressBar(fraction=0.62, valign=Gtk.Align.CENTER)
        apps.append(bar)
        self.append(self._card("Aplicațiile", apps))
        # the dock strip
        dock = Gtk.Box(spacing=8, halign=Gtk.Align.START, css_classes=["ciorba-preview-dock"])
        for i, icon in enumerate(PREVIEW_DOCK_ICONS):
            cell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            img = Gtk.Image.new_from_gicon(Gio.ThemedIcon.new_from_names([icon, "application-x-executable"]))
            img.set_pixel_size(30)
            cell.append(img)
            dot = Gtk.Box(halign=Gtk.Align.CENTER, css_classes=["ciorba-preview-dot"])
            dot.set_opacity(1.0 if i in (0, 2) else 0.0)  # two "running" apps
            cell.append(dot)
            dock.append(cell)
        if not on_polonic():
            self.append(self._card("Dock-ul", dock))
        # Oala
        term = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, css_classes=["ciorba-preview-term"])
        self.term_lines = [Gtk.Label(xalign=0, use_markup=True, selectable=False) for _ in range(2)]
        for lab in self.term_lines:
            term.append(lab)
        self.append(self._card("Oala (terminalul)", term))
        _PREVIEWS.append(self)
        self.connect("destroy", lambda *_: _PREVIEWS.remove(self) if self in _PREVIEWS else None)
        refresh_previews(_PREVIEW_STATE["accent"], None)

    @staticmethod
    def _card(title, child):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=4, margin_bottom=4)
        box.append(Gtk.Label(label=title, xalign=0, css_classes=["caption-heading"]))
        box.append(child)
        return box

    def update(self, accent_id, dark):
        c = kitty_preview_colours(accent_id, dark)
        esc = GLib.markup_escape_text
        self.term_lines[0].set_markup(f'<span foreground="{c["green"]}">{esc("bucătar@ciorba")}</span>:'
                                      f'<span foreground="{c["blue"]}">~</span>$ ciorbafetch')
        self.term_lines[1].set_markup(f'Ciorba e <span background="{c["selection_background"]}" '
                                      f'foreground="{c["selection_foreground"]}">perfectă</span> '
                                      f'<span background="{c["cursor"]}" foreground="{c["cursor_text_color"]}"> </span>')


def preview_group(description=None):
    """Adw.PreferencesGroup "Previzualizare" holding an AccentPreview."""
    where = "în aplicații și în Oala" if on_polonic() else "în aplicații, în dock și în Oala"
    group = Adw.PreferencesGroup(title="Previzualizare", description=description or f"Așa arată condimentul {where}.")
    group.preview = AccentPreview()
    group.add(group.preview)
    return group


class WallpaperPicker(Gtk.FlowBox):
    """The shipped wallpapers as thumbnails; a click sets the light and the dark picture to that file."""

    def __init__(self, settings, preview_dir=None, toasts=None):
        items = wallpapers()
        super().__init__(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=14, row_spacing=14,
                         min_children_per_line=1, max_children_per_line=min(max(len(items), 1), 4), valign=Gtk.Align.START)
        self.settings = settings
        self.interface = interface_settings()
        self.toasts = toasts
        self._guard = False
        self.buttons = {}
        preview_dir = preview_dir or PREVIEW_DIR
        group = None
        shipped_dir = os.path.realpath(wallpaper_dir())
        for title, path, name in items:
            thumb = os.path.join(preview_dir, name) if name else ""
            use_thumb = bool(thumb and os.path.isfile(thumb) and os.path.realpath(os.path.dirname(path)) == shipped_dir)
            btn = _picture_card(_preview_picture(thumb if use_thumb else path, 110), title, None)
            if group is not None:
                btn.set_group(group)
            group = group or btn
            self.buttons[path] = btn
            self.append(btn)
            btn.connect("toggled", self._toggled, path)
        self.refresh()
        for key in ("picture-uri", "picture-uri-dark"):
            if has_key(settings, key):
                settings.connect(f"changed::{key}", lambda *_: self.refresh())
        if has_key(self.interface, "color-scheme"):
            self.interface.connect("changed::color-scheme", lambda *_: self.refresh())

    def refresh(self):
        """Check the card of the picture that is on the desktop now (none when it is a picture of the user's own)."""
        shown = current_wallpaper_path(self.settings, current_scheme_is_dark(self.interface))
        self._guard = True
        try:
            for path, btn in self.buttons.items():
                btn.set_active(same_file(shown, path))
        finally:
            self._guard = False

    def _toggled(self, btn, path):
        if self._guard or not btn.get_active():
            return
        if not set_wallpaper(self.settings, path):
            self.refresh()
            if self.toasts is not None:
                self.toasts.add_toast(Adw.Toast(title="Nu am putut schimba fundalul."))


MORE_ROWS = [
    ("soup-events-enabled", "Întâmplări din oală", "Avertizări despre disc plin și baterie slabă"),
    ("lunch-break-enabled", "Pauza obligatorie de ciorbă",
     "Guvernul Ciorbei · zilnic, 13:30–14:30. Primești o notificare, iar celelalte pauze așteaptă."),
    ("break-reminder-enabled", "Pauza de ciorbă", "O pauză la fiecare ~{minutes} de lucru"),
    ("auto-theme-enabled", "Zi și noapte", "Tema se schimbă singură seara și dimineața"),
]


def more_switches_group(bors, title=None, description=None):
    """"Mai multă ciorbă": Adw.PreferencesGroup of switches bound to the extension's keys, or None when the
    extension (or all of these keys) is missing. The Gio.Settings object lives as long as the group."""
    if bors is None:
        return None
    schema = bors.props.settings_schema
    kwargs = {}
    if title:
        kwargs["title"] = title
    if description:
        kwargs["description"] = description
    group = Adw.PreferencesGroup(**kwargs)
    added = 0
    for key, row_title, sub in MORE_ROWS:
        if not schema.has_key(key):
            continue
        if "{minutes}" in sub:
            n = bors.get_uint("break-minutes") if schema.has_key("break-minutes") else 50
            sub = sub.format(minutes=minutes_ro(n))
        row = Adw.SwitchRow(title=row_title, subtitle=sub)
        bors.bind(key, row, "active", Gio.SettingsBindFlags.DEFAULT)
        group.add(row)
        added += 1
    if not added:
        return None
    group._bors = bors  # keep the settings object alive for the bindings
    return group


# --- desktop layouts (3 modes only, matching layout-logic.js) and Mod ușor -------------------------------
LAYOUT_PRESETS = (
    ("clasic", "Bors Clasic", "Dock flotant jos, bară de sus completă",
     {"dock-position": "BOTTOM", "extend-height": False, "dock-fixed": True, "intellihide": False, "dash-max-icon-size": 48, "show-apps-at-top": False}),
    ("traditional", "Masă tradițională", "Bară jos pe toată lățimea ecranului",
     {"dock-position": "BOTTOM", "extend-height": True, "dock-fixed": True, "intellihide": False, "dash-max-icon-size": 40, "show-apps-at-top": True}),
    ("compact", "Compact", "Dock subțire în stânga, ideal pentru laptopuri mici",
     {"dock-position": "LEFT", "extend-height": True, "dock-fixed": True, "intellihide": False, "dash-max-icon-size": 36, "show-apps-at-top": False}),
)

LITE_MODE_BORS_KEYS = (
    "app-grid-animations",
    "screensaver-enabled",
    "boiling-animation",
    "widget-clock",
    "widget-weather",
    "widget-recipe",
    "widget-radio",
)


def apply_layout_preset(layout_id, dock_settings=None, bors=None):
    """Apply one of the 3 LAYOUT_PRESETS to dash-to-dock settings and bors['desktop-layout'] when available."""
    preset = next((item for item in LAYOUT_PRESETS if item[0] == layout_id), None)
    if preset is None:
        return False
    wrote = False
    for key, value in preset[3].items():
        if not has_key(dock_settings, key):
            continue
        if isinstance(value, bool):
            dock_settings.set_boolean(key, value)
        elif isinstance(value, int):
            dock_settings.set_int(key, value)
        elif isinstance(value, str):
            dock_settings.set_string(key, value)
        wrote = True
    if has_key(bors, "desktop-layout"):
        bors.set_string("desktop-layout", layout_id)
        wrote = True
    return wrote


def enable_lite_mode(interface_s, bors):
    """Snapshot animations/screensaver/widgets into bors['lite-mode-backup'], turn them off, and enable lite mode."""
    snapshot = {"interface": {}, "bors": {}}
    if has_key(interface_s, "enable-animations"):
        snapshot["interface"]["enable-animations"] = interface_s.get_boolean("enable-animations")
    for key in LITE_MODE_BORS_KEYS:
        if has_key(bors, key):
            snapshot["bors"][key] = bors.get_boolean(key)

    already_enabled = has_key(bors, "lite-mode-enabled") and bors.get_boolean("lite-mode-enabled")
    has_backup = has_key(bors, "lite-mode-backup") and bool((bors.get_string("lite-mode-backup") or "").strip())
    if has_key(bors, "lite-mode-backup") and not (already_enabled and has_backup):
        bors.set_string("lite-mode-backup", json.dumps(snapshot))

    if has_key(interface_s, "enable-animations"):
        interface_s.set_boolean("enable-animations", False)
    for key in LITE_MODE_BORS_KEYS:
        if has_key(bors, key):
            bors.set_boolean(key, False)
    if has_key(bors, "lite-mode-enabled"):
        bors.set_boolean("lite-mode-enabled", True)


def disable_lite_mode(interface_s, bors):
    """Restore animations/screensaver/widgets from bors['lite-mode-backup'] safely and disable lite mode."""
    raw = bors.get_string("lite-mode-backup") if has_key(bors, "lite-mode-backup") else ""
    restored = None
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            parsed = None
        if isinstance(parsed, dict):
            iface_data = parsed.get("interface") if isinstance(parsed.get("interface"), dict) else {}
            bors_data = parsed.get("bors") if isinstance(parsed.get("bors"), dict) else {}
            if iface_data or bors_data:
                restored = (iface_data, bors_data)

    if restored is not None:
        iface_data, bors_data = restored
        for key, value in iface_data.items():
            if isinstance(value, bool) and has_key(interface_s, key):
                interface_s.set_boolean(key, value)
        for key, value in bors_data.items():
            if isinstance(value, bool) and has_key(bors, key):
                bors.set_boolean(key, value)
    else:
        if has_key(interface_s, "enable-animations"):
            interface_s.set_boolean("enable-animations", True)
        for key in ("app-grid-animations", "screensaver-enabled"):
            if has_key(bors, key):
                bors.set_boolean(key, True)

    if has_key(bors, "lite-mode-backup"):
        bors.set_string("lite-mode-backup", "")
    if has_key(bors, "lite-mode-enabled"):
        bors.set_boolean("lite-mode-enabled", False)


def layout_chooser_group(bors=None, dock=None, title="Aranjarea mesei", description=None):
    """Adw.PreferencesGroup with 3 selectable rows for Bors Clasic, Masă tradițională, and Compact."""
    dock_s = dock if dock is not None else schema_settings("org.gnome.shell.extensions.dash-to-dock")
    group = Adw.PreferencesGroup(
        title=title,
        description=description or "Alege cum sunt așezate dock-ul și bara de sus.",
    )
    buttons = {}
    rows = {}
    guard = [False]
    first = None

    def infer_current():
        if has_key(bors, "desktop-layout"):
            cur = bors.get_string("desktop-layout")
            if cur in buttons:
                return cur
        if dock_s is not None:
            for lid, _label, _sub, vals in LAYOUT_PRESETS:
                checks = []
                for k in ("dock-position", "extend-height", "dash-max-icon-size", "show-apps-at-top"):
                    if not has_key(dock_s, k):
                        continue
                    v = vals[k]
                    if isinstance(v, bool):
                        checks.append(dock_s.get_boolean(k) == v)
                    elif isinstance(v, int):
                        checks.append(dock_s.get_int(k) == v)
                    elif isinstance(v, str):
                        checks.append(dock_s.get_string(k) == v)
                if checks and all(checks):
                    return lid
        return None

    def sync(*_):
        guard[0] = True
        try:
            cur = infer_current()
            for lid, btn in buttons.items():
                btn.set_active(lid == cur)
        finally:
            guard[0] = False

    def on_toggled(btn, lid):
        if guard[0] or not btn.get_active():
            return
        guard[0] = True
        try:
            apply_layout_preset(lid, dock_s, bors)
        finally:
            guard[0] = False

    for lid, label, sub, _vals in LAYOUT_PRESETS:
        btn = Gtk.CheckButton(valign=Gtk.Align.CENTER)
        if first is None:
            first = btn
        else:
            btn.set_group(first)
        btn.connect("toggled", on_toggled, lid)
        row = Adw.ActionRow(title=label, subtitle=sub, activatable_widget=btn)
        row.add_prefix(btn)
        group.add(row)
        buttons[lid] = btn
        rows[lid] = row

    sync()
    if has_key(bors, "desktop-layout"):
        bors.connect("changed::desktop-layout", sync)
    if dock_s is not None:
        for k in ("dock-position", "extend-height", "dash-max-icon-size", "show-apps-at-top"):
            if has_key(dock_s, k):
                dock_s.connect(f"changed::{k}", sync)

    group.buttons = buttons
    group.rows = rows
    group._keep = [s for s in (bors, dock_s) if s is not None]
    return group
