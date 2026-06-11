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
| Multi-step orchestration | `skills/<name>/SKILL.md` |
| Slash command (single shot) | `commands/<name>.md` |

All are Markdown with YAML frontmatter.

## Frontmatter

### Required
- `name`: kebab-case; must match the filename stem.
- `description`: one sentence. This is what the main agent reads to
  decide *when* to invoke it. The description must:
  - State scope in the first half.
  - End with what the agent does NOT cover, so other reviewers don't
    duplicate work.
  - For optional reviewers, mention the trigger condition explicitly
    (e.g., "Use ... when dependency files change.").

### Recommended
- `model`: `sonnet` for reviewers (cheap, focused). `opus` only for
  orchestration / synthesis. `haiku` if the agent's check is very
  narrow and mechanical.
- `tools`: restrict reviewers to read-only — `Read, Grep, Glob, Bash`.
  Bash is needed for `git diff`; reviewers must not write. If you
  need write access, it isn't a reviewer.

## Body structure (reviewers)

Use exactly these sections, in this order:

1. **Role statement** (1–2 sentences). `"You are a … reviewer. Sole
   focus: …. Other reviewers cover …, stay in your lane."`
2. **Trigger** (optional reviewers only). When the agent should run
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

All review agents must return:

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

- The synthesis step in `multi-review` parses this. If you diverge,
  you break it.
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
| `low` | Nit; usually dropped if higher findings exist. |

Reviewers must not invent their own scale. Synthesis trusts these
labels.

## Designing for parallel safety

- Reviewers must be self-contained: read the diff yourself, don't
  ask the orchestrator for a pre-summary.
- Do not call other reviewers from inside a reviewer — composition
  is the orchestrator's job.
- Do not assume any ordering with other reviewers.
- Two reviewers may legitimately flag the same line from different
  angles; that's the synthesis step's job to merge.

## Mandatory vs optional

- **Mandatory** reviewers run on every `/multi-review`. Currently:
  `security`, `performance`, `domain`, `maintainability`.
- **Optional** reviewers run only when their `Trigger` block matches
  the diff. The orchestrator pre-filters by file patterns to avoid
  spawning them; the reviewer also self-skips with a Notes line if
  invoked unnecessarily (defense in depth).

When adding a new optional reviewer:

1. Add it to the **Optional** table in `skills/multi-review/SKILL.md`
   with the trigger patterns.
2. Make trigger patterns matchable from `git diff --name-only`.
3. Add a `Trigger` section in the agent file that mirrors those
   patterns and tells it to PASS+skip if none match.

## Cost notes

- Per-reviewer prompt should be < 60 lines. It's loaded into every
  invocation's context.
- Output is capped at 8 findings — never allow unbounded lists.
- Default to `sonnet` for review work.
- `opus` is reserved for orchestration (synthesis, planning,
  ambiguity resolution) and for the main session.

## Anti-patterns to avoid

- Reviewers that grep the whole repo "for context" — they get a
  diff, that's the scope.
- Reviewers that include lengthy preamble about the project — that
  belongs in `CLAUDE.md`, not in every reviewer prompt.
- Output formats with unbounded narrative ("Here's what I found:
  first, ..."). The synthesis step cannot parse prose.
- Reviewers that gate on style preferences. Style is the linter's
  job, not a reviewer's.
- "Suggested improvement" sections in addition to "Findings".
  One section, one bar.
