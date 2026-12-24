%global debug_package %{nil}

Name:           kwin-effect-rounded-corners
Version:        @VERSION@
Release:        @REV@%{?dist}
Summary:        KDE KWin effect to round the corners of windows
License:        GPL-3.0-or-later
URL:            https://github.com/niruxx/KDE-Rounded-Corners
Source0:        source.tar.gz

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  gettext
BuildRequires:  extra-cmake-modules
BuildRequires:  kf6-rpm-macros
BuildRequires:  qt6-qtbase-devel
BuildRequires:  qt6-qtbase-private-devel
BuildRequires:  kf6-kconfigwidgets-devel
BuildRequires:  kf6-kcmutils-devel
BuildRequires:  kf6-ki18n-devel
BuildRequires:  kf6-kwindowsystem-devel
BuildRequires:  libepoxy-devel
BuildRequires:  libxcb-devel
BuildRequires:  libdrm-devel
BuildRequires:  wayland-devel
BuildRequires:  kwin-devel

Conflicts:      kwin-effect-roundcorners

# The effect loads only in the KWin version it was built against, so the package requires that version.
%global kwin_version %(rpm -q --qf '%%{VERSION}' kwin-devel 2>/dev/null | grep -v 'not installed')
%if "%{kwin_version}" != ""
Requires:       kwin%{?_isa} = %{kwin_version}
%endif

%description
KDE Rounded Corners is a desktop effect for KWin that smoothly rounds
the corners of all windows and optionally adds an outline, with
minimal impact on performance.

%prep
%setup -q -n @ROOT@

%build
%cmake_kf6 -DBUILD_TESTING=OFF
%cmake_build

%install
%cmake_install

%files
%license LICENSE
%doc README.md
%dir %{_kf6_qtplugindir}/kwin
%dir %{_kf6_qtplugindir}/kwin/effects
%dir %{_kf6_qtplugindir}/kwin/effects/configs
%dir %{_kf6_qtplugindir}/kwin/effects/plugins
%dir %{_kf6_datadir}/kwin
%dir %{_kf6_datadir}/kwin/shaders
%{_kf6_qtplugindir}/kwin/effects/configs/kwin_shapecorners_config.so
%{_kf6_qtplugindir}/kwin/effects/plugins/kwin4_effect_shapecorners.so
%{_kf6_datadir}/kwin/shaders/shapecorners.frag
%{_kf6_datadir}/kwin/shaders/shapecorners_core.frag
%{_kf6_datadir}/locale/*/LC_MESSAGES/kcmcorners.mo*
