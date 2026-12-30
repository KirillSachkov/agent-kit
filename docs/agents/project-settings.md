# Working on Agent Kit

## Tasks and specs

For a recording request, reuse the matching Issue or create one if missing. A task records the goal, scope and observable acceptance criteria. A spec expands the same Issue with scenarios, decisions and how to verify them. Return the link and stop. If posting is unavailable or outside scope, return an unsaved draft.

The [tracker rules](issue-tracker.md) govern labels, starting work, waiting and closing, including when a skill template differs. Use a non-closing reference such as `Refs #42` until owner acceptance.

## Implementation without dev

When asked to implement after discussion, first check whether a session already owns the work. If none does, start one new session through an available, authorized mechanism. Give it a self-contained brief covering the agreed outcome, acceptance criteria, workspace, base, permissions, exclusions, checks and stopping point. If no authorized launch is available, return the ready-to-use brief and state that execution has not started.

The assigned session executes the brief directly. Keep repeated requests, corrections and delivery in that same session. Return questions, blockers and the result with evidence to the original conversation.

## Implementation and delivery

| Setting | Project rule |
| --- | --- |
| Workplace | Confirm the branch, starting SHA and one writer per checkout and shared output. Edits to skill sources immediately affect this checkout's `.agents/skills` and `.claude/skills` links. |
| Delivery | Target `main` under the [rules for commits, contributor PRs and independent Standards and Spec reviews](../../AGENTS.md#work). Keep the change local until authorized to publish the branch or PR. |
| Checks | Run the local checks in [Work](../../AGENTS.md#work) with Python 3.11+ and the [preserved Git history](../migration.md#preserved-sources). On a PR, confirm [`check`](../../.github/workflows/check.yml) passes for the final revision. |
| Verification | Trace changed instructions to the requested stopping point. Exercise changed CLI behavior on a disposable project with synthetic data. Use the shared pack's `verify-app` when available. |
| Merge | **Show** by default. Present the checked revision and evidence. A show-only request stops here. Merge only the authorized change after checks and reviews, then confirm the result on `main`. Stop before any operation whose automatic effects exceed the assignment. |
| After the merge | The workflow on pushes to `main` only runs checks. [Installed copies](../distribution.md) stay pinned. Defer release until authorized for the agreed target and revision. Verify the published SHA and behavior there. |

For a read-only setup trial, run `python3 tools/setup.py --project <empty-directory> --ref <full-commit-SHA>` from the Kit. Check the preview and confirm the directory stayed empty. The preview reads the pinned skills, so it cannot prove uncommitted skill edits.
