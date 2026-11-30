# Pinned distribution

Use Git and Python 3.11 or later. The installer is independent of the agent client. It never fetches, updates global installations or changes project authority implicitly.

## Select a version

Run from this library's checkout with a known full commit SHA:

```bash
python3 tools/skills.py list
python3 tools/skills.py select --project /path/to/project --ref FULL_COMMIT_SHA --skill wayfinder --feature research --client both
python3 tools/skills.py select --project /path/to/project --ref FULL_COMMIT_SHA --skill wayfinder --feature research --client both --apply
```

Selection records `.agents/skills-manifest.json`. Use `select --all` for every released skill at the pin. Full selection and setup preserve the features already enabled for each skill. To replace a single skill’s feature choices, select it explicitly with the desired features. Select a feature with `--feature` to include its conditional dependencies. Required dependencies are included automatically. References remain informational. For project instructions, templates and the complete skill installation together, use the [setup command](first-project.en.md). `--client both` uses the project's canonical `.agents/skills` index and a Claude alias; conflicting client folders are preserved and stop the change.

```json
{
  "schema_version": 1,
  "installation": "copies",
  "skills": [
    {
      "provider": "agent-kit",
      "ref": "FULL_40_CHARACTER_COMMIT_SHA",
      "skill": "tdd",
      "destination": ".agents/skills/tdd"
    }
  ]
}
```

## Take one section

The catalog divides the skills into sections by each row's `group`: `core` for work of any kind and `engineering` for software projects. A section's skills bring their required dependencies, also from another section; `core` requires nothing outside itself.

```bash
python3 tools/skills.py list --section core
python3 tools/setup.py --project /path/to/project --ref FULL_COMMIT_SHA --section core
python3 tools/setup.py --project /path/to/project --ref FULL_COMMIT_SHA --section core --apply
```

`--section` is repeatable. A section with no released skill at the selected revision, including every revision from before sections, stops the command before it writes. `skills.py select --section` adds a section's skills to the manifest like repeated `--skill`, keeps their enabled features and cannot be combined with `--all` or `--skill`.

Setup records its choice as `sections` in `.agents/skills-manifest.json`:

```json
{
  "schema_version": 1,
  "installation": "copies",
  "sections": ["core"]
}
```

- Setup without `--section` uses the recorded choice. With none recorded it installs every released skill.
- Kit skills outside the chosen sections, such as ones added with `select --skill` or moved to another section by a release, stay installed and follow the selected revision. Only a skill that left the Kit is removed.
- Choosing more sections is a normal change. A choice that would leave out selected or installed skills is refused before writing, with their names. The first choice in a project that setup has never installed, with only some skills selected by `skills.py`, leaves nothing out: those skills stay beside the sections. A complete selection, and any installed skill that the manifest does not name, still count. To give them up, delete their folders and their entries in `skills-manifest.json` and `skills-lock.json`, then choose again.
- `skills.py` neither reads nor changes `sections`.

**Older tools ignore `sections`.** A setup tool from a revision before sections, run without knowing the key, installs every released skill and so widens the set. It leaves the key in place. Afterwards the extra skills count as the project's own and stay, as above. Run the setup tool of the selected revision or a later one.

## Preview, install, adopt, check

```bash
python3 tools/skills.py preview --project /path/to/project
python3 tools/skills.py install --project /path/to/project
python3 tools/skills.py check --project /path/to/project
```

Preview shows complete textual, binary and mode differences without creating files or locks. Installation copies entire folders, including references, scripts, assets, native metadata and license notices. A content lock records the chosen source and installed bytes in `.agents/skills-lock.json`.

An existing unmanaged directory is not silently replaced. For a verified exact source copy, use the separate explicit command:

```bash
python3 tools/skills.py adopt --project /path/to/project
```

Adoption compares the complete folder and executable modes with its pinned source before adding management metadata and notices. A changed, added or missing file stops the selected batch. A matching name or SKILL.md alone is insufficient. Keep intentional project adaptations owned by the project until their complete diff and policy implications are reconciled.

Updates require a new explicit SHA selection. The setup tool and the starter templates change together: to set up an earlier pin whose starter version differs, run the tool from that revision, as the error message shows. The tool installs skills only; project decisions belong to the setup skill. Installed local edits stop installation; there is no force-overwrite option. The previous copy and lock are retained in `.agents/skills-backups/`. Restore them together in the authorized idle checkout after preserving later edits. Removing a manifest selection does not delete an installed folder.

## Sources and scope

The catalog maps skill names to source folders. Current-working-tree edits do not change the Git revision selected by an installation. A consumer can also use verified grouped snapshots through `snapshot_paths`, `snapshot_ref` and per-folder SHA-256 identities. Those snapshots work without a provider checkout.

Relative provider `repository` paths resolve from the catalog file's directory,
including license lookups. The canonical `skills/catalog.json` therefore uses `..`
for this checkout. Absolute paths retain their explicit meaning. The same engine
can use another authorized catalog without interpreting its relative paths against
the executable's installation directory.

Public Agent Kit distributions use `PROVIDER-NOTICES/LICENSE`, `NOTICE`,
`LICENSE.mattpocock` and `LICENSE.humanlayer`. Private offline catalogs retain their
own snapshot filenames while mapping to those same installed destination names.

The digest includes sorted relative paths, Git executable modes and bytes. Provider notices are part of the installed lock. Identity checks do not establish the correctness of a skill or an agent's output.

Installation preflights selected destinations and refuses unsafe paths, symlinks, submodules, special files, unmanaged copies and local edits. A cooperating-installer lock excludes parallel writers. This does not sandbox an adversarial process changing directories concurrently; use the project's assigned idle checkout.

Source-linked library discovery is checked separately from installed copies. The installer refuses to replace source-link destinations. Skills remain procedures; the target project's requirements, commands, permissions and delivery gates remain in its own instructions.
