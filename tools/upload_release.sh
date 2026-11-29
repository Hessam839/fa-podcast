#!/usr/bin/env bash
# Upload finished episodes as GitHub Release assets (one release per episode), verifying byte size.
# usage: REPO=owner/repo OUT=out_dir PREFIX=series bash tools/upload_release.sh [first] [last]
# Needs: gh (logged in). Resumable: skips assets already uploaded with the same size.
set -u
: "${REPO:?set REPO=owner/repo}"; OUT=${OUT:-out}; PREFIX=${PREFIX:-episode}
first=${1:-1}; last=${2:-999}; TMP=$(mktemp -d)
for f in "$OUT"/ep[0-9][0-9].mp3; do
  [ -e "$f" ] || continue
  n=$(basename "$f" .mp3); n=${n#ep}; (( 10#$n < first || 10#$n > last )) && continue
  size=$(stat -c %s "$f"); tag="ep$n"; name="$PREFIX-$n.mp3"
  have=$(gh release view "$tag" -R "$REPO" --json assets --jq ".assets[] | select(.name==\"$name\") | .size" 2>/dev/null)
  [ "$have" = "$size" ] && { echo "$tag already uploaded"; continue; }
  gh release view "$tag" -R "$REPO" >/dev/null 2>&1 || gh release create "$tag" -R "$REPO" --title "Episode $((10#$n))" --notes "" >/dev/null
  cp "$f" "$TMP/$name"; ok=0
  for try in 1 2 3; do
    gh release upload "$tag" "$TMP/$name" -R "$REPO" --clobber >/dev/null 2>&1 &&
    [ "$(gh release view "$tag" -R "$REPO" --json assets --jq ".assets[] | select(.name==\"$name\") | .size")" = "$size" ] && { ok=1; break; }
    sleep 30
  done
  rm -f "$TMP/$name"; [ $ok = 1 ] && echo "$tag ok" || echo "$tag FAILED"
done
rm -rf "$TMP"
