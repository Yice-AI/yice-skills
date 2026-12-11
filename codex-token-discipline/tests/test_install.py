"""Exercise the real installer in disposable homes with local download fixtures."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory(prefix="token-install-test-")
        self.addCleanup(self.sandbox.cleanup)
        self.home = Path(self.sandbox.name) / "home with spaces"
        self.codex = Path(self.sandbox.name) / "custom codex home"
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.codex.mkdir()
        self.config = self.codex / "config.toml"
        self.config.write_text('# existing machine configuration\nfixture = "preserve"\n')
        curl = self.bin / "curl"
        curl.write_text(
            f"#!{sys.executable}\n"
            "import os, pathlib, sys\n"
            "url = sys.argv[-1]\n"
            "prefix = 'https://raw.githubusercontent.com/Yice-AI/yice-skills/main/codex-token-discipline/'\n"
            "if not url.startswith(prefix): sys.exit(91)\n"
            "relative = url[len(prefix):]\n"
            "if relative == os.environ.get('TOKEN_TEST_FAIL_DOWNLOAD'): sys.exit(22)\n"
            "source = pathlib.Path(os.environ['TOKEN_TEST_REPO']) / relative\n"
            "sys.stdout.buffer.write(source.read_bytes())\n"
        )
        curl.chmod(0o755)
        for name in ["rtk", "serena"]:
            stub = self.bin / name
            stub.write_text('#!/bin/sh\n[ "$1" = "--version" ] || exit 92\nprintf "fixture version\\n"\n')
            stub.chmod(0o755)
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "CODEX_HOME": str(self.codex),
            "CODEX_TOKEN_DISCIPLINE_REPO": "Yice-AI/yice-skills",
            "CODEX_TOKEN_DISCIPLINE_REF": "main",
            "CODEX_TOKEN_DISCIPLINE_SKIP_DEPS": "1",
            "CODEX_TOKEN_DISCIPLINE_FORCE_AGENTS": "0",
            "TOKEN_TEST_REPO": str(ROOT),
        }

    def install(self, expected=0):
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/install.sh")],
            env=self.env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertEqual(self.config.read_text(), '# existing machine configuration\nfixture = "preserve"\n')
        return result

    def assert_payload(self):
        self.assertEqual((self.codex / "RTK.md").read_bytes(), (ROOT / "RTK.md").read_bytes())
        for relative in [
            "skills/codex-token-discipline/SKILL.md",
            "skills/codex-token-report/SKILL.md",
            "skills/codex-token-discipline/scripts/codex-token-report",
            "skills/caveman/SKILL.md",
        ]:
            self.assertEqual((self.codex / relative).read_bytes(), (ROOT / relative).read_bytes())
        installed_report = self.bin / "codex-token-report"
        self.assertEqual(installed_report.read_bytes(), (ROOT / "skills/codex-token-discipline/scripts/codex-token-report").read_bytes())
        self.assertTrue(installed_report.stat().st_mode & stat.S_IXUSR)

    def test_fresh_install_with_custom_paths(self):
        self.install()
        self.assert_payload()
        agents = (self.codex / "AGENTS.md").read_text()
        self.assertEqual(agents.count("<!-- codex-token-discipline:start -->"), 1)
        self.assertEqual(agents.count("<!-- codex-token-discipline:end -->"), 1)

    def test_upgrade_and_repeat_preserve_existing_content(self):
        agents = self.codex / "AGENTS.md"
        agents.write_text(
            "# Personal rules\nPreserve this preference.\n"
            "<!-- codex-token-discipline:start -->\nobsolete managed content\n"
            "<!-- codex-token-discipline:end -->\n# Other rules\nPreserve this too.\n"
        )
        previous_rtk = "# My previous RTK rules\nPreserve a recovery copy.\n"
        (self.codex / "RTK.md").write_text(previous_rtk)
        self.install()
        self.assert_payload()
        first = agents.read_text()
        self.assertIn("# Personal rules\nPreserve this preference.", first)
        self.assertIn("# Other rules\nPreserve this too.", first)
        self.assertNotIn("obsolete managed content", first)
        self.assertIn(previous_rtk, [p.read_text() for p in (self.codex / "backups_state").iterdir()])
        self.install()
        self.assert_payload()
        second = agents.read_text()
        self.assertEqual(second.count("<!-- codex-token-discipline:start -->"), 1)
        self.assertEqual(second.count("Preserve this preference."), 1)
        self.assertEqual(second.count("Preserve this too."), 1)

    def test_unmanaged_personal_rules_remain_unchanged(self):
        original = "# My own token policy\nUse Serena and RTK according to my task.\n"
        (self.codex / "AGENTS.md").write_text(original)
        self.install()
        self.assert_payload()
        self.assertEqual((self.codex / "AGENTS.md").read_text(), original)

    def test_failed_rtk_download_preserves_old_rules(self):
        original = "# Existing RTK rules\nDo not lose this file.\n"
        (self.codex / "RTK.md").write_text(original)
        self.env["TOKEN_TEST_FAIL_DOWNLOAD"] = "RTK.md"
        self.install(expected=1)
        self.assertEqual((self.codex / "RTK.md").read_text(), original)


if __name__ == "__main__":
    unittest.main()
