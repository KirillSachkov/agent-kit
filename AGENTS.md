# Agent Kit

Public library of agent skills, distribution tools and a project harness example.
Session mode: main

## Ownership

- Edit skill sources in their canonical catalog folders. Use `writing-for-agents` when writing or adapting skills. `skills/catalog.json` is the discoverable inventory. Preserve complete folders, native metadata, licenses and attribution.
- Before editing borrowed engineering skills, read `docs/upstream.md` and use `tools/upstream.py` to compare the adaptation with its frozen upstream source.
- Skills read the target project's policy; the Kit holds none of its own for them.
- Private home data, account configuration, credentials and service caches belong outside this public repository.

## Work

Tasks and ideas are Issues, their labels and rules: [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md).

For work on the Kit itself, follow [project settings](docs/agents/project-settings.md).
When the shared `dev` pack is available separately, use its `to-spec` to record tasks or specs and its `pipeline` to implement, resume, merge or release. Resolve overlapping skill names from the same pack for this workflow. If the pack is absent or the source is ambiguous, follow the project rules directly, including the [handoff after discussion](docs/agents/project-settings.md#implementation-without-dev). Preserve the Kit's source links and invocation flags.

Write code, agent instructions, skills and commit messages in English. Keep the Russian and English human entrypoints consistent. Read `CODING_STANDARDS.md` before implementation or review and `docs/distribution.md` before changing installation behavior.

For assigned work, preserve other writers, record a review base, run `python3 scripts/check.py` and any affected behavioral tests it omits, commit, and obtain independent Standards and Spec review.

For Show, always use a separate branch, even as the maintainer. Contributors use a PR. Only the maintainer's assigned bootstrap and maintenance sessions may commit directly to `main`, and only when the merge is authorized and the exact change has passed all required checks and independent reviews. Publication and archival require authority from the current assignment.
