FROM docker.io/library/debian:trixie
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 ca-certificates gnupg makepkg pacman-package-manager libarchive-tools \
    zstd rpm createrepo-c reprepro gettext-base && useradd -m publisher
USER publisher
WORKDIR /home/publisher
ENV GNUPGHOME=/home/publisher/.gnupg
RUN mkdir -m700 .gnupg .rpmdb && echo "%_dbpath /home/publisher/.rpmdb" > .rpmmacros && rpm --initdb
