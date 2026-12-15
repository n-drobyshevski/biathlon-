#!/usr/bin/env python3
"""
ctfd-setup.py — load the challenges into CTFd from the challenge READMEs.

Creates (or updates, if a challenge with the same name exists) every challenge
with its category, points, description, connection info (the **Connexion :** line —
every challenge is reached through a live service), flag (from .env) and
point-costed hints. Safe to re-run, e.g. after ./scripts/gen-flags.sh: flags are
replaced, hints and texts are updated in place. The hub serves no files any
more, so descriptions carry no download links.

Everything players see is in French, like the cellule de crise: the README
titles, texts and hints are French and match the hub's mission list (name,
category, points), and CTFd's interface language defaults to French. A CTFd
loaded before the switch (English names) is renamed in place, found through
the ids file written below, so no challenge is duplicated.

Cross links with the cellule de crise (hub, port 8080):
- each challenge description links to its row in the hub (/#mission-NN);
- a "Cellule de crise" item is added to CTFd's top menu (needs --host);
- the CTFd id of each challenge is written to handouts/dist/ctfd_ids.json,
  which the hub reads to open the exact challenge from "Soumettre le flag".

Account mode: players play solo by default (CTFd "users" mode, one account per
player, own score and hints). The script switches CTFd to it if no team exists
yet; --user-mode teams keeps team play.

Usage (on the Pi, once the stack is up):
    python3 scripts/ctfd-setup.py --host 192.168.8.2

First run on a fresh CTFd (no CTFD_TOKEN in .env): the script fills in CTFd's
setup wizard itself (presets in SETUP_PRESETS, admin password from
CTFD_ADMIN_PASSWORD), creates an admin API token and saves it as CTFD_TOKEN in
.env. CTFd's interface language defaults to French (--locale to change it).

Online (Cloudflare Tunnel, see CLOUDFLARE.md): pass the base domain instead.
Every **Connexion :** line becomes that challenge's own subdomain
(https://site.<domain>, https://share.<domain>, ...), the hub links become
https://hub.<domain>. CTFd's own public URL comes from REVERSE_PROXY in
docker-compose.cloudflare.yml (it then trusts cloudflared's X-Forwarded-*
headers); there is no separate CTFd setting for it. CTFd publishes no host
port online, so reach it on its container IP:
    CTFD_URL=http://$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' \
        $(docker compose -f docker-compose.yml -f docker-compose.cloudflare.yml ps -q ctfd)):8000 \
    python3 scripts/ctfd-setup.py --base-domain ctf.example.com

In .env (written by gen-flags.sh and by the first run):
    CTFD_ADMIN_PASSWORD=...    admin password used by the automatic setup
    CTFD_TOKEN=ctfd_...        admin access token (created on first run)
Optional:
    CTFD_ADMIN_NAME / CTFD_ADMIN_EMAIL, CTFD_NAME, CTFD_DESCRIPTION,
    CTFD_REGISTRATION (public|private), CTFD_START / CTFD_END   setup presets
    CTFD_PLAYERS=7             create player01..player07 + a hidden "test" account,
                               close the sign-up, list in WRITEUPS/ctfd-comptes.txt
    CTFD_PLAYER_NAMES=alice,bob   named accounts instead of / as well as numbered ones
    CTFD_TEST_ACCOUNT=0        no hidden "test" account
    CTFD_URL=http://localhost:8000
    CTF_HOST=192.168.8.2       instead of --host
    CTF_DOMAIN=ctf.example.com instead of --base-domain (online mode)
CTFD_URL may also come from the shell environment.

Standard library only, so it runs with the Pi's system python3.
"""
import argparse
import datetime
import http.cookiejar
import json
import os
import re
import secrets
import sys
import urllib.parse
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB_PORT = 8080

TITLE_RE = re.compile(r"^# (\d\d) · (.+?) — `([^`]+)` · \w+ · (\d+) pts", re.M)
HINT_RE = re.compile(r"<details><summary>Indice (\d+) \(−(\d+)\)</summary>(.*?)</details>", re.S)
CONNECT_RE = re.compile(r"^\*\*Connexion :\*\* `([^`]+)`", re.M)
HOST_PORT_RE = re.compile(r"http://<CTF-HOST>:\d+")

