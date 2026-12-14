#!/usr/bin/env bash
set -euo pipefail
grep -Eq '"DisableAppUpdate":[[:space:]]*true' "$1"/lib/floorp-bin-*/distribution/policies.json
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/profile"
echo '<html style="background: green"><title>Floorp</title></html>' > "$work/test.html"
timeout 90 "$1/bin/floorp" --headless --no-remote --profile "$work/profile" \
  --screenshot "$work/page.png" "file://$work/test.html"
test -s "$work/page.png"
file "$work/page.png" | grep -F 'PNG image data'
