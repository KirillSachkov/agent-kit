# Working on Agent Kit

## Tasks and specs

For a recording request, reuse the matching Issue or create one if missing. Record the goal and scope, then list observable acceptance criteria under **What must work** (in Russian, **Что должно работать**). A spec expands the same Issue with scenarios, decisions and how to verify them. For either request, return the link and stop before implementation. If posting is unavailable or outside scope, return an unsaved draft.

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
| Show | A plain request to implement defaults to **Show**, even with prior automatic merge permission. Demonstrate the working result and provide the checked revision and evidence. Set the Issue to `waiting`, comment with the link and the decision needed, and wait before merging. |
| Merge | An explicit request to implement and merge or to merge an existing change authorizes that merge and the required PR within the assignment's publication limits. Once required checks and independent reviews pass, proceed without asking again and confirm the result on `main`. |
| After the merge | Updating public `main` publishes the source and triggers `check`. The workflow has no release step. [Installed copies](../distribution.md) stay pinned. A separate release, installation or deployment requires an explicit request for the agreed target. Verify the delivered SHA and behavior there. |

Stop before any operation whose automatic effects exceed the assignment. For a merge without release, stop before merging if release is inseparable.

For a read-only setup trial, run `python3 tools/setup.py --project <empty-directory> --ref <full-commit-SHA>` from the Kit. Check the preview and confirm the directory stayed empty. The preview reads the pinned skills, so it cannot prove uncommitted skill edits.
