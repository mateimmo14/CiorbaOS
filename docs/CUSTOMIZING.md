# Customizing CiorbaOS

This guide documents CiorbaOS user customization directories, the GNOME Shell extension modules, custom **Radio Ciorba** streams, and portable **Pachet la pachet** (`.ciorba`) profiles.

> All user-facing desktop strings in CiorbaOS are Romanian; repository docs, schemas, and file formats documented here are in English.

---

## 1. User Hook Directories

User-level customization assets live under `$XDG_DATA_HOME/ciorba/` (defaulting to `~/.local/share/ciorba/`):

| Directory | Purpose | Accepted files | System counterpart |
|---|---|---|---|
| `~/.local/share/ciorba/wallpapers/` | Custom desktop wallpapers | `.jpg`, `.jpeg`, `.png`, `.webp` | `/usr/share/backgrounds/ciorba/` |
| `~/.local/share/ciorba/recipes/` | Custom daily soup recipes | `.json` | Built-in list in `/usr/bin/ciorba-zilei` |
| `~/.local/share/ciorba/screensavers/` | Custom silent looping screensaver videos | `.mp4` (H.264/H.265, no audio needed) | `/usr/share/ciorba-screensavers/` |

### Wallpapers (`~/.local/share/ciorba/wallpapers/`)

Drop landscape images (`.jpg`, `.png`, `.webp`) into `~/.local/share/ciorba/wallpapers/` or select any local image directly from **Gusturi → Fundal**.

- Separate day/night wallpapers are stored in GSettings under `org.gnome.desktop.background` (`picture-uri` and `picture-uri-dark`).
- Built-in accent-matched wallpapers live in `/usr/share/backgrounds/ciorba/` (with thumbnails in `/usr/share/backgrounds/ciorba/previews/`).

### Recipes (`~/.local/share/ciorba/recipes/`)

Each file in `~/.local/share/ciorba/recipes/*.json` defines one soup recipe using UTF-8 JSON.

