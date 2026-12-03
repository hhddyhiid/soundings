"""Repository-level regressions from the round-3 review.

These are the checks that would have caught S-P1-11 (a README command path
that does not exist in the repository), the LICENSE file GitHub reads as
"other", and the missing CI workflow (S-P2-13).
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SUBMISSION = ROOT / "submission" / "long-tail-analytics.md"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
LICENSE = ROOT / "LICENSE"

#: A command line that changes directory: `cd soundings`, `1) cd x && ./run.sh`.
CHDIR = re.compile(r"^\s*(?:\d+\)\s*)?cd\s+([^\s&|]+)")


def chdir_targets(text: str) -> list[str]:
    targets = []
    for line in text.splitlines():
        match = CHDIR.match(line)
        if match:
            targets.append(match.group(1).strip("`\"'"))
    return targets


class ReadmePathTests(unittest.TestCase):
    """S-P1-11: every command works from the repository root."""

    def test_every_cd_in_the_readme_lands_on_a_directory_that_exists(self):
        text = README.read_text(encoding="utf-8")
        for target in chdir_targets(text):
            self.assertTrue((ROOT / target).is_dir(),
                            f"README says `cd {target}`, which is not a directory here")

    def test_quickstart_is_the_script_at_the_root(self):
        text = README.read_text(encoding="utf-8")
        self.assertIn("./run.sh", text)

    def test_submission_copy_has_no_stale_path_either(self):
        text = SUBMISSION.read_text(encoding="utf-8")
        self.assertNotIn("projects/hackathon-proto-d", text)
        self.assertNotIn("cd hackathon-proto-d", text)
        for target in chdir_targets(text):
            self.assertTrue((ROOT / target).is_dir(),
                            f"submission says `cd {target}`, which is not a directory here")

    def test_the_script_really_runs_from_the_root(self):
        # `run.sh` resolves its own directory, so the README's root-relative
        # command is the same command a judge types after `cd soundings`.
        script = (ROOT / "run.sh").read_text(encoding="utf-8")
        self.assertIn('cd "$(dirname "$0")"', script)


class LicenseTests(unittest.TestCase):
    """GitHub reads an appended paragraph as "other", not MIT."""

    def test_license_is_the_plain_mit_text(self):
        text = LICENSE.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("MIT License\n"))
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", text)
        self.assertTrue(text.rstrip().endswith("SOFTWARE."))
        self.assertNotIn("Data used by this project", text)

    def test_attribution_moved_to_the_readme(self):
        text = README.read_text(encoding="utf-8")
        self.assertIn("Data belongs to its providers", text)


class CiWorkflowTests(unittest.TestCase):
    """S-P2-13: CI runs the suite and proves the demo is deterministic."""

    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def test_runs_the_whole_suite_the_way_the_readme_says(self):
        self.assertIn("python3 -m unittest discover -s tests -t .", self.text)

    def test_compares_two_demo_runs(self):
        self.assertIn("md5sum demo_output/report.md", self.text)
        self.assertIn('test "$first" = "$second"', self.text)

    def test_is_a_checkout_python_job(self):
        self.assertIn("actions/checkout@v4", self.text)
        self.assertIn("actions/setup-python@v5", self.text)

    def test_readme_advertises_the_workflow(self):
        text = README.read_text(encoding="utf-8")
        self.assertIn("actions/workflows/ci.yml/badge.svg", text)


if __name__ == "__main__":
    unittest.main()
