# Task 15: workflows and release
Status: finished, waiting for review by the main session. Nothing committed on the feature branch by this task.
Done: release.sh publishes every ISO; both workflows build a bors/polonic matrix with one release job each; new reusable .github/workflows/checks.yml (apt-smoke + all local tests) that both release jobs need; tests/release-test.sh with a fake gh.
Key fact: the arm64 QEMU boot test hung in 2 of the last 9 finished runs (no KVM on GitHub's arm runners; good boots take 145 to 265 s). It now blocks the release, so it gets two attempts of 20 minutes.
Next: first CI run; read the Checks jobs first, they have never run.
Files: .github/workflows/{build-iso,build-iso-arm64,checks}.yml, build/ci/release.sh, tests/release-test.sh
Untested: everything that needs GitHub's runners (matrix, checks.yml with real GTK/dpkg, the real gh).
