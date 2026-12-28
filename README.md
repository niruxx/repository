# NightOwls

Install native x86_64 applications and receive updates on Arch Linux and Fedora 45 through Pacman or DNF. The [package browser](https://niruxx.github.io/repository/) shows the exact published versions and setup instructions for each distribution.

**[Check live availability and package versions](https://niruxx.github.io/repository/)** · [Build results](https://github.com/niruxx/repository/actions/workflows/reconcile.yml)
For one-command setup, select your distribution in the [package browser](https://niruxx.github.io/repository/) and open **Set up repository**. Run the command as your regular user with Bash, curl and sudo. Verify the signing fingerprint independently before confirming. Arch performs a full system upgrade and installs `nightowls-keyring`. Fedora refreshes package metadata. Manual instructions follow below.


> **Before you add a source**, check that the live page lists your distribution, a package version and a signing fingerprint. If any are missing, wait before configuring your package manager.

| Distribution | Setup | Package index |
| --- | --- | --- |
| Arch Linux | [Pacman](#arch-linux) | `arch/x86_64/nightowls.db` |
| Fedora 45 | [DNF](#fedora-45) | `fedora/45/x86_64/repodata/repomd.xml` |

## Applications

| Application | Package | Status |
| --- | --- | --- |
| [Flamenco Shell](https://github.com/niruxx/Flamenco) | `flamenco-shell` | Preview |
| [Flamenco Greeter](https://github.com/niruxx/Flamenco-Greeter) | `flamenco-greeter` | Preview |
| [Biri](https://github.com/barrulus/biri) ([niruxx fork](https://github.com/niruxx/biri)) | `biri` | Gaming preview |
| [Channex](https://github.com/niruxx/Channex) | `channex` | Release candidate |
| NightOwls Keyring | `nightowls-keyring` | Arch only |
| [Athena](https://github.com/niruxx/Athena) | `athena` | Release candidate |
| [Orbits](https://github.com/niruxx/Orbits) | `orbits` | Release candidate |
| [KDE Rounded Corners](https://github.com/niruxx/KDE-Rounded-Corners) | `kwin-effect-rounded-corners` | Stable |
| [Kinora](https://github.com/niruxx/Kinora) | `plasma6-wallpapers-kinora` | Stable |
| [Tokamak](https://nicco.love/tokamak/design/) | `tokamak-kde-session-self-contained` (Arch), `tokamak-kde-session` (Fedora) | Development preview |

The examples below use Orbits. Substitute the package name you want, or copy the individual command from the package browser.

- **Biri** is maintained by [barrulus](https://github.com/barrulus/biri). These packages come from [niruxx’s fork](https://github.com/niruxx/biri) with gaming and remote play improvements. **Biri conflicts with Niri.** Review any replacement prompt before proceeding. Biri retains the niri command and configuration paths. Avoid switching compositors during an active session.
- **Flamenco Shell and Greeter** need Quickshell and a Wayland compositor. On Fedora include `quickshell` in the install command. Shell now recommends Umbriel, which Arch packages and Fedora 45 does not. Niri and Sway are available on both. Greeter installs greetd and needs Shell. Try `flamenco-greeter preview` before changing the login service.
- **Orbits, Athena and Channex** are release candidates with new Qt 6 interfaces, and replace the previous stable versions here. Orbits keeps its earlier interface as `orbits --gtk`.
- **Biri’s** RPM carries a Fedora 44 release suffix. See the [package provenance notes](docs/upstreams.md).
- **KDE Rounded Corners** is maintained by [matinlotfali](https://github.com/matinlotfali/KDE-Rounded-Corners) and built from commit `65f5684` of [niruxx’s fork](https://github.com/niruxx/KDE-Rounded-Corners) (which includes Fedora 45 / KWin 6.8.80 compatibility fixes after `v0.11.0`). Each package pins the exact KWin version it was built against. Enable it in System Settings → Window Management → Desktop Effects → Rounded Corners.
- **Kinora** needs KDE Plasma 6. Right-click the desktop, open **Configure Desktop and Wallpaper** and choose Kinora as the wallpaper type. If it is missing, or after an update, run `systemctl --user restart plasma-plasmashell.service`.
- **Tokamak** is [Niccolò Venerandi’s](https://nicco.love/tokamak/design/) redesign of KDE Plasma, packaged unofficially as a separate login session. Please do not report packaging problems to him or to KDE. It is a development build that gets no security fixes, and a 300 to 450 MB download. After installing, log out and choose **Tokamak** in the session menu. Your normal Plasma keeps its own settings.

## Verify the public key

NightOwls uses the existing signing identity. Previously configured systems continue to work. Avoid adding the same repository twice. Arch users can skip the file download and use the [one-time bootstrap](#arch-linux) after independently checking the primary fingerprint.

The [public signing certificate](keys/nightowls.asc) belongs to **niruxx Linux Packages**.

- Primary fingerprint — `4A55 2EE5 85C2 C7F2 EFA9 F8AA 1528 92B8 2433 86BA`
- Signing subkey — `2FAC ACBE F38D 7910 6120 207A 2E2B 31B5 5F30 5551` (expires 2027-12-23 UTC)

On Fedora, run this in a fresh directory with curl and GnuPG installed.

```sh
curl -fsSLo nightowls.asc https://niruxx.github.io/repository/keys/nightowls.asc &&
  gpg --show-keys --fingerprint nightowls.asc
```

Compare the **entire primary fingerprint** against a separate trusted announcement from niruxx. Stop if the download fails, the fingerprint differs or you cannot confirm it independently. Keep the verified file in your current directory for the next step. No GitHub login or access token is required.

## Arch Linux

Append this block once to `/etc/pacman.conf`. Keep the literal `$arch`. If you already use `[niruxx]`, rename that section to `[nightowls]` or keep your existing setup. Both names serve the same signed database.

```ini
[nightowls]
SigLevel = Required DatabaseRequired
Server = https://niruxx.github.io/repository/arch/$arch
```

**New installs** — confirm the primary fingerprint above through an independent channel before running this Bash block. It checks the certificate against the pinned SHA-256, grants Pacman trust in that specific key and installs the keyring during a full system upgrade. No manual key file is needed.

```sh
(
  set -eu
  key=$(curl -fsSL https://niruxx.github.io/repository/keys/nightowls.asc)
  printf '%s\n' "$key" | sha256sum | grep -q '^a0f13350bcf83187773b2727db846b51fe6c79aa532057f2f1b7f87fe2b3fd75 ' || {
    echo 'Unexpected NightOwls certificate. Stopping.' >&2
    exit 1
  }
  printf '%s\n' "$key" | sudo pacman-key --add -
  sudo pacman-key --lsign-key 4A552EE585C2C7F2EFA9F8AA152892B8243386BA
  sudo pacman -Syu --needed nightowls-keyring
)
```

**Already trust the signing key?** Simply run `sudo pacman -Syu --needed nightowls-keyring`. After the database has synced, `sudo pacman -S nightowls-keyring` also works. Install apps with `sudo pacman -S orbits`. Future keyring updates arrive through `sudo pacman -Syu`.

## Fedora 45

Keep the quoted heredoc delimiter so DNF expands `$releasever` and `$basearch` itself.

```sh
sudo install -Dm644 nightowls.asc /etc/pki/rpm-gpg/nightowls.asc
sudo tee /etc/yum.repos.d/nightowls.repo >/dev/null <<'REPO'
[nightowls]
name=NightOwls
baseurl=https://niruxx.github.io/repository/fedora/$releasever/$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/nightowls.asc
REPO
sudo dnf --refresh install orbits
```

Check the fingerprint at every import prompt. DNF may ask separately for the repository and package keys. Update with `sudo dnf upgrade --refresh`.

## Troubleshooting and removal

- **Debian and Ubuntu** are no longer supported. Installed packages keep working but get no updates. Remove the source with `sudo rm /etc/apt/sources.list.d/nightowls.sources /etc/apt/keyrings/nightowls.asc`, then run `sudo apt update`.
- **404 or missing index** — check the [live status](https://niruxx.github.io/repository/), release number and architecture. Disable an unavailable source until it is ready.
- **Signature error** — stop, compare the fingerprint and check for a key rotation announcement. Keep verification enabled.
- **Stop receiving updates** — remove the `[nightowls]` block from Pacman or `/etc/yum.repos.d/nightowls.repo` from DNF. Refresh the package manager. On Arch, remove the locally trusted key with `sudo pacman-key --delete FULL_PRIMARY_FINGERPRINT` if no other source needs it. Removing a source leaves installed software in place.

## Maintainers

[Build locally](docs/development.md) · [Signing and deployment](docs/operations.md) · [Architecture](docs/design.md) · [Upstream review](docs/upstreams.md) · [Test results](docs/validation.md)

Packaging infrastructure is GPL-3.0-or-later. Upstream licenses remain unchanged.
