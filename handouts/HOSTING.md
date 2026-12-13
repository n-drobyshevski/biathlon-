# Hosting on a Raspberry Pi 5 (4 GB) + travel router

This CTF is sized to run comfortably on a Pi 5 with 4 GB RAM on an **isolated,
offline** network created by a travel router (GL.iNet, TP-Link, etc.).

## Why offline

The web and SAP challenges are **deliberately vulnerable**. Keep them off the
public internet:

- Put the Pi and all players on the travel router's LAN/Wi-Fi.
- **Disable the router's WAN/uplink** (or just don't plug it in). Players don't
  need internet for any challenge — handouts and the scoreboard are local.
  No online tools are needed even for cracking: 09/10 are solvable fully offline
  with the provided `wordlist.txt` plus the on-Pi browser toolbox (see
  "Browser toolbox" below).
- Give the Pi a static lease, e.g. `192.168.8.2`. Players start at
  `http://192.168.8.2:8080` (the cellule de crise), which links every challenge
  (`:8001` … `:8014`) and serves the handouts. Replace `<CTF-HOST>` in the
  challenge READMEs / scoreboard with that IP.

> Players who can't join a local LAN (corporate laptops with always-on
> Zscaler, etc.): see [`../CLOUDFLARE.md`](../CLOUDFLARE.md) for the
> **optional** online mode. The vulnerable services stay off the open internet
> behind a Cloudflare Tunnel and a Cloudflare Access login, with no egress.

## Setup

```bash
# Raspberry Pi OS (64-bit) — confirm arm64
uname -m   # aarch64

# Docker
curl -fsSL https://get.docker.com | sh      # (do this once, with internet, BEFORE the event)
sudo usermod -aG docker "$USER" && newgrp docker

# then, on the event network (offline is fine once images are built):
cd biathlon-
./scripts/gen-flags.sh
docker compose up -d --build
./scripts/build-handouts.sh
# then the scoreboard: python3 scripts/ctfd-setup.py --host <PiIP>  (sets CTFd up, see scoreboard/README.md)
```

> Build the images **once while you still have internet** (the base
> `python:3.12-slim` and `pip`/`apt` packages download then). After that the
> whole thing runs offline.

## Browser toolbox (for locked-down / corporate laptops)

Players on managed laptops often can't install anything (no admin rights, EDR,
a blocked terminal, download scanning). They don't have to: two extra services
run **on the Pi** and are driven entirely from a browser.

- **CyberChef** — `http://<PiIP>:8090`. A static, 100% client-side app: base64,
  EXIF, unzip (including password-protected), file carving ("Extract Files"),
  MD5, and JWT decode/sign/verify. Covers 02, 03, 05, 07, 09, 10 and 13 with no
  install. Stateless — one shared instance, nothing to isolate between players.
- **Terminal d'équipe (ttyd)** — `http://<PiIP>:8091`. A Linux shell in the
  browser with every tool a hint names: `git-dumper`, `john` (jumbo build, with
  `zip2john`), `hashcat`, `jwt_tool`, `ffuf`, `binwalk`, `foremost`, Sleuth Kit
  (`fls`, `icat`), `pngcheck`, `file`, `exiftool`, `tshark`, `curl`, `python3`.
  `tests/test_toolbox_consistency.py` keeps hints, the hub tile and the image in
  step. The catch-all; in practice only **11** (dump a `.git`) really needs
  a shell. **Each player logs in with a pseudo and a password** (created the
  first time, ideally the same pseudo as on CTFd) and gets their own Unix
  user **named after the pseudo** (`whoami` prints it; 24 seats, uid 2001 to
  2024, pseudos like `root` or `1234` are refused), a private home
  `/work/<pseudo>` and a
  `tmux` session. Closing the tab, losing the Wi-Fi or switching laptops only
  detaches it: logging in again brings back the same session, running
  programs and files. Homes are on the `toolbox-data` volume, so they also
  survive a restart of the container or the Pi. Players cannot read each
  other's files, kill each other's processes, or plant commands in each
  other's shell. A wrong password just says so (no lockout).
  Per player: 64 processes, 300 MB per file, 300 MB of home; a watchdog ends
  (without deleting anything) a session stuck in a fork bomb or still growing
  past the quota. The container has **no repository, flags or challenge
  source mounted**, a read-only image, and the whole thing is capped
  (`mem_limit 1536m`, `cpus 2.0`, `pids 1024`, at most 20 terminals).
  Players cannot even see each other's processes or command lines: at start,
  `toolbox-init` remounts `/proc` with `hidepid`, then drops the capabilities
  that needed (`SYS_ADMIN`, `SETPCAP`) before ttyd starts, so no player shell
  ever has them. `/tmp` is writable but not listable. On a host whose Docker
  applies its default AppArmor profile (check:
  `cat /sys/module/apparmor/parameters/enabled`), that remount is refused:
  the terminal works the same, command lines are just visible again, and
  `docker compose logs toolbox` / `toolbox-admin liste` say so. Note that
  `docker compose exec toolbox ...` (organizer only) still runs with
  `SYS_ADMIN`: only people with access to the Pi's Docker can do that.

  Organizer commands (forgotten password, list, delete):
  ```bash
  docker compose exec toolbox toolbox-admin liste            # pseudos, disk use, processes
  docker compose exec toolbox toolbox-admin mdp <pseudo>     # forget the password (files kept)
  docker compose exec toolbox toolbox-admin supprimer <pseudo>   # delete the account and its files
  ```

