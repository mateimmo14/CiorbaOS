#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Unit and smoke tests for CiorbaOS converter, search provider, and Pipeta metadata."""
import configparser
from decimal import Decimal
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LIB_DIR = ROOT / "overlay/usr/lib/ciorba"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

import ciorba_convert as conv  # noqa: E402


def assert_shape(items):
    assert isinstance(items, list) and len(items) >= 1
    for item in items:
        assert set(item.keys()) == {"id", "title", "subtitle", "value"}
        for key in ("id", "title", "subtitle", "value"):
            assert isinstance(item[key], str) and item[key]
        # Romanian comma-below check (never cedilla)
        for ch in ("\u015f", "\u015e", "\u0163", "\u0162"):
            assert ch not in item["title"] and ch not in item["subtitle"]
    return items


def test_currency():
    res = assert_shape(conv.convert_query("1 eur in ron"))
    assert res[0]["value"] == "5,35 RON"
    assert "curs orientativ offline" in res[0]["subtitle"]

    res = assert_shape(conv.convert_query("3,5 eur în ron"))
    assert res[0]["value"] == "18,72 RON"
    assert "curs orientativ offline" in res[0]["subtitle"]

    res = assert_shape(conv.convert_query("10 USD TO RON"))
    assert res[0]["value"] == "49,99 RON"
    assert "curs orientativ offline" in res[0]["subtitle"]

    res = assert_shape(conv.convert_query("53,492 RON -> EUR"))
    assert res[0]["value"] == "10,00 EUR"
    assert "curs orientativ offline" in res[0]["subtitle"]

    res = assert_shape(conv.convert_query("100 eur in usd"))
    assert res[0]["value"] == "107,01 USD"
    assert "curs orientativ offline" in res[0]["subtitle"]


def test_currency_thousands():
    for query, value in (("1.000 eur", "5349,20 RON"), ("1.234,56 eur in ron", "6603,91 RON"),
                         ("1.000.000 eur", "5349200,00 RON"), ("0.500 eur", "2,67 RON"),
                         ("1.5 eur", "8,02 RON"), ("1000 eur", "5349,20 RON")):
        assert assert_shape(conv.convert_query(query))[0]["value"] == value, query


def test_temperature():
    assert assert_shape(conv.convert_query("0 c in f"))[0]["value"] == "32 °F"
    assert assert_shape(conv.convert_query("100 °C -> °F"))[0]["value"] == "212 °F"
    assert assert_shape(conv.convert_query("32 f în c"))[0]["value"] == "0 °C"
    assert assert_shape(conv.convert_query("-40 C to F"))[0]["value"] == "-40 °F"
    assert assert_shape(conv.convert_query("0 °c in k"))[0]["value"] == "273,15 K"
    assert assert_shape(conv.convert_query("298,15 k -> c"))[0]["value"] == "25 °C"


def test_kitchen_measures():
    res = assert_shape(conv.convert_query("2 linguri in ml"))
    assert res[0]["value"] == "30 ml"
    assert "echivalent apă" not in res[0]["subtitle"]

    res = assert_shape(conv.convert_query("1 lingură -> g"))
    assert res[0]["value"] == "15 g"
    assert "echivalent apă" in res[0]["subtitle"].lower()

    res = assert_shape(conv.convert_query("3 tsp to ml"))
    assert res[0]["value"] == "15 ml"

    res = assert_shape(conv.convert_query("2 lingurite in g"))
    assert res[0]["value"] == "10 g"
    assert "echivalent apă" in res[0]["subtitle"].lower()

    res = assert_shape(conv.convert_query("1 cana în ml"))
    assert res[0]["value"] == "250 ml"

    res = assert_shape(conv.convert_query("2 cani in g"))
    assert res[0]["value"] == "500 g"
    assert "echivalent apă" in res[0]["subtitle"].lower()

    res = assert_shape(conv.convert_query("250 ml in cup"))
    assert res[0]["value"] == "1 cană"

    res = assert_shape(conv.convert_query("1 tbsp in tsp"))
    assert res[0]["value"] == "3 lingurițe"

    res = assert_shape(conv.convert_query("100 g in ml"))
    assert res[0]["value"] == "100 ml"
    assert "echivalent apă" in res[0]["subtitle"].lower()


