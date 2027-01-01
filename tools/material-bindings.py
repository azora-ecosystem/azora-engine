import json
import math
from pathlib import Path
import re
import sys

source, output = map(Path, sys.argv[1:])
text = source.read_text(encoding="utf-8")
bindings = re.findall(r"^\s*// @Material (.+)$", text, re.M)
# Whether the Engine may draw many meshes at once with a vertex stage of its own: only where the material's is
# `materialMesh` and nothing else, and where nothing in it can ask for the model of the mesh it is on, which a draw of
# many does not have. What a module of the project does with the uniforms is not known here, so one that has some is
# drawn alone.
stage = re.search(r"\bfunc\s+materialVertex\s*\((.*?)\)\s*:\s*MaterialVertex\s*"
                  r"(?:=\s*materialMesh\s*\(([^()]*)\)|\{\s*return\s+materialMesh\s*\(([^()]*)\)\s*\})", text, re.S)
stock = False
asks = re.search(r"\bfunc\s+(materialMesh|materialPlaced)\b|\bpack\s+MaterialVertex\b|\.\s*model\b", text) or \
    any(not name.startswith(("engine.", "std."))
        for name in re.findall(r"^\s*(?:exposed\s+)?import\s+([\w.]+)", text, re.M))
if stage and not asks:
    parameters = re.findall(r"(\w+)\s*:\s*@(VertexIndex|ReadOnlyStorage|Uniform)", stage.group(1))
    passed = [name.strip() for name in (stage.group(2) or stage.group(3)).split(",")]
    stock = [kind for _, kind in parameters] == ["VertexIndex", "ReadOnlyStorage", "Uniform"] and \
        passed == [name for name, _ in parameters]
if not bindings and not stock:
    sys.exit(0)
if not bindings:
    bindings = ['{"albedo": [0.8, 0.8, 0.82], "textures": []}']
try:
    if len(bindings) != 1:
        raise ValueError("expected one @Material declaration")
    data = json.loads(bindings[0])
    albedo = data["albedo"]
    textures = data["textures"]
    if len(albedo) != 3 or not all(isinstance(value, (int, float)) and math.isfinite(value)
                                  and 0 <= value <= 1 for value in albedo):
        raise ValueError("albedo requires three numbers in 0..1")
    if len(textures) > 8 or any(
        not isinstance(path, str) or not path.endswith((".aztexture", ".aztex"))
        or any(part in ("", ".", "..") for part in path.split("/"))
        or any(ch in path for ch in '\\"\n\r\x00') for path in textures
    ):
        raise ValueError("textures requires at most eight project-relative texture sets")
    kept = {"albedo": albedo, "textures": textures}
    if stock:
        kept["instances"] = True
    output.write_text(json.dumps(kept), encoding="utf-8")
except (KeyError, TypeError, ValueError) as error:
    sys.exit(f"{source}: {error}")
