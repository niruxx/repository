"""Render only the packages present in the verified snapshot."""
from html import escape
from pathlib import Path
from build import catalog
from metadata import identity

WEB = Path(__file__).with_name('web')
DISTROS = {'arch': 'Arch Linux', 'debian': 'Debian 13', 'fedora': 'Fedora 45', 'ubuntu': 'Ubuntu 26.04'}
APPS = {
    'flamenco-shell': ('Flamenco Shell', 'Desktop shell', 'A Quickshell desktop for Niri and Hyprland, with a panel, quick settings, notifications and a lock screen.'),
    'flamenco-greeter': ('Flamenco Greeter', 'Login screen', 'A Wayland login screen for greetd that shares the theme and widgets of Flamenco Shell. Preview it before changing your login service.'),
    'biri': ('Biri', 'Wayland compositor', 'Biri is a fork of Niri maintained by <a href="https://github.com/barrulus/biri">barrulus</a>. This package comes from <a href="https://github.com/niruxx/biri">niruxx’s fork of Biri</a>, which adds gaming and remote play improvements.'),
    'channex': ('Channex', 'Imageboard browser', 'Browse boards, follow threads and view media in a native GTK 4 and libadwaita app.'),
    'orbits': ('Orbits', 'Desktop appearance', 'Discover wallpapers and fonts, preview color palettes and save your desktop style as a Look.'),
}


def snippet(text):
    return f'<div class="snippet"><pre>{escape(text)}</pre><button class="copy" aria-label="Copy to clipboard">Copy</button></div>'


def setup(target, base, fingerprint):
    suite = catalog['targets'][target][1]
    if target == 'arch':
        return '<p>Import and locally sign the verified key.</p>' + snippet(
            f'sudo pacman-key --add niruxx.asc\nsudo pacman-key --lsign-key {fingerprint}'
        ) + '<p>Append once to <code>/etc/pacman.conf</code>.</p>' + snippet(
            f'[niruxx]\nSigLevel = Required DatabaseRequired\nServer = {base}/arch/$arch')
    if target == 'fedora':
        return snippet('sudo install -Dm644 niruxx.asc /etc/pki/rpm-gpg/niruxx.asc') + (
            '<p>Save as <code>/etc/yum.repos.d/niruxx.repo</code>. Check each import fingerprint.</p>'
        ) + snippet(f"""[niruxx]
name=niruxx Linux packages
baseurl={base}/fedora/$releasever/$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/niruxx.asc""")
    return snippet('sudo install -Dm644 niruxx.asc /etc/apt/keyrings/niruxx.asc') + (
        '<p>Save as <code>/etc/apt/sources.list.d/niruxx.sources</code>.</p>'
    ) + snippet(f"""Types: deb
URIs: {base}/{target}/
Suites: {suite}
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/niruxx.asc""") + snippet('sudo apt update')


def icon(key):
    return f'<svg class="icon" aria-hidden="true" viewBox="0 0 32 32"><use href="#i-{key}"/></svg>'


def workspace(target, apps, base, fingerprint):
    listing, panels = [], []
    for name in sorted(apps, key=lambda n: list(APPS).index(n) if n in APPS else len(APPS)):
        item = apps[name]
        title, kind, about = APPS.get(name, (name, 'Application', ''))
        native = item.get('native') or identity(name, target, item['version'], item['revision'])[1]
        url = 'https://github.com/' + catalog['apps'][name]['repo'] + '/tree/' + item['commit']
        preview = '<small>Preview</small>' if item.get('preview') else ''
        badge = f'<span class="badge {name}">{icon(name)}</span>'
        active = not listing
        short = title.removeprefix('Flamenco ')
        listing.append(f"""<button data-app="{name}" aria-pressed="{str(active).lower()}">{badge}
            <span class="full">{title}<em>{kind}</em></span><span class="short">{short}</span><span class="arrow">›</span></button>""")
        note = ''
        if name == 'biri':
            note = 'Conflicts with Niri. Review the proposed replacement before confirming. Use a separate session when switching compositors.'
        if name.startswith('flamenco-'):
            note = 'Requires Quickshell and a Wayland compositor.'
            if target == 'debian':
                note += ' Enable <a href="https://backports.debian.org/Instructions/">trixie-backports</a> for Quickshell first.'
            if name == 'flamenco-greeter':
                note += ' Installs Flamenco Shell and greetd. Run <code>flamenco-greeter preview</code> before enabling it.'
        if target == 'fedora' and name in ('channex', 'biri'):
            note += ' RPM built for Fedora ' + ('43' if name == 'channex' else '44') + '.'
        packages = ('quickshell ' if name.startswith('flamenco-') and target != 'arch' else '') + name
        cmd = {'arch': 'sudo pacman -Syu niruxx/', 'fedora': 'sudo dnf --refresh install '}.get(target, 'sudo apt install ')
        extra = f'<aside>{note}</aside>' if note else ''
        panels.append(f"""<article data-panel="{name}" {'' if active else 'hidden'}>
            <div class="heading">{badge}<div><h2>{title} {preview}</h2><code>{escape(native)}</code></div></div>
            <p>{about}</p>{extra}
            <div class="action"><strong>Install</strong><button class="setup">Set up repository ↗</button></div>
            {snippet(cmd + packages)}
            <div class="links"><a href="{url}">Source code ↗</a><a href="{url.split('/tree/')[0]}/releases">Releases ↗</a></div>
            </article>""")
    return f"""<section data-target="{target}">
    <div class="list"><div class="caption">Packages <span>{len(listing)}</span></div>{''.join(listing)}</div>
    <div class="detail">{''.join(panels)}</div>
    <dialog><form method="dialog"><button aria-label="Close">×</button></form>
    <h2>Set up {DISTROS[target]}</h2>
    <h3>1. Verify the signing key</h3>
    {snippet(f'curl -fsSLo niruxx.asc {base}/keys/niruxx.asc' + chr(10) + 'gpg --show-keys --fingerprint niruxx.asc')}
    <p>Compare the complete primary fingerprint with an independent announcement from niruxx. Stop if you cannot verify it.</p>
    {snippet(fingerprint)}
    <h3>2. Add the repository</h3>{setup(target, base, fingerprint)}
    <p>Return to the package browser and run the install command for your selection.</p>
    </dialog></section>"""


def render(active, base, fingerprint):
    tabs, content = [], []
    for target, label in DISTROS.items():
        if not active.get(target):
            continue
        tabs.append(f'<button data-tab="{target}" aria-pressed="{str(not tabs).lower()}">{icon(target)}{label}</button>')
        content.append(workspace(target, active[target], base, fingerprint))
    template = (WEB / 'index.html').read_text()
    for marker, value in [('CSS', (WEB / 'style.css').read_text()), ('ICONS', (WEB / 'icons.svg').read_text()),
                          ('JS', (WEB / 'app.js').read_text()), ('TABS', ''.join(tabs)),
                          ('PANELS', ''.join(content)), ('FINGERPRINT', escape(fingerprint))]:
        template = template.replace('@@' + marker + '@@', value)
    return template