def test_length():
    assert assert_shape(conv.convert_query("10 in in cm"))[0]["value"] == "25,4 cm"
    assert assert_shape(conv.convert_query("2,54 cm -> inch"))[0]["value"] == "1 inch"
    assert assert_shape(conv.convert_query("2500 mm în m"))[0]["value"] == "2,5 m"
    assert assert_shape(conv.convert_query("10 ft to m"))[0]["value"] == "3,048 m"
    assert assert_shape(conv.convert_query("1 mi in km"))[0]["value"] == "1,6093 km"
    assert assert_shape(conv.convert_query("5 km -> m"))[0]["value"] == "5000 m"


def test_mass():
    assert assert_shape(conv.convert_query("1000 mg in g"))[0]["value"] == "1 g"
    assert assert_shape(conv.convert_query("2,5 kg în g"))[0]["value"] == "2500 g"
    assert assert_shape(conv.convert_query("1 lb to g"))[0]["value"] == "453,5924 g"
    assert assert_shape(conv.convert_query("10 oz -> g"))[0]["value"] == "283,4952 g"
    assert assert_shape(conv.convert_query("1000 g in kg"))[0]["value"] == "1 kg"


def test_colors():
    res = assert_shape(conv.convert_query("#E2552B"))
    assert len(res) == 2
    assert res[0]["value"] == "rgb(226, 85, 43)"
    assert res[1]["value"] == "hsl(14, 76%, 53%)"

    res_lower = assert_shape(conv.convert_query("#000000"))
    assert res_lower[0]["value"] == "rgb(0, 0, 0)"
    assert res_lower[1]["value"] == "hsl(0, 0%, 0%)"

    res_rgb = assert_shape(conv.convert_query("rgb(226,85,43)"))
    assert res_rgb[0]["value"] == "#E2552B"
    assert res_rgb[1]["value"] == "hsl(14, 76%, 53%)"

    res_rgb_spaces = assert_shape(conv.convert_query("RGB( 255 , 255 , 255 )"))
    assert res_rgb_spaces[0]["value"] == "#FFFFFF"


def test_non_matching():
    for bad in (
        None,
        "",
        "   ",
        "salut",
        "ciorbă de burtă",
        "123",
        "5 m",
        "5",
        "eur",
        "$20 eur",
        "100 eur in",
        "10 eur in xyz",
        "1000000000000000000000000000000 eur",
        "10 abc in xyz",
        "10 eur in kg",
        "10 m in kg",
        "rgb(300, 0, 0)",
        "#12345",
        "#GGGGGG",
        "3,5,2 eur in ron",
    ):
        assert conv.convert_query(bad) == [], f"Expected empty for {bad!r}"


def test_currency_forms():
    rates = {"date": "2026-01-05", "rates": {
        "EUR": Decimal("5"), "USD": Decimal("4"), "GBP": Decimal("6"), "CHF": Decimal("5.5"),
        "HUF": Decimal("0.0125"), "PLN": Decimal("1.2"), "IDR": Decimal("0.000271"),
    }}
    for query, value in (
        ("50 eur", "250,00 RON"),
        ("50eur", "250,00 RON"),
        ("50 lei", "10,00 EUR"),
        ("50 RON", "10,00 EUR"),
        ("50 €", "250,00 RON"),
        ("50€", "250,00 RON"),
        ("$20", "80,00 RON"),
        ("£5", "30,00 RON"),
        ("$20 in eur", "16,00 EUR"),
        ("2 lire", "12,00 RON"),
        ("1 liră", "6,00 RON"),
        ("2 franci", "11,00 RON"),
        ("1000 forinți", "12,50 RON"),
        ("10 zloți", "12,00 RON"),
        ("12 lei->gbp", "2,00 GBP"),
        ("8 usd în euro", "6,40 EUR"),
        ("1 idr", "0,000271 RON"),
    ):
        res = assert_shape(conv.convert_query(query, rates=rates))
        assert res[0]["value"] == value, (query, res[0]["value"])
        assert "curs BNR din 05.01.2026" in res[0]["subtitle"]
        assert conv.is_currency_query(query)

    offline = assert_shape(conv.convert_query("100 eur"))[0]
    assert offline["value"] == "534,92 RON"
    assert "curs orientativ offline din 22.12.2026" in offline["subtitle"]
    assert conv.convert_query("$20")[0]["value"] == "99,98 RON"
    # No made-up offline values for other currencies, but they still count as currency queries.
    assert conv.convert_query("5 gbp") == []
    assert conv.is_currency_query("5 gbp")
    assert conv.convert_query("5 nok", rates=rates) == []
    for other in ("5 m", "10 in in cm", "2 linguri in ml", "#E2552B", "salut", None):
        assert not conv.is_currency_query(other), other


