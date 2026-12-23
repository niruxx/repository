# niruxx Linux packages

Install native x86_64 applications and receive updates through Pacman, APT or DNF. The [package browser](https://niruxx.github.io/repository/) shows the exact published versions and setup instructions for each distribution.

**[Check live availability and package versions](https://niruxx.github.io/repository/)** · [Build results](https://github.com/niruxx/repository/actions/workflows/reconcile.yml)

> **Before you add a source**, check that the live page lists your distribution, a package version and a signing fingerprint. If any are missing, wait before configuring your package manager.

| Distribution | Setup | Package index |
| --- | --- | --- |
| Arch Linux | [Pacman](#arch-linux) | `arch/x86_64/niruxx.db` |
| Debian 13 | [APT · trixie](#debian-13) | `debian/dists/trixie/InRelease` |
| Ubuntu 26.04 | [APT · resolute](#ubuntu-2604) | `ubuntu/dists/resolute/InRelease` |
| Fedora 45 | [DNF](#fedora-45) | `fedora/45/x86_64/repodata/repomd.xml` |

## Applications

| Application | Package | Arch, Debian 13 and Fedora 45 | Ubuntu 26.04 |
| --- | --- | --- | --- |
| [Flamenco Shell](https://github.com/niruxx/Flamenco) | `flamenco-shell` | Preview | — |
| [Flamenco Greeter](https://github.com/niruxx/Flamenco-Greeter) | `flamenco-greeter` | Preview | — |
| [Biri](https://github.com/barrulus/biri) ([niruxx fork](https://github.com/niruxx/biri)) | `biri` | Gaming preview | — |
| [Channex](https://github.com/niruxx/Channex) | `channex` | Stable | — |
| [Orbits](https://github.com/niruxx/Orbits) | `orbits` | Stable | Stable |

The examples below use Orbits. Substitute the package name you want, or copy the individual command from the package browser.

- **Biri** is maintained by [barrulus](https://github.com/barrulus/biri). These packages come from [niruxx’s fork](https://github.com/niruxx/biri) with gaming and remote play improvements. **Biri conflicts with Niri.** Review any replacement prompt before proceeding. Biri retains the niri command and configuration paths. Avoid switching compositors during an active session.
- **Flamenco Shell and Greeter** need Quickshell and a Wayland compositor. On Debian 13 enable [official trixie-backports](https://backports.debian.org/Instructions/) first. Include `quickshell` in the APT or DNF install command. Greeter installs greetd and needs Shell. Try `flamenco-greeter preview` before changing the login service.
- **Channex on Debian** uses GTK’s shortcut window for libadwaita 1.7 compatibility. The Channex and Biri RPMs carry Fedora 43 and 44 release suffixes respectively. See the [package provenance notes](docs/upstreams.md).

## Verify the public key

The [public signing certificate](keys/niruxx.asc) belongs to **niruxx Linux Packages**.

- Primary fingerprint — `4A55 2EE5 85C2 C7F2 EFA9 F8AA 1528 92B8 2433 86BA`
- Signing subkey — `2FAC ACBE F38D 7910 6120 207A 2E2B 31B5 5F30 5551` (expires 2027-12-23 UTC)

Use a fresh directory with curl and GnuPG installed. Run this first on every distribution.

```sh
curl -fsSLo niruxx.asc https://niruxx.github.io/repository/keys/niruxx.asc &&
  gpg --show-keys --fingerprint niruxx.asc
```

Compare the **entire primary fingerprint** against a separate trusted announcement from niruxx. Stop if the download fails, the fingerprint differs or you cannot confirm it independently. Keep the verified file in your current directory for the next step. No GitHub login or access token is required.

## Arch Linux

Import the verified certificate. Replace `FULL_PRIMARY_FINGERPRINT` with the complete fingerprint you checked above, without spaces. Local signing gives this key trust in Pacman’s keyring.

```sh
sudo pacman-key --add niruxx.asc
sudo pacman-key --lsign-key FULL_PRIMARY_FINGERPRINT
```

Append this block once at the end of `/etc/pacman.conf`. Keep the literal `$arch`.

```ini
[niruxx]
SigLevel = Required DatabaseRequired
Server = https://niruxx.github.io/repository/arch/$arch
```

```sh
sudo pacman -Syu niruxx/orbits
```

Future updates arrive through `sudo pacman -Syu`.

## Debian 13

For **trixie** only. Use the verified certificate from the first step.

```sh
sudo install -Dm644 niruxx.asc /etc/apt/keyrings/niruxx.asc
sudo tee /etc/apt/sources.list.d/niruxx.sources >/dev/null <<'SOURCE'
Types: deb
URIs: https://niruxx.github.io/repository/debian/
Suites: trixie
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/niruxx.asc
SOURCE
sudo apt update && apt-cache policy orbits
```

Confirm the candidate comes from the Debian URL above, then run `sudo apt install orbits`. Update with `sudo apt update && sudo apt upgrade`.

## Ubuntu 26.04

For **resolute** only. Ubuntu has its own builds and index. Use only the Ubuntu source on this system.

```sh
sudo install -Dm644 niruxx.asc /etc/apt/keyrings/niruxx.asc
sudo tee /etc/apt/sources.list.d/niruxx.sources >/dev/null <<'SOURCE'
Types: deb
URIs: https://niruxx.github.io/repository/ubuntu/
Suites: resolute
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/niruxx.asc
SOURCE
sudo apt update && apt-cache policy orbits
```

Confirm the candidate comes from the Ubuntu URL above, then run `sudo apt install orbits`. Update with `sudo apt update && sudo apt upgrade`.

## Fedora 45

Keep the quoted heredoc delimiter so DNF expands `$releasever` and `$basearch` itself.

```sh
sudo install -Dm644 niruxx.asc /etc/pki/rpm-gpg/niruxx.asc
sudo tee /etc/yum.repos.d/niruxx.repo >/dev/null <<'REPO'
[niruxx]
name=niruxx Linux packages
baseurl=https://niruxx.github.io/repository/fedora/$releasever/$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/niruxx.asc
REPO
sudo dnf --refresh install orbits
```

Check the fingerprint at every import prompt. DNF may ask separately for the repository and package keys. Update with `sudo dnf upgrade --refresh`.

## Troubleshooting and removal

- **404 or missing index** — check the [live status](https://niruxx.github.io/repository/), release number and architecture. Disable an unavailable source until it is ready.
- **Signature error** — stop, compare the fingerprint and check for a key rotation announcement. Keep verification enabled.
- **Stop receiving updates** — remove the `[niruxx]` block from Pacman, `/etc/apt/sources.list.d/niruxx.sources` from APT or `/etc/yum.repos.d/niruxx.repo` from DNF. Refresh the package manager. On Arch, remove the locally trusted key with `sudo pacman-key --delete FULL_PRIMARY_FINGERPRINT` if no other source needs it. Removing a source leaves installed software in place.

## Maintainers

[Build locally](docs/development.md) · [Signing and deployment](docs/operations.md) · [Architecture](docs/design.md) · [Upstream review](docs/upstreams.md) · [Test results](docs/validation.md)

Packaging infrastructure is GPL-3.0-or-later. Upstream licenses remain unchanged.
