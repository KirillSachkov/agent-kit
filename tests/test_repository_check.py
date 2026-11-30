"""Run scripts/check.py on a copy of the library with one fault planted in it."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


KIT = Path(__file__).resolve().parents[1]


class RepositoryCheckTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.copy = Path(temporary.name) / "kit"
        self.env = os.environ.copy()
        for name in subprocess.check_output(["git", "rev-parse", "--local-env-vars"], text=True).splitlines():
            self.env.pop(name, None)
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
        names = subprocess.check_output(["git", "-C", str(KIT), "ls-files", "-z"], env=self.env).decode().split("\0")
        for name in filter(None, names):
            if os.path.lexists(KIT / name):
                (self.copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(KIT / name, self.copy / name, follow_symlinks=False)
        self.git("init", "-q", "--template=")
        self.git("add", "-A")

    def git(self, *args):
        subprocess.check_call(["git", "-C", str(self.copy), *args], env=self.env)

    def check(self):
        # The copy has no history, so the check always stops at its structure errors.
        run = subprocess.run([sys.executable, self.copy / "scripts/check.py"], capture_output=True, text=True, env=self.env,
                             timeout=20)
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertEqual(run.stderr, "")
        return run.stdout

    def edit_catalog(self, name, **changes):
        path = self.copy / "skills/catalog.json"
        catalog = json.loads(path.read_text())
        next(row for row in catalog["skills"] if row["skill"] == name).update(changes)
        path.write_text(json.dumps(catalog))

    def test_core_must_not_depend_on_engineering(self):
        self.assertNotIn("depends on the engineering skill", self.check())
        for extra in ({}, {"feature": "interview"}):
            with self.subTest(extra=extra):
                self.edit_catalog("handoff", dependencies=[{"skill": "tdd", "reason": "False edge.", **extra}])
                self.assertIn("handoff: a core skill depends on the engineering skill tdd", self.check())
        self.edit_catalog("handoff", dependencies=[{"skill": "tdd", "reason": "Further reading.", "reference": True}])
        self.assertNotIn("depends on the engineering skill", self.check())

    def test_a_section_outside_the_known_two_is_reported(self):
        self.assertNotIn("unknown section", self.check())
        self.edit_catalog("handoff", group="misc")
        self.assertIn("handoff: unknown section 'misc'; use one of core, engineering", self.check())

    def test_private_traces_in_tracked_files_are_reported(self):
        # Assembled here, so that this file passes the check it tests.
        traces = {"/Users" + "/someone/notes": "home directory path: /Users" + "/someone",
                  "file:///home" + "/someone": "home directory path: /home" + "/someone",
                  "-C /Users" + "/dev;": "home directory path: /Users" + "/dev",
                  "${SOMEONE" + "_HOME_REPO}": "private home variable: SOMEONE" + "_HOME_REPO",
                  "Write to person" + "@mail.org.": "email address: person" + "@mail.org",
                  "x" + "@notexample.com": "email address: x" + "@notexample.com",
                  "user" + "@163.com": "email address: user" + "@163.com",
                  "icon" + "@2xmail.com": "email address: icon" + "@2xmail.com",
                  "git" + "@mail.org wrote": "email address: git" + "@mail.org",
                  "git" + "@mail.net: wrote": "email address: git" + "@mail.net",
                  "legit" + "@mail.org:path": "email address: legit" + "@mail.org",
                  "https://a.com/x?open=/Users" + "/someone": "home directory path: /Users" + "/someone",
                  "https://a.com:/Users" + "/someone": "home directory path: /Users" + "/someone",
                  "ssh://host/home" + "/someone/repo": "home directory path: /home" + "/someone"}
        clean = ["<home>/Worktrees", "~/Work", "/Users/<name>", "$HOME/x", "a@example.com", "a@sub.example.org",
                 "a@example.invalid", "a@kit.test", "git" + "@github.com:owner/repo.git", "actions/checkout@v4", "@name",
                 "icon" + "@2x.png", "x" + "@1.0.0-rc.abc", "https://a.com/home" + "/page", "(http://a.com:80/x/home" + "/page)"]
        report = self.check()
        for kind in ("home directory path", "private home variable", "email address"):
            self.assertNotIn(kind, report)
        page = self.copy / "docs/page.txt"
        page.write_text("\n".join([*clean, *traces]))
        self.assertNotIn("docs/page.txt", self.check())  # not tracked yet
        (self.copy / "docs/link").symlink_to("/Users" + "/someone/private")
        self.git("add", "docs/page.txt", "docs/link")
        found = [line for line in self.check().splitlines() if line.startswith(("docs/page.txt", "docs/link"))]
        self.assertEqual(found, [f"docs/link:1: home directory path: /Users" + "/someone"]
                         + [f"docs/page.txt:{number}: {trace}" for number, trace in enumerate(traces.values(), len(clean) + 1)])

    def test_a_frozen_license_may_name_its_authors_address_and_nothing_else(self):
        line = "Copyright Author <author" + "@mail.org> /home" + "/author\n"
        for name in ("provenance/upstream/one/LICENSE", "provenance/upstream/one/LICENSE.two",
                     "provenance/upstream/one/SOURCE", "docs/LICENSE"):
            (self.copy / name).parent.mkdir(parents=True, exist_ok=True)
            (self.copy / name).write_text(line)
            self.git("add", name)
        report = self.check()
        for name, reported in (("provenance/upstream/one/LICENSE", False), ("provenance/upstream/one/LICENSE.two", False),
                               ("provenance/upstream/one/SOURCE", True), ("docs/LICENSE", True)):
            with self.subTest(name=name):
                self.assertEqual(f"{name}:1: email address:" in report, reported)
                self.assertIn(f"{name}:1: home directory path:", report)

    def test_long_lines_are_checked_in_linear_time(self):
        page = self.copy / "docs/long.txt"
        tail = " person" + "@mail.org"
        page.write_text("\n".join(unit * 200_000 + tail for unit in ("a", "a.", "@a", "@a.1", "https://a/", "/home", "A_")))
        self.git("add", "docs/long.txt")
        self.assertEqual(self.check().count("email address: person"), 7)


if __name__ == "__main__":
    unittest.main()
