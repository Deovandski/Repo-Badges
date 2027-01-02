"""Runs the script for real, on small made-up files (.github/workflows/checks.yml).

    python3 -m unittest discover -s tests -v

The made-up files hold Japanese on purpose: Windows reads and prints text in an old encoding unless a script says
otherwise.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class UpdateRepoPills(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="repo-badges-")).resolve()
        self.addCleanup(self.wipe)

    def wipe(self):
        for d, _, names in os.walk(self.dir):   # git marks its files read-only, and Windows won't delete those
            for n in names:
                os.chmod(os.path.join(d, n), stat.S_IWRITE | stat.S_IREAD)
        shutil.rmtree(self.dir)

    def run_script(self, *args, cwd=None, code=0):
        """Runs a script as a person would, with its output going to a file or a pipe. Gives back what it printed."""
        env = {k: v for k, v in os.environ.items()   # as on somebody's own computer, not in GitHub Actions
               if k not in ("PYTHONUTF8", "PYTHONIOENCODING") and not k.startswith("GITHUB_")}
        run = subprocess.run([sys.executable, str(ROOT / "Update-RepoPills.py"), *map(str, args)],
                             cwd=cwd or self.dir, env=env, capture_output=True)
        said = run.stdout.decode("utf-8", "replace") + run.stderr.decode("utf-8", "replace")
        self.assertEqual(run.returncode, code, f"{' '.join(map(str, args))}\n{said}")
        return run.stdout.decode("utf-8").replace("\r\n", "\n")

    def file(self, path, text):
        full = self.dir / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return full

    def read(self, path):
        return (self.dir / path).read_bytes().decode("utf-8")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "core.autocrlf=false",
                               "-c", "commit.gpgsign=false", *args], cwd=cwd or self.dir, capture_output=True, check=True
                              ).stdout.decode("utf-8").strip()

    def repo(self, folder="."):
        where = self.dir / folder
        where.mkdir(parents=True, exist_ok=True)
        self.git("init", "--quiet", "--initial-branch=main", cwd=where)
        return where

    def test_draws_and_counts(self):
        self.file("tests.xml", '<testsuites><testsuite><testcase name="one"/><testcase name="海"><skipped/></testcase>'
                               '<testcase name="three"/></testsuite></testsuites>')
        self.file("src/海.ts", "a\nb\nc\nd\n")
        self.file("src/untried.ts", "a\nb\nc\nd\n")
        self.file("src/skip.test.ts", "a\n")
        self.file("coverage.lcov", "SF:src/海.ts\nDA:1,1\nDA:2,0\nDA:3,0\nDA:4,0\nend_of_record\n"
                                   # the same file, run in a copy of the repository
                                   f"SF:{self.dir.parent}/elsewhere/src/海.ts\nDA:1,0\nDA:2,5\nend_of_record\n")
        self.run_script("--tests", "tests.xml", "--coverage", "coverage.lcov",
                        "--source", "src/*.ts\n!src/*.test.ts")
        numbers = json.loads(self.read("pills/pills.json"))
        self.assertEqual(numbers, {"tests": {"passed": 2, "failed": 0, "skipped": 1},
                                   "coverage": {"percent": 25, "lines": 8, "covered": 2}})
        self.assertIn('aria-label="tests: 2 passed"', self.read("pills/tests.svg"))
        self.assertIn('aria-label="coverage: 25%"', self.read("pills/coverage.svg"))
        self.run_script("--tests", "41/42")
        self.assertIn("1 of 42 failed", self.read("pills/tests.svg"))
        self.run_script("--tests", "nowhere/*.xml", code=1)

    def test_the_group_gets_a_pill_of_its_own(self):
        self.run_script("--tests", "3/3", "--group", " HusbandOutWorld  & 海\n")
        self.assertIn('aria-label="group: HusbandOutWorld &amp; 海"', self.read("pills/group.svg"))
        self.assertEqual(json.loads(self.read("pills/pills.json"))["group"], "HusbandOutWorld & 海")
        self.run_script("--group", "Alone", "--out", "alone")   # a repository without tests can still say its group
        self.assertEqual(sorted(p.name for p in (self.dir / "alone").iterdir()), ["group.svg", "pills.json"])
        self.run_script("--group", " ", code=2)

    def test_a_report_made_on_windows_counts_on_any_computer(self):
        self.file("src/App/海.cs", "a\nb\n")
        self.file("coverage.lcov", "SF:D:\\a\\Repo\\Repo\\src\\App\\海.cs\nDA:1,3\nDA:2,0\nend_of_record\n")
        self.run_script("--coverage", "coverage.lcov", "--source", "src/**/*.cs")
        self.assertEqual(json.loads(self.read("pills/pills.json"))["coverage"], {"percent": 50, "lines": 2, "covered": 1})

    def test_publishes_to_a_branch_of_its_own(self):
        work = self.repo("work")
        self.git("init", "--quiet", "--bare", str(self.dir / "remote.git"))
        self.git("remote", "add", "origin", str(self.dir / "remote.git"), cwd=work)
        self.file("work/海.txt", "not committed yet")
        before = self.git("status", "--porcelain", "--branch", cwd=work)

        def publish(*args, code=0):
            return self.run_script("--out", self.dir / "pills", "--publish", *args, cwd=work, code=code)

        def branch(*args):
            return self.git("-C", str(self.dir / "remote.git"), *args)

        self.assertIn('pushed to "badges"', publish("--tests", "3/3"))
        self.assertEqual(branch("ls-tree", "--name-only", "badges").split(), ["pills.json", "tests.svg"])
        self.assertIn("nothing changed", publish("--tests", "3/3"))
        self.assertIn('pushed to "badges"', publish("--tests", "2/3"))
        self.assertIn("1 of 3 failed", branch("show", "badges:tests.svg"))
        self.assertEqual(branch("rev-list", "--count", "badges"), "2")
        publish("--tests", "2/3", "--group", "海")
        self.assertEqual(branch("ls-tree", "--name-only", "badges").split(), ["group.svg", "pills.json", "tests.svg"])
        publish("--tests", "2/3")   # a group that is taken out goes away
        self.assertEqual(branch("ls-tree", "--name-only", "badges").split(), ["pills.json", "tests.svg"])
        self.assertEqual(self.git("status", "--porcelain", "--branch", cwd=work), before)
        self.git("commit", "--quiet", "--allow-empty", "-m", "Mine", cwd=work)
        self.git("push", "--quiet", "origin", "HEAD:refs/heads/mine", cwd=work)
        publish("--tests", "3/3", "--branch", "mine", code=1)   # it holds something else, so it stays as it is

    def test_help(self):
        self.assertIn("usage:", self.run_script("--help"))

    def test_readme_names_every_input_of_the_action(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        inputs = action[action.index("inputs:"):action.index("runs:")]
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in re.findall(r"^  ([a-z-]+):", inputs, re.M):
            with self.subTest(name):
                self.assertIn(f"| `{name}` |", readme)

    def test_the_marketplace_can_show_the_action(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        said = dict(re.findall(r"^(?:  )?(name|description|icon|color): (.+)$", action.partition("inputs:")[0], re.M))
        self.assertEqual(sorted(said), ["color", "description", "icon", "name"])
        self.assertLess(len(said["description"]), 125)


if __name__ == "__main__":
    unittest.main()
