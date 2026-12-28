# Upstream has no RPM for this release. Install the files its Arch package has.
Name:           flamenco-shell
Version: @VERSION@
Release: @REV@%{?dist}
Summary:        Quickshell desktop shell for Umbriel, niri and Hyprland
License:        LicenseRef-Flamenco AND Apache-2.0 AND OFL-1.1 AND MIT
URL:            https://github.com/niruxx/Flamenco
Source0: source.tar.gz
BuildArch:      noarch
BuildRequires:  make python3 python3-pillow python3-gobject
Requires:       python3 >= 3.10
Requires:       python3-gobject python3-pillow
Requires:       qt6-qtdeclarative qt6-qtmultimedia
Requires:       bubblewrap procps-ng adwaita-icon-theme
Recommends:     quickshell
Recommends:     (umbriel or niri or hyprland or sway or mango)
Recommends:     clamav qt6-qtimageformats xsettingsd xrandr xrdb

%description
Includes the Flamenco launcher, panels, settings, CLI and bundled fonts.
Running the desktop requires Quickshell and a supported compositor: Umbriel,
niri, Hyprland, Sway or Mango. Install those separately if missing from your
distribution.

%prep
%autosetup -n @ROOT@

%build

%install
startdir=$PWD/packaging/arch
pkgdir=%{buildroot}
. "$startdir/PKGBUILD"
package

%check
make check

%files
%{_bindir}/flamenco
%{_datadir}/flamenco-shell/
%{_datadir}/applications/flamenco-settings.desktop
%{_datadir}/icons/hicolor/scalable/apps/flamenco-settings.svg
%{_datadir}/sounds/flamenco/
%{_datadir}/fonts/flamenco-shell/
%license %{_datadir}/licenses/flamenco-shell/
%doc %{_datadir}/doc/flamenco-shell/
