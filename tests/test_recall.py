import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "kit" / "lib"))
import recall  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)


def line(kind, content, cwd, ts, sidechain=False, branch="main", entry="cli"):
    return json.dumps({
        "type": kind, "entrypoint": entry, "cwd": cwd, "gitBranch": branch, "isSidechain": sidechain,
        "timestamp": ts.isoformat().replace("+00:00", "Z"),
        "message": {"role": kind, "content": content},
    })


class RecallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self.tmp.name) / "cfg"
        self.repo = Path(self.tmp.name) / "repo"
        self.other = Path(self.tmp.name) / "other"
        for p in (self.repo, self.other):
            p.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(p)], check=True)
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.cfg)
        self.write("s-refund", self.repo, [
            ("user", "Fix the refund rounding bug in checkout"),
            ("user", [{"type": "tool_result", "content": "refund SECRET_TOKEN=abcdef1234567890 from tool output"}]),
            ("assistant", [{"type": "text", "text": "Root cause: refund totals used floats. api_key=sk-live1234567890abcdef"}]),
        ], NOW - dt.timedelta(hours=2))
        self.write("s-old", self.repo, [("user", "Refund webhook design")], NOW - dt.timedelta(days=30))
        self.write("s-other", self.other, [("user", "refund in another project")], NOW - dt.timedelta(hours=1))
        self.write("s-side", self.repo, [("user", "<command-name>/clear</command-name>")], NOW)

    def tearDown(self):
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.tmp.cleanup()

    def write(self, sid, cwd, rows, ts, entry="cli"):
        d = self.cfg / "projects" / str(cwd).replace("/", "-")
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{sid}.jsonl"
        p.write_text("\n".join(line(k, c, str(cwd), ts, entry=entry) for k, c in rows) + "\n")
        t = ts.timestamp()
        os.utime(p, (t, t))

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = recall.main([*argv, "--cwd", str(self.repo), "--json"])
        return code, json.loads(buf.getvalue())

    def test_scoped_to_repo_and_ranked(self):
        _, res = self.run_cli("refund")
        ids = [r["session"] for r in res]
        self.assertEqual(ids[0], "s-refund")
        self.assertIn("s-old", ids)
        self.assertNotIn("s-other", ids)

    def test_all_includes_other_projects(self):
        _, res = self.run_cli("refund", "--all")
        self.assertIn("s-other", [r["session"] for r in res])

    def test_since_filters_old_sessions(self):
        _, res = self.run_cli("refund", "--since", "7d")
        self.assertEqual([r["session"] for r in res], ["s-refund"])

    def test_tool_output_never_searched_or_shown(self):
        _, res = self.run_cli("SECRET_TOKEN")
        self.assertEqual(res, [])
        _, res = self.run_cli("refund")
        dump = json.dumps(res)
        self.assertNotIn("abcdef1234567890", dump)

    def test_secrets_scrubbed_from_snippets(self):
        _, res = self.run_cli("root", "cause")
        dump = json.dumps(res)
        self.assertNotIn("sk-live1234567890abcdef", dump)
        self.assertIn("[redacted]", dump)

    def test_harness_only_sessions_skipped(self):
        _, res = self.run_cli()
        self.assertNotIn("s-side", [r["session"] for r in res])

    def test_session_outline_and_resume(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = recall.main(["--session", "s-refund", "--json"])
        o = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(o["resume"], "claude --resume s-refund")
        self.assertEqual(len(o["prompts"]), 1)

    def test_headless_runs_skipped_unless_asked(self):
        self.write("s-bot", self.repo, [("user", "refund memory curation")], NOW, entry="sdk-cli")
        _, res = self.run_cli("refund")
        self.assertNotIn("s-bot", [r["session"] for r in res])
        _, res = self.run_cli("refund", "--headless")
        self.assertIn("s-bot", [r["session"] for r in res])

    def test_bad_since_is_a_clear_error(self):
        with self.assertRaises(SystemExit):
            recall.parse_since("soon", NOW)


if __name__ == "__main__":
    unittest.main()