Both link from the cellule de crise's **Outils** tab and auto-point at the Pi's
IP. Override the addresses with `CYBERCHEF_URL` / `TERMINAL_URL` on the `hub`
service if you host them elsewhere.

**Build both while you still have internet**, same as the challenge images.
`docker compose up -d --build` builds them locally (arm64):

- `cyberchef` downloads a pinned CyberChef release and checks its SHA-256. To
  build with no network, drop a release zip in as `tools/cyberchef/cyberchef.zip`
  first; it is then used as-is (see `tools/cyberchef/README.md`).
- `toolbox` pulls its `apt`/`pip` tools, `ttyd`, `jwt_tool`, and compiles John
  the Ripper jumbo from a pinned commit. Debian's own `john` is the core build,
  which cannot crack Raw-MD5 or JWT. The compile takes a few minutes on a Pi 5.

Then check the terminal has everything the hints use:

```bash
docker compose run --rm toolbox selftest     # ends with "Tout est prêt."
```

## Turn on memory limits (Raspberry Pi OS, once)

Raspberry Pi OS boots with the kernel's **memory cgroup off**. Docker then
prints `Your kernel does not support memory limit capabilities ... Limitation
discarded` and silently **ignores every `mem_limit`** in `docker-compose.yml`:
one player's hashcat run or SSTI payload can then eat the whole Pi, and the
kernel picks what to kill (possibly CTFd). Turn it on once:

```bash
F=/boot/firmware/cmdline.txt; [ -f "$F" ] || F=/boot/cmdline.txt   # Bookworm / older
grep -q cgroup_enable=memory "$F" \
  || sudo sed -i '1 s/$/ cgroup_enable=memory cgroup_memory=1/' "$F"
cat "$F"                      # must still be ONE line
sudo reboot
```

After the reboot, recreate the containers (limits are applied when a
container is created, so the ones made before still have none) and check:

```bash
docker compose up -d --force-recreate
./scripts/check-pi.sh          # read-only: prints OK / FIX lines
```

## Resource budget (4 GB)

| Component | Approx RAM |
|-----------|-----------|
| 7 challenge containers + the hub + the file share (gunicorn, 2 workers each; capped at 256 MB / 0.5 CPU each) | ~0.6–0.9 GB actual |
| War Room (gunicorn, 1 worker, capped at 64 MB) | ~40 MB |
| CTFd (in docker-compose, SQLite + `WORKERS 1`, `mem_limit` 768 MB) | ~0.4–0.7 GB |
| CyberChef (static, `mem_limit` 96 MB) | ~15–30 MB actual |
| Terminal toolbox (`mem_limit` 1.5 GB, `cpus 2.0`) | ~50 MB + ~10 MB per player idle; **hashcat ~0.7 GB** the first time a player runs a hash mode (kernel compile), ~0.45 GB after; git-dumper ~90 MB, tshark ~85 MB |
| OS + Docker | ~0.5–0.8 GB |

Each container is capped in `docker-compose.yml`. One shared instance per
challenge is fine for 6 players, and players can't spoil it for each other:

- **04, 06, 10, 11, 14** and the sites keep no state between requests (06 even
  rebuilds its SQLite database in memory for every login attempt).
- **12 (SSTI)** is code execution by design, so each certificate is rendered
  in a throwaway child process: `config.update(FLAG=...)`, swapped pages or a
  background `yes` die with that request (CPU-limited, killed after 3 s).
  At most 4 renders run at once (2 per address), and a child that eats too
  much memory is the one the kernel kills, never the app: a flood of heavy
  payloads only gets its sender "Le générateur est occupé".
- Every Flask app runs as `nobody` with no capabilities on a **read-only
  image**, with `pids`/`cpu` caps and an init that reaps orphans. A popped app
  cannot rewrite its code or files, and `docker compose restart <service>`
  always brings it back pristine.
- The Intranet share never locks its login: a wrong password just says so,
  and the player (or anyone sharing their IP, like the browser terminal)
  can retry at once.

With CTFd and the browser toolbox the full stack is ~2–2.5 GB in practice,
~3 GB while two players run hashcat at the same time: fine on 4 GB, but test
it before the event.

