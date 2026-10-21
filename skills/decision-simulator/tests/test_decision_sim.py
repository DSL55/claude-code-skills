"""decision_sim: spec validation, self-contained build, engine maths against hand-computed values.

Fixture abc.json, weights cost 5 / comfort 4 / risk 1, Base totals A 6,4 · B 7,1 · C 6,1.
Leader-vs-rival is linear in one weight, so the flip points below are exact roots, not sweep steps.
"""
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FIX = SKILL / "tests" / "fixtures" / "abc.json"
SIM = SKILL / "scripts"
sys.path.insert(0, str(SIM))
import build  # noqa: E402

NODE = shutil.which("node")


def spec():
    return json.loads(FIX.read_text())


def engine(spec_obj, view, js):
    """Run a JS expression against the engine; `m` is the model, `E` the engine."""
    code = (
        f"var E=require({json.dumps(str(SIM / 'engine.js'))});"
        f"var m=E.modelFromSpec({json.dumps(spec_obj)});var view={json.dumps(view)};"
        f"process.stdout.write(JSON.stringify({js}));"
    )
    return json.loads(subprocess.run([NODE, "-e", code], capture_output=True, text=True, check=True).stdout)


class Validate(unittest.TestCase):
    def test_fixture_valid(self):
        self.assertEqual(build.validate(spec()), [])

    def test_score_without_reason_rejected(self):
        s = spec()
        s["scores"]["a"]["cost"]["why"] = "  "
        self.assertTrue(any("no reason" in e for e in build.validate(s)))

    def test_out_of_range_and_missing_cells(self):
        s = spec()
        s["scores"]["b"]["risk"]["s"] = 11
        del s["scores"]["c"]["comfort"]
        errs = build.validate(s)
        self.assertTrue(any("b/risk must be 1-10" in e for e in errs))
        self.assertTrue(any("score missing: c/comfort" in e for e in errs))

    def test_probabilities_and_base(self):
        s = spec()
        s["scenarios"][1]["p"] = 0.5
        self.assertTrue(any("sum to" in e for e in build.validate(s)))
        s = spec()
        s["scenarios"][0]["id"] = "central"
        self.assertTrue(any("include id 'base'" in e for e in build.validate(s)))

    def test_override_needs_reason_and_valid_ids(self):
        s = spec()
        del s["scenarios"][1]["why"]
        s["scenarios"][2]["overrides"]["z"] = {"cost": 5}
        errs = build.validate(s)
        self.assertTrue(any("best overrides scores but has no 'why'" in e for e in errs))
        self.assertTrue(any("unknown option z" in e for e in errs))

    def test_weights_source_required(self):
        s = spec()
        del s["weights_source"]
        self.assertTrue(any("weights_source" in e for e in build.validate(s)))


class Build(unittest.TestCase):
    def test_self_contained_and_injected(self):
        s = spec()
        s["title"] = "A </script> <b>test</b>"
        s["options"][0]["name"] = "</script><script>alert(1)</script>"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "spec.json"
            p.write_text(json.dumps(s))
            out = build.build(p)
            h = out.read_text()
        self.assertNotRegex(h, r"(src|href)\s*=\s*[\"']https?:")
        self.assertNotIn("@import", h)
        self.assertNotIn("__SPEC_JSON__", h)
        self.assertNotIn("/*__ENGINE__*/", h)
        self.assertIn("<title>A &lt;/script&gt; &lt;b&gt;test&lt;/b&gt;</title>", h)
        # exactly the three script tags of the template survive the hostile names
        self.assertEqual(len(re.findall(r"<script", h)), 3)
        self.assertIn("Decision simulator", h)


@unittest.skipUnless(NODE, "node not installed")
class Engine(unittest.TestCase):
    def test_base_totals_and_leader(self):
        r = engine(spec(), "base", "E.rank(m,view)")
        self.assertEqual([x["id"] for x in r], ["b", "a", "c"])
        for x, t in zip(r, (7.1, 6.4, 6.1)):
            self.assertAlmostEqual(x["total"], t)

    def test_expected_view_is_probability_weighted(self):
        r = {x["id"]: x["total"] for x in engine(spec(), "expected", "E.rank(m,view)")}
        self.assertAlmostEqual(r["a"], 6.525)  # A cost 0,5*4 + 0,25*6 + 0,25*3 = 4,25
        self.assertAlmostEqual(r["b"], 6.9)    # B comfort 0,5*6 + 0,25*6 + 0,25*4 = 5,5

    def test_exact_weight_flips(self):
        f = {x["crit"]: x for x in engine(spec(), "base", "E.weightFlips(m,view)")}
        self.assertAlmostEqual(f["cost"]["down"]["at"], 3.25)
        self.assertEqual(f["cost"]["down"]["to"], "a")
        self.assertIsNone(f["cost"]["up"])
        self.assertAlmostEqual(f["comfort"]["down"]["at"], 2 / 3)
        self.assertEqual(f["comfort"]["down"]["to"], "c")
        self.assertAlmostEqual(f["comfort"]["up"]["at"], 19 / 3)
        self.assertAlmostEqual(f["risk"]["up"]["at"], 8)

    def test_score_fragility(self):
        g = {x["crit"]: x for x in engine(spec(), "base", "E.scoreFragility(m,view)")}
        self.assertAlmostEqual(g["cost"]["points"], 1.4)
        self.assertTrue(g["cost"]["leaderCan"])
        self.assertFalse(g["comfort"]["rivalCan"])  # A comfort 9 + 1,75 > 10
        self.assertFalse(g["risk"]["leaderCan"])    # B risk 7 - 7 < 1

    def test_must_have_knockout_by_scenario(self):
        r = engine(spec(), "worst", "E.rank(m,view)")
        self.assertEqual(r[-1]["id"], "a")
        self.assertEqual(r[-1]["ko"], ["cost"])
        self.assertEqual(engine(spec(), "base", "E.knockouts(m,'expected')")["a"], [])

    def test_verdict_scenarios_robustness_drift(self):
        v = engine(spec(), "base", "E.verdict(m,view)")
        self.assertEqual(v["byScenario"], {"base": "b", "best": "a", "worst": "b"})
        self.assertAlmostEqual(sum(v["robustness"].values()), 1.0)
        self.assertGreater(v["robustness"]["b"], v["robustness"]["a"])
        self.assertEqual(v["nearestWeightFlip"]["crit"], "cost")
        self.assertFalse(v["drift"]["changedLeader"])
        # deterministic: same seed, same share
        self.assertEqual(v["robustness"], engine(spec(), "base", "E.verdict(m,view).robustness"))
        moved = engine(spec(), "base", "(m.weights.cost=2, E.verdict(m,view))")
        self.assertEqual(moved["leader"], "a")
        self.assertTrue(moved["drift"]["changedLeader"])
        self.assertEqual(moved["drift"]["intakeLeader"], "b")

    def test_single_eligible_option_has_no_flips(self):
        s = copy.deepcopy(spec())
        for o in ("a", "c"):
            s["scores"][o]["cost"]["s"] = 2
        self.assertEqual(engine(s, "base", "E.weightFlips(m,view)"), [])
        self.assertEqual(engine(s, "base", "E.verdict(m,view).leader"), "b")

    def test_summary_cli(self):
        v = build.summary(FIX)
        self.assertEqual(v["leader"], "b")
        lines = build.headline(spec(), v)
        self.assertIn("Margin 0.38 over Option A", lines[1])


if __name__ == "__main__":
    unittest.main()
