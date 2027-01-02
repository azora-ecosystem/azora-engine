"""Run the same Engine calculations and target-compiled C buffer contract."""
import argparse
import ctypes
import math
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys

project = Path(__file__).resolve().parent
root = project.parents[1]
out = project / ".azora-build"
target = {"darwin": "macos", "win32": "windows"}.get(sys.platform, sys.platform)
entry = out / f"vulkan-{target}/src/main.az"
compiler = os.environ.get("AZORA_COMPILER_BIN", root.parent / "azora-lang/build/release/azora")
clang = os.environ.get("AZORA_CLANG", "/usr/bin/clang" if sys.platform == "darwin" else "clang")
sources = [project / "record.c", root / "runtime/src/ffi/az_ffi.c"]
flags = ["-O2", "-Wno-override-module", "-I", root / "runtime/include"]
sanitize = ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
libs = {"macos": ["-lobjc"], "windows": []}.get(target, ["-ldl", "-lm"])
ir = out / "probe.ll"


def run(*cmd, capture=False):
    return subprocess.run(cmd, check=True, text=True, cwd=root,
                          stdout=subprocess.PIPE if capture else None).stdout


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(label, output, width=None, reference=None):
    (out / f"{label}.txt").write_text(output)
    rows = [line.split() for line in output.splitlines()]
    layout = ""
    if width:
        header = rows.pop(0)
        require(header[0] == "abi" and int(header[3]) == width, f"{label}: bad ABI {header}")
        layout = f", C size/alignment/pointer bytes {'/'.join(header[1:])}, packed record"
    require(len(rows) == 606, f"{label}: incomplete output, got {len(rows)} rows")
    for tag, name, key in rows[:2]:
        # Independent unsigned FNV-1a, converted to signed only at the ABI.
        value = 14695981039346656037
        for byte in name.encode():
            value = (value ^ byte) * 1099511628211 % (1 << 64)
        require(tag == "key" and int(key) == ctypes.c_int64(value).value, f"{label}: {name} key {key}")
    for tag, raw, *values in rows[2:5]:
        n = int(raw)
        quotient = abs(n) // 3 * (-1 if n < 0 else 1)
        expected = [n % (1 << 64) >> 32, n >> 63, ctypes.c_int64(n << 33).value,
                    ctypes.c_int32(n).value, quotient, n - 3 * quotient]
        require(tag == "bits" and list(map(int, values)) == expected, f"{label}: integer results for {raw}")
    require(rows[5][0] == "leases", f"{label}: missing audio lease checks")
    if reference is not None:
        require(rows[:6] == reference[:6], f"{label}: integer, ECS or lease divergence")
    largest = 0.0
    for i, row in enumerate(rows[6:]):
        require(len(row) == 5 and row[:2] == ["step", str(i)], f"{label}: missing physics step {i}")
        for column, value in enumerate(row[2:], 2):
            x = float(value)
            require(math.isfinite(x), f"{label}: non-finite value at step {i}")
            if reference is not None:
                y = float(reference[6 + i][column])
                require(math.isclose(x, y, abs_tol=1e-12, rel_tol=1e-12),
                        f"{label}: step {i}, column {column}: {x} vs interpreter {y}")
                largest = max(largest, abs(x - y))
    print(f"PASS {label}{layout}, ECS, integers, audio leases, 600 physics steps"
          + (f", max absolute difference {largest:g}" if reference is not None else ""), flush=True)
    return rows


def check_callback():
    # Use the production SDL driver. A dummy sink would hide lifetime bugs.
    require(os.environ.get("SDL_AUDIODRIVER") not in {"dummy", "disk"}, "Select a real SDL output device")
    script = entry.with_name("callback.az")
    shutil.copyfile(project / "callback.az", script)
    run(compiler, "compile", "llvm", script, "-o", out / "callback.ll")
    cflags = shlex.split(run("pkg-config", "--cflags", "sdl2", "vulkan", capture=True))
    sdl = shlex.split(run("pkg-config", "--libs", "sdl2", capture=True))
    binary = out / "callback"
    run(clang, *flags, *sanitize, *cflags, out / "callback.ll", root / "runtime/src/vulkan/audio.c",
        root / "runtime/src/ffi/az_ffi.c", *libs, *sdl, "-o", binary)
    run(binary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-only", action="store_true", help="run interpreter and host Clang only")
    parser.add_argument("--audio", action="store_true", help="also open the actual SDL output device")
    args = parser.parse_args()
    # Stage the same portable contracts the SDL audio driver implements.
    os.environ.update(AZORA_RENDERER="vulkan", AZORA_TARGET=target)
    os.environ["AZORA_COMPILER_BIN"] = str(compiler)
    run("bash", root / "tools/build.sh", project, "check")
    # Interpreted code has no FFI. It runs the identical parity module.
    script = entry.with_name("interpreted.az")
    shutil.copyfile(project / "interpreted.az", script)
    reference = verify("interpreter", run(compiler, "run", script, capture=True))
    run(compiler, "compile", "llvm", entry, "-o", ir)
    native = out / "probe"
    run(clang, *flags, *sanitize,
        *sources, ir, *libs, "-o", native)
    verify("native-" + platform.machine(), run(native, capture=True), ctypes.sizeof(ctypes.c_void_p), reference)
    if args.audio:
        check_callback()
    if args.native_only:
        return

    emcc = os.environ.get("EMCC") or shutil.which("emcc") or (
        Path(os.environ.get("EMSDK", Path.home() / "emsdk")) / "upstream/emscripten/emcc")
    common = [emcc, *flags, "-Wno-unused-command-line-argument", *sources, "-sENVIRONMENT=node"]
    run(compiler, "compile", "wasm", entry, "-o", out / "probe.wasm")
    host = project / "wasm32.cjs"
    exports = run("node", host, "--exports", capture=True).strip()
    run(*common, "--no-entry", "-sMODULARIZE", "-sEXPORTED_FUNCTIONS=" + exports,
        "-o", out / "runtime.cjs")
    verify("wasm32", run("node", host, capture=True), 4, reference)
    linked = out / "linked.cjs"
    run(*common, "-m64", ir, "-o", linked)
    options = run("node", "--v8-options", capture=True)
    memory64 = ["--experimental-wasm-memory64"] if "--experimental-wasm-memory64 " in options else []
    verify("wasm64", run("node", *memory64, linked, capture=True), 8, reference)


if __name__ == "__main__":
    main()
