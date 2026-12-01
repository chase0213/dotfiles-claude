---
name: fix-github-issue
description: Analyze and fix a GitHub issue when the user provides an issue URL or number and asks for implementation. Requires GitHub access through gh; do not trigger for issue discussion only.
disable-model-invocation: true
---

# Fix a GitHub issue

Apply this workflow to the GitHub issue URL or number provided by the user:

1. Read the issue and relevant discussion with `gh issue view`.
2. Confirm the affected repository and inspect the relevant code paths.
3. State a concise implementation and verification plan.
4. Implement the smallest complete fix.
5. Add or update focused tests and run relevant lint and type checks.
6. Report the changed files and verification evidence.
7. Create a branch, commit, push, or open a pull request only when the user explicitly requests that action.

If `gh` access is unavailable, ask the user for the issue text or appropriate authentication rather than guessing.
