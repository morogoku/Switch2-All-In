#!/bin/bash
# Builds the ready-to-use installer and its ZIP into dist/
#   dist/All-In Installer & Update.zip
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DIST="$ROOT/dist"
NAME="All-In Installer & Update"
VERSION="${1:-$(date +%Y.%m.%d)}"

rm -rf "$DIST"
STAGE="$DIST/stage"
mkdir -p "$STAGE/roms/ports/images"
python3 - "$ROOT" "$STAGE/roms/ports/$NAME.sh" "$VERSION" <<'PY'
import base64, sys
root, out, ver = sys.argv[1:4]
def b64(p):
    return base64.encodebytes(open(p, "rb").read()).decode().rstrip("\n")
t = open(root + "/src/installer.template.sh").read()
import json
from pathlib import Path
catalogs = {p.stem: json.loads(p.read_text(encoding="utf-8-sig"))
            for p in sorted((Path(root) / "src/locales").glob("*.json"))}
if not {"es", "de", "fr", "it", "pt"}.issubset(catalogs):
    sys.exit("Missing Switch 2 menu translations")
payload = base64.encodebytes(json.dumps(catalogs).encode()).decode().strip()
t = t.replace("@@LOCALES@@", payload)
t = t.replace("@@LANGHELPER@@", b64(root + "/src/menu_language.py"))
for key, val in {"@@VERSION@@": ver,
                 "@@FEATURES@@": b64(root + "/src/es_features_switch2.cfg"),
                 "@@OPTIONS@@": b64(root + "/src/options.py"),
                 "@@SDL3@@": b64(root + "/assets/libSDL3.so.0"),
                 "@@SDLLICENSE@@": b64(root + "/assets/SDL3-LICENSE.txt"),
                 "@@POSTER@@": b64(root + "/assets/cover.jpg"),
                 "@@HOTKEY@@": b64(root + "/src/hotkey.py"),
                 "@@DIALOGPAD@@": b64(root + "/src/dialogpad.py"),
                 "@@AUTOPAD@@": b64(root + "/src/autopad.py")}.items():
    assert key in t, key
    t = t.replace(key, val)
assert "@@" not in t
open(out, "w", newline="\n").write(t)
PY
chmod +x "$STAGE/roms/ports/$NAME.sh"
bash -n "$STAGE/roms/ports/$NAME.sh"
cp "$ROOT/assets/cover.jpg" "$STAGE/roms/ports/images/$NAME.jpg"
cp "$ROOT/README.md" "$STAGE/README.txt"
(cd "$STAGE" && zip -qr "$DIST/$NAME.zip" README.txt roms)
cp "$STAGE/roms/ports/$NAME.sh" "$DIST/"
rm -rf "$STAGE"
echo "built: dist/$NAME.zip"