The only way to push a 4 GB Pi is several players cracking at once. hashcat's
memory comes from compiling its CPU kernels, not from the wordlist: our
cracks are tiny (a 15-word `wordlist.txt`, a 1 MB carve), keep it that way,
**don't drop `rockyou.txt` in**. If three or more crack at the very same
moment, the toolbox cap kills one hashcat run (that player just runs it
again); the other players' shells and the Pi are not affected. Note that
Debian's `john` (1.9.0, not "jumbo") has no raw-MD5 or JWT formats: for 09
and 10 use `hashcat` (the hints say so) or CyberChef. As cheap insurance, enable compressed RAM swap once
(prep, with internet):

```bash
sudo apt-get install -y zram-tools
printf 'ALGO=zstd\nPERCENT=50\n' | sudo tee /etc/default/zramswap
sudo systemctl restart zramswap        # ~2 GB of zram-backed swap, no SD wear
```

## Serving the files

The hub serves **no files**. Everything is built into `handouts/dist/` by
`./scripts/build-handouts.sh` and mounted read-only into the two services that
publish it, so players *find* each file in context:

- **Intranet DécaFlop** — the internal file share (`share/`, `:8020`). The crew logs
  in (default `equipe-it` / `transition2026`; override with `SHARE_USER` /
  `SHARE_PASSWORD`) and browses department folders for the evidence: the pcap
  (05), the USB image (07), the SAP export + note + wordlist + encrypted zip
  (09), the `.sap` shortcut (13) and the ABAP source (15). Files are served
  byte-for-byte through an explicit path→name map; nothing else is downloadable
  and there is no path traversal. A file that isn't built yet shows "pas encore
  disponible" in the listing and 404s on download.
