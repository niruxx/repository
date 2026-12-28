"""Render only the packages present in the verified snapshot."""
from html import escape
import json
from pathlib import Path
from build import catalog
from metadata import identity
import installer

WEB = Path(__file__).with_name('web')
DISTROS = {'arch': 'Arch Linux', 'fedora': 'Fedora 45'}
TOKAMAK = ('Tokamak', 'Plasma session', 'Niccolò Venerandi’s redesign of KDE Plasma as a separate login session. Your normal Plasma stays installed and keeps its own settings.')
APPS = {
    'flamenco-shell': ('Flamenco Shell', 'Desktop shell', 'A Quickshell desktop for Umbriel, Niri and Hyprland, with a panel, quick settings, notifications and a lock screen.'),
    'flamenco-greeter': ('Flamenco Greeter', 'Login screen', 'A Wayland login screen for greetd that shares the theme and widgets of Flamenco Shell. Preview it before changing your login service.'),
    'biri': ('Biri', 'Wayland compositor', 'Biri is a fork of Niri maintained by <a href="https://github.com/barrulus/biri">barrulus</a>. This package comes from <a href="https://github.com/niruxx/biri">niruxx’s fork of Biri</a>, which adds gaming and remote play improvements.'),
    'athena': ('Athena', 'Package manager', 'Search, install, update and remove software from your distribution, Flatpak and Snap in one Qt app. On Arch Linux it also builds AUR packages.'),
    'channex': ('Channex', 'Imageboard browser', 'Browse imageboards and boorus, follow threads and view media in a native Qt 6 app.'),
    'orbits': ('Orbits', 'Desktop appearance', 'Discover wallpapers, fonts and themes, recolor your apps, design your login screen and save it all as a Look. Works with KDE Plasma, GNOME and more.'),
    'kwin-effect-rounded-corners': ('KDE Rounded Corners', 'KWin effect', 'A KDE Plasma 6 KWin desktop effect that rounds window corners and optionally adds outlines with minimal performance impact.'),
    'plasma6-wallpapers-kinora': ('Kinora', 'Plasma wallpaper', 'Play local videos and animated GIFs as your KDE Plasma 6 wallpaper. Playback pauses behind maximized windows and the lock screen to save power.'),
    'tokamak-kde-session-self-contained': TOKAMAK,
    'tokamak-kde-session': TOKAMAK,
    'nightowls-keyring': ('NightOwls Keyring', 'Repository keys', 'Keeps the NightOwls public signing certificate current through Pacman. For a first install, open Set up repository to establish trust.'),
}


TOKAMAK_SHOTS = ('docs/screenshots', [('tokamak-light', 'Tokamak light'), ('tokamak-dark', 'Tokamak dark')])
SHOTS = {
    'athena': ('docs/screenshots', [('home', 'Software home'), ('discover', 'Discover software'), ('updates', 'Available updates')]),
    'flamenco-shell': ('docs/screenshots', [('desktop', 'Desktop'), ('control-center', 'Control center'), ('launcher', 'Launcher')]),
    'flamenco-greeter': ('docs/screenshots', [('login-dark', 'Login screen'), ('session-picker', 'Session picker'), ('widgets', 'Widgets')]),
    'biri': ('docs/wiki/img', [('fullscreen-window-in-overview', 'Window overview'), ('blur', 'Blur effect'), ('focus-ring', 'Focus ring')]),
    'channex': ('screenshots', [('thread', 'Thread view'), ('catalog', 'Board catalog'), ('viewer', 'Media viewer')]),
    'orbits': ('docs/images', [('looks.webp', 'Saved Looks'), ('kde-store.webp', 'KDE Store wallpapers'), ('login-screen.webp', 'Login screen editor')]),
    'tokamak-kde-session-self-contained': TOKAMAK_SHOTS,
    'tokamak-kde-session': TOKAMAK_SHOTS,
}
# Screenshots that are not in the published commit, because they were taken after the release
# or because the site is rendered while an older version is still the published one.
SHOT_COMMITS = {
    'athena': '616639ffa72d3e081ec740e8afd89df3068423a8',
    'orbits': 'd380fc140f1cf3ac7072c96118157c3c006035ae',
}


