# Stable CiorbaOS updates

The installed source is `https://ciorbaos-repo.ciorba.me/`. It must serve every requested path over HTTPS,
including nested paths, without HTML framing. The existing Pages project serves the archive under
`https://os.ciorba.me/apt/`. The friendly hostname must preserve the rest of the path.

## One-time release setup

1. Put the Piper version of `.github/workflows/static.yml` on the website's `main` branch, preserving
   `.github/pages`. This workflow includes the signed `apt` branch on every website publish. It works
   before the first archive exists. Pushing Piper code alone does not update the website workflow.
2. On a trusted maintainer machine, use a dedicated signing identity. Keep a secure backup and never
   commit or paste the private key into chat. The example uses a new isolated keyring and an unattended
   signing key. Run it only once with a GitHub account allowed to administer Actions secrets.

   ```bash
   set -euo pipefail
   umask 077
   export GNUPGHOME="$(mktemp -d "$HOME/.ciorba-signing.XXXXXXXX")"
   gpg --batch --passphrase '' --quick-generate-key 'CiorbaOS archive' ed25519 sign 0
   gpg --list-keys --fingerprint
   repo=mateimmo14/CiorbaOS
   gpg --armor --export | gh variable set CIORBA_APT_PUBLIC_KEY --repo "$repo"
   gpg --armor --export-secret-keys | gh secret set CIORBA_APT_PRIVATE_KEY --repo "$repo"
   ```

3. Restrict changes to release workflows and the `deploy` and `apt` branches to trusted maintainers.
   Allow the release workflow to push package data and dispatch the existing Pages workflow. Confirm
   that the public fingerprint in repository variables matches the backed-up key. Keep it stable.
   Rotation needs a transition package signed with the old identity before switching signers.
4. For an authorized release, use the normal `deploy` flow. Both architectures install the six
   Architecture-all packages. The amd64 release job signs the repository, verifies the signature
   against the ISO public key, and publishes it. A regular non-release test build without the variable
   has the packages but no APT source. Do not distribute that image as a release.
5. After Pages finishes, check the actual redirect and content. Use a disposable installed VM for APT.

   ```bash
   curl -fsSL --proto '=https' --proto-redir '=https' https://ciorbaos-repo.ciorba.me/dists/stable/InRelease | head -1
   sudo apt-get --error-on=any update
   apt-cache policy ciorba-release ciorba-desktop
   apt-get -s dist-upgrade
   ```

   The first line must be `-----BEGIN PGP SIGNED MESSAGE-----`. Require a clean APT verification,
   a candidate from the expected origin and the expected versions before announcing availability.

## Development

Edit the component files listed in `packages.py` and bump `OS_VERSION` in `build/config.env` for new
OS versions. Revisions count commits touching each component. Keep full, continuous release history.
Never rewrite the release history or reuse a version for a different payload. If a change introduces
new dependencies, add them to the owning package as well as the ISO. The live installer, partitioning
and boot media remain ISO-only. This feed is for Noble-based installations, not Ubuntu suite upgrades.

Run `bash tests/apt-smoke.sh /path/to/rendered-art` with dpkg-dev, apt-utils and GnuPG installed.
The test uses temporary state, a throwaway key and a local archive. It simulates upgrading just the
Store. The normal signing identity is never needed for local tests.
