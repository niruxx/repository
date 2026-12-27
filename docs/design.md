# Implementation sequence and decisions

1. Audit tagged source and pin the initial release. Build in disposable distribution roots with native tools. Test unsigned outputs outside production.
2. Resolve stable releases against a reviewed manifest. Keep revisions independent of upstream. Fan out by target and require all builds to succeed.
3. Assemble a complete snapshot from the previous deployment and new binaries. Sign in isolation, validate indexes and only then promote. Keep immutable payloads and versioned indexes accessible across updates.
4. Deploy a single Pages artifact or stage objects for R2. Require operator approval for production. Reserve testing for CI artifacts.

Use Python's standard library and native tools. Add new architectures as separate targets after testing hardware and dependencies. Keep openSUSE and Flatpak separate adapters.

## Trust boundaries

The controller serializes whole runs. Scheduled runs check the latest release for each configured channel. Explicitly selected previews require an exact tag, release status and commit match. A newer tag alerts maintainers through a failed pin check. Review the exact commit and downloaded archive before updating the catalog. Package builds run without credentials as an unprivileged user with networking off after installing distribution dependencies. Official container tags and distro dependencies move, so a repeat build need not be bit-identical.

The assembler checks pinned SHA-256 values for imported release binaries. The testing job reads native identities and verifies indexes. The protected signing job repeats validation, restores the entire last signed inventory via HTTPS and checks each SHA-256. It rejects downgrades and duplicate versions with changed source, preserves unchanged targets and skips identical entries. Duplicate builds can still consume CI time. Arch packages are signed before repo-add and both database names have detached signatures. RPMs are signed and checked before indexing and repomd.xml gets an armored signature.

The site is rebuilt off-branch. A single signed inventory tracks all retained files. Old binaries and immutable RPM indexes remain available. Mutable indexes describe the current version per application. No automatic garbage collection, except that distributions removed from the catalog are left out of the next snapshot together with all their files. Pages deploys the full tar snapshot. R2 switches one pointer after upload. CDN propagation or two requests crossing a switch can cause a temporary signature mismatch. Retry with verification enabled. A signed manifest proves authenticity, not freshness. Before approving, compare the prior deployment with the live inventory to guard against stale caches or replay. Back up signed snapshots independently.

Trust the reviewed main branch and native package parsers. No package install scripts execute in the signer. Protect workflows and templates as signing-sensitive code. The language-specific build and package formats, release schemes, suites and architectures require explicit adapter support. Testing currently uses short-lived CI artifacts only.
