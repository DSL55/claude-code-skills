# claude-code-skills

Maintained by S.K. Lam.

A small, curated library of Claude Code skills — practical, battle-tested, drop-in.

Each file is a self-contained skill: copy it into `~/.claude/skills/<name>/SKILL.md` (or your project's `.claude/skills/`), restart Claude Code, and invoke.

## Skills

| Skill | Trigger | What it does |
|---|---|---|
| [ss](skills/ss.md) | `/ss [N] [action]` | Grab the user's newest macOS screenshot(s) and act on them — describe, fix the bug shown, remix the design, generate artifacts. Visual channel into Claude. |
| [fable-prompting](skills/fable-prompting/SKILL.md) | drafting/auditing prompts for Claude Fable 5 | Prompting patterns for Fable-class models from Anthropic's official guide — reasons + boundaries over rule lists, effort-level dial, async subagent orchestration, and a migration audit that finds `reasoning_extraction` triggers (silent Opus 4.8 fallback) in your existing skills and CLAUDE.md. |
| [decision-simulator](skills/decision-simulator/SKILL.md) | "help me decide between A, B and C" | Turns a choice between 2-6 options into a self-contained interactive HTML page: your weights (set before you see the scores), evidence-backed 1-10 scores, must-haves, best/base/worst scenarios, and the exact weight or score that would flip the answer. Python 3; Node optional. Folder skill: copy the whole `decision-simulator/` folder. |
| [big-project](skills/big-project/SKILL.md) | "help me design and build a big project" | Six steps from Alex Albert's (Anthropic) tips for bigger projects: a one-to-two-sentence brief, a bar list of the details you will check, an agreed way of working, a rough version first with a look after every change, a cold reviewer that sees only the brief and the result, and a closing scorecard (met / still rough / could not check). |

## How to install a skill

```bash
mkdir -p ~/.claude/skills/<name>
curl -o ~/.claude/skills/<name>/SKILL.md \
  https://raw.githubusercontent.com/DSL55/claude-code-skills/main/skills/<name>.md
```

Restart Claude Code. The skill name from the file's frontmatter becomes the invocation trigger.

Folder skills (with `scripts/`), such as `decision-simulator`, need the whole folder:

```bash
git clone --depth 1 https://github.com/DSL55/claude-code-skills.git /tmp/ccs
cp -r /tmp/ccs/skills/decision-simulator ~/.claude/skills/
```

## Not a Claude Code user?

These skills are written as structured prompts. Paste the body of any `.md` into Claude.ai, ChatGPT, or any other capable model — the workflow still applies, you just lose the auto-trigger.

## License

MIT — see [LICENSE](LICENSE).

## Contributing

Issues and PRs welcome. Each new skill should:
- Stay in a single `.md` file
- Have valid YAML frontmatter (`name` + `description`)
- Be sanitised of personal context (no usernames, no private paths, no employer references)
- Include an Installation section
