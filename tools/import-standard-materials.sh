#!/usr/bin/env bash
set -euo pipefail
# Copies a library of the Engine's materials into a project, leaving what is there already as it is: `standard`, the
# surfaces of the land and of roads, `decals`, the texture sets for Decal components, `roads`, the types of roads with the
# surfaces and the paint they are made of, or `tunnels`, what a TunnelInterior is covered with.

ENGINE="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="${1:?usage: import-standard-materials.sh PROJECT [standard|decals|roads|tunnels]}"
LIBRARY="$ENGINE/materials/${2:-standard}"

if [ ! -f "$PROJECT/azora.azon" ]; then
    echo "Project manifest missing from $PROJECT" >&2
    exit 1
fi

python3 - "$LIBRARY" "$PROJECT" <<'PY'
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile

library, project = map(Path, sys.argv[1:])
STANDARD = ("standard", ("Textures/Standard/*/*.aztexture", "Materials/Standard/*.az"))
# What a road type is covered with that is a surface of the land too.
SHARED = ("asphalt", "grass", "gravel", "soil-forest")
libraries = {
    "standard": [STANDARD],
    "decals": [("decals", ("Textures/Decals/*/*.aztexture",))],
    "tunnels": [("tunnels", ("Textures/Tunnels/*/*.aztexture", "Materials/Tunnels/*.az"))],
    "roads": [("roads", ("Roads/*.azon", "Textures/Roads/*/*.aztexture", "Materials/Roads/*.az")),
              ("decals", ("Textures/Decals/paint-*/*.aztexture",)),
              ("standard", tuple(f"{folder}{name}{rest}" for name in SHARED for folder, rest in
                                 (("Textures/Standard/", "/*.aztexture"), ("Materials/Standard/", ".az"))))],
}
for folder, pattern in ((library.parent / name, pattern) for name, patterns in libraries[library.name] for pattern in patterns):
    sources = sorted(folder.glob(pattern))
    if not sources:
        sys.exit(f"Standard material library assets missing: {folder / pattern}")
    for source in sources:
        target = project / source.relative_to(folder)
        if target.exists() or target.is_symlink():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent) as staged, source.open("rb") as data:
            shutil.copyfileobj(data, staged)
            staged.flush()
            try:
                os.link(staged.name, target)
            except FileExistsError:
                pass
PY
