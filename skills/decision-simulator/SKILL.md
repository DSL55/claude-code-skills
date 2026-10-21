---
name: decision-simulator
description: Use when the user wants to choose between 2-6 concrete options and asks for a decision simulator, a decision dashboard, a weighted comparison, "help me decide between", "weigh up A vs B vs C", "which should I pick", or wants to test how priorities, costs or risks change the answer. Builds a self-contained interactive HTML page with weight sliders, scenarios, must-haves and the exact weight that would flip the answer. Not for open-ended "should I do anything?" questions with no options yet.
license: MIT
compatibility: Requires Python 3. Node.js is optional (prints the verdict summary in chat).
---

# Decision simulator

The user decides; the page shows how sturdy each answer is. The engine is deterministic and lives in `scripts/` inside this skill folder (`engine.js` = maths, `template.html` = page, `build.py` = validate + render). Claude's job is the spec: honest options, the user's weights, and scores that carry their evidence.

**The weights belong to the user, and the user gives them before seeing any scores.** Weights picked after seeing the scores are the result reverse-engineered. The page flags this ("leads only because the weights moved").

## Steps

1. **Gather what is already known.** Read anything the user points to (notes, quotes, files in the project) so facts go into the scores, not into questions.
2. **Frame in one message** (numbered plain text):
   - the decision in one sentence; options (2-6, including "do nothing" when it is real);
   - proposed criteria (3-8 works best; the validator accepts 2-12), each with its direction ("10 = cheapest");
   - ask for a **0-10 weight per criterion** and any **must-haves** (a floor below which an option is out, whatever its total);
   - ask only for facts you cannot find and that would move a score.
   If the user's message already gives options, weights and must-haves, skip straight to step 3. If the user says "you pick the weights", propose them, set `weights_source: "Claude-proposed"`, and say so in the reply.
3. **Write the spec** to `decisions/YYYY-MM-DD-<slug>/spec.json` in the current project (or where the user asks; the slug names this decision, so earlier decisions on the same date keep their own folders), using `example-spec.json` in this folder as the format. Scoring rules:
   - every cell 1-10, oriented 10 = best for the user; `why` = the evidence in one line (required); `src` = where the figure came from: file path, "user", a URL, "estimate" or "illustrative", or a mix such as "URL + estimate". `src` is optional for pure judgement calls but expected wherever a figure appears; the page shows it next to the reason;
   - public facts (specs, list prices, terms) are looked up, not recalled: `src` = the URL;
   - a number the user has not given and the web cannot settle is never invented: score it as an explicit estimate with the range in `why`, build, and if the verdict hinges on it (step 5) make it the one question in the reply. Ask before building only when the options themselves depend on the answer;
   - when location or currency changes the figures and the user has not said, ask in step 2; if you are already past step 2, state the assumption (e.g. "Netherlands prices, EUR") in `assumptions`;
   - money and other quantities map linearly between two anchors, both written in `assumptions`: 10 at the best realistic figure, and the low anchor at a figure the user would call unacceptable. Never anchor 1 at the worst option: that turns a small gap into 1 versus 10 and lets the convention, not the evidence, decide;
   - a hard limit the user gives in money or units (a budget ceiling, a maximum travel time) is the low anchor at **score 2**, with `must.min: 2` on that criterion: anything beyond the limit scores below 2 and drops out, anything inside stays in. A must-have the user gives as a score is used as given;
   - Best/Worst scenarios override only the cells with real uncertainty, each scenario with a `why`; probabilities sum to 1 (default 25/50/25);
   - `weights_source`: `"user"`, `"user-adjusted"` or `"Claude-proposed"`.
4. **Build:** `python3 <this skill folder>/scripts/build.py build <spec.json>`. Fix every validation error it lists; never loosen the validator. It writes `decision-simulator.html` beside the spec and prints the headline. Tell the user the path so they can open it in a browser (macOS: `open <path>`).
5. **Reply:** the builder's headline lines (they include the nearest weight flip and the most fragile score; without Node, open the page's "What would change the answer" card instead), then one line on what the answer hinges on and what evidence would settle it. If that cell is an estimate, say so plainly: the verdict is provisional until the user supplies the fact. Present; do not choose for the user unless asked.
6. **Afterwards.** Slider and score edits live in the user's browser only. When the user pastes the "Copy result for Claude" JSON and wants to change the structure (add an option or criterion, new facts): fold their edited weights and scores into the spec first, then rebuild. A rebuilt spec starts a fresh browser state, so unsaved edits are lost unless folded in.

## Common mistakes

| Mistake | Fix |
|---|---|
| Scoring first, then asking for weights | Weights in step 2, scores in step 3, always that order |
| "Placeholder" prices or quotes | Ask, or mark `src: "estimate"` with the range |
| Every cell overridden in Best/Worst | Override only what is genuinely uncertain |
| Costs scored as raw money | Convert to 1-10 with 10 = cheapest; put the figure in `why` |
| Must-have as a high weight | A floor is `must.min`, not weight 10 |
| Rebuilding after the user edited in the browser | Get their Copy-result JSON first, fold it in, then rebuild |
| Hand-editing the generated HTML | Change the spec or `scripts/`, then rebuild; tests: `python3 -m unittest discover -s tests` from this folder |
