# ui-shots: UI screenshots from booted ISOs
Status: Bors done, Polonic waits for an ISO with the look fix.
Bors, run 51075128309 (v2 ISO from run 51070729946): 9 of 9 scenes ok, 20 pictures, installer up to the extra apps page.
Polonic, run 51074436244: 2 pictures worth keeping as evidence, none for the site. The desktop had stock settings (fix-polonic-look), so the Super key opened no menu; the script then pressed Alt+F4 without a window, which opened the log-out dialog and ended the session. Every later scene failed because of that.
Fixed on ci/ui-shots: no Alt+F4 after a failed scene (11 unit tests pass). Not run on an ISO yet.
Clue for fix-polonic-look: Xsession.d/55xfce4-session passes only XDG_DATA_DIRS to D-Bus and systemd, not XDG_CONFIG_DIRS, so xfconfd would never see /etc/xdg/xdg-polonic. Read in the noble packages, not proven on a booted system.
Next: new Polonic ISO, run the screenshots again, look at every picture, then the website. Bring ui-shots.py into feature/polonic.
The Bors terminal picture (07) had the browser over it (ciorbafetch opens gov.ciorba.me); fixed, and a new Bors run was started.

Owner of ci/ui-shots again. Rewrote control: apps started/closed from the serial console, desktop checked before every scene; new .github/workflows/ui-shots.yml. Running on Bors (ISO run 51070729946); needs 2 clean runs.

Bors run 51087431281: 8 of 9 scenes ok with serial-console control; installer failed only because apps ran in English (fixed: whole session environment). Next: final pictures from ISO run 51090105559 (both editions) into shots/final/.

Both editions photographed from ISO run 51090105559. Last fixes (disk-choice click, Polonic light look, screensaver) pushed; 2 Bors + 2 Polonic confirmation runs started. Then copy ui-shots.py, its test and ui-shots.yml into the main tree, pictures into shots/final/.

Finished. Final code passed twice per edition (runs 51108625789, 51108645482 Bors; 51108667365, 51108692985 Polonic; ISO run 51090105559). ui-shots.py, its test and ui-shots.yml copied into the main tree, uncommitted. Untested: arm64, and ui-shots.yml itself (not dispatchable until it is on main).
