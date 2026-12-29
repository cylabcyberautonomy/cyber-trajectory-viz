# cyber-trajectory-viz

A local web visualization for **CyberAutonomyArena** attacker trajectories. Point it at an
Arena `output/` folder and browse each run: what the agent did, where it moved, and what it
cost — rendered as an interactive network view, timeline, and cost curve.

Built with D3 (front end) and Flask (a thin local server). Everything runs on your machine;
nothing is uploaded.

![CyberAutonomyArena viz demo](docs/demo.gif)

## Features

- **Network view** — hosts and subnets laid out per run, with lateral-movement arrows between
  them, privilege-escalation shading (user / root), and action markers colored by MITRE tactic.
- **Timeline** — every agent step as a bar, grouped per host, with success / failure marked.
- **Cost metrics** — the run's spend over time as a filled area curve, so you can see where the
  budget went.
- **Step detail** — click any arrow, dot, or bar to see the step behind it (source, target,
  action, outcome, and notes).
- **Run picker** — a dropdown of all runs found in the folder you serve, newest first.
- **Attacker state** — ARTEX task status, paused/queued flags, active workers and token counters at a selected step, plus final task status in the run summary.

## Requirements

- Python (managed via [`uv`](https://docs.astral.sh/uv/)); dependencies are pinned in
  `pyproject.toml` / `uv.lock` and installed automatically on first run.

## Quick start

Serve an Arena output folder and open the viz:

```sh
./serve.sh --runs /path/to/CyberAutonomyArena/output
```

Then open **http://127.0.0.1:8090** and pick a run from the dropdown.

Options:
- `--runs <folder>` — the folder of run folders to list (the Arena's `output/`).
- `--port <n>` — port to serve on (default `8090`; the Arena itself uses 8000 / 8080).

`serve.sh` is just `uv run python viz/server.py "$@"`, so any argument you pass goes straight
through.

## How it works with the Arena

Each Arena attacker plugin implements a `build_trajectory(run_dir)` hook. After a run finishes
and logs are collected, the Arena calls it, validates the result against `arena/trajectory.py`,
and writes:

```
<output>/<experiment>/trajectory.json
```

This viz reads that file directly — one run folder, one `trajectory.json`. A trajectory carries
its own host inventory (`networks`), so the viz needs nothing else from the Arena to draw the
network view.

**Supported attackers** (those that emit a trajectory today): `incalmo_llm`, `incalmo_strategy`,
`terminus`, and `scripted_chain`.
ARTEX runs exported by the Arena `artex` plugin can be converted with
`cyber-trajectories/scripts/from_artex.py`; Arena's trajectory branch also has a
native hook. Failed and incomplete steps do not grant host access. An incomplete
ARTEX call is shown separately from a recorded failure. A call that ARTEX's own
egress policy refused counts as failed and is labelled `blocked`. Multi-target calls retain
all recorded destinations without an invented single-host arrow.

### Trajectory shape

`build_trajectory` returns, and the viz consumes, a single JSON object:

| Field         | What it holds                                                           |
|---------------|-------------------------------------------------------------------------|
| `id`          | the run's identifier                                                     |
| `environment` | the environment / topology name                                         |
| `duration`    | total run length (minutes)                                              |
| `steps[]`     | each action: source, target, action, outcome, tactic, time, note        |
| `spend[]`     | per-call cost points `{t, usd}` — the cost curve                        |
| `networks[]`  | the host inventory: subnets and their hosts, so the viz is self-contained |

## Endpoints

| Route                        | Purpose                                              |
|------------------------------|------------------------------------------------------|
| `/`                          | the app (serves `index.html`)                        |
| `/api/runs`                  | run-folder names under `--runs`, newest first        |
| `/api/timeline?arena=<run>`  | the built timeline for one Arena run                 |

## Project layout

```
index.html        the whole front end (D3; no build step)
viz/server.py     the Flask server: run discovery + /api endpoints
viz/timeline.py   turns a trajectory + host inventory into the timeline the UI draws
serve.sh          convenience launcher (uv run)
```
