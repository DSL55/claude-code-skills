---
name: big-project
description: Designs and builds a large, in-depth project with the user over hours, in six steps taken from Alex Albert's (Anthropic) tips on prompting Claude for bigger projects. The steps are a one-to-two-sentence brief, the bar the user will judge it by, an agreed way of working, a rough version first with a look after every change, a cold second opinion, and a closing report on what is still rough and what could not be checked. Use when the user says "help me design and build a large / big / in-depth project", "bigger project", "big build", "long project", or hands over work meant to run for hours and be checked as it goes (a dashboard, model, research system, visual piece, tool, or multi-part document). Not for a quick task or a single file.
---

# Big project

Alex Albert's advice for bigger projects comes down to one line: "Give Claude time, and have it keep looking at its own work." This skill turns that line into six gates. Steps 1-3 happen in conversation before anything is built. Steps 4-6 run while the work is built.

## 1. Keep the idea short
- Restate the project in one or two sentences: what it is, who it is for, what "done" looks like. If the user gave a long description, compress it and show them the short version.
- If there is still no clear object or user, help sharpen the idea first. Don't start building a fog.
- Look for earlier work on the same topic in the project (files, notes, past outputs) and mention it before going further.

## 2. Set the bar
- If the user already said what they will look at, use that and do not ask again. Otherwise ask which details they will look at first. Example: "I'll notice if one tree or the water in the background looks fake."
- Write the answers as a numbered **bar list**. Each line is something a person or a check can test: "every number ties to its source row", "dark mode has no unreadable text", "loads in under 2 s". Add 2-3 lines of your own that the user is likely to judge by and did not name, and mark them as yours.
- Collect **references**: files, pages, screenshots or earlier outputs that show what good looks like. Steps 4 and 5 compare against them.

## 3. Agree how you work together
Default to mode (a) and say so in one line. Switch only if the user objects or asks for (b) or (c):
- **(a) Check in at the end** (default for long builds): "Take your time. If a question comes up, make your best call and flag it so I can review it at the end."
- **(b) Notes at milestones**: stop at each named milestone for the user's notes.
- **(c) Close collaboration**: show each section before the next.

Also agree where the work lives (confirm the folder; never invent a path), and which actions stop for approval whatever the mode: sending, posting, spending money, deleting files, signing up for paid services.

**Set up for a long run.** Before building, check that the run can actually last hours:
- **No stalls.** Name the commands the build will need (installs, test runs, file writes, a local server). If the session would stop to ask permission for them, tell the user now which setting to change (auto mode, or allowing those tools), before they leave.
- **A way to look.** For each bar line, name how it will be checked: a test, script output, a recomputed number, a screenshot or a browser view. If visual output cannot be seen (no screenshot or browser tool), say so now and mark those lines *needs your eye*, rather than finding out at the end.

Ask only the questions still open, as one numbered list, each with a recommended answer. Once the user approves the wording, write the **brief** (idea + bar list + references + mode) to `BRIEF.md` in the project folder, and turn the steps into a visible task list.

## 4. Check the work as it goes
- **Rough version first.** Build an end-to-end rough cut before polishing any one part, so the shape can be judged early.
- **Look after every change.** Look the way the user will: render the page and screenshot it, run the script and read the output, recompute the totals, open the file. Compare it to the references and the bar list, fix what looks off, then look again. A change has not been looked at until its output has been inspected; finishing the edit does not count. Visual work is judged from a screenshot or browser view, never by reading the code; with neither available, the line stays *needs your eye* in the final report.
- When code can test a bar line (a count, a number that ties, a missing field, a page that loads), write the check once and run it on every pass, not by eye.
- **Decision log.** In mode (a), each judgement call goes in `DECISIONS.md` as one line: the question, the call made, why, and how to reverse it. Stop to ask only when different readings lead to materially different work *and* the wrong one would be costly to undo.
- Long runs: write a short progress note at each milestone (doing now / done / next), so a context reset loses nothing.

## 5. Get a second opinion
Drafts look better to their author than they are. At each milestone in mode (b), and before the final report in any mode, get a cold review:
- Give a fresh sub-agent, or a new chat, **only** `BRIEF.md` and the output itself, never the build conversation. Prompt: "Here is what was asked for and what was produced. What needs the most work? Rank the top five problems against the bar list, and name any bar line you could not check."
- Treat the findings as claims, not orders: fix the ones the evidence supports, rebut the rest in one line each, then repeat step 4 on what changed.

## 6. Leave the last look to the user
Close with a short report, written for someone who has not watched the build:
1. **What was built**: path(s) and one line each.
2. **Bar list scorecard**: each line marked met / partly / not met, with how it was checked.
3. **Still rough**: what is weakest, in order, i.e. where to look first.
4. **Could not check**: everything not verified, and why (no access, needs a human eye, needs real data).
5. **Calls to review**: the `DECISIONS.md` entries worth their attention, most consequential first.

The project is not done until the user has taken their last look.

## Boundaries
- Nothing is built before steps 1-3 are approved.
- No parallel sub-agents beyond the step 5 reviewer unless the user asks for them.
- A lesson that code can detect becomes a check (step 4), not a line of prose.

## Installation
```bash
mkdir -p ~/.claude/skills/big-project
curl -o ~/.claude/skills/big-project/SKILL.md \
  https://raw.githubusercontent.com/DSL55/claude-code-skills/main/skills/big-project/SKILL.md
```
Restart Claude Code, then say "help me design and build a big project". Not on Claude Code? Paste everything below the frontmatter into a Claude.ai project's instructions; the steps still apply, you just lose the auto-trigger.

*Source: Alex Albert (Anthropic), "How to prompt Claude for bigger projects". The six step names are his; the bar list, decision log, cold-review prompt and closing scorecard are this skill's way of carrying them out.*
