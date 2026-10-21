#!/usr/bin/env python3
"""Decision simulator builder: validate a decision spec and render the self-contained dashboard.

  python3 scripts/build.py check  SPEC.json       # validate only
  python3 scripts/build.py build  SPEC.json [OUT]  # validate + write HTML (default: next to SPEC)
  python3 scripts/build.py summary SPEC.json       # verdict lines from the same JS engine (needs node)

Paths are relative to the skill folder. Spec format and the rules behind it: SKILL.md.
"""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


class SpecError(ValueError):
    pass


def validate(spec):
    """Return a list of problems; empty means the spec is buildable."""
    errs = []

    def need(cond, msg):
        if not cond:
            errs.append(msg)
        return cond

    for k in ("id", "title", "question", "date", "options", "criteria", "scores", "scenarios"):
        need(k in spec, f"missing key: {k}")
    if errs:
        return errs
    need(ID.match(str(spec["id"])), f"id must be a lowercase slug: {spec['id']!r}")
    need(re.match(r"^\d{4}-\d{2}-\d{2}$", str(spec["date"])), "date must be YYYY-MM-DD")
    need(spec.get("weights_source") in ("user", "user-adjusted", "Claude-proposed"),
         "weights_source must be user, user-adjusted or Claude-proposed")

    opts, crits = spec["options"], spec["criteria"]
    need(2 <= len(opts) <= 6, f"2-6 options, got {len(opts)}")
    need(2 <= len(crits) <= 12, f"2-12 criteria, got {len(crits)}")
    oids = [o.get("id") for o in opts]
    cids = [c.get("id") for c in crits]
    for kind, ids in (("option", oids), ("criterion", cids)):
        need(len(set(ids)) == len(ids), f"duplicate {kind} ids")
        for i in ids:
            need(isinstance(i, str) and ID.match(i), f"bad {kind} id: {i!r}")
    for o in opts:
        need(str(o.get("name", "")).strip(), f"option {o.get('id')} has no name")
    for c in crits:
        need(str(c.get("name", "")).strip(), f"criterion {c.get('id')} has no name")
        w = c.get("weight")
        need(isinstance(w, (int, float)) and 0 <= w <= 10, f"criterion {c.get('id')}: weight must be 0-10")
        if c.get("must") is not None:
            m = c["must"].get("min") if isinstance(c["must"], dict) else None
            need(isinstance(m, (int, float)) and 1 <= m <= 10, f"criterion {c.get('id')}: must.min must be 1-10")
    need(sum(c.get("weight", 0) or 0 for c in crits) > 0, "all weights are zero")

    sc = spec["scores"]
    for o in oids:
        for c in cids:
            cell = (sc.get(o) or {}).get(c)
            if not need(isinstance(cell, dict), f"score missing: {o}/{c}"):
                continue
            s = cell.get("s")
            need(isinstance(s, (int, float)) and 1 <= s <= 10, f"score {o}/{c} must be 1-10, got {s!r}")
            # the reason is the point: a bare number is the model's opinion dressed up as data
            need(str(cell.get("why", "")).strip(), f"score {o}/{c} has no reason ('why')")

    scens = spec["scenarios"]
    sids = [s.get("id") for s in scens]
    need("base" in sids, "scenarios must include id 'base'")
    need(len(set(sids)) == len(sids), "duplicate scenario ids")
    need(1 <= len(scens) <= 5, "1-5 scenarios")
    ptot = 0.0
    for s in scens:
        p = s.get("p")
        if need(isinstance(p, (int, float)) and 0 <= p <= 1, f"scenario {s.get('id')}: p must be 0-1"):
            ptot += p
        need(str(s.get("name", "")).strip(), f"scenario {s.get('id')} has no name")
        for o, row in (s.get("overrides") or {}).items():
            need(o in oids, f"scenario {s.get('id')}: unknown option {o}")
            for c, v in (row or {}).items():
                need(c in cids, f"scenario {s.get('id')}: unknown criterion {c}")
                need(isinstance(v, (int, float)) and 1 <= v <= 10, f"scenario {s.get('id')}: {o}/{c} must be 1-10")
        if s.get("id") != "base" and s.get("overrides"):
            need(str(s.get("why", "")).strip(), f"scenario {s.get('id')} overrides scores but has no 'why'")
    need(abs(ptot - 1.0) <= 0.011, f"scenario probabilities sum to {ptot:.3f}, not 1")
    return errs


def load(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = validate(spec)
    if errs:
        raise SpecError("spec invalid:\n  - " + "\n  - ".join(errs))
    return spec


def render(spec):
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    engine = (HERE / "engine.js").read_text(encoding="utf-8")
    # any "<" in the JSON could close or confuse the script block; \u003c is the same string to JSON.parse
    data = json.dumps(spec, ensure_ascii=False).replace("<", "\\u003c")
    out = tpl.replace("__TITLE__", html.escape(spec["title"]), 1)
    out = out.replace("__SPEC_JSON__", data, 1)
    out = out.replace("/*__ENGINE__*/", engine, 1)
    return out


def build(spec_path, out_path=None):
    spec = load(spec_path)
    out = Path(out_path) if out_path else Path(spec_path).with_name("decision-simulator.html")
    out.write_text(render(spec), encoding="utf-8")
    return out


def summary(spec_path):
    load(spec_path)
    node = shutil.which("node")
    if not node:
        raise SpecError("node not found: open the HTML for the verdict")
    res = subprocess.run([node, str(HERE / "summary.js"), str(spec_path)], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def headline(spec, v):
    """Plain-text verdict for the chat reply."""
    names = {o["id"]: o["name"] for o in spec["options"]}
    crit = {c["id"]: c["name"] for c in spec["criteria"]}
    n = lambda x, d=2: f"{x:.{d}f}"
    if not v.get("leader"):
        return ["No option passes every must-have."]
    lines = [f"Leader (expected): {names[v['leader']]} · {v['band']} · wins {int(v['robustness'][v['leader']] * 100 + 0.5)}% of noisy runs"]
    if v.get("runnerUp"):
        lines.append(f"Margin {n(v['margin'])} over {names[v['runnerUp']]}")
    f = v.get("nearestWeightFlip")
    if f:
        lines.append(f"Flips if {crit[f['crit']]} weight goes {'below' if f['at'] < f['now'] else 'above'} {n(f['at'])} (now {n(f['now'], 1)}) → {names[f['to']]}")
    frag = [x for x in v.get("fragility", []) if x.get("points") is not None and (x.get("leaderCan") or x.get("rivalCan"))]
    if frag and v.get("runnerUp"):
        x = min(frag, key=lambda x: x["points"])
        who, way = (names[v["leader"]], "lower") if x.get("leaderCan") else (names[v["runnerUp"]], "higher")
        lines.append(f"Most fragile score: {who} on {crit[x['crit']]}, {n(x['points'], 1)} points {way} ties the top two")
    lines.append("By scenario: " + " · ".join(f"{s['name']} {names.get(v['byScenario'][s['id']], 'none')}" for s in spec["scenarios"]))
    return lines


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "build", "summary"):
        print(__doc__)
        return 2
    try:
        if argv[0] == "check":
            load(argv[1])
            print("OK")
        elif argv[0] == "build":
            out = build(argv[1], argv[2] if len(argv) > 2 else None)
            print(f"built {out} ({out.stat().st_size // 1024} KB)")
            try:
                print("\n".join(headline(load(argv[1]), summary(argv[1]))))
            except SpecError as e:
                print(e)
        else:
            print("\n".join(headline(load(argv[1]), summary(argv[1]))))
    except SpecError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