# Online mode: the subdomain each challenge's **Connexion :** line points at
# (same names as the hub's *_URL values in docker-compose.cloudflare.yml).
CONNECT_SUB = {"01": "site", "02": "site", "03": "site", "04": "site",
               "05": "share", "07": "share", "08": "share", "09": "share", "13": "share", "15": "share",
               "06": "sqli", "10": "jwt", "11": "git", "12": "ssti", "14": "sapgw", "16": "warroom"}

# Missions whose flag is not named FLAG_<NN>_*: the finale's is FLAG_FINALE (the War Room's variable).
FLAG_ALIAS = {"16": "FLAG_FINALE"}


def read_env(path):
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def hub_url(host, domain):
    """The cellule de crise's address: https://hub.<domain>/ online, else http://host:8080/."""
    return f"https://hub.{domain}/" if domain else f"http://{host}:{HUB_PORT}/"


def parse_readme(path, host, domain=None):
    text = open(path, encoding="utf-8").read()
    m = TITLE_RE.search(text)
    if not m:
        raise SystemExit(f"Unrecognised title line in {path}")
    num, name, category, value = m.group(1), m.group(2).strip(), m.group(3), int(m.group(4))

    # description: everything after the title, up to the hints.
    # Evidence files are no longer handed out by the hub: each challenge is
    # reached through a live service (its **Connexion :** line — the DécaFlop site
    # for 02/03, the internal share "Intranet DécaFlop" :8020 for 05/07/08/09/13/15),
    # so there are no hub /fichiers download links to generate here.
    body = text[m.end():].split("<details>", 1)[0].strip()
    if domain:                                     # online: one subdomain per service
        body = HOST_PORT_RE.sub(f"https://{CONNECT_SUB[num]}.{domain}", body)
        body = body.replace("<CTF-HOST>", f"hub.{domain}")
        hub = hub_url(host, domain)
        body += (f"\n\n**Cellule de crise :** [fiche de la mission {num}]({hub}#mission-{num})"
                 f" · toutes les missions et liens : {hub}")
    else:
        host_s = host or "<CTF-HOST>"
        body = body.replace("<CTF-HOST>", host_s)

        body += (f"\n\n**Cellule de crise :** [fiche de la mission {num}](http://{host_s}:{HUB_PORT}/#mission-{num})"
                 f" · toutes les missions et liens : http://{host_s}:{HUB_PORT}")

    cm = CONNECT_RE.search(body)
    connection = cm.group(1) if cm else ""
    hints = [{"title": f"Indice {int(i)}", "cost": int(c), "content": h.strip()}
             for i, c, h in HINT_RE.findall(text)]
    return {"num": num, "name": name, "category": category, "value": value,
            "description": body, "connection_info": connection, "hints": hints}


