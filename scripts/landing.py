from html import escape
from build import catalog
from metadata import identity


def render(active, base, fingerprint):
    sections = []
    for target, apps in sorted(active.items()):
        suite = catalog['targets'][target][1]
        rows = []
        for name, entry in sorted(apps.items()):
            _, version = identity(name, target, entry['version'], entry['revision'])
            url = 'https://github.com/' + catalog['apps'][name]['repo'] + '/tree/' + entry['commit']
            rows.append(f'<li><a href="{url}">{name}</a><code>{version}</code></li>')
        names = ' '.join(sorted(apps))
        if target == 'arch':
            title = 'Arch Linux · x86_64'
            setup = f"""sudo pacman-key --add niruxx.asc
sudo pacman-key --lsign-key {fingerprint}

# Add to /etc/pacman.conf
[niruxx]
SigLevel = Required DatabaseRequired
Server = {base}/arch/$arch

# Then run
sudo pacman -Syu {names}"""
        elif target == 'fedora':
            title = 'Fedora ' + suite
            setup = f"""sudo install -Dm644 niruxx.asc /etc/pki/rpm-gpg/niruxx.asc

# Save as /etc/yum.repos.d/niruxx.repo
[niruxx]
name=niruxx
baseurl={base}/fedora/$releasever/$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/niruxx.asc

# Verify every import prompt
sudo dnf install {names}"""
        else:
            title = target.title() + ' · ' + suite
            setup = f"""sudo install -Dm644 niruxx.asc /etc/apt/keyrings/niruxx.asc

# Save as /etc/apt/sources.list.d/niruxx.sources
Types: deb
URIs: {base}/{target}/
Suites: {suite}
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/niruxx.asc

# Then run
sudo apt update
sudo apt install {names}"""
        sections.append(f'<article><h2>{title}</h2><ul>{"".join(rows)}</ul>'
                        f'<details><summary>Setup &amp; install</summary><pre>{escape(setup)}</pre></details></article>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Linux packages · niruxx</title>
<style>
*{{box-sizing:border-box}}body{{background:#101519;color:#eef5f6;font:16px/1.6 system-ui;margin:auto;max-width:1080px;padding:5vw}}
h1{{font-size:clamp(2.5rem,7vw,5rem);letter-spacing:-.055em;line-height:1.05;margin:.3em 0}}
a,summary,b{{color:#81e3c0}}summary{{cursor:pointer}}main{{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,370px),1fr))}}
article,aside{{padding:1.4rem;background:#1a2329;border:1px solid #35434c;border-radius:18px;min-width:0}}
aside{{margin:2rem 0}}h2{{margin:0;font-size:1.2rem}}pre{{overflow:auto;background:#101519;padding:1em;border-radius:10px}}
code{{overflow-wrap:anywhere;color:#b4cbe6}}ul{{padding:0}}li{{display:flex;justify-content:space-between;flex-wrap:wrap}}
</style><b>niruxx / packages</b><h1>Linux packages</h1>
Select your distribution. Package names link to the exact upstream source.
<aside><b>Verify the signing key first</b>
<p>Compare the full fingerprint with a separate announcement from niruxx. Stop if it differs.</p>
<code>{escape(fingerprint)}</code><pre>curl -fsSLo niruxx.asc {base}/keys/niruxx.asc
gpg --show-keys --fingerprint niruxx.asc</pre></aside>
<main>{''.join(sections)}</main><p><a href="snapshot.json">Snapshot manifest</a> ·
<a href="https://github.com/niruxx/repository">Packaging source</a></p></html>"""
