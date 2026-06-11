---
name: multi-review
description: Multi-perspective parallel review of pending changes. Spawns security, performance, domain, and maintainability reviewers in parallel, then synthesizes a deduplicated, prioritized report. Use after implementing a feature or before opening a PR.
---

# Multi-Perspective Review

Run security / performance / domain / maintainability reviewers in
parallel against a diff and synthesize the results. Your job here is
**orchestration + synthesis**, not review yourself.

## When to use
- After a non-trivial implementation, before opening a PR.
- When the user asks for a comprehensive review.
- NOT for trivial changes (typo, log line, rename) — skip and say so.

## Procedure

### 1. Gather scope

- Default scope: `git diff` against the base branch (use the project's
  base, usually `main` or `master`; fall back to `HEAD~1` if unclear).
- If the user passed a path, commit range, or PR number, use that.
- If there is nothing to review, ask the user what to review and stop.

### 2. Launch reviewers in parallel

In a **single message**, make four Agent tool calls — never
sequential. Use the agent definitions:

- `security-reviewer`
- `performance-reviewer`
- `domain-reviewer`
- `maintainability-reviewer`

Each reviewer's prompt should include:
- The scope (diff command output or paths under review).
- Brief task context if the user gave any (what the change is for).
- The instruction "Return your standard output format."

Do NOT pre-summarize the diff for them — they read it themselves.
Do NOT re-read the diff yourself between launches.

### 3. Synthesize

- **Deduplicate**: if multiple reviewers flag the same `file:line`,
  keep the reviewer with the sharpest framing; note the other
  reviewers' agreement in parentheses.
- **Sort by severity** (critical → high → medium → low), then by
  reviewer agreement (issues flagged by multiple reviewers float up).
- **Drop noise**: if any critical/high finding exists, omit medium
  and low from the top section (still list per-reviewer counts).
- **Do not invent severity**: trust each reviewer's labeling.

### 4. Report

Output exactly this structure:

```
## Multi-Review Summary — <PASS | NEEDS WORK>

### Critical / High
- [reviewer · severity] <title>
  - `file:line`
  - <one-sentence issue> · Fix: <one sentence>

(omit section if none)

### Medium / Low
(only show if no critical/high above; same format)

### Per-reviewer status
- security: PASS | FAIL (N findings)
- performance: PASS | FAIL (N findings)
- domain: PASS | FAIL (N findings)
- maintainability: PASS | FAIL (N findings)

### Next steps
<one or two concrete actions, or "ready for PR">
```

## Token efficiency notes

- Reviewers run in isolated contexts; your main context only sees
  their short structured reports. Do not re-quote the diff into the
  report.
- If a reviewer returns malformed output, do NOT re-run it — extract
  what you can and note the issue in the synthesis.
- The synthesis itself should be short. The user wants a punch list,
  not a re-explanation.
