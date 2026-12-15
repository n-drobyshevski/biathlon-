#!/bin/sh
# toolbox-init: container entrypoint, runs once as root before ttyd.
#
# Hides every player's processes (and so their command lines) from the other
# players: /proc is remounted with hidepid=invisible, so a user only sees
# their own processes. gid=0 keeps them visible to root's group, i.e. the
# login wrapper, the watchdog and `toolbox-admin`, which must count them.
#
# Remounting needs CAP_SYS_ADMIN. docker-compose.yml grants it (plus
# CAP_SETPCAP) for this step only: both are then removed from the bounding
# set, so ttyd, the wrappers and every player's shell can never use them.
# If the remount is refused, the terminal still works, the command lines are
# just visible, and the log and `toolbox-admin liste` say so. That happens on
# hosts whose Docker applies its default AppArmor profile, which forbids
# mounts (check on the Pi: cat /sys/module/apparmor/parameters/enabled).
# The AppArmor profile is deliberately kept, so the hiding is skipped there.
mkdir -p /run/toolbox && chmod 700 /run/toolbox
if mount -o remount,hidepid=invisible,gid=0 /proc 2>/dev/null \
   || mount -o remount,hidepid=2,gid=0 /proc 2>/dev/null; then
  echo "oui" >/run/toolbox/hidepid
  echo "toolbox-init: /proc hidepid on, players only see their own processes"
else
  echo "non" >/run/toolbox/hidepid
  echo "toolbox-init: WARNING could not remount /proc with hidepid; players can see" \
       "each other's command lines (see handouts/HOSTING.md)" >&2
fi
# players' Unix names = their pseudos: write /etc/passwd + /etc/group (on the
# volume) before anything looks a user up
/usr/local/bin/player-shell --sync-users
# localhost:<port> inside the terminal reaches the service published on that
# port of the Pi, so `curl http://localhost:8011/` works like it does on the
# Pi itself, offline and online alike. One socat relay per service, listening
# on loopback only and forwarding to the service by its Compose name (resolved
# per connection, so a service started later still works). Only the challenge
# services and the share: never CTFd, the hub, CyberChef or the War Room,
# which online are on other networks on purpose. The relays run as nobody,
# with no capabilities, and are not players' processes (no seat uid), so
# hidepid hides them and the watchdog ignores them.
for fwd in 8001:staff 8004:idor 8006:sqli 8010:jwt 8011:gitleak \
           8012:ssti 8014:sapgw 8020:share; do
  setpriv --reuid=65534 --regid=65534 --clear-groups --inh-caps=-all \
          --bounding-set=-all -- \
    socat "TCP4-LISTEN:${fwd%%:*},bind=127.0.0.1,fork,reuseaddr" \
          "TCP:${fwd#*:}:5000" </dev/null >/dev/null 2>&1 &
done
echo "toolbox-init: localhost:8001-8020 forwarded to the challenge services"
exec setpriv --bounding-set=-sys_admin,-setpcap -- "$@"
