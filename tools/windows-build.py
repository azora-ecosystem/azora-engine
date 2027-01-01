"""Portable Studio project driver. Run with the bundled isolated Python."""
import contextlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

tools = Path(__file__).resolve().parent
sys.path.insert(0, str(tools))
import azpm

root = tools.parent.parent
project = Path(sys.argv[1]).resolve()
action = sys.argv[2]
compiler = root / "azora.exe"
build = project / ".azora-build" / "vulkan-windows"


def run(*args, **kwargs):
    subprocess.run([a.as_posix() if isinstance(a, Path) else a for a in args],
                   check=True, **kwargs)


def stage(src):
    plan = io.StringIO()
    with contextlib.redirect_stdout(plan):
        azpm._cmd_resolve(azpm.Workspace(), project.as_posix())
    suffix = ""
    for line in plan.getvalue().splitlines():
        kind, a, *more = line.split("\t")
        if kind == "ENTRY":
            if Path(a).name != a or ":" in a:
                sys.exit("Invalid project entry")
            entry = src / a
        elif kind == "ENTRYPOINT":
            suffix = "\n" + Path(a).read_text(encoding="utf-8") + "\n" + more[0] + "\n"
        elif kind in ("SOURCE", "STAGE"):
            dest = (src / more[0]).resolve()
            dest.relative_to(src)
            dest.mkdir(parents=True, exist_ok=True)
            if kind == "SOURCE":
                shutil.copyfile(a, dest / Path(a).name)
            else:
                for directory in (Path(a), Path(a).parent / "vulkan"):
                    for path in directory.glob("*.az"):
                        shutil.copyfile(path, dest / path.name)
    for path in (project / "src").glob("*.az"):
        shutil.copyfile(path, src / path.name)
    if not entry.is_file():
        sys.exit(f"Missing project entry {entry.name}")
    with entry.open("ab") as stream:
        stream.write(suffix.encode())
    return entry


def shaders(out):
    packages = tools.parent / "packages"
    imports = []
    for folder in [*sorted(packages.glob("*/shaders")), project]:
        imports.extend(["--import-path", folder])
    spirv = out / "spirv"
    spirv.mkdir(parents=True, exist_ok=True)
    for directory, folders, files in os.walk(project):
        folders[:] = [f for f in folders if not f.startswith(".") and f != "build"
                      and not Path(directory, f, "azora.azon").exists()]
        for name in sorted(files):
            if not name.endswith(".az"):
                continue
            path = Path(directory, name)
            text = path.read_text(encoding="utf-8")
            if not (re.search(r'@Execution\s*\(\s*"GPU"\s*\)', text)
                    and re.search(r"^\s*@(Vertex|Fragment|Compute)(?:[\s(]|$)", text, re.M)):
                continue
            stamp = (spirv / "project" / path.relative_to(project)).with_suffix(".spv.stamp")
            stamp.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as temp:
                run(compiler, "compile", "spv", path, "--profile", "vulkan1.0", *imports,
                    "-o", Path(temp).as_posix() + "/")
                products = sorted(Path(temp).glob("*.spv"))
                if not products:
                    sys.exit(f"No SPIR-V generated for {path}")
                for product in products:
                    shutil.copyfile(product, stamp.parent / product.name)
                binding = Path(str(stamp) + ".bindings")
                binding.unlink(missing_ok=True)
                run(sys.executable, "-I", "-B", tools / "material-bindings.py", path, binding)
                stamp.write_bytes("".join(p.name + "\n" for p in products).encode())
    run(sys.executable, "-I", "-B", tools / "vulkan-shaders.py", spirv, packages, project)


def main():
    if action == "shaders":
        shaders(build.parent / "shaders")
        return
    if action not in ("inspect", "build", "run"):
        sys.exit("Unknown project action")
    build.mkdir(parents=True, exist_ok=True)
    name = re.sub("[^A-Za-z0-9_-]", "", project.name) or "app"
    exe = build / (name + ".exe")
    with tempfile.TemporaryDirectory(dir=build) as temp:
        src = Path(temp) / "src"
        src.mkdir()
        entry = stage(src)
        if action == "inspect":
            run(compiler, "analyze", entry)
            return
        ir = Path(temp) / "app.ll"
        with ir.open("wb") as stream:
            run(compiler, "compile", "llvm", entry, stdout=stream)
        win = Path(temp) / "win.ll"
        run(sys.executable, "-I", "-B", tools / "abi.py", ir, win)
        runtime = root / "runtime"
        run(root / "llvm/bin/clang.exe", "-O0", "-Wno-override-module", win,
            *sorted(runtime.glob("*.obj")), runtime / "libazora_voice.a",
            runtime / "SDL2.lib", runtime / "vulkan-1.lib", "-static", "-lwinpthread", "-o", exe)
    shutil.copyfile(root / "SDL2.dll", build / "SDL2.dll")
    out = build / "shaders"
    shutil.copytree(root / "shaders", out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("project"))
    shaders(out)
    print(exe.as_posix(), flush=True)
    if action == "run":
        os.environ["AZORA_SHADER_DIR"] = out.as_posix()
        run(exe, cwd=project)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode or 1)