**JSON Schema:**

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["title", "ingredients", "preparation"],
  "additionalProperties": false,
  "properties": {
    "title": {
      "type": "string",
      "minLength": 1,
      "description": "Display name of the soup recipe."
    },
    "servings": {
      "type": "integer",
      "minimum": 1,
      "default": 4,
      "description": "Number of portions."
    },
    "ingredients": {
      "type": "array",
      "minItems": 1,
      "items": { "type": "string", "minLength": 1 },
      "description": "Ingredient list."
    },
    "preparation": {
      "type": "string",
      "minLength": 1,
      "description": "Step-by-step cooking instructions."
    }
  }
}
```

**Example (`~/.local/share/ciorba/recipes/ciorba-de-perisoare.json`):**

```json
{
  "title": "Ciorbă de perișoare",
  "servings": 4,
  "ingredients": [
    "400 g minced pork/beef mix",
    "2 tbsp rice",
    "1 carrot, 1 onion, 1 parsnip, 1 bell pepper",
    "300 ml borș (fermented wheat bran broth)",
    "Fresh lovage (leuștean) and salt"
  ],
  "preparation": "Simmer the diced vegetables in 1.5 L of salted water for 15 minutes. Drop in the meatballs formed with rice and egg white, cook gently for 20 minutes, pour in boiled borș, simmer 5 more minutes, and finish with chopped lovage."
}
```

### Screensavers (`~/.local/share/ciorba/screensavers/`)

Place silent looping `.mp4` clips (1080p recommended) in `~/.local/share/ciorba/screensavers/`.

- Bors launches `mpv` with `--no-config --no-audio --no-osc --no-osd-bar --no-input-default-bindings --no-stop-screensaver --no-border --ontop --panscan=1.0 --fullscreen --loop-file=inf`.
- Built-in landscapes (`maramures.mp4`, `carpati.mp4`) are installed by the `ciorba-screensavers` package into `/usr/share/ciorba-screensavers/` and selected in **Gusturi → Animații → Peisaj** (`org.gnome.shell.extensions.bors` key `screensaver-video`).

---

## 2. GNOME Shell Extensions (`GPL-2.0-or-later`)

Both CiorbaOS GNOME Shell extensions are licensed under **`GPL-2.0-or-later`** (see the `LICENSE` file inside each extension directory). They target GNOME Shell `46`.

### `bors-shell@ciorba.os`

Installed at `/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/` (GSettings schema: `org.gnome.shell.extensions.bors`).

| File / Module | Role |
|---|---|
| `metadata.json` | Extension manifest (`shell-version: ["46"]`, `session-modes: ["user", "ubuntu"]`, `settings-schema: org.gnome.shell.extensions.bors`). |
| `LICENSE` | GNU General Public License v2.0 or later (`GPL-2.0-or-later`). |
| `schemas/org.gnome.shell.extensions.bors.gschema.xml` | GSettings schema for look, accent, layout, screensaver, weather, widgets, timer, caffeine, clipboard, and `Mod ușor`. |
| `extension.js` | Main entrypoint: top-bar **Bors** menu, CPU soup temperature gauge, soup events, break reminder, *La foc mic* timer, workspace presets, daily update check, and sub-controller lifecycle. |
| `tarhon-desktop.js` | Open-Meteo weather top-bar indicator, optional desktop widgets (clock, weather, *Ciorba zilei*, *Radio Ciorba*), and `Super+K` search binding (`bors-search`). |
| `screensaver.js` | Idle/manual screensaver overlay with live clock backdrop, multi-monitor cover actors, and `mpv` process management. |
| `video-logic.js` | Pure helpers for video paths, `mpv` arguments, backdrop CSS, and idle/manual trigger rules. |
| `shell-look.js` | Runtime accent stylesheet loader (`$XDG_RUNTIME_DIR/ciorba/`) and `St` animation speed factor (`animation-speed`). |
| `shell-look-logic.js` | Pure color math, runtime accent CSS generation, toggle/checkbox SVG helpers, and app-grid reveal timings. |
| `look-logic.js` | Pure look-consistency logic syncing `gtk-theme`/`icon-theme` with `color-scheme`, guarding against Yaru overwrites, and theming the Ubuntu Dock. |
| `theme-logic.js` | Pure automatic day/night (`Ciorba` / `Ciorba-dark`) and four-stage schedule math. |
| `layout-logic.js` | Pure layout presets (`clasic`, `traditional`, `compact`) and *Mod ușor* (`lite-mode-enabled`) helpers. |
| `gauge-logic.js` | Pure CPU load/temperature thresholds and Romanian soup status lines (*Ciorbă arsă*, etc.). |
| `soup-logic.js` | Pure threshold/hysteresis rules for disk, battery, and memory soup events. |
| `break-logic.js` | Pure idle/work tracking for *Pauza de ciorbă* and lunch-break suppression. |
| `timer-logic.js` | Pure monotonic countdown formatting for the *La foc mic* panel timer. |
| `update-logic.js` | Pure daily update-notification state reading `/var/lib/ciorba/updates-count`. |
| `caffeine.js` / `caffeine-logic.js` | *Foc continuu* session-inhibit controller (`org.gnome.SessionManager`) and pure duration/expiry math. |
| `focus-mode.js` | Do Not Disturb (`org.gnome.desktop.notifications`) focus-mode controller with optional timer start. |
| `clipboard.js` / `clipboard-logic.js` | Top-bar clipboard history manager and pure sensitive-app/item filter (`MAX_ITEMS = 25`). |
| `app-volume.js` | Per-application audio stream sliders in Quick Settings. |
| `power-profile.js` | `net.hadess.PowerProfiles` integration. |
| `tiling-logic.js` | Pure window-tiling preset definitions (`left-half`, `right-half`, `top-half`, `bottom-half`, etc.). |
| `workspace-presets.js` | *Mese de lucru* preset app sets (**Programare**, **Birou**, **Lectură**). |
| `ciorba-shell.css`, `stylesheet*.css` | Shell stylesheets for Bors dark/light theming and Tarhon desktop widgets. |

### `tarhon-lock@ciorba.os`

Installed at `/usr/share/gnome-shell/extensions/tarhon-lock@ciorba.os/` (runs in `user`, `ubuntu`, and `unlock-dialog` session modes).

| File / Module | Role |
|---|---|
| `metadata.json` | Extension manifest (`shell-version: ["46"]`, `session-modes: ["user", "ubuntu", "unlock-dialog"]`). |
| `LICENSE` | GNU General Public License v2.0 or later (`GPL-2.0-or-later`). |
| `extension.js` | Applies Tarhon lock-screen styling and displays live status text read from `$XDG_RUNTIME_DIR/ciorba/lock-status.json` (such as the active Radio Ciorba station). |
| `stylesheet.css` | Lock-screen clock and status banner styles. |

---

## 3. Custom Radio Ciorba Streams

**Radio Ciorba** (`os.ciorba.Radio`, `/usr/bin/ciorba-radio`) reads user stations and favorites from `$XDG_CONFIG_HOME/ciorba/radio.json` (default: `~/.config/ciorba/radio.json`).

- You can add stations inside the app with the **`+`** button in the header bar, or edit `~/.config/ciorba/radio.json` directly.
- Valid stream URLs must use `http://` or `https://` with a non-empty hostname, an optional port (`1–65535`), and no whitespace or control characters.
- Built-in categories are `"Manele"`, `"Populară"`, `"Rock românesc"`, `"Lo-fi de gătit"`, and `"Știri & Chill"`. Custom categories are preserved; an empty category defaults to `"Manele"`.

