#!/usr/bin/env bash
# NightOwls client setup. Run as your normal user. Only system changes use sudo.
set -euo pipefail

fail() { printf 'NightOwls: %s\n' "$*" >&2; exit 1; }
as_root() {
    if (( EUID == 0 )); then "$@"; else sudo "$@"; fi
}

. /etc/os-release
target=${1:-$ID}
[[ $target == "$ID" && $(uname -m) == x86_64 ]] || fail "Wrong distribution or architecture."
base=https://niruxx.github.io/repository
fingerprint=4A552EE585C2C7F2EFA9F8AA152892B8243386BA
checksum=a0f13350bcf83187773b2727db846b51fe6c79aa532057f2f1b7f87fe2b3fd75
repo=nightowls
case "$target" in
    arch)
        repos=$(pacman-conf --repo-list)
        if grep -qx niruxx <<<"$repos"; then
            ! grep -qx nightowls <<<"$repos" || fail 'Both repository names are configured. Keep one.'
            repo=niruxx
        fi
        if grep -qx "$repo" <<<"$repos"; then
            [[ $(pacman-conf -r "$repo" Server) == "$base/arch/x86_64" ]] ||
                fail 'Existing Pacman repository has a different server.'
            policy=$(pacman-conf -r "$repo" SigLevel)
            for rule in PackageRequired PackageTrustedOnly DatabaseRequired DatabaseTrustedOnly; do
                grep -qx "$rule" <<<"$policy" || fail 'Existing Pacman signature policy differs.'
            done
        fi
        ;;
    debian|ubuntu)
        case "$ID:${VERSION_CODENAME:-}" in
            debian:trixie|ubuntu:resolute) ;;
            *) fail 'Requires Debian 13 or Ubuntu 26.04.' ;;
        esac
        dir=/etc/apt/sources.list.d
        ext=sources
        keydir=/etc/apt/keyrings
        candidates=(/etc/apt/sources.list "$dir"/*.list "$dir"/*.sources)
        ;;
    fedora)
        [[ $VERSION_ID == 45 ]] || fail 'Requires Fedora 45.'
        dir=/etc/yum.repos.d
        ext=repo
        keydir=/etc/pki/rpm-gpg
        candidates=("$dir"/*.repo)
        ;;
    *) fail 'Unsupported distribution.' ;;
esac

if [[ $target != arch ]]; then
    if [[ -e $dir/niruxx.$ext ]]; then repo=niruxx; fi
    config=$dir/$repo.$ext
    keypath=$keydir/$repo.asc
    for file in "${candidates[@]}"; do
        [[ -f $file && $file != "$config" ]] || continue
        if grep -Fq -e "$base/" -e '[nightowls]' -e '[niruxx]' "$file"; then
            fail "Review the existing repository in $file before continuing."
        fi
    done
    if [[ $target == fedora ]]; then
        label=NightOwls
        if [[ $repo == niruxx ]]; then label='niruxx Linux packages'; fi
        settings="[$repo]
name=$label
baseurl=$base/fedora/\$releasever/\$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file://$keypath"
    else
        settings="Types: deb
URIs: $base/$target/
Suites: $VERSION_CODENAME
Components: main
Architectures: amd64
Signed-By: $keypath"
    fi
    for path in "$config" "$keypath"; do
        [[ ! -L $path ]] || fail "Refusing to replace a symlink at $path."
    done
    if [[ -e $config ]]; then
        [[ -f $config && $(cat "$config") == "$settings" ]] || fail "Existing $config differs."
    fi
fi

key=$(curl --proto '=https' -fsSL "$base/keys/nightowls.asc")
printf '%s\n' "$key" | sha256sum | grep -q "^$checksum " || fail 'Certificate checksum mismatch.'
if [[ $target != arch && -e $keypath ]]; then
    [[ -f $keypath && $(cat "$keypath") == "$key" ]] || fail "Existing $keypath differs."
fi
printf 'NightOwls (%s) — %s\nPrimary fingerprint: %s\n' "$target" "$base" "$fingerprint"
if [[ $target == arch ]]; then
    echo 'This grants Pacman system-wide trust and runs a full upgrade with nightowls-keyring.'
else
    echo 'This configures a signed repository and refreshes its package metadata.'
fi
read -r -p 'Verified the fingerprint independently and want to continue? [y/N] ' answer || exit 1
[[ $answer == [yY] ]] || fail 'Cancelled.'

if [[ $target == arch ]]; then
    printf '%s\n' "$key" | as_root pacman-key --add -
    as_root pacman-key --lsign-key "$fingerprint"
    if ! grep -qx "$repo" <<<"$repos"; then
        printf '\n[nightowls]\nSigLevel = Required DatabaseRequired\nServer = %s/arch/$arch\n' "$base" |
            as_root tee -a /etc/pacman.conf >/dev/null
    fi
    as_root pacman -Syu --needed "$repo/nightowls-keyring"
    pacman -Q nightowls-keyring
else
    if [[ ! -e $keypath ]]; then
        printf '%s\n' "$key" | as_root install -Dm644 /dev/stdin "$keypath"
    fi
    if [[ ! -e $config ]]; then
        printf '%s\n' "$settings" | as_root install -Dm644 /dev/stdin "$config"
    fi
    if [[ $target == fedora ]]; then
        as_root dnf --refresh --repo="$repo" makecache
    else
        as_root apt-get update --error-on=any
    fi
fi
printf 'NightOwls is configured for %s.\n' "$target"
