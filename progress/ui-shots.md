# ui-shots: UI screenshots from booted ISOs
Status: fixed script pushed to ci/ui-shots; second run in progress on the ISOs of run 51070729946 (Polonic, then Bors).
First run 51069533070 (Bors, old v2 ISO): 7 of 9 scenes ok. The two failures were script errors, not OS bugs: kitty is dark on a dark wallpaper (3 % change, threshold was 5 %), and the click on the partition page landed above the "Șterge discul" row.
Fixed: threshold, erase click with retries, passwords on the users page, the new "Alt desktop" page, xfce4-terminal and the light look on Polonic.
Next: read both runs, look at every PNG, copy the good ones to the website and docs, bring ui-shots.py into feature/polonic.
