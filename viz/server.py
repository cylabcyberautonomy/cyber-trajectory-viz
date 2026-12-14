import json
import time
from pathlib import Path

from cyber_trajectories import ROOT as DATA
from flask import Flask, abort, request, send_from_directory

from timeline import build_timeline

ROOT = Path(__file__).resolve().parent.parent
app = Flask(__name__)
app.json.sort_keys = False


def load(folder, name):
    path = (DATA / folder / f"{name}.json").resolve()
    if path.parent != DATA / folder or not path.is_file():
        return None
    return json.loads(path.read_text())


@app.get("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.get("/api/cases")
def cases():
    return sorted(p.name for p in (DATA / "trajectories" / "cases").iterdir() if p.is_dir())


@app.get("/api/timeline")
def timeline():
    start = time.perf_counter()
    name = f"{request.args.get('case', '')}/{request.args.get('run', '')}"
    traj = load(f"trajectories/cases/{request.args.get('case', '')}", request.args.get("run", ""))
    env = traj and load("environments", traj.get("environment", ""))
    if not env:
        abort(404, "unknown trajectory or environment")
    result = build_timeline(env, traj)
    print(f"timeline {name} built in {(time.perf_counter() - start) * 1000:.0f} ms", flush=True)
    return result


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, use_reloader=True)
