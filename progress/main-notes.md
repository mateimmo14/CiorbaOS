# Notes from the main session (review results for later tasks)

**Owner instruction (2026-12-22): get real UI screenshots, then finish the website, then deploy v2.** Order to follow:
1. screenshots tool (branch `ci/ui-shots`, commits with [skip ci]); 2. tasks 14 and 15, push `feature/polonic`, both
editions must build and boot in CI; 3. take final screenshots from those ISOs and put them on the site; 4. website to
`main`; 5. merge to `main` (keep `.github/pages/`, `static.yml`), then `deploy`. Do not deploy anything that fails CI.

First v2 ISOs (branch `feature/v2` at c8f85fc, Bors only, before Polonic): both arches built, every boot test passed.
The amd64 one is about 1843 MiB; the split limit is 1900 MiB.

Reviewed and committed on local branch `feature/polonic` (pushed): wallpapers, tasks 1-15.
First CI run of both editions (51070729946 amd64, 51070729749 arm64, commit c9c7f69): all four ISOs built. Sizes:
Bors 1845 MiB, Polonic 1602 MiB (amd64). amd64: all 7 boot tests pass, Polonic also with 2 GB. arm64: Polonic passed on
the second try, Bors failed twice (black screen 146 s after the login manager, probably just slow emulation).

**Now (2026-12-22, 19:45 local):** final candidate = `feature/polonic` 2b573c3, builds 51119807345 (amd64) and 51119807136 (arm64):
every check and boot test is green. Website with the v2 screenshots is live (`main` c99378c).
Running: all five install scenarios on that build, 51125222797 (two with 5 extra restarts), and an early Polonic one, 51120167502.
**If they pass, release:** merge `feature/polonic` (now fb14932, includes origin/main) into `main` and push; then merge `main` into
`deploy` with the release notes as the commit message (first line = release title) and push `deploy`. The owner asked for this.
The notes are written; the text is at the end of this file. After the release: check the four ISOs, the APT feed, the website
buttons and the mailing run; replace the website's fallback 1.0.0 text; delete `ci/ui-shots` and `ci/install-test`.
Known and left for later: the pale notification bell in Polonic's light panel until the next login (upstream bug), the plain grey
Bors login screen, raw ids on the installer's summary page.

## For task 8 (package split)
- `ciorba_session.py` ships in `ciorba-gusturi`, beside `ciorba_look.py`; `set-display-manager` ships in `ciorba-release`.
- `ciorba-theme-build.py` imports `gi`, but `ciorba-themes` does not declare `python3-gi`: add it to its dependencies.
- On a package upgrade the theme script replaces `Ciorba[-dark]/index.theme` (written by `build/chroot/setup.sh`) with
  Yaru-red's, and the postinst does not write ours back: fix it.
- Make sure `__pycache__` folders under `overlay/` never reach a package or the image.
- `ciorba-store` must depend on `ciorba-gusturi` (it needs `ciorba_session.py`), or the Store acts like Bors on Polonic.
## For task 14 (image build)
- `build/chroot/setup.sh:27` and `build/stages/40-customize.sh:57` read only the common and per-arch lists. They must also
  read `packages-$DESKTOP.list` and `packages-$DESKTOP-$ARCH.list`, or Bors loses 59 packages including GNOME Shell.
- The installer needs, in the image: `/usr/share/ciorba/desktops/<other id>/packages.list` (copy of
  `build/packages-<id>.list`, no arch list) and only that desktop's session .deb beside it; `/etc/ciorba/edition` with
  `DESKTOP=<id>`; on Polonic, `var current = "bors"` in the branding's `Desktops.js` rewritten to `"polonic"` (fail the
  build if it did not change); no session file of the other edition.
## For task 15 (workflows)
- The Polonic BIOS boot test must pass `--memory 2048`.
- ISO artifact names expected by install-test.yml: `ciorbaos-iso-<desktop>` and `ciorbaos-iso-arm64-<desktop>`.
## For task 16 (docs)
- List the new tests in `tests/README.md`.
- CI must run `tests/gusturi-test.py` and `tests/calamares-apps-test.py`: neither can run fully on the Mac.

## Release notes

CiorbaOS 2.0 „Perișoare”

CiorbaOS are acum **două ediții**, fiecare cu ISO-ul ei, pentru calculatoare obișnuite și pentru ARM:

- **Bors Desktop**: ediția completă, gândită pentru calculatoare cu 4 GB de memorie sau mai mult.
- **Polonic Desktop** (nou): ediția ușoară, pentru calculatoare vechi și slabe. La desktopul gol folosește cam 630 MB de memorie, față de aproape 1 GB cât folosește Bors (măsurat într-un calculator virtual).

**Noutăți**

- Instalatorul poate adăuga și celălalt desktop. Ai nevoie de internet, iar la autentificare alegi cu care intri.
- Mai ușor pentru calculatoarele slabe, în ambele ediții: memorie comprimată (zram), protecție când se umple memoria, mai puține servicii la pornire și un „Mod ușor” mai ușor.
- Fundaluri noi, „Perișoare”, pentru aspectul întunecat și pentru cel luminos, plus pictograme noi pentru aplicații.
- **Citește eticheta** (Super+Shift+T): selectezi o zonă de pe ecran și textul din ea ajunge în clipboard, fără internet.
- **Calendarul bucătăriei**: sărbători legale, zile de nume și posturi, în calendarul de la ceas.
- **Cursul zilei** de la BNR, în Pipeta și în căutarea rapidă (Super+K).
- **Fără ceapă**: oprește o oră notificările unei aplicații. **Foc continuu** îți arată ce program ține calculatorul treaz.
- Sunete de bucătărie și căutare cu cuvinte românești în meniu.

Citește eticheta, Calendarul bucătăriei, Fără ceapă, Foc continuu și căutarea rapidă sunt doar în Bors Desktop.

**Reparate**

- Instalatorul nu mai spune că nu există internet atunci când există, este tradus în română și nu mai este acoperit de economizorul de ecran.
- „S-a ars ciorba!” nu mai apare din când în când la pornire pe un calculator sănătos.

**Ai deja CiorbaOS?** Primești 2.0 ca actualizare din Ciorba Store sau din Actualizator și rămâi pe Bors Desktop. Fă întâi o copie a fișierelor importante.

**Ce nu am testat încă:** instalarea pe ARM, calculatoare reale (testele au rulat în calculatoare virtuale), instalarea lângă alt sistem, partiționarea manuală și criptarea discului. Încearcă întâi sesiunea live.
