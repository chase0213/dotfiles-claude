---
name: multi-review
description: Multi-perspective parallel review of pending changes. Always runs the four mandatory reviewers (security/performance/domain/maintainability) and additionally runs optional reviewers (dependency/migration/a11y/api-contract) only when the diff matches their file-pattern triggers. Use after a non-trivial change or before opening a PR.
---

# Multi-Perspective Review

Run mandatory and trigger-matched optional reviewers **in parallel**
against a diff, then synthesize the results. Your job here is
**orchestration + synthesis**, not review yourself.

## When to use
- After a non-trivial implementation, before opening a PR.
- When the user asks for a comprehensive review.
- NOT for trivial changes (typo, log line, rename) — skip and say so.

## Reviewer roster

### Mandatory (always run)
- `security-reviewer`
- `performance-reviewer`
- `domain-reviewer`
- `maintainability-reviewer`

### Optional (run only when triggers match the diff)

Match against `git diff --name-only <base>..HEAD`:

| Reviewer | Trigger file patterns |
| --- | --- |
| `dependency-reviewer` | `package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Cargo.toml`, `Cargo.lock`, `requirements*.txt`, `Pipfile*`, `pyproject.toml`, `poetry.lock`, `go.mod`, `go.sum`, `Gemfile*`, `composer.json`, `composer.lock`, `Dockerfile` |
| `migration-reviewer` | files under `migrations/`, `db/migrate/`, `prisma/migrations/`, `alembic/versions/`; `schema.rb`, `schema.prisma`; `*.sql` under a migrations dir; `V<n>__*.sql` |
| `a11y-reviewer` | `*.tsx`, `*.jsx`, `*.vue`, `*.svelte`, `*.astro`, HTML templates, CSS touching `outline`/`focus`/contrast |
| `api-contract-reviewer` | `openapi.{yaml,json}`, `swagger.*`, `*.proto`, `*.graphql`, `*.graphqls`, files under `routes/`/`controllers/`/`handlers/`/`api/`, `sdk/`, `client/` |

If unsure whether a file matches, **prefer not to launch** — the
optional reviewer would self-skip cheaply, but launching still
costs a model call you can avoid.

## Procedure

### 1. Gather scope
- Default: `git diff` against the base branch (usually `main`; fall
  back to `HEAD~1` if no clear base).
- If the user passed a path, commit range, or PR number, use that.
- If there is nothing to review, ask and stop.

### 2. Decide the launch list
Run `git diff --name-only <base>..HEAD` once. For each optional
reviewer, check if any changed file matches its trigger patterns.
Build: launch_list = mandatory ∪ matched_optionals.

### 3. Launch all reviewers in ONE message (parallel)
Make N Agent tool calls in a single message — never sequential.
Each prompt must include:
- The scope (diff command output or paths under review).
- Brief task context if the user gave any (what the change is for).
- "Return your standard output format."

Do NOT pre-summarize the diff for them — they read it themselves.
Do NOT re-read the diff yourself between launches.

### 4. Synthesize
- **Deduplicate** identical `file:line` findings across reviewers;
  keep the sharpest framing and note agreement in parentheses.
- **Sort by severity** (critical → high → medium → low), then by
  reviewer agreement (multi-flagged issues float up).
- **Drop noise**: if any critical/high finding exists, omit
  medium/low from the top section (still count per-reviewer).
- **Trust** each reviewer's severity label; do not relabel.

### 5. Report

Output exactly:

```
## Multi-Review Summary — <PASS | NEEDS WORK>

### Critical / High
- [reviewer · severity] <title>
  - `file:line`
  - <one-sentence issue> · Fix: <one sentence>

(omit if none)

### Medium / Low
(only show if no critical/high above; same format)

### Per-reviewer status
- security: PASS | FAIL (N findings)
- performance: PASS | FAIL (N findings)
- domain: PASS | FAIL (N findings)
- maintainability: PASS | FAIL (N findings)
- dependency: PASS | FAIL (N) | SKIPPED (no trigger)
- migration: PASS | FAIL (N) | SKIPPED (no trigger)
- a11y: PASS | FAIL (N) | SKIPPED (no trigger)
- api-contract: PASS | FAIL (N) | SKIPPED (no trigger)

### Next steps
<one or two concrete actions, or "ready for PR">
```

## Token efficiency notes
- Optional reviewers are gated by file-pattern triggers to avoid
  spawning agents that have nothing to do — this is the main cost
  control.
- Reviewers run in isolated contexts; main context only sees their
  short structured reports. Do not re-quote the diff into the
  synthesis.
- If a reviewer returns malformed output, extract what you can and
  note the issue in synthesis — do not re-run.
- The synthesis itself should be short — a punch list, not a
  re-explanation.
