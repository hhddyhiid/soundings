"""The command line: the three commands a judge will actually type."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, ROOT, TEST_WALLET

from soundings import __version__
from soundings.cli import main

STONK = "6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx"


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class DemoTests(unittest.TestCase):
    def test_demo_writes_three_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES)])
            self.assertEqual(code, 0)
            for name in ("report.md", "report.json", "card.svg"):
                self.assertTrue((Path(tmp) / name).exists(), name)
            self.assertIn("Soundings", out)

    def test_demo_prints_the_desk(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES)])
            self.assertIn("Solve", out)
            self.assertIn("target", out)

    def test_demo_with_symbol_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--symbol", "Buffett"])
            self.assertEqual(code, 0)
            self.assertIn("Buffett", out)
            self.assertNotIn("Solve", out)

    def test_demo_unknown_symbol_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--symbol", "NOPE"])
            self.assertEqual(code, 1)
            self.assertIn("unknown token", err)

    def test_demo_measures_an_arbitrary_mint(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--mint", STONK])
            self.assertEqual(code, 0)
            self.assertIn("STONK", out)
            self.assertNotIn("Solve", out)
            self.assertTrue((Path(tmp) / "report.md").exists())

    def test_a_malformed_mint_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--mint", "; DROP TABLE"])
            self.assertEqual(code, 1)
            self.assertIn("not a Solana mint address", err)

    def test_a_malformed_wallet_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--wallet", "notanaddress"])
            self.assertEqual(code, 1)
            self.assertIn("not a Solana address", err)

    def test_offline_wallet_requires_the_synthetic_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--wallet", TEST_WALLET])
            self.assertEqual(code, 1)
            self.assertIn("--synthetic", err)

    def test_synthetic_wallet_replays_the_recorded_balance(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--symbol", "Solve", "--wallet", TEST_WALLET, "--synthetic"])
            self.assertEqual(code, 0)
            report = (Path(tmp) / "report.md").read_text(encoding="utf-8")
            self.assertIn("12,000,000", report)
            self.assertIn("SYNTHETIC", report)


class OfflineMintTests(unittest.TestCase):
    """S-P1-12: an offline mint with no recording is a refusal, not an empty report."""

    STRANGER = "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"

    def test_scan_without_a_recording_exits_two_and_names_the_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run(["scan", "--out", tmp, "--fixtures", str(FIXTURES),
                                  "--mint", self.STRANGER])
            self.assertEqual(code, 2)
            self.assertIn("--live", err)
            self.assertIn(self.STRANGER, err)
            self.assertIn("no recorded data", err)
            # No half-written report that could be mistaken for a measured zero.
            self.assertFalse((Path(tmp) / "report.md").exists())
            self.assertNotIn("No token in this sample could be measured", out)

    def test_demo_without_a_recording_exits_two_as_well(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["demo", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--mint", self.STRANGER])
            self.assertEqual(code, 2)
            self.assertIn("scan --live --mint", err)

    def test_a_desk_mint_still_runs_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["scan", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--mint", STONK])
            self.assertEqual(code, 0)
            self.assertIn("STONK", out)
            self.assertTrue((Path(tmp) / "report.md").exists())

    def test_a_malformed_mint_is_still_a_validation_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["scan", "--out", tmp, "--fixtures", str(FIXTURES),
                                "--mint", "notamint"])
            self.assertEqual(code, 1)
            self.assertIn("not a Solana mint address", err)


class ServeTests(unittest.TestCase):
    def test_serve_without_report_is_a_clear_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run(["serve", "--out", tmp, "--port", "0"])
            self.assertEqual(code, 2)
            self.assertIn("demo", err)


class VerifyTests(unittest.TestCase):
    def test_verify_offline_uses_fixtures(self):
        code, out, _ = run(["verify", "--fixtures", str(FIXTURES)])
        self.assertEqual(code, 0)
        self.assertIn("jupiter", out)
        self.assertIn("solana-rpc", out)


class ParserTests(unittest.TestCase):
    def test_version_flag_exits_zero(self):
        with self.assertRaises(SystemExit) as caught:
            run(["--version"])
        self.assertEqual(caught.exception.code, 0)

    def test_no_command_is_an_error(self):
        with self.assertRaises(SystemExit) as caught:
            run([])
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_command_is_an_error(self):
        with self.assertRaises(SystemExit) as caught:
            run(["fly"])
        self.assertEqual(caught.exception.code, 2)

    def test_scan_offline_matches_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run(["scan", "--out", tmp, "--fixtures", str(FIXTURES)])
            self.assertEqual(code, 0)
            self.assertIn("offline", out)


class VersionTests(unittest.TestCase):
    def test_version_is_a_string(self):
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")


class RunScriptTests(unittest.TestCase):
    """`run.sh` must hand every argument to the CLI (S-P1-7)."""

    def _run(self, *args):
        return subprocess.run(["bash", str(ROOT / "run.sh"), *args],
                              cwd=ROOT, capture_output=True, text=True, timeout=120)

    def test_arguments_reach_the_cli(self):
        result = self._run("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("soundings", result.stdout)

    def test_a_subcommand_with_flags_is_passed_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run("demo", "--out", tmp, "--fixtures", str(FIXTURES),
                               "--symbol", "Buffett")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Buffett", result.stdout)
            self.assertTrue((Path(tmp) / "report.md").exists())


if __name__ == "__main__":
    unittest.main()
