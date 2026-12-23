# Maintaining packages

Run commands from this repository root. Inspect tagged upstream files before changing pins or recipes. Keep application sources, generated binaries, keys with secret material and credentials out of Git. Never run an upstream build on the signing runner. Keep external Actions pinned to reviewed commits and use environment variables for event fields.

Run the README tests and affected native builds. Check the staging inventory and installation in disposable environments. Record exact failures and anything untested. Keep production opt-in and require user authorization for remote changes, key operations and release hooks.
