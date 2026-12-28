# Production setup

## GitHub

Pages and the repository variables BASE_URL and BACKEND are configured. Both signing and github-pages restrict deployments to main and require niruxx approval. Self-review remains available for a single maintainer. Testing has no credentials. Production is enabled. The initial deployment succeeded and BOOTSTRAP was removed. The steps below describe provisioning and recovery.

1. Use the existing public niruxx/repository repository with main as default. Protect main against direct changes, deletion and force pushes. Require review for workflows, recipes, manifests and keys. Enable Actions with read-only default token permissions and allow the pinned official Actions. No PAT is required for Pages.
2. Create testing (empty), signing, github-pages and optionally r2 environments. Restrict production environments to main, require trusted reviewers and prevent self-review where available. Make sure a reviewer can actually approve. Keep PRODUCTION unset until protection is effective. Signing and R2 credentials belong only to their respective environments.
3. In Settings → Pages choose GitHub Actions as source. Set repository variables BACKEND to pages and BASE_URL to https://niruxx.github.io/repository without a trailing slash. No custom DNS is necessary. For a custom subdomain, verify ownership in GitHub, configure the Pages custom domain, add a DNS CNAME to niruxx.github.io, enable HTTPS and set BASE_URL to the actual HTTPS root. Preserve old URLs during migration.
4. Run Reconcile manually with publish off. Inspect CI logs and package artifacts. Set the signing environment variables FINGERPRINT and, for an empty origin only, BOOTSTRAP=yes. Set repository variable PRODUCTION=enabled. Run Reconcile on main with publish checked and all filters empty. Approve signing and then deployment after review. Remove BOOTSTRAP immediately. A missing prior inventory otherwise stops the run. The first published snapshot must be available before another run.
5. Download snapshot.json and snapshot.json.sig from the origin. Verify with the approved public certificate. Test each package manager in a disposable OS before announcing availability. Confirm DNF imports both package and repository keys. Test a revision bump, a duplicate run and a failed build. Clear PRODUCTION to pause new publishing runs and cancel pending approvals during incidents.

[GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) include a 1 GB published site, 100 GB/month soft bandwidth limit and a 10-minute deployment timeout. Check usage policy before rollout. The pipeline stops Pages assembly at 990 MB. Monitor growth and migrate early. The Tokamak packages take about 756 MB of that budget, and old packages are kept, so another Tokamak version does not fit on Pages. Move to R2 or prune old packages first. Each Reconcile run on main also downloads the whole published site again, which counts toward the bandwidth limit.

## Operator-owned OpenPGP key

No key is supplied. On a trusted offline machine use GnuPG's interactive full key generation to create a dedicated passphrase-protected RSA 4096 certification primary. Add an expiring RSA signing subkey using the key editor. Back up the primary and revocation certificate separately offline. Record primary and subkey fingerprints with `gpg --list-secret-keys --with-subkey-fingerprint`. Keep the primary offline.

Export the public certificate using `gpg --armor --export "$PRIMARY_FINGERPRINT" > keys/nightowls.asc`. Inspect with `gpg --show-keys --fingerprint keys/nightowls.asc`. Commit only this public export. Set FINGERPRINT to the full uppercase 40-character primary fingerprint. Announce it independently on a trusted channel.

Use an isolated temporary keyring to provision only the chosen signing subkey with GnuPG export-secret-subkeys and the exact subkey fingerprint followed by !. Confirm the primary appears as a stub and no other usable secrets are present. The current unattended signer requires a non-interactive subkey. Remove passphrase protection only from the isolated CI copy, keep the protected offline backup, and transfer the armored subkey directly into the signing environment secret SIGNING_SUBKEY using secure standard input to `gh secret set SIGNING_SUBKEY --env signing --repo niruxx/repository`. Never print the export, save it in the checkout or enable shell tracing. Destroy the temporary keyring. Use a dedicated external signer instead if a CI-held subkey is unacceptable.

Before expiry, add a replacement subkey to the same primary. Distribute the updated public certificate through a separately authenticated channel before switching. Retain prior public subkeys for verification. Bump revisions on all targets to refresh signatures. For compromise, stop deployment, remove the secret, revoke the affected key offline, distribute the revocation and alert users. Rebuild from reviewed source in a clean environment. A primary change or revoked snapshot signer requires manual verification and recovery from an independently trusted backup. Never bypass failed verification or bootstrap over an existing origin.

## Clients

Use the generated site's instructions only after publication. Download keys/nightowls.asc over HTTPS and verify the full fingerprint against the independent announcement before trusting it. The Arch stanza requires package and database signatures. The Fedora repo enables both gpgcheck and repo_gpgcheck. Exact commands are generated in scripts/landing.py using the configured origin and indexed versions.

## Release dispatch

No upstream hook has been installed. With separate approval create a GitHub App installed only on niruxx/repository with Contents read and write for the dispatch endpoint. Use a short-lived installation token in the upstream release job. Alternatively use a fine-grained PAT limited to that repository with the same permission and short expiry, stored as PACKAGES_DISPATCH. Protect the upstream release environment. Example step for Orbits on release published:

```yaml
- name: Notify packages
  env:
    GH_TOKEN: ${{ secrets.PACKAGES_DISPATCH }}
    RELEASE_TAG: ${{ github.event.release.tag_name }}
  run: |
    gh api --method POST repos/niruxx/repository/dispatches \
      -f event_type=upstream-release \
      -f 'client_payload[app]=orbits' \
      -f "client_payload[tag]=$RELEASE_TAG"
```

A tag must match the reviewed pin. Check the new GitHub release, resolve it using `gh api repos/niruxx/Orbits/commits/v1.0.0rc2 --jq .sha` with the reviewed tag, audit changes, hash the codeload tar.gz at that commit and update the catalog by PR. The daily 07:23 UTC run checks each reviewed release channel, including explicitly enabled previews. Manual app, target and tag filters are optional.

## Cloudflare R2

Create a private bucket and a Worker using scripts/worker.mjs with the bucket binding PACKAGES. Connect a dedicated custom hostname to that Worker in Cloudflare DNS. Avoid caching mutable responses. Set r2 environment variables R2_ACCOUNT and R2_BUCKET and secrets R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY for a bucket-scoped object read/write token. Use the AWS CLI on the hosted runner. Each publish uploads a complete immutable prefix and writes current last. Budget storage for full snapshots. Roll back only to a verified previous prefix by restoring its current pointer.

For migration, pause production, verify a complete backup of the live Pages snapshot, and upload it unchanged with scripts/r2 pointing to its directory using the scoped environment. Check the new HTTPS origin against that inventory. Set BACKEND=r2 and BASE_URL to the Worker origin, bump package revisions to refresh the site, resume production and communicate the new URL. Do not bootstrap a second empty inventory.

## NightOwls keyring maintenance

The keyring is built from the local public certificate and reviewed Arch recipe. For a planned subkey rotation, add the new public subkey to the existing certificate while the previous signing subkey still works. Update the certificate hash, recipe commit and revision in the manifest and the bootstrap checksum in the README. Publish the keyring with the previous signing subkey and allow time for upgrades before switching. Users who miss that window must independently verify the updated key and repeat the bootstrap. Keep private keys out of the package.

The NightOwls site and clients use nightowls.asc. The original certificate user ID remains unchanged. Both Arch database names and the former public key URL are served for existing clients. Never configure both repository names on one system.
