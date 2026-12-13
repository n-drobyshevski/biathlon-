#!/bin/sh
# jwt_tool wrapper. jwt_tool writes ~/.jwt_tool/jwtconf.ini on its first run in
# a home and stops there; do that run quietly first, so a player's first command
# does real work. Each player's home gets its own config and keys.
if [ ! -f "$HOME/.jwt_tool/jwtconf.ini" ]; then
    mkdir -p "$HOME/.jwt_tool" && python3 /opt/jwt_tool/jwt_tool.py >/dev/null 2>&1 </dev/null
fi
exec python3 /opt/jwt_tool/jwt_tool.py "$@"
