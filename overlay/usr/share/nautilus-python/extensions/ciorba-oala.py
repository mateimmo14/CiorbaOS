# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Right-click "Deschide în Oala" in Cămara (Nautilus).

Ubuntu's Nautilus only gets an "Open in Terminal" entry from the GNOME Terminal
extension, which CiorbaOS does not ship (Oala is kitty). This is the small
replacement, built on python3-nautilus (Nautilus 4.0 API).
"""
import subprocess

from gi.repository import GObject, Nautilus


class OalaMenu(GObject.GObject, Nautilus.MenuProvider):
    def _open(self, _item, path):
        subprocess.Popen(["kitty", "--directory", path], start_new_session=True)

    def _item(self, name, path):
        item = Nautilus.MenuItem(
            name=name,
            label="Deschide în Oala",
            tip="Pornește terminalul în acest dosar",
        )
        item.connect("activate", self._open, path)
        return item

    def get_background_items(self, current_folder):
        path = current_folder.get_location().get_path()
        return [self._item("Ciorba::OalaHere", path)] if path else []

    def get_file_items(self, files):
        if len(files) != 1 or not files[0].is_directory():
            return []
        path = files[0].get_location().get_path()
        return [self._item("Ciorba::OalaFolder", path)] if path else []
