---
name: feature-dev
description: Workflow for large features — design with a capable model, decompose into subtasks, implement with a cost-efficient model, integrate with a capable model. Use for multi-file feature additions, new features, or work with unclear scope.
---

# Feature Development Workflow

## Phase 1: Design — use a capable model
- Run this phase in plan mode with a high-capability model. If the main
  session is not on opus, suggest the user switch to `/model opusplan`
  (opus in plan mode, auto-switches to sonnet for execution) or `/model opus`
  before proceeding.
- Delegate codebase research to the Explore subagent to preserve main context.
- If requirements are ambiguous, interview the user with AskUserQuestion
  (technical implementation, UI/UX, edge cases, tradeoffs).
- Write the design to `docs/plans/<feature>.md`. Include:
  - Target files and interfaces
  - Out-of-scope items
  - An end-to-end verification procedure to run at the end

## Phase 2: Decompose — split into subtasks
- Break the design into independently implementable subtasks.
- For every subtask, define the following and append it to the design doc:
  - **Definition of Done**
  - **Acceptance criteria**: a check that can be executed. Tests by default
    (normal, abnormal, and boundary cases). Where tests can't express it,
    use a build, lint, a verification script, or a screenshot comparison.
  - **Dependencies** (subtasks that must be completed first)
- Present the breakdown to the user and get approval before Phase 3.

## Phase 3: Implement — use cost-efficient subagents
- Delegate each subtask to the **implementer subagent**.
- Make the delegation prompt self-contained: include the subtask's DoD,
  acceptance tests, relevant files, and out-of-scope items (subagents do
  not see the main conversation's context).
- The implementer writes the acceptance tests first, iterates until all
  tests pass, and reports test output as evidence.
- Commit after each completed subtask.
- Independent subtasks can run in parallel with isolation: worktree.

## Phase 4: Integrate & Review — use a capable model
- After all subtasks are done, integrate in the main session (opus
  recommended):
  1. Check consistency at the seams and run the full test suite
  2. Execute the end-to-end verification procedure from the design doc
- Have a review subagent with a fresh context check the diff against the
  design doc: "Verify every requirement is implemented, the listed edge
  cases have tests, and nothing outside the task's scope changed.
  No style nitpicks."
- Fix only findings that affect correctness or the stated requirements
  (no defensive refactors, no tests for cases that can't happen).
