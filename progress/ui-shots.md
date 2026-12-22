# ui-shots: UI screenshots from booted ISOs

Status: first run in progress.
Done: build/ci/ui-shots.py, `test: screenshots` input in install-test.yml, tests/ui-shots-test.py (8 pass). On branch ci/ui-shots (commits carry [skip ci]), run 51069533070 (bors amd64, ISO from run 51064148954).
Next: look at the PNGs, fix scenes (installer click positions), copy files into the working tree. Polonic run once its ISO exists.

Update (first agent, stopping): a second agent is working on the same ci/ui-shots worktree (commit 1fcdc44, run 51074436244), so the first one stopped to avoid collisions. Run 51069533070: 7 of 9 scenes ok; failed scenes were Oala (change threshold too high for a dark window) and installer (erase option click position). 1fcdc44 addresses both.
