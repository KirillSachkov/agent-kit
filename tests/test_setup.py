"""Exercise full setup through its public entry point, using a local versioned provider."""
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


KIT = Path(__file__).resolve().parents[1]


class SetupTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.project = self.base / "project"
        self.project.mkdir()
        self.provider = self.base / "kit"
        self.provider.mkdir()
        self.env = os.environ.copy()
        for name in subprocess.check_output(["git", "rev-parse", "--local-env-vars"], text=True).splitlines():
            self.env.pop(name, None)
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        self.git("init", "-q", "--template=")
        (self.provider / "tools").mkdir()
        for name in ("setup.py", "skills.py"):
            shutil.copy(KIT / "tools" / name, self.provider / "tools" / name)
        shutil.copytree(KIT / "templates", self.provider / "templates")
        (self.provider / "templates/project/WORKFLOW.md").write_text("Fixture starter file\n")  # the kit ships none today
        skill = self.provider / "skills/engineering/probe"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: probe\ndescription: Observe a fixture.\n---\nProbe contents\n")
        (skill / "reference.txt").write_text("v1\n")
        (self.provider / "skills/catalog.json").write_text(json.dumps({
            "schema_version": 1, "providers": {"agent-kit": {"repository": "..",
            "catalog_path": "skills/catalog.json", "skills_prefix": "skills/engineering"}},
            "skills": [{"provider": "agent-kit", "skill": "probe", "group": "engineering"}],
        }))
        self.ref = self.release("Initial release")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                      "-c", "commit.gpgSign=false", "-c", f"core.hooksPath={os.devnull}",
                                      *args], cwd=self.provider, env=self.env, text=True).strip()

    def release(self, title):
        self.git("add", ".")
        self.git("commit", "-qm", title)
        return self.git("rev-parse", "HEAD")

    def setup(self, *flags, status=0):
        run = subprocess.run([sys.executable, self.provider / "tools/setup.py", "--project", self.project,
                              "--ref", self.ref, *flags], capture_output=True, text=True, env=self.env)
        self.assertEqual(run.returncode, status, run.stdout[-3000:] + run.stderr)
        return run.stdout + run.stderr

    def test_fresh_preview_commit_and_noop_use_one_pin(self):
        (self.provider / "templates/project/WORKFLOW.md").write_text("Unselected workflow")
        (self.provider / "skills/engineering/probe/reference.txt").write_text("Unselected skill")
        new = self.release("New release")
        preview = self.setup("--client", "both")
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertIn("Observe a fixture", preview)
        self.assertRegex(preview, re.escape(f".agents/skills/probe: agent-kit@{self.ref} / probe, sha256 ")
                         + r"[0-9a-f]{12}, new\n")
        self.assertNotIn("selected/reference.txt", preview)
        self.assertIn("selected/WORKFLOW.md", preview)
        full = self.setup("--client", "both", "--full")
        self.assertIn("current/.agents/skills-lock.json", full)
        self.assertIn("selected/reference.txt", full)
        self.assertEqual(list(self.project.iterdir()), [])
        self.setup("--client", "both", "--apply")
        lock = json.loads((self.project / ".agents/setup-lock.json").read_text())
        self.assertEqual(sorted(lock), ["files", "ref", "schema_version"])
        self.assertEqual(list(lock["files"]), ["WORKFLOW.md"])
        for name in ("AGENTS.md", "CLAUDE.md"):  # the root instructions are the project's and its setup skill's
            self.assertFalse((self.project / name).exists())
        self.assertFalse((self.project / "docs").exists())
        self.assertNotIn("Unselected", (self.project / "WORKFLOW.md").read_text())
        self.assertEqual((self.project / ".agents/skills/probe/reference.txt").read_text(), "v1\n")
        self.assertTrue((self.project / ".claude/skills").is_symlink())
        before = {p: p.stat().st_mtime_ns for p in self.project.rglob("*") if p.is_file()}
        self.assertIn("No changes.", self.setup("--apply"))
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in before})
        self.ref = new
        self.setup("--apply")
        self.assertEqual((self.project / "WORKFLOW.md").read_text(), "Unselected workflow")
        self.assertEqual((self.project / ".agents/skills/probe/reference.txt").read_text(), "Unselected skill")

    def test_existing_instructions_and_client_settings_are_left_alone(self):
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text('{"private": true}')
        rules = "Use [testing](docs/checks.md). Submit a pull request for delivery.\n"
        (self.project / "CLAUDE.md").write_text(rules)
        (self.project / "AGENTS.md").symlink_to("CLAUDE.md")
        self.setup("--client", "both", "--apply")
        self.assertEqual((self.project / "CLAUDE.md").read_text(), rules)
        self.assertTrue((self.project / "AGENTS.md").is_symlink())
        self.assertEqual((self.project / ".claude/settings.json").read_text(), '{"private": true}')
        self.assertIn("No changes.", self.setup())

    def test_a_block_an_earlier_release_managed_becomes_the_projects_own_text(self):
        begin, end = "<!-- agent-kit project instructions -->", "<!-- end agent-kit project instructions -->"
        (self.project / "AGENTS.md").write_text(f"# Shop\n\n{begin}\n## Agent Kit\n\nRead the settings.\n{end}\n\nOwn rule.\n")
        (self.project / "CLAUDE.md").write_text(f"{begin}\nRead [AGENTS.md](AGENTS.md) for the project instructions.\n{end}\n")
        report = self.setup("--apply")
        self.assertIn("AGENTS.md: the instruction block an earlier release managed is now the project's own text", report)
        self.assertEqual((self.project / "AGENTS.md").read_text(), "# Shop\n\n## Agent Kit\n\nRead the settings.\n\nOwn rule.\n")
        self.assertEqual((self.project / "CLAUDE.md").read_text(), "Read [AGENTS.md](AGENTS.md) for the project instructions.\n")
        (self.project / "AGENTS.md").write_text("# Shop\n\nRewritten by the owner.\n")
        self.assertIn("No changes.", self.setup("--apply"))

    def test_preserves_local_edits_and_unmanaged_destinations(self):
        self.setup("--apply")
        path = self.project / ".agents/skills/probe/reference.txt"
        path.write_text("local skill edit")
        (self.provider / "templates/project/WORKFLOW.md").write_text("Next workflow\n")
        self.ref = self.release("Change the workflow")
        workflow = self.project / "WORKFLOW.md"
        old = workflow.read_bytes()
        self.setup("--apply", status=1)
        self.assertEqual(workflow.read_bytes(), old)
        self.assertEqual(path.read_text(), "local skill edit")
        path.write_text("v1\n")
        workflow.write_text("local policy edit")
        self.assertIn("locally changed starter document", self.setup("--apply", status=1))
        self.assertEqual(workflow.read_text(), "local policy edit")

    def test_upgrade_hands_settings_to_the_project_and_retires_starter_files(self):
        self.setup("--apply")
        lock = self.project / ".agents/setup-lock.json"
        state = json.loads(lock.read_text())
        settings = self.project / "docs/agents/project-settings.md"
        settings.parent.mkdir(parents=True)
        settings.write_text("- Delivery route: pr\n")
        untouched = self.project / "evidence-manifest.json"
        untouched.write_text("{}\n")
        edited = self.project / "old-form.md"
        edited.write_text("edited by the project\n")
        def digest(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()
        state["decisions"] = {"delivery": "pr"}
        state["files"] |= {"docs/agents/project-settings.md": digest(settings),
                           "evidence-manifest.json": digest(untouched), "old-form.md": "0" * 64}
        lock.write_text(json.dumps(state, indent=2) + "\n")
        preview = self.setup("--apply")
        self.assertIn("Decisions an earlier release recorded now live in docs/agents/project-settings.md", preview)
        self.assertIn("docs/agents/project-settings.md: now the project's own file", preview)
        self.assertIn("evidence-manifest.json: no longer part of the starter; removed", preview)
        self.assertIn("old-form.md: no longer part of the starter; the project edited it, so it stays", preview)
        self.assertEqual(settings.read_text(), "- Delivery route: pr\n")
        self.assertFalse(untouched.exists())
        self.assertTrue(edited.exists())
        after = json.loads(lock.read_text())
        self.assertNotIn("decisions", after)
        self.assertEqual(list(after["files"]), ["WORKFLOW.md"])
        self.assertIn("No changes.", self.setup())

    def test_another_starter_version_names_the_tool_to_run(self):
        (self.provider / "templates/project/starter.json").unlink()
        self.ref = self.release("A pin from before starter versions")
        report = self.setup(status=1)
        self.assertIn("is version 1; this tool installs version 5", report)
        self.assertIn(f"show {self.ref}:tools/setup.py", report)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_existing_client_conflict_invalid_options_and_writer_lock_do_not_write(self):
        (self.project / ".claude/skills").mkdir(parents=True)
        self.assertIn("unmanaged", self.setup("--client", "both", "--apply", status=1))
        self.assertFalse((self.project / ".agents").exists())
        agents = self.project / ".agents"
        agents.mkdir()
        lock = agents / "skills-sync.lock"
        lock.write_text("another installer\n")
        self.assertIn("Another installation", self.setup("--apply", status=1))
        self.assertTrue(lock.exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_known_backup_obstacle_blocks_preview_and_apply(self):
        root = self.project / "AGENTS.md"
        root.write_text("Project-owned instructions.\n")
        agents = self.project / ".agents"
        agents.mkdir()
        backup = agents / "skills-backups"
        backup.write_text("owned obstruction")
        self.assertIn("Backup destination must be a directory", self.setup(status=1))
        self.assertIn("Backup destination must be a directory", self.setup("--apply", status=1))
        self.assertEqual(root.read_text(), "Project-owned instructions.\n")
        self.assertEqual({p.name for p in self.project.iterdir()}, {".agents", "AGENTS.md"})
        self.assertEqual(list(agents.iterdir()), [backup])
        self.assertEqual(backup.read_text(), "owned obstruction")

    def test_obstructed_skill_parent_blocks_preview(self):
        agents = self.project / ".agents"
        agents.mkdir()
        (agents / "skills").write_text("Existing file")
        before = self.snapshot()
        self.assertIn("must be a directory", self.setup(status=1))
        self.assertIn("must be a directory", self.setup("--apply", status=1))
        self.assertEqual(self.snapshot(), before)

    def skill_command(self, *args, status=0):
        result = subprocess.run([sys.executable, self.provider / "tools/skills.py", *args,
                                 "--project", self.project], capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def add_skill(self, name, **row):
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"].append({"provider": "agent-kit", "skill": name, "group": "engineering", **row})
        catalog.write_text(json.dumps(inventory))
        folder = self.provider / "skills/engineering" / name
        folder.mkdir()
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: The {name} fixture.\n---\n")

    def manifest(self):
        return json.loads((self.project / ".agents/skills-manifest.json").read_bytes())

    def snapshot(self):
        return {str(path.relative_to(self.project)): path.readlink() if path.is_symlink() else
                path.read_bytes() if path.is_file() else None for path in self.project.rglob("*")}

    def test_retained_provider_identity_blocks_selection_install_and_setup(self):
        catalog = self.base / "third-party.json"
        catalog.write_text(json.dumps({"schema_version": 1, "providers": {"other": {
            "repository": str(self.provider), "skills_prefix": "skills/engineering"}},
            "skills": [{"provider": "other", "skill": "probe", "group": "engineering"}]}))
        self.skill_command("select", "--provider", "other", "--catalog", catalog,
                          "--ref", self.ref, "--all", "--apply")
        self.skill_command("install", "--catalog", catalog)
        manifest = self.project / ".agents/skills-manifest.json"
        selected = json.loads(manifest.read_bytes())
        manifest.unlink()
        before = self.snapshot()
        self.assertIn("identity conflict", self.setup("--apply", status=1))
        self.assertIn("identity conflict", self.skill_command("select", "--ref", self.ref,
                                                              "--all", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)
        selected["skills"][0]["provider"] = "agent-kit"
        manifest.write_text(json.dumps(selected))
        before = self.snapshot()
        self.assertIn("identity conflict", self.skill_command("install", status=1))
        self.assertEqual(self.snapshot(), before)

    def test_full_setup_preserves_individual_features(self):
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"][0]["dependencies"] = [{"skill": "extra", "feature": "extended",
                                                  "reason": "A conditional practice."}]
        inventory["skills"].append({"provider": "agent-kit", "skill": "extra", "group": "engineering"})
        extra = self.provider / "skills/engineering/extra"
        extra.mkdir()
        (extra / "SKILL.md").write_text("# Extra\n")
        catalog.write_text(json.dumps(inventory))
        self.ref = self.release("Add conditional practice")
        self.skill_command("select", "--ref", self.ref, "--skill", "probe", "--feature", "extended", "--apply")
        self.skill_command("install")
        self.setup("--apply")
        manifest = json.loads((self.project / ".agents/skills-manifest.json").read_bytes())
        self.assertEqual(manifest["selection_features"], {".agents/skills/probe": ["extended"]})
        self.assertIn("No changes.", self.setup())

    def test_upgrade_names_pin_only_changed_and_retired_skills(self):
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"].append({"provider": "agent-kit", "skill": "retired", "group": "engineering",
                                    "dependencies": [{"skill": "probe", "reason": "It called a skill that stays."}]})
        retired = self.provider / "skills/engineering/retired"
        retired.mkdir()
        (retired / "SKILL.md").write_text("---\nname: retired\ndescription: Leaves the catalog.\n---\n")
        catalog.write_text(json.dumps(inventory))
        old = self.ref = self.release("Add a skill that later retires")
        self.setup("--apply")
        inventory["skills"].pop()
        catalog.write_text(json.dumps(inventory))
        self.ref = self.release("Retire it")
        preview = self.setup()
        self.assertIn(".agents/skills/retired: no longer in the Kit; removed, as the project never edited it", preview)
        self.assertRegex(preview, r"/ probe, sha256 [0-9a-f]{12}, pin only\n")
        self.assertTrue((self.project / ".agents/skills/retired").is_dir())  # a preview removes nothing
        edited = self.base / "edited"
        shutil.copytree(self.project, edited, symlinks=True)
        (edited / ".agents/skills/retired/SKILL.md").write_text("local edit\n")
        run = subprocess.run([sys.executable, self.provider / "tools/setup.py", "--project", edited, "--ref", self.ref, "--apply"],
                             capture_output=True, text=True, env=self.env)
        self.assertIn("Refusing locally edited copy: .agents/skills/retired", run.stdout + run.stderr)
        self.assertTrue((edited / ".agents/skills/retired").is_dir())
        self.setup("--apply")
        self.assertFalse((self.project / ".agents/skills/retired").exists())
        self.assertNotIn("retired", (self.project / ".agents/skills-lock.json").read_text())
        self.assertNotIn("retired", (self.project / ".agents/skills-manifest.json").read_text())
        self.assertEqual(len(list((self.project / ".agents/skills-backups").glob("retired-*/retired/SKILL.md"))), 1)
        self.assertIn("No changes.", self.setup("--apply"))
        (self.provider / "skills/engineering/probe/reference.txt").write_text("v2\n")
        self.ref = self.release("Change one file")
        self.assertRegex(self.setup(), r"/ probe, sha256 [0-9a-f]{12}, 1 changed file\n")

    def test_only_a_skill_missing_from_the_selected_catalog_counts_as_retired(self):
        self.add_skill("helper", internal=True)
        self.ref = self.release("Add an internal skill")
        self.skill_command("select", "--ref", self.ref, "--skill", "helper", "--apply")
        self.setup("--apply")
        (self.provider / "skills/engineering/probe/reference.txt").write_text("v2\n")
        self.ref = self.release("Change another skill")
        self.assertNotIn("no longer in the Kit", self.setup("--apply"))  # in the catalog, though full setup skips it
        self.assertTrue((self.project / ".agents/skills/helper/SKILL.md").is_file())
        self.assertIn(self.ref, [entry["ref"] for entry in self.manifest()["skills"] if entry["skill"] == "helper"])
        self.skill_command("check")
        self.assertIn("No changes.", self.setup("--apply"))

    def test_a_dependency_stays_when_nothing_requires_it_and_retires_when_it_leaves_the_kit(self):
        catalog = self.provider / "skills/catalog.json"
        def require(*names):
            inventory = json.loads(catalog.read_bytes())
            inventory["skills"][0]["dependencies"] = [{"skill": name, "reason": "Fixture."} for name in names]
            catalog.write_text(json.dumps(inventory))
        self.add_skill("helper", internal=True)
        require("helper")
        self.ref = self.release("Require a helper")
        self.setup("--apply")
        self.assertIn(".agents/skills/helper", self.manifest()["dependency_reasons"])
        require()
        self.ref = self.release("Stop requiring it")
        self.setup("--apply")
        self.assertEqual({entry["skill"]: entry["ref"] for entry in self.manifest()["skills"]},
                         {"probe": self.ref, "helper": self.ref})
        self.assertIn("No changes.", self.setup("--apply"))
        require("helper")
        self.ref = self.release("Require it again")
        (self.project / ".agents/skills-manifest.json").unlink()
        self.setup("--apply")  # a dependency again, not a selection of the project's own
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"].pop()
        catalog.write_text(json.dumps(inventory))
        require()
        self.ref = self.release("Retire it")
        self.assertIn(".agents/skills/helper: no longer in the Kit; removed", self.setup("--apply"))
        self.assertFalse((self.project / ".agents/skills/helper").exists())

    def release_sections(self):
        """core: interview -> method, notes; engineering: probe, tdd -> method (core)."""
        self.before_sections = self.ref
        self.add_skill("interview", group="core", dependencies=[{"skill": "method", "reason": "Ask well."}])
        self.add_skill("method", group="core")
        self.add_skill("notes", group="core")
        self.add_skill("tdd", dependencies=[{"skill": "method", "reason": "Ask first."}])
        self.ref = self.release("Divide the skills into sections")

    def installed(self):
        return {path.name for path in (self.project / ".agents/skills").iterdir()}

    def move_to_engineering(self, name):
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        next(row for row in inventory["skills"] if row["skill"] == name)["group"] = "engineering"
        catalog.write_text(json.dumps(inventory))

    def test_a_section_is_installed_recorded_and_used_by_the_next_setup(self):
        self.release_sections()
        self.assertIn("selected/.agents/skills-manifest.json", self.setup("--section", "core"))
        self.assertEqual(list(self.project.iterdir()), [])
        self.setup("--section", "core", "--client", "both", "--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes"})
        self.assertEqual(self.manifest()["sections"], ["core"])
        self.skill_command("check")
        before = self.snapshot()
        self.assertIn("No changes.", self.setup("--apply"))
        self.assertIn("No changes.", self.setup("--section", "core", "--section", "core", "--apply"))
        self.assertEqual(self.snapshot(), before)
        self.add_skill("review")
        self.add_skill("map", group="core")
        self.ref = self.release("Add a skill to each section")
        self.setup("--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes", "map"})

    def test_setup_without_a_section_installs_everything(self):
        self.release_sections()
        self.setup("--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes", "probe", "tdd"})
        self.assertNotIn("sections", self.manifest())

    def test_unknown_sections_and_revisions_without_them_do_not_write(self):
        self.release_sections()
        for sections in (("cores",), ("core", "cores"), ("",)):
            with self.subTest(sections=sections):
                flags = [flag for section in sections for flag in ("--section", section)]
                self.assertIn("No released skills in section", self.setup(*flags, "--apply", status=1))
        sectioned, self.ref = self.ref, self.before_sections
        self.assertIn("No released skills in section 'core'", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(list(self.project.iterdir()), [])
        self.ref = sectioned
        self.setup("--section", "core", "--apply")
        before = self.snapshot()
        self.ref = self.before_sections  # the recorded choice does not exist there either
        self.assertIn("No released skills in section 'core'", self.setup("--apply", status=1))
        self.assertEqual(self.snapshot(), before)
        manifest = self.project / ".agents/skills-manifest.json"
        self.ref = sectioned
        for invalid in ([], "core", [1], {}, None):
            with self.subTest(invalid=invalid):
                manifest.write_text(json.dumps({**self.manifest(), "sections": invalid}))
                before = self.snapshot()
                self.assertIn("Invalid sections", self.setup("--apply", status=1))
                self.assertEqual(self.snapshot(), before)

    def test_skills_outside_the_section_stay_and_follow_the_selected_revision(self):
        self.release_sections()
        self.setup("--section", "core", "--apply")
        self.skill_command("select", "--ref", self.ref, "--skill", "tdd", "--apply")
        self.skill_command("install")
        self.assertIn("No changes.", self.setup("--apply"))
        (self.provider / "skills/engineering/tdd/more.md").write_text("More\n")
        self.move_to_engineering("notes")
        self.ref = self.release("Change tdd and move notes out of core")
        self.assertNotIn("no longer in the Kit", self.setup("--apply"))
        self.assertEqual(self.installed(), {"interview", "method", "notes", "tdd"})
        self.assertTrue((self.project / ".agents/skills/tdd/more.md").is_file())
        self.assertEqual({entry["ref"] for entry in self.manifest()["skills"]}, {self.ref})
        self.skill_command("check")
        self.assertIn("No changes.", self.setup("--section", "core", "--apply"))
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"] = [row for row in inventory["skills"] if row["skill"] not in ("tdd", "notes")]
        catalog.write_text(json.dumps(inventory))
        self.ref = self.release("Retire both")
        report = self.setup("--apply")
        for name in ("tdd", "notes"):
            self.assertIn(f".agents/skills/{name}: no longer in the Kit; removed", report)
        self.assertEqual(self.installed(), {"interview", "method"})
        self.assertIn("No changes.", self.setup("--apply"))

    def test_narrowing_is_refused_with_the_skills_it_would_leave_out(self):
        self.release_sections()
        self.setup("--apply")
        before = self.snapshot()
        for flags in (("--section", "core"), ("--section", "core", "--apply")):
            report = self.setup(*flags, status=1)
            self.assertIn("leaves out selected skills: probe, tdd.", report)
            self.assertEqual(self.snapshot(), before)
        self.setup("--section", "engineering", "--section", "core", "--apply")  # covers what is there
        self.assertEqual(self.manifest()["sections"], ["core", "engineering"])
        before = self.snapshot()
        self.assertIn("leaves out selected skills: interview, notes.",
                      self.setup("--section", "engineering", "--apply", status=1))
        self.assertIn("leaves out selected skills: probe, tdd.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)
        self.assertIn("No changes.", self.setup("--apply"))

    def test_narrowing_looks_at_installed_copies_and_skills_can_be_given_up_by_hand(self):
        self.release_sections()
        self.setup("--apply")
        path, lock_path = (self.project / f".agents/skills-{name}.json" for name in ("manifest", "lock"))
        path.unlink()
        before = self.snapshot()
        self.assertIn("leaves out selected skills: probe, tdd.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)
        lock = json.loads(lock_path.read_bytes())
        for name in ("probe", "tdd"):
            shutil.rmtree(self.project / ".agents/skills" / name)
            del lock["skills"][f".agents/skills/{name}"]
        lock_path.write_text(json.dumps(lock))
        self.setup("--section", "core", "--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes"})
        self.setup("--section", "core", "--section", "engineering", "--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes", "probe", "tdd"})

    def test_narrowing_looks_at_skills_selected_but_not_installed_yet(self):
        self.release_sections()
        self.skill_command("select", "--ref", self.ref, "--all", "--apply")
        before = self.snapshot()
        self.assertIn("leaves out selected skills: probe, tdd.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)

    def test_a_section_brings_what_it_requires_from_another(self):
        self.release_sections()
        self.setup("--section", "engineering", "--apply")
        self.assertEqual(self.installed(), {"probe", "tdd", "method"})
        self.assertEqual(list(self.manifest()["dependency_reasons"]), [".agents/skills/method"])
        self.assertIn("No changes.", self.setup("--apply"))

    def test_widening_the_recorded_choice_is_allowed(self):
        self.release_sections()
        self.setup("--section", "core", "--apply")
        before = self.snapshot()
        self.assertIn("leaves out selected skills: interview, notes.",
                      self.setup("--section", "engineering", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)
        self.setup("--section", "core", "--section", "engineering", "--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes", "probe", "tdd"})
        self.assertIn("No changes.", self.setup("--apply"))

    def retire(self, *names):
        """Release the Kit without these skills, and with another one changed."""
        catalog = self.provider / "skills/catalog.json"
        inventory = json.loads(catalog.read_bytes())
        inventory["skills"] = [row for row in inventory["skills"] if row["skill"] not in names]
        catalog.write_text(json.dumps(inventory))
        (self.provider / "skills/engineering/probe/reference.txt").write_text("v2\n")
        self.ref = self.release("Retire " + ", ".join(names))

    def test_retiring_moves_only_a_managed_skill_folder_of_this_provider(self):
        self.add_skill("leaving")
        self.ref = self.release("Add a skill that later leaves")
        self.setup("--apply")
        self.retire("leaving")
        manifest_path, lock_path = (self.project / f".agents/skills-{name}.json" for name in ("manifest", "lock"))
        manifest, lock = manifest_path.read_text(), lock_path.read_text()
        shutil.copytree(self.project / ".agents/skills/leaving", self.project / "src")
        other = json.loads(lock)
        other["skills"][".agents/skills/leaving"]["provider"] = "other"
        renamed = json.loads(lock)
        renamed["skills"][".agents/skills/leaving"]["skill"] = "another"
        outside = [text.replace('".agents/skills/leaving"', '"src"') for text in (manifest, lock)]
        for changed, message in ((outside, "Unsafe destination: src"),
                                 ((manifest, json.dumps(other)), "identity conflict at .agents/skills/leaving"),
                                 ((manifest, json.dumps(renamed)), "identity conflict at .agents/skills/leaving")):
            with self.subTest(message=message):
                manifest_path.write_text(changed[0])
                lock_path.write_text(changed[1])
                before = self.snapshot()
                self.assertIn(message, self.setup("--apply", status=1))
                self.assertEqual(self.snapshot(), before)
        manifest_path.write_text(manifest)
        lock_path.write_text(lock)
        self.setup("--apply")
        self.assertFalse((self.project / ".agents/skills/leaving").exists())
        self.assertTrue((self.project / "src/SKILL.md").is_file())

    def test_a_failure_around_retiring_restores_everything_and_setup_can_be_repeated(self):
        for name in ("first", "second"):
            self.add_skill(name)
        self.ref = self.release("Add skills that later leave")
        self.setup("--apply")
        self.retire("first", "second")
        shutil.rmtree(self.project / ".agents/skills-backups")  # so that a leftover would show
        before = self.snapshot()
        script = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
import setup
fault = sys.argv.pop(1)
replace = os.replace
def fail(source, destination):
    source, destination = Path(source), Path(destination)
    retiring = destination.parent.name.startswith('retired-')
    if fault == 'before-move' and retiring and source.name == 'second':
        raise OSError('injected move failure')
    if fault == 'before-copy' and source.parent.name.startswith('.skills-stage-') and source.name == '0':
        raise OSError('injected install failure')
    replace(source, destination)
    if fault == 'after-move' and retiring and source.name == 'second':
        raise KeyboardInterrupt('injected interrupt')
    if fault == 'after-lock' and source.name == 'lock.json':
        raise KeyboardInterrupt('injected interrupt')
os.replace = fail
sys.exit(setup.main(sys.argv[1:]))
"""
        for fault in ("before-move", "after-move", "before-copy", "after-lock"):
            with self.subTest(fault=fault):
                result = subprocess.run([sys.executable, "-c", script, self.provider / "tools", fault, "--project",
                                         self.project, "--ref", self.ref, "--apply"],
                                        capture_output=True, text=True, env=self.env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("injected", result.stderr)
                self.assertEqual(self.snapshot(), before)
        self.setup("--apply")
        self.assertEqual(self.installed(), {"probe"})
        self.assertIn("No changes.", self.setup("--apply"))

    def test_a_section_joins_skills_selected_by_hand(self):
        self.release_sections()
        self.skill_command("select", "--ref", self.ref, "--skill", "tdd", "--apply")
        self.skill_command("install")
        self.setup("--section", "core", "--apply")
        self.assertEqual(self.installed(), {"interview", "method", "notes", "tdd"})
        self.assertEqual(self.manifest()["sections"], ["core"])
        self.skill_command("check")
        self.assertIn("No changes.", self.setup("--apply"))

    def test_a_complete_selection_made_by_hand_is_not_narrowed_at_a_later_release(self):
        self.release_sections()
        self.skill_command("select", "--ref", self.ref, "--all", "--apply")
        self.add_skill("review")
        self.ref = self.release("Add a skill, so that the selection is no longer all of them")
        before = self.snapshot()
        self.assertIn("leaves out selected skills: probe, tdd.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)

    def test_an_incomplete_set_that_setup_installed_is_not_one_made_by_hand(self):
        self.release_sections()
        self.setup("--apply")
        manifest_path, lock_path = (self.project / f".agents/skills-{name}.json" for name in ("manifest", "lock"))
        manifest, lock = self.manifest(), json.loads(lock_path.read_bytes())
        shutil.rmtree(self.project / ".agents/skills/probe")
        manifest["skills"] = [entry for entry in manifest["skills"] if entry["skill"] != "probe"]
        del lock["skills"][".agents/skills/probe"]
        manifest_path.write_text(json.dumps(manifest))
        lock_path.write_text(json.dumps(lock))
        self.assertIn("leaves out selected skills: tdd.", self.setup("--section", "core", "--apply", status=1))
        (self.project / ".agents/setup-lock.json").unlink()
        manifest_path.write_text(json.dumps({**manifest, "sections": ["engineering"]}))
        before = self.snapshot()
        self.assertIn("leaves out selected skills: tdd.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)

    def test_copies_missing_from_a_manifest_made_by_hand_still_count_as_narrowing(self):
        self.release_sections()
        for name in ("probe", "tdd"):
            self.skill_command("select", "--ref", self.ref, "--skill", name, "--apply")
        self.skill_command("install")
        path = self.project / ".agents/skills-manifest.json"
        manifest = self.manifest()
        manifest["skills"] = [entry for entry in manifest["skills"] if entry["skill"] != "probe"]
        path.write_text(json.dumps(manifest))
        before = self.snapshot()
        self.assertIn("leaves out selected skills: probe.", self.setup("--section", "core", "--apply", status=1))
        self.assertEqual(self.snapshot(), before)

    def test_a_manifest_without_a_skills_array_is_named_invalid(self):
        self.release_sections()
        path = self.project / ".agents/skills-manifest.json"
        path.parent.mkdir()
        for skills in (None, {}, "core"):
            for flags in (("--section", "core"), ()):
                with self.subTest(skills=skills, flags=flags):
                    path.write_text(json.dumps({"schema_version": 1, "skills": skills}))
                    before = self.snapshot()
                    self.assertIn("setup: Invalid existing manifest", self.setup(*flags, "--apply", status=1))
                    self.assertEqual(self.snapshot(), before)

    def test_recorded_sections_are_kept_sorted_and_single(self):
        self.release_sections()
        self.setup("--section", "core", "--section", "engineering", "--apply")
        path = self.project / ".agents/skills-manifest.json"
        path.write_text(json.dumps({**self.manifest(), "sections": ["engineering", "core", "engineering"]}))
        self.setup("--apply")
        self.assertEqual(self.manifest()["sections"], ["core", "engineering"])
        self.assertIn("No changes.", self.setup("--apply"))

    def test_installer_failure_restores_setup_and_prior_backups(self):
        (self.project / "AGENTS.md").write_text("Keep project instructions.\n")
        self.setup("--apply")
        (self.provider / "skills/engineering/probe/reference.txt").write_text("v2\n")
        self.ref = self.release("Update installed skill")
        before = self.snapshot()
        for fault in ("before-copy", "after-lock"):
            script = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
import setup
fault = sys.argv.pop(1)
replace = os.replace
def fail(source, destination):
    source = Path(source)
    if fault == 'before-copy' and source.parent.name.startswith('.skills-stage-') and source.name == '0':
        raise OSError('injected write failure')
    replace(source, destination)
    if fault == 'after-lock' and source.name == 'lock.json':
        raise KeyboardInterrupt('injected interrupt')
os.replace = fail
sys.exit(setup.main(sys.argv[1:]))
"""
            result = subprocess.run([sys.executable, "-c", script, self.provider / "tools", fault,
                                     "--project", self.project, "--ref", self.ref, "--client", "both",
                                     "--apply"], capture_output=True, text=True, env=self.env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("injected", result.stderr)
            self.assertEqual(self.snapshot(), before)
