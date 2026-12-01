#!/bin/sh
# Install Root's business packs: ~/.rootcode/packs/<name>/ (or $ROOT_HOME/packs).
#
#   packs/install.sh                 every pack
#   packs/install.sh finance legal   just those
#
# A pack is a folder: PACK.md (the brief), skills/ and commands/. Switching packs
# is `/pack finance`, `/finance`, or `rootcode --pack=finance`.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
DEST="${ROOT_HOME:-$HOME/.rootcode}/packs"
mkdir -p "$DEST"

names="$*"
if [ -z "$names" ]; then
    names=$(cd "$HERE" && for d in */; do
        [ -f "$d/PACK.md" ] && basename "$d"
    done)
fi

for name in $names; do
    if [ ! -f "$HERE/$name/PACK.md" ]; then
        echo "  no pack named '$name' in $HERE" >&2
        exit 1
    fi
    rm -rf "$DEST/$name"
    mkdir -p "$DEST/$name"
    cp -R "$HERE/$name/." "$DEST/$name/"
    find "$DEST/$name" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
    echo "  packs/$name   installed"
done

# The first edition installed finance skills and commands straight into ~/.rootcode.
if [ -d "$HOME/.rootcode/skills/books-keeper" ]; then
    for old in books-keeper ar-ap runway unit-economics peer-benchmark fx-check; do
        rm -rf "$HOME/.rootcode/skills/$old"
    done
    for old in aging books fx metrics peers runway; do
        rm -f "$HOME/.rootcode/commands/$old.md"
    done
    echo "  removed the old finance skills/commands from ~/.rootcode (they live in the pack now)"
fi

echo
echo "  Installed into $DEST"
echo "  Try it:  rootcode --pack=finance \"what is my runway?\""
echo "           rootcode   then   /pack            (lists the modes)"
