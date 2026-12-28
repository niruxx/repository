# Local validation

On an Arch host using rootless Podman, resolved the live Orbits tag and built the four packages from the reviewed commit in separate official images. The normal build command runs the upstream Meson test target through the native build system. The inspected Arch test log reported 136 tests with 11 skipped. The full interactive desktop and privileged GDM behavior were not exercised.

* Arch 0.3.0-3 installed in a disposable Arch image using pacman -U. pacman -Qk reported 106 files and zero missing. repo-add ran on both Arch and the Debian metadata runner. The staged database and file-list aliases are regular files identical to the compressed originals.
* Debian 0.3.0-2+trixie1 and Ubuntu 0.3.0-2+resolute1 installed with dpkg -i. dpkg -V passed after explicitly including package docs and the Spanish translation excluded by Ubuntu's minimized image. Separate reprepro indexes passed checksum validation.
* Fedora 0.3.0-2.fc45 built and passed package listing and createrepo_c checks. Fedora 45 refused the unsigned install. Verification remained enabled.
* Unit tests cover allowlists, tag movement, revision order, duplicates, missing inputs, trust settings, Action pins and simulated R2 failure ordering. A truncated Arch file failed assembly. A production invocation without a fingerprint failed closed. Staging produced no deploy marker.

[Hosted staging](https://github.com/niruxx/repository/actions/runs/51225462825) passed discovery, all four Docker builds and combined metadata checks. [Initial Pages deployment](https://github.com/niruxx/repository/actions/runs/51225595294) served only a status page. The one-time workflow was retired to protect future snapshots.

## Signed installation checks

The first dedicated signing subkey signed a local snapshot of the hosted staging artifacts. GnuPG verified the snapshot inventory. Each native package manager installed Orbits from this snapshot mounted read-only via file URLs inside a fresh official container. Arch required signatures on packages and databases and reported 106 files with zero missing. Both APT suites used Signed-By with the public certificate. Fedora 45 accepted the signed RPM with gpgcheck and repo_gpgcheck enabled. All four installations provided an executable /usr/bin/orbits.

## Live deployment

The [first signed release](https://github.com/niruxx/repository/actions/runs/51231242055) deployed through the protected signing and Pages environments. The live manifest signature and all 38 file digests matched the deployment artifact. Fresh Arch, Debian 13, Ubuntu 26.04 and Fedora 45 containers installed Orbits from the public HTTPS feeds with signature verification enabled. APT used a world-readable certificate in /etc/apt/keyrings. Arch reported 106 files and zero missing.

Restoring the public snapshot with the pinned certificate succeeded and all four duplicate releases were skipped. A connection reset during the first attempt led to bounded retries for transient download failures.

Still untested: devtools chroot path, signed version upgrades and live R2/Worker hosting.

## Expanded catalog

The [expanded production run](https://github.com/niruxx/repository/actions/runs/51234607334) passed all 16 preparation jobs and combined staging validation. Nine binaries were checked against exact upstream release hashes. The additional source builds cover Greeter on Debian and Fedora plus Channex on Debian. The local Channex test suite reported 50 passes and four ignored cases. Native dependency resolution succeeded with official trixie-backports enabled for Quickshell. Both rebuilt Greeter service files invoke /usr/bin/python3.

Chromium tested selection, install commands, setup dialogs and horizontal fit across all 16 combinations at 375, 768 and 1400 pixels. No graphical desktop session or display-manager switch was exercised.

## Athena 4.0.2

All 15 unit tests passed. Live discovery returned 21 entries including Athena on all four targets. The four imports matched the pinned SHA-256 values. Extraction into separate temporary directories confirmed an executable x86-64 `/usr/bin/athena` and the Athena desktop entry in each payload.

Athena-only staging stopped with `scripts/assemble: line 11: podman: command not found`. Docker was also unavailable. Staging inventory, package manager installations, dependency resolution (including the shared DEB on Ubuntu), and desktop launch remain untested.

## KDE Rounded Corners (`0.11.0`, commit `65f5684`)

All 16 unit tests passed (including new `test_pinned_commit` and updated `test_package_browser` covering 24 package panels). `bash -n` passed on `scripts/native`, `tests/install-live`, and rendered Arch `PKGBUILD` / `.install` files. `make -f debian/rules -n binary` resolved cleanly on the rendered Debian recipe. Live discovery returned `arch`, `debian`, and `fedora` for `kwin-effect-rounded-corners` (24 entries total across the catalog). `build.prepare()` downloaded and verified the pinned `niruxx/KDE-Rounded-Corners` tarball (`6b76b97e1a820c72b10676af405caa67e1efd22e61c3feac237988bf7952c638`) across all three targets with no unreplaced template tokens, and `landing.render()` produced valid HTML containing the new entry, icon, and install commands.

Native container build stopped with `FileNotFoundError: [Errno 2] No such file or directory: 'podman'`. Staging stopped with `scripts/assemble: line 11: podman: command not found`. Docker was also unavailable. Arch, Debian 13, and Fedora 45 native builds, KWin version pin extraction during package build, staging inventory, disposable container installations, live upgrade behavior, and visual desktop testing remain untested.

## Kinora 0.5.0 (commit `b61c89f`)

All 17 unit tests passed, including the new `test_pinned_commit_import` and `test_package_browser` covering 28 package panels. Live discovery of Kinora returned all four targets. `scripts/build.py` fetched the prebuilt Arch, DEB and RPM files from the pinned commit and matched the reviewed SHA-256 values. The Arch and DEB plugin files are identical to `package/` in the pinned source. Every declared dependency name was found in the Debian 13, Ubuntu 26.04 and Fedora 45 indexes.

Podman and Docker were unavailable, so staging inventory, index generation, package manager installations, RPM signing and use in a Plasma session remain untested.

## Tokamak and the end of Debian and Ubuntu support (26 December 2026)

All 18 unit tests passed, including the new `test_restore_drops_retired_targets`, and `bash -n` passed on the changed shell scripts. The Arch package matched its pinned SHA-256 and native identity and passed `zstd -t`. The Fedora RPM matched its pinned SHA-256, and its header names `tokamak-kde-session` 20261224-1.fc45 x86_64. Every declared dependency name was found in the Arch package search and in the Fedora 45 release and updates indexes. Library versions were not compared.

Live discovery returned 15 rows and stopped for Flamenco Shell with `niruxx/Flamenco RC2-1 differs from reviewed pin. Review and update catalog.` Unfiltered Reconcile runs fail until that pin is reviewed. Tokamak was left out because its release did not exist yet.

Podman, Docker, rpm and a browser were unavailable. Staging inventory, index generation, RPM signing, package manager installations, a Pages deployment of about 880 MB, the rendered website and the Tokamak session itself remain untested.

## Orbits 1.0.0rc2, Athena 5.0.0-RC2 and Channex 1.0.0-rc1 (27 December 2026)

All 20 unit tests passed, including the new `test_release_candidate_versions` and `test_changes_match_version`. `bash -n` passed on the rendered Orbits `PKGBUILD` and install script and on `tests/install-live`. Live discovery returned both targets for each of the three applications. The Athena packages and the Channex Arch package matched their pinned SHA-256 values. `build.prepare()` downloaded and verified the pinned Orbits and Channex sources and left no template tokens in the recipes.

Dependency names were compared with the Fedora 45 release and updates indexes. Everything the Athena RPM and the upstream Orbits RPM require is available, and so are all build dependencies of the Orbits and Channex recipes. The upstream Channex RPM for Fedora 43 cannot be installed because nothing in Fedora 45 provides `libQt6Qml.so.6(Qt_6.10_PRIVATE_API)(64bit)`, so Channex is built from source for Fedora.

The website rendered from the live snapshot with the three updates applied. Its HTML tags are balanced, and every screenshot, source and changelog link for the three applications returned HTTP 200. The published files total 882 MB of the 990 MB Pages budget before this update.

Unfiltered discovery still stops with `niruxx/Flamenco RC2-1 differs from reviewed pin. Review and update catalog.` Reconcile was run once per application instead. The pin was reviewed on 28 December 2026.

Hosted staging passed on commit `4b816e0` for [Orbits](https://github.com/niruxx/repository/actions/runs/52227529122), [Channex](https://github.com/niruxx/repository/actions/runs/52227551286) and [Athena](https://github.com/niruxx/repository/actions/runs/52227861648), each on Arch and Fedora 45 with the combined metadata checks. The Orbits test target passed on both distributions. The Channex tests passed on Fedora 45 with four live network tests ignored. The built Orbits and Channex RPMs were downloaded, and Fedora 45 provides everything they require.

Podman, Docker, rpm, makepkg and a browser were unavailable locally. RPM signing, installation, upgrades from the previous versions, use on a desktop and the appearance of the website remain untested.

## Published release candidates (28 December 2026)

The [Orbits](https://github.com/niruxx/repository/actions/runs/52240346248), [Athena](https://github.com/niruxx/repository/actions/runs/52246846873) and [Channex](https://github.com/niruxx/repository/actions/runs/52248440326) runs deployed through the protected signing and Pages environments. The live package lists offered the new versions, all six downloads matched the signed inventory, and the signatures of the inventory, both indexes and the Arch packages were good. After the Athena deployment the Pages cache served the previous `repomd.xml` with the new signature for about four minutes, which makes DNF report a bad signature until the cache expires.
