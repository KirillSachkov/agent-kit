# Skill catalog

[Main entry](../README.en.md) · [Distribution](../docs/distribution.md)

One editable source folder per skill. The [parts map](../docs/parts.en.md) shows which part each skill belongs to, who starts it and what it reads and writes. Supporting files stay inside that folder. Full setup offers every released skill. A project can also take one [section](../docs/distribution.md#take-one-section) or select one procedure and its dependencies.

A section is the `group` of a catalog row, not a folder: both sections live under `engineering/`. No core skill depends on an engineering skill; `scripts/check.py` holds that.

## Core

Procedures for any kind of work. They need no code, tracker or project settings.

| Skill | Status |
| --- | --- |
| [grill-me](engineering/grill-me/SKILL.md) | Available for explicit selection |
| [grilling](engineering/grilling/SKILL.md) | Available for explicit selection |
| [handoff](engineering/handoff/SKILL.md) | Available for explicit selection |
| [research](engineering/research/SKILL.md) | Available for explicit selection |
| [teach](engineering/teach/SKILL.md) | Available for explicit selection |
| [to-questionnaire](engineering/to-questionnaire/SKILL.md) | Available for explicit selection |
| [writing-for-agents](engineering/writing-for-agents/SKILL.md) | Available for explicit selection |

## Engineering

Procedures for software projects. Some bring core skills as dependencies.

| Skill | Status |
| --- | --- |
| [ask](engineering/ask/SKILL.md) | Available for explicit selection |
| [code-review](engineering/code-review/SKILL.md) | Available for explicit selection |
| [create-verification-skill](engineering/create-verification-skill/SKILL.md) | Available for explicit selection |
| [codebase-design](engineering/codebase-design/SKILL.md) | Available for explicit selection |
| [diagnosing-bugs](engineering/diagnosing-bugs/SKILL.md) | Available for explicit selection |
| [domain-modeling](engineering/domain-modeling/SKILL.md) | Available for explicit selection |
| [grill-with-docs](engineering/grill-with-docs/SKILL.md) | Available for explicit selection |
| [implement](engineering/implement/SKILL.md) | Available for explicit selection |
| [implement-spec](engineering/implement-spec/SKILL.md) | Available for explicit selection |
| [improve-codebase-architecture](engineering/improve-codebase-architecture/SKILL.md) | Available for explicit selection |
| [owner-gate](engineering/owner-gate/SKILL.md) | Available for explicit selection |
| [pr](engineering/pr/SKILL.md) | Available for explicit selection |
| [prototype](engineering/prototype/SKILL.md) | Available for explicit selection |
| [retro](engineering/retro/SKILL.md) | Available for explicit selection |
| [setup-project](engineering/setup-project/SKILL.md) | Available for explicit selection |
| [deliver](engineering/deliver/SKILL.md) | Available for explicit selection |
| [tdd](engineering/tdd/SKILL.md) | Available for explicit selection |
| [to-spec](engineering/to-spec/SKILL.md) | Available for explicit selection |
| [to-tickets](engineering/to-tickets/SKILL.md) | Available for explicit selection |
| [triage](engineering/triage/SKILL.md) | Available for explicit selection |
| [wait-what](engineering/wait-what/SKILL.md) | Available for explicit selection |
| [wayfinder](engineering/wayfinder/SKILL.md) | Available for explicit selection |
| [wizard](engineering/wizard/SKILL.md) | Available for explicit selection |

## Find a procedure

- Clarify and plan: `ask`, `grill-me`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`.
- Build and diagnose: `implement`, `implement-spec`, `tdd`, `diagnosing-bugs`, `prototype`.
- Work of any kind: `grill-me`, `grilling`, `to-questionnaire`, `research`, `teach`, `handoff`, `writing-for-agents`.
- Review and deliver: `code-review`, `create-verification-skill`, `pr`, `deliver`, `owner-gate`, `retro`.

Read the selected SKILL.md before recommending or running its procedure. Invocation metadata and project policy determine when it can run.
