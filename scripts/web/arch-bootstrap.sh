(
  set -eu
  key=$(curl -fsSL @BASE@/keys/nightowls.asc)
  printf '%s\n' "$key" | sha256sum | grep -q '^@SHA256@ ' || {
    echo 'Unexpected NightOwls certificate. Stopping.' >&2
    exit 1
  }
  printf '%s\n' "$key" | sudo pacman-key --add -
  sudo pacman-key --lsign-key @FINGERPRINT@
  sudo pacman -Syu --needed nightowls-keyring
)
