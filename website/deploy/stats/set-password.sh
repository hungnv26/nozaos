#!/bin/sh
# Sets the user name and password of the private statistics page
# (https://nozaos.com/stats/). Run it on the server, in a terminal:
#
#   ssh -t root@SERVER /opt/nozaos/stats/set-password.sh
#
# The password is typed here and nowhere else; only its hash is stored, in
# the file the front Caddy reads.
set -eu
FILE=/opt/blml/deploy/sites/stats-users.inc
CADDY=blml-caddy-1

printf 'User name [admin]: '
read -r NAME
NAME=${NAME:-admin}
case "$NAME" in
  *[!A-Za-z0-9._-]*) echo 'Use only letters, digits, dot, dash and underscore.'; exit 1 ;;
esac

trap 'stty echo 2>/dev/null || true' EXIT
stty -echo
printf 'New password: '
read -r P1
printf '\nThe same again: '
read -r P2
printf '\n'
stty echo
[ "$P1" = "$P2" ] || { echo 'The two do not match. Nothing changed.'; exit 1; }
[ "${#P1}" -ge 10 ] || { echo 'Use at least 10 characters. Nothing changed.'; exit 1; }

# caddy reads one line, so the password goes in with a line end.
HASH=$(printf '%s\n' "$P1" | docker exec -i "$CADDY" caddy hash-password 2>/dev/null) || HASH=
P1=; P2=
case "$HASH" in
  '$2'*) ;;
  *) echo 'Could not make the hash. Nothing changed.'; exit 1 ;;
esac

OLD=$(cat "$FILE" 2>/dev/null || true)
printf '%s %s\n' "$NAME" "$HASH" > "$FILE"
chmod 644 "$FILE"
if docker exec "$CADDY" caddy validate --config /etc/caddy/Caddyfile >/dev/null 2>&1; then
  docker exec "$CADDY" caddy reload --config /etc/caddy/Caddyfile >/dev/null 2>&1
  echo "Done. Sign in at https://nozaos.com/stats/ as $NAME."
else
  printf '%s\n' "$OLD" > "$FILE"
  echo 'The server did not accept the new file, so the old one is back. Nothing changed.'
  exit 1
fi