- **DécaFlop site** (`:8001`): the poster (02) in `/presse` and the race photo
  (03) in `/actualites`, served byte-for-byte at `:8001/medias/...` (only those
  two names; placeholders before they're built).

No restart is needed after `./scripts/build-handouts.sh` — both services read
`handouts/dist/` live. You can still attach the files in CTFd, or drop them on a
USB stick.

### Challenge 01 gates the share login

The share login is **no longer printed by the hub, nor by the staff portal**.
Players work challenge 01: `/robots.txt` on the DécaFlop site points to the
hidden staff portal, which shows the share **address** (`:8020`) and hints that
the team service account is still shipped with the site's front-end. It is —
every DécaFlop page loads `/assets/site.config.js`, which carries the login
**base64-encoded**. Players recover it from view-source (open
`/assets/site.config.js`, base64-decode the `svc` value → `user:pass`). So 01
(easy, 50 pts) is a soft prerequisite for the five share-hosted challenges —
**05, 07, 09, 13, 15, ~700 pts in all, including the 250-pt finale (09)**. It's a
reference, not a hard gate: the share's own login is unchanged, so a teammate who
already has the credentials can log in directly.

`docker-compose.yml` feeds the SAME `SHARE_USER` / `SHARE_PASSWORD` to the staff
portal (01), the `/assets/site.config.js` asset and the share, so they can never
drift. If a team is stuck on 01, an organizer can just read them the login — it's
`equipe-it` / `transition2026` unless you overrode it in `.env`.

## Pre-event test checklist

Run through this once, ideally the day before:

- [ ] `uname -m` is `aarch64`
- [ ] Hub sign-in: create a test account on CTFd, open the hub: it asks to sign
      in; sign in with that account, set a mission to "En cours", open the hub in
      another browser, sign in: the status is there. Type a line in Bloc-notes,
      `docker compose restart hub`, reload: still there. Then
      `docker compose exec hub python notes_admin.py vider --oui` and delete the
      test account in CTFd
- [ ] `./scripts/check-pi.sh` (lab running) prints no FIX line: memory
      limits are enforced (see "Turn on memory limits" above)
- [ ] `docker compose up -d --build` while still online (CyberChef and the
      toolbox download their tools at build time, see "Browser toolbox" above)
      → all containers `Up` (7 challenge apps + hub + share + CTFd + cyberchef
      + toolbox)
- [ ] `docker compose run --rm toolbox selftest` ends with "Tout est prêt."
- [ ] `pytest tests/` passes (generates every handout with test flags and
      solves 07, 09 and 10 the way the hints say)
- [ ] **`./scripts/build-handouts.sh` → 10 files in `handouts/dist/`. Run this
      BEFORE the checks below.** The poster, the race photo and every share
      download are served from that folder, so until it is built `:8001/presse`,
      `:8001/actualites` and the `:8020` share show "pas encore disponible" and
      the files 404. (No restart needed afterwards — the mount is read-only.)
- [ ] `curl -s localhost:8001/robots.txt` shows the staff path; opening that
      staff portal shows the Intranet DécaFlop address (`:8020`) and a hint, but
      NOT the password; `curl -s localhost:8001/assets/site.config.js` carries the
      login base64-encoded (`svc`), and it decodes to the one the share accepts
- [ ] `curl -s localhost:8001/presse` and `:8001/actualites` load; the poster
      downloads at `:8001/medias/decaflop_poster.png` and the race photo at
      `:8001/medias/transition_shot.jpg` (both byte-identical to `handouts/dist/`)
- [ ] `Intranet DécaFlop` at `:8020`: logged out redirects to the login; `equipe-it`
      / `transition2026` logs in; folders browse; a listed file downloads
      byte-identical to `handouts/dist/`; a bad login is rejected
- [ ] `curl -s localhost:8010/api/token` returns a JWT; `:8011/.git/` lists;
      `:8012` and `:8014` load
- [ ] `:8090` opens CyberChef; `:8091` opens the terminal and drops you in a
      shell (try `git-dumper --help`); the hub's **Outils** tab links both at
      the Pi's IP
- [ ] Solve each handout once using the steps in `WRITEUPS/` (confirm the
      flags match your `.env`)
- [ ] From a second device on the travel router, open
      `http://<PiIP>:8080`: 14 missions, every "Accès" link reaches its live
      service (site, share or challenge)
- [ ] CTFd at `:8000`: `ctfd-setup.py` did the setup (English, Users mode, solo) and
      loaded the 14 challenges; a test player can register, submit a flag and
      unlock a hint
- [ ] Terminal at `:8091`: log in with a test pseudo, create a file, close the
      tab, log in again: same session and file. Then
      `docker compose exec toolbox toolbox-admin supprimer <pseudo>`
- [ ] The cellule de crise's "Tableau des scores" and "Soumettre le flag" links
      open CTFd
- [ ] Decide whether the router's WAN stays off (recommended)

## Hub accounts, mission statuses and Bloc-notes

**Players sign in to the hub with their scoreboard (CTFd) account**. Easiest:
create the accounts yourself with `python3 scripts/ctfd-users.py --count 7 --test
--close-registration` and hand out the cards (see scoreboard/README.md), so
nobody fills CTFd's e-mail form. Players sign in before any sheet: one name and one password for the scoreboard and the hub. So
**finish CTFd's setup before players arrive**, and tell them to create their
CTFd account first (the hub's sign-in page links to CTFd's registration). The
hub checks the name (or e-mail) and password with CTFd over the internal
Docker network (`CTFD_INTERNAL_URL`, default `http://ctfd:8000`) and keeps a
hash of the last password that worked, so players can still sign in while CTFd
is down or restarting. The terminal keeps its own accounts.

- **Statut column:** each player's choices on the Missions sheet are saved on
  the Pi under their name, so they follow them to another device and stay
  theirs on a shared laptop. On first sign-in, the statuses already in that
  browser are moved over, then cleared from the browser.
- **Bloc-notes tab:** everyone gets a private **Mes notes**; anyone can create a
  shared notepad and add players who have signed in once (names separated by
  commas). Notes save as players type, teammates' changes show up within a few
  seconds, and if two people save at once the second is asked which version to
  keep. A player who is added sees it live, with a count on the header.
- Stored in SQLite on the `hub-data` volume (`/data/notes.db`), so it survives
  `docker compose restart hub`. `docker compose down -v` deletes it (and CTFd's data).
- `.env` switches: `NOTES_SHARED=0` (private notes only), `HUB_LOGIN=0` (open
  hub as before: statuses stay in each browser), `CTFD_INTERNAL_URL=` (empty:
  the hub keeps its own pseudos, created on first sign-in).
- Forgotten password: reset it in CTFd (Admin > Users).
- Organizer commands:
  ```bash
  docker compose exec hub python notes_admin.py liste               # accounts and notepads
  docker compose exec hub python notes_admin.py mdp <pseudo>        # forget the hub's copy of a password
  docker compose exec hub python notes_admin.py supprimer <pseudo>  # delete an account
  docker compose exec hub python notes_admin.py vider --oui         # wipe everything between events
  ```

## During the event

- 6 people, 1h–1h30: expect most players to clear the easy + medium tier and at
  least start the SAP pair. The hint system (point-costed, in each README /
  your scoreboard) keeps beginners from stalling. For a true first-timer, the
  hub's **Mode guidé** tab is a full step-by-step walkthrough (stops before the
  flag), gated by `GUIDE_PASSWORD` (default `debutant`) — give the word only to
  players who want it, so others aren't spoiled.
- If a flag leaks, `./scripts/gen-flags.sh` + `docker compose up -d --build` +
  `./scripts/build-handouts.sh` rotates everything in ~1 minute. Update the
  scoreboard flags afterward.
