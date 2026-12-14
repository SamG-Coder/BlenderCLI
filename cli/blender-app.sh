#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Explicit compatibility mode for a desktop Blender installation.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
blender=${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}
if [ ! -x "$blender" ]; then
    echo "Cannot execute $blender. Set BLENDER_BIN to the Blender executable inside Blender.app." >&2
    exit 127
fi
case "${1:-}" in
    --help|-h|'')
        echo 'Usage: cli/blender-app.sh help | command [args...] | script.py [args...] | --stream'
        echo 'Use cli/blender-app.sh help for JSON command descriptions. Blender flags follow.'
        exec "$blender" --background --help ;;
    --stream) ;;
    -*) exec "$blender" --background "$@" ;;
esac
# Keep Blender startup and render logs off the JSON/script output channel.
exec "$blender" --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python "$root/cli/mac_startup.py" -- "$@" 3>&1 1>&2