def gallery(name, title, commit):
    if name == 'nightowls-keyring':
        return '<details><summary>Keyring files</summary><pre>/usr/share/pacman/keyrings/\n  nightowls.gpg\n  nightowls-trusted\n  nightowls-revoked</pre></details>'
    if name not in SHOTS:
        return ''
    commit = SHOT_COMMITS.get(name, commit)
    folder, shots = SHOTS[name]
    repo = catalog['apps'][name]['repo']
    links = []
    for stem, label in shots:
        file = stem if '.' in stem else stem + '.png'
        src = f'https://raw.githubusercontent.com/{repo}/{commit}/{folder}/{file}'
        links.append(f'<a href="{src}" target="_blank" rel="noopener noreferrer">'
                     f'<img loading="lazy" decoding="async" referrerpolicy="no-referrer" src="{src}" alt="{title} — {label}">'
                     f'<span>{label} ↗</span></a>')
    return '<div class="shots">' + ''.join(links) + '</div>'


def changes(name, version):
    """Release highlights, only while the version they describe is the published one."""
    path = Path('packages', name, 'changes.json')
    if not path.exists():
        return ''
    notes = json.loads(path.read_text())
    if notes['version'] != version:
        return ''
    items = ''.join(f'<li>{escape(text)}</li>' for text in notes['changes'])
    return (f'<div class="changes"><h3>What’s new in {escape(version.replace("-rc", " RC"))}</h3>'
            f'<time datetime="{notes["date"]}">{notes["date"]}</time><ul>{items}</ul>'
            f'<a href="{escape(notes["url"])}">All changes ↗</a></div>')


def bootstrap(base, fingerprint):
    sha = catalog['apps']['nightowls-keyring']['sha256']
    return (WEB / 'arch-bootstrap.sh').read_text().strip().replace(
        '@BASE@', base).replace('@SHA256@', sha).replace('@FINGERPRINT@', fingerprint)


def snippet(text):
    return f'<div class="snippet"><pre>{escape(text)}</pre><button class="copy" aria-label="Copy to clipboard">Copy</button></div>'


def setup(target, base, fingerprint):
    if target == 'arch':
        return ('<p>Append once to <code>/etc/pacman.conf</code>. If you already use the previous repository, rename its section instead of adding a second one.</p>' +
                snippet(f'[nightowls]\nSigLevel = Required DatabaseRequired\nServer = {base}/arch/$arch') +
                '<h3>3. Install the keyring</h3><p>Run this Bash block once. It checks the certificate checksum before locally trusting the fingerprint and installing the keyring. No saved key file is required.</p>' +
                snippet(bootstrap(base, fingerprint)))
    return snippet('sudo install -Dm644 nightowls.asc /etc/pki/rpm-gpg/nightowls.asc') + (
            '<p>Save as <code>/etc/yum.repos.d/nightowls.repo</code>. Check each import fingerprint.</p>'
        ) + snippet(f"""[nightowls]
name=NightOwls
baseurl={base}/fedora/$releasever/$basearch/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/nightowls.asc""")


def icon(key):
    return f'<svg class="icon" aria-hidden="true" viewBox="0 0 32 32"><use href="#i-{key}"/></svg>'


