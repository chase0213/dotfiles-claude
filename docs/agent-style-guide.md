# Agent Style Guide

Conventions for writing review / specialist subagents and orchestrator
skills for this `.claude/` setup. Follow these when adding a new
reviewer so that:

1. The orchestrator (`multi-review`, etc.) can invoke it correctly.
2. Its output composes cleanly with other agents' outputs.
3. Main-context token usage stays low.

## File layout

| Kind | Path |
| --- | --- |
| Reviewer / specialist subagent | `agents/<name>.md` |
| Reusable workflow / slash command | `skills/<name>/SKILL.md` |

All are Markdown with YAML frontmatter. (Legacy `commands/*.md` files are merged into `skills/<name>/SKILL.md`; set `disable-model-invocation: true` for manual-only workflows.)

## Frontmatter

### Required
- `name`: kebab-case; must match the filename stem.
- `description`: one sentence. This is what the main agent reads to
  decide *when* to invoke it. The description must:
  - State scope in the first half.
  - End with what the agent does NOT cover, so other reviewers don't
    duplicate work.
  - For focused reviewers, mention the trigger condition explicitly
    (e.g., "Use ... when dependency files change.").

### Recommended
- `model`: omit by default so the subagent inherits the active session model unless a particular review materially benefits from an explicit override.
- `tools`: restrict reviewers to read-only — `Read, Grep, Glob, Bash`.
  Bash is needed for `git diff`; reviewers must not write. If you
  need write access, it isn't a reviewer.
- `disallowedTools`: explicitly set `Write, Edit` on reviewers as defense in depth.
- `maxTurns`: set an upper bound (e.g., `15`) on reviewers to prevent runaway loops.
- `effort`: set `high` only on reviewers where deeper reasoning materially improves findings (e.g., security, migration, API contract, domain).

## Body structure (reviewers)

Use these sections where they clarify the reviewer's contract:

1. **Role statement** (1–2 sentences). `"You are a … reviewer. Sole
   focus: …. Other reviewers cover …, stay in your lane."`
2. **Trigger** (where scope benefits from one). When the agent should run
   vs self-skip with PASS. List file patterns or conditions.
3. **In scope** (bullets). What to flag.
4. **Out of scope** (bullets). Explicit. Prevents overlap with other
   reviewers.
5. **Method** (numbered). How to walk the diff.
6. **Quality bar** (one paragraph). `"Flag only if you can name X."`
   This is what suppresses noise findings.
7. **Output** (fenced code block). Exact Markdown template with
   placeholders.

## Output template (the standard reviewer format)

Existing review agents use this concise format; new agents may adapt it while preserving evidence, location, impact, and a focused fix:

```
## <Name> Review — <PASS | FAIL>

### Findings
- [critical|high|medium|low] <title>
  - `file:line`
  - <one-sentence issue / risk / cost>
  - Fix: <one sentence>

(omit Findings if none; cap at 8, sort by severity)

### Notes
<one line if scope did not apply, else omit this section>
```

### Why this format

- A consistent format helps synthesis. The orchestrator checks evidence and can handle concise alternatives; there is no strict parser contract.
- The fixed cap (8) keeps each report short → main context stays
  small.
- The Notes line tells the orchestrator "this reviewer had nothing
  to do" without invoking it again.
- Severity in square brackets is machine-greppable for prioritization.

## Severity scale

| Level | Meaning |
| --- | --- |
| `critical` | Shipping this causes user harm / data loss / breach. Block. |
| `high` | Meaningfully wrong; will cause issues before next release. |
| `medium` | Worth fixing in the same PR but not blocking. |
| `low` | Small concrete impact; report concisely after higher-priority findings. |

Use this shared scale. Synthesis checks the evidence and may correct unsupported severity labels with an explanation.

## Designing for parallel safety

- Reviewers must be self-contained: read the diff yourself, don't
  ask the orchestrator for a pre-summary.
- Do not call other reviewers from inside a reviewer — composition
  is the orchestrator's job.
- Do not assume any ordering with other reviewers.
- Two reviewers may legitimately flag the same line from different
  angles; that's the synthesis step's job to merge.

## Selecting reviewers

There is no mandatory roster. Select perspectives by changed behavior and plausible impact; paths help discovery but do not replace semantic review.

When adding a reviewer, describe its scope and exclusions, add the relevant selection guidance to `skills/multi-review/SKILL.md`, and update the README. A non-applicable trigger is a coverage note, not evidence that the area was reviewed, even if a legacy agent labels it PASS.

## Cost notes

- Per-reviewer prompt should be < 60 lines. It's loaded into every
  invocation's context.
- Output is capped at 8 findings — never allow unbounded lists.
- Use the configured model unless a different choice materially helps the task.

## Anti-patterns to avoid

- Reviewers that grep the whole repo "for context" — they get a
  diff, that's the scope.
- Reviewers that include lengthy preamble about the project — that
  belongs in `CLAUDE.md`, not in every reviewer prompt.
- Unbounded narrative that obscures findings and evidence.
- Reviewers that gate on style preferences. Style is the linter's
  job, not a reviewer's.
- "Suggested improvement" sections in addition to "Findings".
  One section, one bar.