def test_provider_and_metadata():
    ini_path = ROOT / "overlay/usr/share/gnome-shell/search-providers/os.ciorba.Converter.ini"
    srv_path = ROOT / "overlay/usr/share/dbus-1/services/os.ciorba.Converter.service"
    desk_path = ROOT / "overlay/usr/share/applications/os.ciorba.Pipeta.desktop"
    prov_path = ROOT / "overlay/usr/lib/ciorba/ciorba-converter-provider"
    app_path = ROOT / "overlay/usr/bin/ciorba-pipeta"

    for p in (ini_path, srv_path, desk_path, prov_path, app_path):
        assert p.is_file(), f"Missing {p}"
    assert os.access(prov_path, os.X_OK)
    assert os.access(app_path, os.X_OK)

    ini_cp = configparser.ConfigParser()
    ini_cp.optionxform = str
    ini_cp.read(ini_path, encoding="utf-8")
    assert ini_cp["Shell Search Provider"]["DesktopId"] == "os.ciorba.Pipeta.desktop"
    assert ini_cp["Shell Search Provider"]["BusName"] == "os.ciorba.Converter"
    assert ini_cp["Shell Search Provider"]["ObjectPath"] == "/os/ciorba/Converter"
    assert ini_cp["Shell Search Provider"]["Version"] == "2"

    srv_cp = configparser.ConfigParser()
    srv_cp.optionxform = str
    srv_cp.read(srv_path, encoding="utf-8")
    assert srv_cp["D-BUS Service"]["Name"] == "os.ciorba.Converter"
    assert srv_cp["D-BUS Service"]["Exec"] == "/usr/lib/ciorba/ciorba-converter-provider"

    desk_cp = configparser.ConfigParser()
    desk_cp.optionxform = str
    desk_cp.read(desk_path, encoding="utf-8")
    assert desk_cp["Desktop Entry"]["Exec"] == "ciorba-pipeta"
    assert desk_cp["Desktop Entry"]["StartupWMClass"] == "os.ciorba.Pipeta"

    if importlib.util.find_spec("gi") is None:
        print("SKIP: provider D-Bus checks (no gi on this machine)")
        return

    loader = importlib.machinery.SourceFileLoader("ciorba_converter_provider", str(prov_path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)

    provider = mod.ConverterProvider()
    with patch.object(mod.bnr, "load_cache", return_value=None), \
            patch.object(mod.bnr, "refresh_async") as refresh_mock:
        provider._query(["salut"])
        refresh_mock.assert_not_called()
        ids = provider._query(["3,5", "eur", "in", "ron"])
        refresh_mock.assert_called_once_with()
    assert len(ids) == 1
    metas = provider._metas(ids)
    assert metas[0]["name"].unpack() == "18,72 RON"
    assert "curs orientativ offline" in metas[0]["description"].unpack()
    with patch.object(mod, "copy_to_clipboard", return_value=True) as copy_mock:
        provider._activate(ids[0], ["3,5", "eur", "in", "ron"])
        copy_mock.assert_called_once_with("18,72 RON")


def main():
    test_currency()
    test_currency_thousands()
    test_temperature()
    test_kitchen_measures()
    test_length()
    test_mass()
    test_colors()
    test_non_matching()
    test_currency_forms()
    test_provider_and_metadata()
    print("All convert-test.py checks passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
