# Agent Kit

[Русский](README.md)

Agent Kit brings a development workflow to a new or existing project. Set up the complete set of practices, take one section or select one skill with its dependencies. Each project owns its start rules, checks and acceptance authority.

## First installation

From the Kit checkout, substitute your project path and select a full commit SHA. The first command previews the composition and diff. The second applies that selection.

```bash
kit_ref=$(git rev-parse HEAD)
python3 tools/setup.py --project /path/to/project --ref "$kit_ref"
python3 tools/setup.py --project /path/to/project --ref "$kit_ref" --apply
```

After setup, a fresh agent can read the project instructions and explain how to take the first task through the owner's decision. Requires Git and Python 3.11+. [Start a project](docs/first-project.en.md) · [Parts map](docs/parts.en.md)

Use `$deliver` on a finished branch to run the checks and present the change for acceptance or merge it under the project’s rules. For an agreed ticket or spec, the experimental `$run-pipeline` leads the work from implementation to owner acceptance. [Two ways to work](experiments/factory/README.md)

## Take one section

The `core` section holds seven skills for work of any kind, with or without code. `engineering` holds the rest. Without `--section` setup installs both.

```bash
python3 tools/setup.py --project /path/to/project --ref "$kit_ref" --section core --apply
```

Setup remembers the choice and does not narrow an existing set. [Sections](docs/distribution.md#take-one-section)

## Select one skill

```bash
python3 tools/skills.py select --project /path/to/project --ref "$kit_ref" --skill implement --apply
python3 tools/skills.py preview --project /path/to/project
python3 tools/skills.py install --project /path/to/project
python3 tools/skills.py check --project /path/to/project
```

Selection shows why each dependency is included. For example, `implement` includes `code-review`, and `grilling` works on its own. [Skill catalog](skills/README.md) · [Versions, updates and existing copies](docs/distribution.md)

## Inside the Kit

- The [factory experiment](experiments/factory/README.md) leads a ready ticket to a PR with no human in between and measures it on three clients.
- [Models for sessions and subagents](docs/models.en.md) shows where each client takes the model from.
- The [parts map](docs/parts.en.md) shows the Kit's eight parts, the skills in each and the project files they read and write.
- [Engineering skills](skills/README.md) supply procedures.
- The [migration record](docs/migration.md) covers the preserved Agent Harness and Agent Clarity histories. Matt Pocock's skills retain their licenses, frozen source revision and adaptation diff. [Upstream maintenance](docs/upstream.md)
- Run `python3 scripts/check.py` to check the catalog, source integrity, personal paths and addresses in tracked files, and tool behavior on disposable projects.
