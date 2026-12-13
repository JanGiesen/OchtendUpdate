#!/usr/bin/env bash
# Zet de site-map (feed.xml, cover.jpg, afleveringen/) als één verse commit op de tak gh-pages, zodat oude
# mp3's niet in de geschiedenis blijven hangen. Gebruik: tools/publiceer.sh ../site
set -euo pipefail
SITE="$(cd "${1:?geef de site-map op}" && pwd)"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
git -C "$TMP" init -q -b gh-pages
(cd "$SITE" && tar --exclude=.git -cf - .) | (cd "$TMP" && tar -xf -)
git -C "$TMP" add -A
git -C "$TMP" -c user.name="OchtendUpdate" -c user.email="ochtendupdate@users.noreply.github.com" \
    commit -q -m "OchtendUpdate $(date +%F)"
git -C "$TMP" push -q -f "$(git -C "$REPO" remote get-url origin)" gh-pages:gh-pages
echo "Gepubliceerd: https://jangiesen.github.io/OchtendUpdate/feed.xml"