**Example (`~/.config/ciorba/radio.json`):**

```json
{
  "favorites": [
    "https://ice1.somafm.com/groovesalad-128-aac",
    "https://stream.example.ro:8443/live.aac"
  ],
  "custom": [
    {
      "name": "Radio Bucătărie FM",
      "url": "https://stream.example.ro:8443/live.aac",
      "category": "Lo-fi de gătit"
    }
  ]
}
```

---

## 4. Exporting and Importing `.ciorba` Profiles (Pachet la pachet)

**Pachet la pachet** saves and restores your CiorbaOS setup in a single portable JSON file with the `.ciorba` extension (maximum size 5 MiB).

### In the GUI

Open **Gusturi → Obiceiuri → Pachet la pachet (Export / Import setări)**:

- **Exportă setările (`.ciorba`)** — writes your current configuration (default filename `profil-ciorba.ciorba`).
- **Importă setările (`.ciorba`)** — validates and applies a `.ciorba` file immediately.

### File Structure

A `.ciorba` file is validated by `/usr/lib/ciorba/ciorba_profile.py` (`format: "ciorba-profile"`, `version: 1`):

```json
{
  "format": "ciorba-profile",
  "version": 1,
  "exported_at": "2026-12-20T12:00:00Z",
  "look": {
    "color-scheme": "prefer-dark",
    "gtk-theme": "Ciorba-dark",
    "icon-theme": "Ciorba"
  },
  "accent": "tomato",
  "layout": "clasic",
  "dock": {
    "dock-position": "BOTTOM",
    "dash-max-icon-size": 48,
    "dock-fixed": true,
    "intellihide": false
  },
  "bors": {
    "weather-city": "bucuresti",
    "screensaver-enabled": true,
    "screensaver-video": "maramures"
  },
  "wallpaper": {
    "picture-uri": "file:///usr/share/backgrounds/ciorba/smantana.jpg",
    "picture-uri-dark": "file:///usr/share/backgrounds/ciorba/ciorba-de-seara.jpg"
  },
  "apps": {
    "flatpak": [],
    "apt": []
  }
}
```

- `accent` accepts `"tomato"`, `"parsley"`, `"lemon"`, `"beet"`, or any `#rrggbb` hex string.
- `layout` accepts `"clasic"`, `"traditional"`, or `"compact"`.
- `wallpaper` URIs must be empty, absolute file paths, or `file://` URIs without `..` path traversal.
- `apps.flatpak` and `apps.apt` record installed app IDs/package names for reference and portability.
