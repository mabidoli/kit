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
import repeats  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)


def line(kind, content, cwd, ts, entry="cli"):
    return json.dumps({
        "type": kind, "entrypoint": entry, "cwd": cwd, "gitBranch": "main", "isSidechain": False,
        "timestamp": ts.isoformat().replace("+00:00", "Z"),
        "message": {"role": kind, "content": content},
    })


class RepeatsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self.tmp.name) / "cfg"
        self.repo = Path(self.tmp.name) / "repo"
        self.other = Path(self.tmp.name) / "other"
        for p in (self.repo, self.other):
            p.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(p)], check=True)
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.cfg)
        self.write("a1", self.repo, ["Fix the flaky checkout test on main", "yes go ahead"], 9)
        self.write("a2", self.repo, ["the checkout test is flaky again, fix it on main", "/kit:sitrep"], 5)
        self.write("a3", self.repo, ["fix flaky checkout test on main please, token=sk-live1234567890abcdef",
                                     "fix flaky checkout test on main"], 1)
        for sid in ("i1", "i2", "i3"):
            self.write(sid, self.repo, ["[Request interrupted by user]", "Stop hook feedback: record the lesson learned today",
                                        "Another Claude session sent a message: <agent-message from=\"x\"> report ready",
                                        "review this pasted deployment log " + "line of pasted output " * 40], 4)
        self.write("b1", self.repo, ["Design the refund webhook retry policy"], 3)
        self.write("c1", self.other, ["fix the flaky checkout test on main"], 2)
        self.write("old", self.repo, ["fix the flaky checkout test on main"], 90)
        self.write("bot", self.repo, ["fix the flaky checkout test on main"], 2, entry="sdk-cli")

    def tearDown(self):
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.tmp.cleanup()

    def write(self, sid, cwd, prompts, days_ago, entry="cli"):
        ts = NOW - dt.timedelta(days=days_ago)
        d = self.cfg / "projects" / str(cwd).replace("/", "-")
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{sid}.jsonl"
        p.write_text("\n".join(line("user", t, str(cwd), ts, entry=entry) for t in prompts) + "\n")
        os.utime(p, (ts.timestamp(), ts.timestamp()))

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = repeats.main([*argv, "--cwd", str(self.repo), "--json"])
        return code, json.loads(buf.getvalue())

    def test_groups_a_request_made_in_three_sessions(self):
        code, res = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(len(res), 1)
        self.assertEqual(sorted(res[0]["session_ids"]), ["a1", "a2", "a3"])
        self.assertEqual(res[0]["sessions"], 3)

    def test_same_session_counts_once_and_steering_is_ignored(self):
        _, res = self.run_cli("--min", "1")
        blob = json.dumps(res)
        self.assertNotIn("go ahead", blob)
        self.assertNotIn("sitrep", blob)
        self.assertEqual(max(r["sessions"] for r in res), 3)

    def test_examples_are_scrubbed(self):
        _, res = self.run_cli()
        self.assertNotIn("sk-live", json.dumps(res))

    def test_all_and_since_and_headless_widen_the_scan(self):
        _, res = self.run_cli("--all")
        self.assertEqual(res[0]["sessions"], 4)
        _, res = self.run_cli("--since", "120d")
        self.assertEqual(res[0]["sessions"], 4)
        _, res = self.run_cli("--headless")
        self.assertEqual(res[0]["sessions"], 4)

    def test_nothing_recurring_says_so(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            repeats.main(["--cwd", str(self.other)])
        self.assertIn("No request recurs", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
