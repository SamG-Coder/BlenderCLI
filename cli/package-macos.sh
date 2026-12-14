#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Package a fresh, staged macOS install with the BlenderCLI bundle identity.
set -euo pipefail
if [[ $# != 3 || ! $3 =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Usage: bash cli/package-macos.sh STAGING_DIR ICON_PNG X.Y.Z" >&2
  exit 2
fi
root=$(cd "$1" && pwd -P)
icon=$2
test -s "$icon"
test ! -e "$root/blender"
test -d "$root/Blender.app"
test ! -e "$root/BlenderCLI.app"
mv "$root/Blender.app" "$root/BlenderCLI.app"
app="$root/BlenderCLI.app"
res="$app/Contents/Resources"
exe="$app/Contents/MacOS/Blender"
lipo "$exe" -verify_arch arm64
test "$(lipo -archs "$exe")" = arm64
file "$exe"
xcrun vtool -show-build "$exe"
python3 - "$app" "$3" <<'PY'
import plistlib,sys
from pathlib import Path
contents=Path(sys.argv[1])/'Contents'
version=sys.argv[2]
plist=contents/'Info.plist'
info=plistlib.loads(plist.read_bytes())
for k in ('CFBundleIconName','CFBundleSignature','CFBundleDocumentTypes',
          'UTExportedTypeDeclarations','UTImportedTypeDeclarations','CFBundleURLTypes'):
    info.pop(k,None)
info.update(CFBundleDisplayName='BlenderCLI',CFBundleName='BlenderCLI',
            CFBundleIdentifier='io.github.samg-coder.BlenderCLI',
            CFBundleGetInfoString=f'BlenderCLI {version}, based on Blender',
            CFBundleShortVersionString=version,CFBundleVersion=version,
            CFBundleIconFile='BlenderCLI.icns')
assert (contents/'MacOS'/info['CFBundleExecutable']).is_file()
plist.write_bytes(plistlib.dumps(info))
for name in ('Assets.car','blender_icon_legacy.icns','Blender_Legacy_Document_Icon.icns'):
    file=contents/'Resources'/name
    if file.is_file():
        file.unlink()
if (contents/'PkgInfo').exists():
    (contents/'PkgInfo').write_bytes(b'APPL????')
PY
plutil -lint "$app/Contents/Info.plist"
tmp=$(mktemp -d)
icons="$tmp/BlenderCLI.iconset"
trap 'rm -f "$icons"/icon_*.png && rmdir "$icons" "$tmp"' EXIT
mkdir "$icons"
for n in 16 32 128 256 512; do
  sips -z "$n" "$n" "$icon" --out "$icons/icon_${n}x${n}.png" >/dev/null
  sips -z "$((2*n))" "$((2*n))" "$icon" --out "$icons/icon_${n}x${n}@2x.png" >/dev/null
done
iconutil -c icns -o "$res/BlenderCLI.icns" "$icons"
test -s "$res/BlenderCLI.icns"
codesign --force --deep --sign - --timestamp=none "$app"
codesign --verify --deep --strict --verbose=2 "$app"
codesign -dv "$app" 2>&1 | grep 'Identifier=io.github.samg-coder.BlenderCLI'
cat > "$root/blender" <<'SH'
#!/bin/sh
set -eu
launcher=$0
while [ -L "$launcher" ]; do
  target=$(readlink "$launcher")
  case "$target" in
    /*) launcher=$target ;;
    *) launcher=$(dirname "$launcher")/$target ;;
  esac
done
base=$(CDPATH= cd -- "$(dirname -- "$launcher")" && pwd -P)
exec "$base/BlenderCLI.app/Contents/MacOS/Blender" "$@"
SH
chmod 755 "$root/blender"
