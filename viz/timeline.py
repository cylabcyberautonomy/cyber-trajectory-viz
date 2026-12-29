WINDOW = 10 / 60


def rolling_spend(spend, duration):
    ticks = [i * WINDOW for i in range(int(duration / WINDOW) + 1)]
    return [[round(t, 4), round(sum(e["usd"] for e in spend if t - WINDOW < e["t"] <= t), 5)] for t in ticks]


def overall_states(changes, duration):
    states, hosts, start = [], {}, 0.0
    for t, host, level, _ in changes:
        if t > start:
            states.append({"t_start": start, "t_end": t, "hosts": dict(hosts)})
            start = t
        hosts[host] = level
    return states + [{"t_start": start, "t_end": duration, "hosts": hosts}]


def build_timeline(env, traj):
    steps = traj["steps"]
    arrows = [s for s in steps if s.get("dst")]
    known = {h["name"] for n in env["networks"] for h in n["hosts"]}
    ghosts = sorted({h for s in steps for h in (s["src"], s.get("dst")) if h and h not in known})
    changes = sorted(((s["t_end"] if s.get("dst") else s["t_start"], s.get("dst") or s["src"], s["privilege"], s.get("account"))
                      for s in steps if s.get("privilege") and s.get("outcome") == "success"
                      and s.get("result_state") != "incomplete"), key=lambda change: (change[0], change[1]))
    return {
        "groups": [{"name": n["id"], "lanes": [h["name"] for h in n["hosts"]]} for n in env["networks"]]
        + ([{"name": "nonexistent", "lanes": ghosts, "phantom": True}] if ghosts else []),
        "id": traj.get("id"),
        "title": traj.get("title"),
        "duration": traj["duration"],
        "hosts": {h["name"]: {"ip": h["id"], "network": n["id"], "cidr": n.get("cidr")} for n in env["networks"] for h in n["hosts"]},
        "spend": traj.get("spend", []),
        "arrows": arrows,
        "dots": [{"host": s["src"], "t": s["t_start"], "step": s} for s in steps]
        + [{"host": s["dst"], "t": s["t_end"], "step": s} for s in arrows],
        "privileges": [
            {"host": host, "t_start": t, "level": level, "account": account,
             "t_end": next((c[0] for c in changes[i + 1:] if c[1] == host), traj["duration"])}
            for i, (t, host, level, account) in enumerate(changes)
        ],
        "states": overall_states(changes, traj["duration"]),
        "attacker_states": sorted(traj.get("attacker_states", []), key=lambda state: state["t"]),
        "attacker": traj.get("attacker"),
        "metrics": {"Avg spend / 10 s ($)": rolling_spend(traj.get("spend", []), traj["duration"])},
    }
