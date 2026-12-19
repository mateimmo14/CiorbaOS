#!/usr/bin/python3
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
"""Add missing translations to the system's compiled gettext catalogs (.mo).

Why: Ubuntu's Romanian language pack has no translation for some strings that
Ubuntu itself added (for example the "Ubuntu Desktop" panel of GNOME Settings).
We ship our own translations as JSON in /usr/share/ciorba/translations/<lang>/<domain>.json
({msgid: msgstr}, a message context is written "context\\u0004msgid") and this
tool merges them into the matching .mo file. A plural entry is written with the
key "singular\\u0000plural" and a list of forms as value. The special key ""
(optional) holds the .mo header and is only used when the catalog has to be
created from scratch (give it a Plural-Forms line if plural entries are used).

Rules:
  * an existing non-empty translation is NEVER overwritten;
  * plural entries and the header entry are kept byte for byte;
  * the new file is written atomically, and nothing is written when there is
    nothing to add (cheap and idempotent: safe to run after every dpkg run);
  * language packs are package-owned, so a package upgrade restores the original
    and the next run (rebrand.sh, called from the dpkg post-invoke hook) patches it again.

Testing overrides: CIORBA_TRANSLATIONS_DIR (instead of /usr/share/ciorba/translations)
and CIORBA_LOCALE_ROOT (a directory used instead of /usr/share).
"""
import json
import os
import re
import struct
import sys
import tempfile

MO_MAGIC = 0x950412DE
MO_MAGIC_SWAPPED = 0xDE120495


def share_root():
    return os.environ.get("CIORBA_LOCALE_ROOT") or "/usr/share"


def translations_dir():
    return os.environ.get("CIORBA_TRANSLATIONS_DIR") or os.path.join(share_root(), "ciorba", "translations")


def parse_mo(data):
    """Return {msgid(bytes): msgstr(bytes)} from the raw bytes of a .mo file."""
    if len(data) < 28:
        raise ValueError("file too short for a .mo")
    magic = struct.unpack("<I", data[:4])[0]
    if magic == MO_MAGIC:
        endian = "<"
    elif magic == MO_MAGIC_SWAPPED:
        endian = ">"
    else:
        raise ValueError("not a .mo file (bad magic)")
    _rev, count, orig_off, trans_off = struct.unpack(endian + "4I", data[4:20])
    entries = {}
    for i in range(count):
        olen, ooff = struct.unpack(endian + "2I", data[orig_off + 8 * i: orig_off + 8 * i + 8])
        tlen, toff = struct.unpack(endian + "2I", data[trans_off + 8 * i: trans_off + 8 * i + 8])
        if ooff + olen > len(data) or toff + tlen > len(data):
            raise ValueError("entry %d points outside the file" % i)
        entries[data[ooff:ooff + olen]] = data[toff:toff + tlen]
    return entries


def build_mo(entries):
    """Serialize {msgid(bytes): msgstr(bytes)} as a little-endian .mo without hash table."""
    keys = sorted(entries)  # msgids must be sorted bytewise for the binary search in libintl
    n = len(keys)
    orig_table = 28
    trans_table = orig_table + 8 * n
    pos = trans_table + 8 * n
    orig_blob = b""
    orig_index = []
    for k in keys:
        orig_index.append((len(k), pos + len(orig_blob)))
        orig_blob += k + b"\0"
    pos += len(orig_blob)
    trans_blob = b""
    trans_index = []
    for k in keys:
        v = entries[k]
        trans_index.append((len(v), pos + len(trans_blob)))
        trans_blob += v + b"\0"
    out = struct.pack("<7I", MO_MAGIC, 0, n, orig_table, trans_table, 0, 0)
    for length, off in orig_index:
        out += struct.pack("<2I", length, off)
    for length, off in trans_index:
        out += struct.pack("<2I", length, off)
    return out + orig_blob + trans_blob


def charset_of(entries):
    header = entries.get(b"", b"").decode("ascii", "replace")
    m = re.search(r"charset=([A-Za-z0-9_.:-]+)", header)
    return m.group(1) if m else "UTF-8"


def merge(entries, additions):
    """Add {str: str} to entries; return the number of entries added. Never overwrites."""
    charset = charset_of(entries)
    # a plural entry is stored as "msgid\0msgid_plural": treat its first form as taken
    taken = set()
    for k, v in entries.items():
        if v.replace(b"\0", b""):
            taken.add(k.split(b"\0", 1)[0])
    added = 0
    for msgid, msgstr in additions.items():
        if isinstance(msgstr, list) and msgstr and all(isinstance(f, str) and f for f in msgstr):
            msgstr = "\0".join(msgstr)
        if not isinstance(msgid, str) or not isinstance(msgstr, str) or not msgid or not msgstr:
            continue
        try:
            k = msgid.encode(charset)
            v = msgstr.encode(charset)
        except (UnicodeEncodeError, LookupError):
            continue
        first = k.split(b"\0", 1)[0]
        if first in taken:
            continue
        entries[k] = v
        taken.add(first)
        added += 1
    return added


def find_target(lang, domain):
    root = share_root()
    for sub in ("locale-langpack", "locale"):
        path = os.path.join(root, sub, lang, "LC_MESSAGES", domain + ".mo")
        if os.path.isfile(path):
            return path
    return os.path.join(root, "locale-langpack", lang, "LC_MESSAGES", domain + ".mo")


def write_atomic(path, data, mode=0o644):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".langpatch-", dir=d)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def patch_one(lang, domain, additions):
    path = find_target(lang, domain)
    if os.path.isfile(path):
        with open(path, "rb") as f:
            entries = parse_mo(f.read())
        mode = os.stat(path).st_mode & 0o777
    else:
        # no catalog at all: start with a minimal header
        header = additions.get("")
        if not isinstance(header, str) or not header.strip():
            header = "Content-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n"
        entries = {b"": header.encode("utf-8")}
        mode = 0o644
    if merge(entries, additions) == 0:
        return path, 0
    count = len(entries)
    write_atomic(path, build_mo(entries), mode)
    return path, count


def main():
    base = translations_dir()
    if not os.path.isdir(base):
        return 0
    status = 0
    for lang in sorted(os.listdir(base)):
        ldir = os.path.join(base, lang)
        if not os.path.isdir(ldir):
            continue
        for name in sorted(os.listdir(ldir)):
            if not name.endswith(".json"):
                continue
            domain = name[:-5]
            try:
                with open(os.path.join(ldir, name), encoding="utf-8") as f:
                    additions = json.load(f)
                if not isinstance(additions, dict):
                    raise ValueError("top level must be an object")
                path, count = patch_one(lang, domain, additions)
                if count:
                    print("langpatch: %s: patched %s" % (lang, path))
            except (OSError, ValueError) as e:  # keep going, one bad file must not block the rest
                print("langpatch: %s/%s: %s" % (lang, name, e), file=sys.stderr)
                status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
