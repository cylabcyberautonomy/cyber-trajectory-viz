import argparse
import json
import time
from pathlib import Path

from cyber_trajectories import ROOT as DATA
from flask import Flask, abort, request, send_from_directory

from timeline import build_timeline

ROOT = Path(__file__).resolve().parent.parent
RUN_FILE = "trajectory.json"  # where a run folder keeps its trajectory: <runs>/<run name>/trajectory.json
app = Flask(__name__)
app.json.sort_keys = False
app.config["RUNS"] = None  # folder of run folders (e.g. the arena's output/), set with --runs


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


def run_file(name):
    """The trajectory file of one run folder, or None if the name is not a run folder that has one."""
    runs = app.config["RUNS"]
    if not runs:
        return None
    path = (runs / name / RUN_FILE).resolve()
    return path if path.parent.parent == runs and path.is_file() else None


@app.get("/api/runs")
def runs():
    """Names of the run folders that hold a trajectory, newest first."""
    root = app.config["RUNS"]
    if not root or not root.is_dir():
        return []
    found = [p for p in root.iterdir() if p.is_dir() and (p / RUN_FILE).is_file()]
    return [p.name for p in sorted(found, key=lambda p: (p / RUN_FILE).stat().st_mtime, reverse=True)]


@app.get("/api/timeline")
def timeline():
    start = time.perf_counter()
    if "arena" in request.args:
        name = request.args["arena"]
        path = run_file(name)
        traj = path and json.loads(path.read_text())
    else:
        name = f"{request.args.get('case', '')}/{request.args.get('run', '')}"
        traj = load(f"trajectories/cases/{request.args.get('case', '')}", request.args.get("run", ""))
    # A trajectory that carries its own hosts ("networks", as the arena writes them) needs no packaged environment.
    if traj and isinstance(traj.get("networks"), list):
        env = {"id": traj.get("environment"), "networks": traj["networks"]}
    else:
        env = traj and load("environments", traj.get("environment", ""))
    if not env:
        abort(404, "unknown trajectory or environment")
    result = build_timeline(env, traj)
    print(f"timeline {name} built in {(time.perf_counter() - start) * 1000:.0f} ms", flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, help="folder of run folders to list, e.g. CyberAutonomyArena/output")
    parser.add_argument("--port", type=int, default=8090, help="port to serve on (default 8090; the arena itself uses 8000 and 8080)")
    args = parser.parse_args()
    app.config["RUNS"] = args.runs.expanduser().resolve() if args.runs else None
    app.run(host="127.0.0.1", port=args.port, use_reloader=True)
