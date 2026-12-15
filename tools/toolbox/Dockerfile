# Terminal d'équipe — a Linux shell in the browser (ttyd) with the CTF toolkit
# pre-installed, for players on locked-down laptops. Built natively on arm64.
#
# Isolation: NO repository, flags or challenge source mounted. It only reaches
# the challenge services over the LAN. Every player logs in with a pseudo and
# password and gets their OWN Unix user (named after the pseudo) with a private,
# persistent home and a tmux session that survives a closed tab or lost
# Wi-Fi: see shell.sh. ttyd itself runs as root so it can switch to the
# player's user, but docker-compose.yml drops every capability except
# SETUID/SETGID/CHOWN/KILL (SYS_ADMIN/SETPCAP too, but only for toolbox-init,
# which drops them before ttyd starts), sets no-new-privileges and a read-only
# root filesystem; the players' shells have no capabilities at all.
#
# Every tool a hint or the hub's Outils tile names must exist here:
# tests/test_toolbox_consistency.py checks the names, selftest.sh checks the
# built image (`docker compose run --rm toolbox selftest`).

# --- Stage 1: John the Ripper "jumbo" ---------------------------------------
# Debian's `john` package is the core build: no raw-md5, no HMAC-SHA256 (JWT),
# no zip2john. Jumbo is what every CTF guide assumes, so build it from a pinned
# bleeding-jumbo commit. Takes a while on a Pi 5: do it during prep, online.
FROM debian:bookworm-slim AS john
ARG JOHN_COMMIT=ea6b98c095559785903a10d51c47d90aafcc52c8
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates git build-essential pkg-config \
        libssl-dev zlib1g-dev libbz2-dev libgmp-dev \
    && rm -rf /var/lib/apt/lists/*
RUN set -eu; \
    git init -q /opt/src && cd /opt/src; \
    git fetch -q --depth 1 https://github.com/openwall/john.git "${JOHN_COMMIT}"; \
    git checkout -q FETCH_HEAD; \
    cd src; \
    # System-wide mode, like Debian's package: binaries and .conf in /opt/john
    # (read-only), the player's pot and session files in ~/.john.
    ./configure --disable-opencl --with-systemwide \
        CFLAGS="-O2 -DJOHN_SYSTEMWIDE_EXEC='\"/opt/john\"' -DJOHN_SYSTEMWIDE_HOME='\"/opt/john\"'" \
        >/dev/null; \
    make -s clean && make -sj"$(nproc)" >/dev/null; \
    mkdir -p /opt/john && cp -a ../run/. /opt/john/; \
    rm -rf /opt/src

# --- Stage 2: the player toolbox --------------------------------------------
FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

# CLI toolkit used across the challenges (triage, carving, filesystem forensics,
# exif, pcap, cracking, git, http). Build-time apt/pip/download needs internet,
# do it during prep.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl wget git python3 python3-pip \
        file binwalk foremost sleuthkit pngcheck libimage-exiftool-perl \
        hashcat pocl-opencl-icd ocl-icd-libopencl1 \
        libssl3 zlib1g libbz2-1.0 libgmp10 libgomp1 \
        tshark binutils \
        unzip xxd jq nano less openssh-client tmux socat \
    && rm -rf /var/lib/apt/lists/*

# John jumbo from stage 1. john finds its .conf next to the binary; the *2john
# helpers (zip2john, ...) are on PATH too.
COPY --from=john /opt/john /opt/john
RUN set -eu; \
    ln -s /opt/john/john /usr/local/bin/john; \
    for t in zip2john rar2john; do ln -s /opt/john/$t /usr/local/bin/$t; done

# ttyd: static binary (serves the shell over HTTP). arm64 on the Pi; the
# x86_64 build is picked automatically when building on an x86 laptop.
ARG TARGETARCH
RUN case "$TARGETARCH" in amd64) a=x86_64 ;; *) a=aarch64 ;; esac \
    && curl -fsSL -o /usr/local/bin/ttyd \
        "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.$a" \
    && chmod +x /usr/local/bin/ttyd

# ffuf: web fuzzer (IDOR id-walk on 04, directory/parameter recon). Single Go
# binary; ffuf's release arch names match Docker's TARGETARCH (amd64/arm64).
RUN case "$TARGETARCH" in amd64) a=amd64 ;; *) a=arm64 ;; esac \
    && curl -fsSL "https://github.com/ffuf/ffuf/releases/download/v2.1.0/ffuf_2.1.0_linux_$a.tar.gz" \
        | tar -xz -C /usr/local/bin ffuf \
    && chmod +x /usr/local/bin/ffuf

# git-dumper + PyJWT helpers + jwt_tool's own requirements.
RUN pip3 install --no-cache-dir --break-system-packages \
        git-dumper pyjwt requests termcolor cprint pycryptodomex ratelimit

# jwt_tool (not on PyPI): pinned commit, wrapped as a command.
ARG JWT_TOOL_COMMIT=3bc7407cf2222d6a821dcc19c776e5a1b1cb9a9b
RUN set -eu; \
    git init -q /opt/jwt_tool && cd /opt/jwt_tool; \
    git fetch -q --depth 1 https://github.com/ticarpi/jwt_tool.git "${JWT_TOOL_COMMIT}"; \
    git checkout -q FETCH_HEAD && rm -rf .git
COPY jwt_tool.sh /usr/local/bin/jwt_tool

# One Unix user per player (uid 2001..2024) whose NAME is the player's pseudo,
# home /work/<pseudo>. /work itself is root-owned 0711: players can enter their
# own home but cannot list the others. docker-compose.yml mounts the
# toolbox-data volume there (a new volume starts as a copy of this empty, 0711
# directory).
RUN mkdir -p /work /etc/toolbox && chmod 0711 /work
COPY shell.sh /usr/local/bin/player-shell
COPY grab.sh /usr/local/bin/grab
COPY bashrc tmux.conf /etc/toolbox/
COPY init.sh /usr/local/bin/toolbox-init
COPY selftest.sh /usr/local/bin/selftest
RUN chmod 0755 /usr/local/bin/player-shell /usr/local/bin/grab /usr/local/bin/toolbox-init \
        /usr/local/bin/selftest /usr/local/bin/jwt_tool \
    && ln -s player-shell /usr/local/bin/toolbox-admin \
    && chmod 0644 /etc/toolbox/bashrc /etc/toolbox/tmux.conf

# Players' Unix names follow their pseudos, so passwd/group are rebuilt at run
# time (read-only image): the system accounts are kept here as a base, and
# /etc/passwd + /etc/group point to the copies toolbox-init / player-shell
# write on the volume (/work/.etc, world-readable like any /etc/passwd).
# Keep this the LAST step that needs user names at build time.
RUN cp /etc/passwd /etc/toolbox/passwd.base && cp /etc/group /etc/toolbox/group.base \
    && ln -sf /work/.etc/passwd /etc/passwd && ln -sf /work/.etc/group /etc/group

# Curated wordlists for john / hashcat (challenges 09 and 10): short on purpose, so a
# crack finishes in seconds on the Pi. World-readable; root-owned so players cannot edit them.
COPY wordlists/sap_default.txt wordlists/jwt_secrets.txt /usr/share/wordlists/
RUN chmod 644 /usr/share/wordlists/sap_default.txt /usr/share/wordlists/jwt_secrets.txt

WORKDIR /work
EXPOSE 7681

# -W = writable (accept keyboard input), -O = refuse WebSockets from another
# origin, -m 20 = at most 20 terminals. Each client lands in player-shell,
# which logs the player in. (docker-compose.yml repeats this command.)
# toolbox-init runs first: it hides each player's processes from the others
# (/proc hidepid), then drops the capabilities that needed, and starts ttyd.
ENTRYPOINT ["/usr/local/bin/toolbox-init"]
CMD ["ttyd", "-p", "7681", "-W", "-O", "-m", "20", "/usr/local/bin/player-shell"]