def workspace(target, apps, base, fingerprint):
    listing, panels = [], []
    for name in sorted(apps, key=lambda n: list(APPS).index(n) if n in APPS else len(APPS)):
        item = apps[name]
        title, kind, about = APPS.get(name, (name, 'Application', ''))
        native = item.get('native') or identity(name, target, item['version'], item['revision'])[1]
        url = 'https://github.com/' + catalog['apps'][name]['repo'] + '/tree/' + item['commit']
        # Some release candidates are published as regular GitHub releases, without the preview flag.
        preview = '<small>Preview</small>' if item.get('preview') or '-rc' in item['version'] else ''
        badge = f'<span class="badge {name}">{icon(name)}</span>'
        active = not listing
        short = title.removeprefix('Flamenco ').removeprefix('NightOwls ').removeprefix('KDE ')
        listing.append(f"""<button data-app="{name}" aria-pressed="{str(active).lower()}">{badge}
            <span class="full">{title}<em>{kind}</em></span><span class="short">{short}</span><span class="arrow">›</span></button>""")
        note = ''
        if name == 'biri':
            note = 'Conflicts with Niri. Review the proposed replacement before confirming. Use a separate session when switching compositors.'
        if name.startswith('flamenco-'):
            note = 'Requires Quickshell and a Wayland compositor.'
            if name == 'flamenco-shell' and target == 'fedora':
                note += ' Fedora 45 packages Niri, Sway and Mango, but not Umbriel or Hyprland.'
            if name == 'flamenco-greeter':
                note += ' Installs Flamenco Shell and greetd. Run <code>flamenco-greeter preview</code> before enabling it.'
        if name == 'kwin-effect-rounded-corners':
            note = 'Requires KDE Plasma 6 and the exact KWin version this package was built against. Enable it in System Settings → Window Management → Desktop Effects → Rounded Corners.'
            note += ' Conflicts with <code>' + ('kwin-effect-rounded-corners-git' if target == 'arch' else 'kwin-effect-roundcorners') + '</code>.'
        if name == 'plasma6-wallpapers-kinora':
            note = 'Requires KDE Plasma 6. Right-click the desktop, open Configure Desktop and Wallpaper and choose Kinora as the wallpaper type. If it is missing, or after an update, run <code>systemctl --user restart plasma-plasmashell.service</code>.'
        if name.startswith('tokamak-'):
            url = 'https://invent.kde.org'
            note = ('Requires KDE Plasma 6. This is an unofficial package of a development build that gets no security fixes. Large download. '
                    'After installing, log out and choose Tokamak in the session menu of the login screen.')
        if target == 'fedora' and name == 'biri':
            note += ' RPM built for Fedora 44.'
        packages = ('quickshell ' if name.startswith('flamenco-') and target != 'arch' else '') + name
        cmd = {'arch': 'sudo pacman -Syu nightowls/', 'fedora': 'sudo dnf --refresh install '}[target]
        extra = f'<aside>{note}</aside>' if note else ''
        panels.append(f"""<article data-panel="{name}" {'' if active else 'hidden'}>
            <div class="heading">{badge}<div><h2>{title} {preview}</h2><code>{escape(native)}</code></div></div>
            <p>{about}</p>{extra}
            <div class="action"><strong>Install</strong><button class="setup">Set up repository ↗</button></div>
            {snippet(cmd + packages)}
            {gallery(name, title, item['commit'])}
            {changes(name, item['version'])}
            <div class="links"><a href="{url}">Source code ↗</a><a href="https://github.com/{catalog['apps'][name]['repo']}/releases">Releases ↗</a></div>
            </article>""")
    effect = ('Arch runs a full system upgrade and installs nightowls-keyring.' if target == 'arch'
              else 'This adds the signed source and refreshes package metadata. No apps are installed.')
    download = '' if target == 'arch' else snippet(
        f'curl -fsSLo nightowls.asc {base}/keys/nightowls.asc\ngpg --show-keys --fingerprint nightowls.asc')
    return f"""<section data-target="{target}">
    <div class="list"><div class="caption">Packages <span>{len(listing)}</span></div>{''.join(listing)}</div>
    <div class="detail">{''.join(panels)}</div>
    <dialog><form method="dialog"><button aria-label="Close">×</button></form>
    <h2>Set up {DISTROS[target]}</h2>
    <p>Paste this command into a terminal with Bash, curl and sudo. {effect}</p>
    {snippet(installer.command(target, base))}
    <p>The command checks the <a href="https://github.com/niruxx/repository/blob/main/scripts/setup.sh">installer</a> before running it. Confirm the fingerprint independently before answering yes.</p>
    <code>{escape(fingerprint)}</code>
    <details><summary>Manual setup</summary>
    <h3>1. Verify the signing key</h3>
    {download}
    <p>Compare the complete primary fingerprint with an independent announcement from the maintainer. The certificate still displays “niruxx Linux Packages”. Stop if you cannot verify it.</p>
    {snippet(fingerprint)}
    <h3>2. Add the repository</h3>{setup(target, base, fingerprint)}
    </details>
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