class CTFd:
    def __init__(self, url, token):
        self.url, self.token = url.rstrip("/"), token

    def call(self, method, path, data=None):
        req = urllib.request.Request(
            self.url + "/api/v1" + path, method=method,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Authorization": f"Token {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read()[:300]
            if e.code in (401, 403) and b"expired" in detail:
                raise SystemExit("CTFD_TOKEN in .env has expired (CTFd tokens made by hand last 30 days). "
                                 "Log in to CTFd as the admin, Settings > Access Tokens, generate a new "
                                 "one with a far expiration date, put it in .env as CTFD_TOKEN and re-run.")
            raise SystemExit(f"CTFd {method} {path} failed: HTTP {e.code} {detail!r}")
        except urllib.error.URLError as e:
            raise SystemExit(f"Cannot reach CTFd at {self.url}: {e.reason}")
        out = json.loads(body) if body else {}
        if out.get("success") is False:
            raise SystemExit(f"CTFd {method} {path} refused: {out}")
        return out.get("data")


def ensure_user_mode(api, mode):
    """Solo play by default: each player has their own CTFd account, score and
    unlocked hints. Switching is only safe before any team exists, so an event
    already running in the other mode is left alone (with a warning)."""
    current = (api.call("GET", "/configs/user_mode") or {}).get("value") or "users"
    if current == mode:
        print(f"CTFd account mode: {mode}.")
        return
    if current == "teams" and api.call("GET", "/teams"):
        print(f"Warning: CTFd is in 'teams' mode and teams already exist; left as is. To switch "
              f"to '{mode}', use CTFd's Admin > Config > Reset (accounts), then re-run this script.")
        return
    api.call("PATCH", "/configs", {"user_mode": mode})
    print(f"CTFd account mode switched from '{current}' to '{mode}'.")


# ---------------------------------------------------------------- first run
# CTFd has no switch to skip its setup wizard, but the wizard is one form POST
# (CTFd/views.py: setup) guarded by the session nonce. So on a fresh CTFd this
# script fills it in with the presets below, stays logged in as the new admin,
# creates an API token and saves it in .env: no browser step at all.
# Every preset can be overridden in .env.
SETUP_PRESETS = {
    "ctf_name": ("CTFD_NAME", "Opération Dernière Transition"),
    "ctf_description": ("CTFD_DESCRIPTION", "CTF DécaFlop : retrouvez qui a truqué la course."),
    "challenge_visibility": ("CTFD_CHALLENGE_VISIBILITY", "private"),       # log in to see challenges
    "account_visibility": ("CTFD_ACCOUNT_VISIBILITY", "public"),
    "score_visibility": ("CTFD_SCORE_VISIBILITY", "public"),
    "registration_visibility": ("CTFD_REGISTRATION", "public"),             # ctfd-users.py --close-registration closes it
    "verify_emails": (None, "false"),                                       # offline: no mail server
    "social_shares": (None, "false"),                                       # offline: no share buttons
    "ctf_theme": (None, "core"),
    "start": ("CTFD_START", ""),                                            # optional, e.g. 2026-12-18T09:00:00Z
    "end": ("CTFD_END", ""),
}
NONCE_FIELD_RE = re.compile(r'<input[^>]*name="nonce"[^>]*value="([^"]+)"|<input[^>]*value="([^"]+)"[^>]*name="nonce"')
NONCE_JS_RE = re.compile(r"'csrfNonce':\s*\"([0-9a-f]+)\"")


def set_env_value(path, key, value):
    """Set KEY=value in .env. read_env() keeps the LAST KEY= line, so every active
    KEY= line is collapsed into one; failing that, the commented placeholder
    (# KEY=...) is filled in; failing that, the line is appended."""
    lines = open(path, encoding="utf-8").read().splitlines() if os.path.exists(path) else []
    active = re.compile(rf"^\s*{re.escape(key)}\s*=")
    placeholder = re.compile(rf"^#\s*{re.escape(key)}\s*=")
    hits = [i for i, line in enumerate(lines) if active.match(line)]
    if hits:
        lines[hits[0]] = f"{key}={value}"
        lines = [line for i, line in enumerate(lines) if i not in hits[1:]]
    else:
        spot = next((i for i, line in enumerate(lines) if placeholder.match(line)), None)
        if spot is None:
            lines.append(f"{key}={value}")
        else:
            lines[spot] = f"{key}={value}"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def bootstrap_ctfd(url, env, env_path, user_mode):
    """On a fresh CTFd (setup wizard still open), run the wizard and return a new
    admin API token. Returns None when CTFd is already set up."""
    url = url.rstrip("/")
    jar = http.cookiejar.CookieJar()
    web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def fetch(path, data=None, headers=None):
        req = urllib.request.Request(url + path, data=data, headers=headers or {})
        try:
            with web.open(req, timeout=30) as resp:
                return resp.geturl(), resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            raise SystemExit(f"CTFd {path} failed: HTTP {e.code} {e.read()[:300]!r}")
        except urllib.error.URLError as e:
            raise SystemExit(f"Cannot reach CTFd at {url}: {e.reason}. Is the stack up (docker compose ps)?")

    final, page = fetch("/setup")
    if not urllib.parse.urlparse(final).path.startswith("/setup"):
        return None                                    # already set up: keep the token in .env
    m = NONCE_FIELD_RE.search(page)
    if not m:
        raise SystemExit("Could not read the CTFd setup form (no nonce). Finish the wizard in a browser instead.")
    nonce = m.group(1) or m.group(2)

    admin_name = env.get("CTFD_ADMIN_NAME") or "admin"
    admin_email = env.get("CTFD_ADMIN_EMAIL") or "admin@decaflop.example"
    password = env.get("CTFD_ADMIN_PASSWORD")
    if not password:                                   # .env made before this option existed
        password = secrets.token_urlsafe(15)
        set_env_value(env_path, "CTFD_ADMIN_PASSWORD", password)
    form = {"nonce": nonce, "user_mode": user_mode,
            "name": admin_name, "email": admin_email, "password": password}
    for field, (key, default) in SETUP_PRESETS.items():
        form[field] = (env.get(key) if key else None) or default
    final, page = fetch("/setup", data=urllib.parse.urlencode(form).encode(),
                        headers={"Content-Type": "application/x-www-form-urlencoded"})
    if urllib.parse.urlparse(final).path.startswith("/setup"):
        errs = re.findall(r'role="alert"[^>]*>\s*(?:<[^>]+>\s*)*([^<]+)', page)
        raise SystemExit("CTFd refused the setup: " + ("; ".join(e.strip() for e in errs) or "unknown error"))
    print(f"CTFd setup done: '{form['ctf_name']}', admin '{admin_name}' "
          f"(password: CTFD_ADMIN_PASSWORD in .env).")

    # login_user() issued a new session nonce: read it back, then create the token.
    _, page = fetch("/admin/config")
    m = NONCE_JS_RE.search(page)
    if not m:
        raise SystemExit("Setup done, but the admin session nonce was not found. Create a token in CTFd "
                         "(Settings > Access Tokens), put CTFD_TOKEN=... in .env and re-run.")
    # CTFd tokens last 30 days unless told otherwise: ask for a year, so a lab set up
    # weeks before the event still works on the day.
    expires = (datetime.date.today() + datetime.timedelta(days=365)).isoformat()
    _, body = fetch("/api/v1/tokens", data=json.dumps({"description": "ctfd-setup.py",
                                                       "expiration": expires}).encode(),
                    headers={"Content-Type": "application/json", "CSRF-Token": m.group(1)})
    token = (json.loads(body).get("data") or {}).get("value")
    if not token:
        raise SystemExit(f"Setup done, but CTFd did not return a token: {body[:300]}")
    set_env_value(env_path, "CTFD_TOKEN", token)
    print("Admin API token created and saved as CTFD_TOKEN in .env.")
    return token


# ------------------------------------------------------------ player accounts
# Option "cards": with CTFD_PLAYERS (and/or CTFD_PLAYER_NAMES) in .env, the same
# run creates the players' accounts (ctfd-users.py, easy passwords), closes the
# public sign-up and writes the pseudo/password list for the cards. Re-running is
# safe: existing accounts are left as they are and keep the password noted in the
# list. gen-flags.sh puts CTFD_PLAYERS=7 in .env (6 players + a spare).
def create_player_accounts(url, token, env, host, domain):
    names = [n for n in re.split(r"[,\s]+", env.get("CTFD_PLAYER_NAMES", "")) if n]
    try:
        count = int(env.get("CTFD_PLAYERS") or 0)
    except ValueError:
        raise SystemExit("CTFD_PLAYERS in .env must be a number (e.g. CTFD_PLAYERS=7).")
    if not names and not count:
        return
    import importlib.util
    spec = importlib.util.spec_from_file_location("ctfd_users", os.path.join(ROOT, "scripts", "ctfd-users.py"))
    users = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(users)
    test = (env.get("CTFD_TEST_ACCOUNT") or "1") != "0"
    rows = users.plan(names, count, test)
    print(f"\nPlayer accounts ({len(rows)}):")
    results = users.apply(users.CTFd(url, token), rows)
    for name, pw, status in results:
        print(f"  {name:<20} {pw or '-':<22} {status}")
    users.CTFd(url, token).call("PATCH", "/configs", {"registration_visibility": "private"})
    print("CTFd sign-up form closed: only these accounts can play.")
    out = os.path.join(ROOT, "WRITEUPS", "ctfd-comptes.txt")
    board = "" if domain else (f"http://{host}:8000" if host else "")
    users.write_list(out, results, board)
    print(f"Cards: pseudo / password list in {os.path.relpath(out, ROOT)} (git-ignored).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", help="address players use to reach the Pi (e.g. 192.168.8.2)")
    ap.add_argument("--base-domain", help="online mode (Cloudflare Tunnel): base domain of the lab "
                                          "subdomains, e.g. ctf.example.com (or CTF_DOMAIN in .env)")
    ap.add_argument("--env", default=os.path.join(ROOT, ".env"))
    ap.add_argument("--locale", default="fr", help="CTFd default interface language: fr, en, ... (default: fr)")
    ap.add_argument("--ids-file", default=os.path.join(ROOT, "handouts", "dist", "ctfd_ids.json"),
                    help="where to write the challenge ids for the hub's deep links")
    ap.add_argument("--user-mode", choices=("users", "teams"), default="users",
                    help="CTFd account mode (default: users = everyone plays solo)")
    ap.add_argument("--no-accounts", action="store_true",
                    help="skip the player accounts even if CTFD_PLAYERS is set in .env")
    ap.add_argument("--dry-run", action="store_true", help="parse and print, change nothing")
    ap.add_argument("--unlock-gate", action="store_true",
                    help="make challenge 01's credentials hint free (cost 0), then exit; run it ~45 min "
                         "into the event if teams are stuck at the soft gate")
    args = ap.parse_args()

    env = read_env(args.env)
    host = args.host or env.get("CTF_HOST", "")
    # online when --base-domain is given, or CTF_DOMAIN is set and no explicit --host
    domain = args.base_domain or ("" if args.host else env.get("CTF_DOMAIN") or os.environ.get("CTF_DOMAIN", ""))
    domain = domain.strip().strip("./")
    challenges = [parse_readme(os.path.join(ROOT, "challenges", d, "README.md"), host, domain or None)
                  for d in sorted(os.listdir(os.path.join(ROOT, "challenges")))
                  if os.path.exists(os.path.join(ROOT, "challenges", d, "README.md"))]

    # Hints quoting the share login follow .env, so a rotated password never leaves a wrong hint.
    creds = {"{{SHARE_USER}}": env.get("SHARE_USER") or "equipe-it",
             "{{SHARE_PASSWORD}}": env.get("SHARE_PASSWORD") or "transition2026"}
    for ch in challenges:
        for h in ch["hints"]:
            for k, v in creds.items():
                h["content"] = h["content"].replace(k, v)

    for ch in challenges:                          # flag for mission NN = FLAG_NN_* in .env
        keys = [k for k in env if k.startswith(f"FLAG_{ch['num']}_")]
        if not keys and FLAG_ALIAS.get(ch["num"]) in env:
            keys = [FLAG_ALIAS[ch["num"]]]
        ch["flag"] = env[keys[0]] if len(keys) == 1 else None

    if args.dry_run:
        for ch in challenges:
            print(f"{ch['num']} {ch['name']!r} [{ch['category']}] {ch['value']} pts, "
                  f"{len(ch['hints'])} hints, flag {'ok' if ch['flag'] else 'MISSING'}, "
                  f"connect={ch['connection_info'] or '-'}")
        return

    missing = [c["num"] for c in challenges if not c["flag"]]
    if missing:
        raise SystemExit(f"No flag in {args.env} for: {', '.join(missing)}. Run ./scripts/gen-flags.sh first.")
    ctfd_url = env.get("CTFD_URL") or os.environ.get("CTFD_URL") or "http://localhost:8000"
    # A fresh CTFd (first run, or after `docker compose down -v`) gets its setup
    # wizard done here, which also replaces a stale CTFD_TOKEN left in .env.
    token = bootstrap_ctfd(ctfd_url, env, args.env, args.user_mode) \
        or env.get("CTFD_TOKEN") or os.environ.get("CTFD_TOKEN")
    if not token:
        raise SystemExit("CTFd is already set up but .env has no CTFD_TOKEN. Create one in CTFd "
                         "(admin: Settings > Access Tokens), put CTFD_TOKEN=... in .env, re-run.")
    if domain:
        print(f"Online mode: Connect links on the subdomains of {domain}.")
    elif not host:
        print("Note: no --host given; descriptions will say <CTF-HOST> and skip download links.")

    api = CTFd(ctfd_url, token)
    ensure_user_mode(api, args.user_mode)


    # Soft-gate safety net. CTFd 3.8 has no time-based hint unlock (a hint's only
    # 'requirements' are other hints), so the "after 45 minutes" rule is applied by
    # the organiser: this zeroes the cost of challenge 01's credentials hint. Teams
    # still click to reveal it, but it no longer costs points. Same effect by hand:
    # CTFd admin > Challenges > 01 > Hints > edit the 'post-it' hint > Cost 0.
    if args.unlock_gate:
        gate = next(c for c in challenges if c["num"] == "01")
        cid = {c["name"]: c["id"] for c in api.call("GET", "/challenges?view=admin")}.get(gate["name"])
        if cid is None:
            raise SystemExit("Challenge 01 is not in CTFd yet: run this script once without --unlock-gate.")
        hints = [api.call("GET", f"/hints/{h['id']}") for h in api.call("GET", f"/challenges/{cid}/hints")]
        target = [h for h in hints if "post-it" in (h.get("content") or "")]
        if not target:
            raise SystemExit("No 'post-it' hint on challenge 01: re-run this script without --unlock-gate first.")
        for h in target:
            api.call("PATCH", f"/hints/{h['id']}", {"cost": 0})
        print(f"Soft gate opened: challenge 01 hint {target[0]['id']} is now free (cost 0).")
        return
    existing = {c["name"]: c["id"] for c in api.call("GET", "/challenges?view=admin")}
    # ids from the last run: a challenge whose name changed (the English names
    # before the French switch) is updated in place instead of duplicated
    try:
        with open(args.ids_file, encoding="utf-8") as fh:
            previous = {num: v["id"] for num, v in json.load(fh).items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        previous = {}
    ids = {}

    for ch in challenges:
        fields = {k: ch[k] for k in ("name", "category", "value", "description", "connection_info")}
        cid = existing.get(ch["name"])
        if cid is None and previous.get(ch["num"]) in existing.values():
            cid = previous[ch["num"]]
        if cid is not None:
            api.call("PATCH", f"/challenges/{cid}", {**fields, "state": "visible"})
            action = "updated"
        else:
            cid = api.call("POST", "/challenges", {**fields, "type": "standard", "state": "visible"})["id"]
            action = "created"

        for f in api.call("GET", f"/challenges/{cid}/flags"):      # replace flags (handles rotation)
            api.call("DELETE", f"/flags/{f['id']}")
        api.call("POST", "/flags", {"challenge_id": cid, "type": "static", "content": ch["flag"], "data": ""})

        old = api.call("GET", f"/challenges/{cid}/hints")             # update hints in place, by order
        for i, h in enumerate(ch["hints"]):
            payload = {"challenge_id": cid, **h}
            if i < len(old):
                api.call("PATCH", f"/hints/{old[i]['id']}", payload)
            else:
                api.call("POST", "/hints", payload)
        for extra in old[len(ch["hints"]):]:
            api.call("DELETE", f"/hints/{extra['id']}")

        ids[ch["num"]] = {"id": cid, "name": ch["name"]}
        print(f"[{action}] {ch['num']} {ch['name']} — {ch['value']} pts, {len(ch['hints'])} hints, flag set")

    # CTFd top menu: a page whose route is a URL becomes an external link
    if host or domain:
        menu = {"title": "Cellule de crise", "route": hub_url(host, domain), "content": "",
                "format": "markdown", "draft": False, "hidden": False, "auth_required": False,
                "link_target": "_blank"}
        page = next((p for p in api.call("GET", "/pages") if p.get("title") == menu["title"]), None)
        if page:
            api.call("PATCH", f"/pages/{page['id']}", menu)
        else:
            api.call("POST", "/pages", menu)
        print(f"CTFd menu: 'Cellule de crise' -> {menu['route']}")
    else:
        print("Note: no --host given; skipped the 'Cellule de crise' item in CTFd's menu.")

    # challenge ids for the hub's "Soumettre le flag" deep links
    try:
        os.makedirs(os.path.dirname(args.ids_file), exist_ok=True)
        with open(args.ids_file, "w", encoding="utf-8") as fh:
            json.dump(ids, fh, ensure_ascii=False, indent=1)
        print(f"Challenge ids for the hub written to {os.path.relpath(args.ids_file, ROOT)}")
    except OSError as e:
        print(f"Warning: could not write {args.ids_file} ({e.strerror}). The hub will link to the "
              f"challenge list instead. Fix with: sudo chown -R $USER {os.path.dirname(args.ids_file)}")

    if args.locale:
        api.call("PATCH", "/configs", {"default_locale": args.locale})
        print(f"Default CTFd language set to '{args.locale}'.")
    if not args.no_accounts:
        create_player_accounts(api.url, token, env, host, domain)
    print(f"\nDone: {len(challenges)} challenges in CTFd at {api.url}")


if __name__ == "__main__":
    main()
