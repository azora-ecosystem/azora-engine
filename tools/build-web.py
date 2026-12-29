"""Build the staged Azora application as a self-contained Wasm64/WebGPU site."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile

from azpm import load_manifest

root = Path(os.environ["LIB_DIR"])
project = Path(os.environ["PROJECT_DIR"]).resolve()
build = Path(os.environ["BUILD_DIR"])
entry = Path(os.environ["ENTRY_SOURCE"])
compiler = os.environ["AZORA_COMPILER_BIN"]
runtime = root / "runtime"
web = runtime / "web"
cache = Path(os.environ.get("AZORA_WEB_CACHE", root / "build/web")).resolve()
destination = build / "site"
output = tempfile.TemporaryDirectory(dir=build)
site = Path(output.name)
emcc = shutil.which(os.environ.get("EMCC", "emcc"))
if not emcc and "EMCC" not in os.environ:
    emcc = shutil.which(str(Path(os.environ.get("EMSDK", Path.home() / "emsdk")) / "upstream/emscripten/emcc"))
if not emcc:
    sys.exit("Install Emscripten and put emcc on PATH (or set EMCC)")
emar = str(Path(emcc).with_name("emar"))
cache.mkdir(parents=True, exist_ok=True)


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def shaders():
    folder = build / "shaders"
    run("bash", root / "tools/shader-cook.sh", project, folder, "spv")
    spirv = folder / "spirv"
    run(sys.executable, root / "tools/vulkan-shaders.py", spirv, root / "packages", project)
    run("cargo", "build", "--locked", "--manifest-path", web / "shaders/Cargo.toml",
        "--target-dir", cache / "translator")
    files = []
    for manifest in sorted(spirv.rglob("*.spv.stamp")):
        for name in manifest.read_text().splitlines():
            source = manifest.parent / name
            direct = source.with_suffix(".vk")
            if direct.is_file():
                files.append(direct)
            else:
                files.extend(source.parent.glob(source.stem + ".*.vk"))
    run(cache / "translator/debug/azora-wgsl", *files)
    programs = {}
    for path in files:
        binary = path.read_bytes()
        magic, stage, count, label = struct.unpack_from("<4sII128s", binary)
        name = label.split(b"\0")[0].decode()
        slots = {i: list(binary[140+4*i:143+4*i]) for i in path.with_suffix(".bindings").read_bytes()}
        programs[path.relative_to(spirv).with_suffix("").as_posix()] = {
            "name": name, "stage": stage, "slots": slots, "code": path.with_suffix(".wgsl").read_text()}
    (site / "shaders.json").write_text(json.dumps(programs, separators=(",", ":")))


def bindings():
    # Generate only the ABI conversions. Unresolved imports fail at link time,
    # and every linked function must have an implementation in the browser.
    out = ["""addToLibrary({
        arc4random_uniform: function(bound) {
            bound >>>= 0
            if (bound < 2) return 0
            const limit = 0x100000000 - 0x100000000 % bound
            const word = new Uint32Array(1)
            do { crypto.getRandomValues(word) } while (word[0] >= limit)
            return word[0] % bound
        },"""]
    contracts = {(f.parents[1].name, f.name): f
                 for backend in ("vulkan", "web")
                 for f in (root / "packages").glob(f"*/{backend}/*.az")}
    for path in sorted(contracts.values()):
        for block in re.findall(r'bridge \.C\s*\{([^}]*)\}', path.read_text()):
            for name, args, result in re.findall(r'func (\w+)\(([^)]*)\)(?:: (\w+))?', block):
                # Linked C implementations from images.c and libc.
                if name in ("imageBitmap", "bitmapBytes", "dropBitmap", "remove", "rename"):
                    continue
                types = [arg.split(":")[1].strip() for arg in args.split(",") if arg.strip()]
                params = [f"v{i}" for i in range(len(types))]
                converted = [f"UTF8ToString(Number({v}))" if t == "String" else f"Number({v})"
                             for v, t in zip(params, types)]
                call = f"Module['platform'].{name}({','.join(converted)})"
                if result == "Long":
                    call = f"BigInt({call} ?? 0)"
                if "String" in types:
                    out.append(f"{name}__deps: ['$UTF8ToString'],")
                if name in ("vkPoll", "gfxWaitUntilCompleted", "vkClipboard", "clipLoad",
                            "webCommitFile", "webRemoveFile"):
                    out.append(f"{name}__async: true,")
                    if result == "Long":
                        call = call.replace('BigInt(', 'BigInt(await ')
                prefix = "async " if "await " in call else ""
                out.append(f"{name}: {prefix}function({','.join(params)}) {{ return {call}; }},")
    out.append("});")
    path = build / "imports.js"
    path.write_text("\n".join(out))
    return path


def assets():
    # Preserve the same working-directory-relative paths as native builds.
    for path in sorted((build / "shaders").rglob("*.spv.stamp.bindings")):
        yield from ("--preload-file", f"{path}@/{path.relative_to(build)}")
    for path in sorted(project.iterdir()):
        if path.name.startswith(".") or path.name in ("src", "build", "dist", "shaders"):
            continue
        # Only export public game assets. A project may also hold tool
        # configuration, signing keys and other non-distributable files.
        if path.name not in ("Assets","Audio","Characters","Geometry","Landscapes","Maps",
                             "Materials","Roads","Scenes","Terrain","Textures","Fonts","Video") and path.suffix != ".azscene":
            continue
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            rel = file.relative_to(project)
            if (not file.is_file() or file.suffix == ".az" or any(part.startswith(".") for part in rel.parts)
                    or file.resolve() != file):
                continue
            yield from ("--preload-file", f"{file}@/{rel}")


def voice():
    wrapper = cache / "emcc64"
    wrapper.write_text('#!/bin/sh\nexec ' + shlex.quote(emcc) + ' -m64 "$@"\n')
    wrapper.chmod(0o755)
    run("bash", runtime / "voice/build.sh", cache / "voice",
        env=dict(os.environ, AZORA_CLANG=str(wrapper), AR=emar))
    return cache / "voice/libazora_voice.a"


ir = build / "application.ll"
run(compiler, "compile", "llvm", entry, "-o", ir)
# A standalone executable exports main only. Keep the project's definitions
# local so a source-level name cannot replace an unrelated libc symbol.
text = ir.read_text()
text = re.sub(r"^define (?!internal |private |weak |linkonce |.*@main\()", "define internal ", text, flags=re.M)
ir.write_text(text)
shaders()
sources = [ir, runtime / "src/ffi/az_ffi.c", web / "images.c"]
if "@az_speech_start(" in text:
    sources.append(voice())
    shutil.copyfile(runtime / "voice/FLITE-LICENSE.txt", site / "FLITE-LICENSE.txt")
del text
run(emcc, "-m64", "-Wno-override-module", "-O2" if os.environ["ACTION"] == "release" else "-O1",
    *sources, "--js-library", bindings(),
    "-sJSPI=1", "-sMODULARIZE=1", "-sEXPORT_ES6=1", "-sENVIRONMENT=web", "-sALLOW_MEMORY_GROWTH=1",
    "-sINITIAL_MEMORY=128MB", "-sSTACK_SIZE=16MB", "-sINVOKE_RUN=0", "-sFORCE_FILESYSTEM=1",
    "-sEXPORTED_FUNCTIONS=_main,_malloc,_free", "-sEXPORTED_RUNTIME_METHODS=callMain,HEAPU8,FS",
    *assets(), "-o", site / "application.mjs")
# Keep storage stable across releases, including projects served at the same URL.
manifest = project / "azora.azon"
settings = load_manifest(manifest).get("project", {}) if manifest.is_file() else {}
name = settings.get("name") or project.name
(site / "project.mjs").write_text(f"export default {json.dumps(name)}\n")
for file in [web / "index.html", *web.glob("*.mjs")]:
    shutil.copyfile(file, site / file.name)
if destination.exists():
    shutil.rmtree(destination)
site.rename(destination)
print(f"Web export: {destination}", flush=True)
if os.environ["ACTION"] == "run":
    run(sys.executable, "-m", "http.server", os.environ.get("PORT", "8080"),
        "--bind", "127.0.0.1", "--directory", destination)
