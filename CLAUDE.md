# Workflow
- Trivial changes (typo fix, log line, rename) — implement directly, no planning.
- Anything else: explore relevant code first (delegate to the Explore subagent
  to keep main context clean), present a plan, then implement.
- Before implementing, establish a check you can run: write tests first
  (normal, abnormal, and boundary cases), then iterate until all tests pass.
- When reporting completion, show evidence (test command + output),
  never just claim success.
- Large features (multi-file, new feature, unclear scope): follow the
  feature-dev skill (/feature-dev).

# Review
- For comprehensive review of a non-trivial change, use `/multi-review`.
  - Always runs: security / performance / domain / maintainability.
  - Optionally runs (only if the diff matches file-pattern triggers):
    dependency / migration / a11y / api-contract.
- For adversarial scenario thinking on a security-sensitive feature,
  use `/red-team` (complements, does not replace, security-reviewer).
- For test-first scaffolding before implementation, delegate to the
  `test-writer` subagent.

# Git
- Ask the user at the start whether to create a new branch, and at the end
  whether to open a PR.
- Commit after each completed (sub)task with a descriptive message.
- Do not include Claude's name or co-author attribution in commits.
 
