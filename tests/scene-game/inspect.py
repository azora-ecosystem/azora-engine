"""Consume the public play stream from a headless game, never from a saved scene."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def snapshots(output):
    frame = None
    for line in output.splitlines(keepends=True):
        if line.startswith("AZORA_PLAY_V1_BEGIN "):
            frame = int(line.split()[-1])
            body = []
        elif frame is not None and line.startswith("AZORA_PLAY_V1_END "):
            data = json.loads("".join(body))
            require(int(line.split()[-1]) == data["frame"] == frame, "mixed snapshot frames")
            yield data
            frame = None
        elif frame is not None:
            body.append(line)
    require(frame is None, "truncated snapshot")


def inspect(binary):
    with tempfile.TemporaryDirectory() as folder:
        scene = Path(folder) / "scene.azscene"
        authored = {"parent": -1, "components": {"Name": {"value": "Authored"}}}
        scene.write_text(json.dumps({"format": "azora-scene", "version": 2, "entities": [authored]}))
        before = scene.read_bytes(), scene.stat().st_mtime_ns
        env = dict(os.environ, AZORA_HEADLESS="1", AZORA_FRAME_LIMIT="6", AZORA_PHYSICS_RATE="120",
                   AZORA_WORKING_DIRECTORY=folder, AZORA_EMBED="", AZORA_EMBED_SCENE="",
                   AZORA_SHADER_DIR=str(binary.parent / "shaders"), SDL_AUDIODRIVER="dummy")

        def run(interval):
            env["AZORA_PLAY_SNAPSHOT_EVERY"] = interval
            output = subprocess.check_output([binary], cwd=folder, env=env, text=True, timeout=90)
            require("scene game passed" in output, "game did not run through pause and resume")
            require(before == (scene.read_bytes(), scene.stat().st_mtime_ns), "authored scene was written")
            return list(snapshots(output))

        require(not run(""), "snapshot output must be opt-in")
        frames = run("2")
        require([f["frame"] for f in frames] == [1, 3, 5], "unexpected sampling interval")
        identity = set()
        for data, updates in zip(frames, [1, 1, 2]):
            entities = data["entities"]
            require(any(e["components"].get("Name") == authored["components"]["Name"] for e in entities),
                    "authored entity missing")
            player, = [e for e in entities if e["name"] == 'Play "probe"']
            identity.add((player["id"], player["generation"]))
            require(player["components"]["Counter"]["updates"] == updates, "wrong live component")
            system, = [s for s in data["systems"] if s["name"].endswith("countUpdates")]
            require(system["phase"] == "Update" and system["runs"] == updates, "incorrect system trace")
            require(math.isfinite(system["lastMs"]) and system["lastMs"] >= 0, "invalid timing")
        require(len(identity) == 1, "live entity changed identity")
        print("PASS read-only play snapshots")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).resolve())
