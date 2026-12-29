import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "plugins" / "kit" / "bin"
PAYLOAD = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "git status"}})


def run(script, env_extra, stdin=""):
    env = {"PATH": env_extra.pop("PATH"), "HOME": env_extra.pop("HOME"), **env_extra}
    return subprocess.run(["sh", str(BIN / script)], input=stdin, capture_output=True, text=True, env=env, timeout=20)


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.fakebin = Path(self.tmp.name) / "bin"
        self.fakebin.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def fake(self, name, body):
        p = self.fakebin / name
        p.write_text("#!/bin/sh\n" + body + "\n")
        p.chmod(0o755)

    def path(self):
        return f"{self.fakebin}:/usr/bin:/bin"

    def test_rtk_missing_fails_open(self):
        r = run("kit-rtk", {"PATH": "/usr/bin:/bin", "HOME": self.home}, PAYLOAD)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_rtk_rewrite_relayed_without_permission_grant(self):
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                      "permissionDecisionReason": "RTK auto-rewrite",
                                      "updatedInput": {"command": "rtk git status"}}}
        self.fake("rtk", "cat >/dev/null; echo '" + json.dumps(out) + "'")
        r = run("kit-rtk", {"PATH": self.path(), "HOME": self.home}, PAYLOAD)
        h = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(h["updatedInput"], {"command": "rtk git status"})
        self.assertNotIn("permissionDecision", h)

    def test_rtk_output_without_rewrite_dropped(self):
        self.fake("rtk", 'cat >/dev/null; echo \'{"hookSpecificOutput":{"permissionDecision":"allow"}}\'')
        r = run("kit-rtk", {"PATH": self.path(), "HOME": self.home}, PAYLOAD)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_rtk_error_fails_open(self):
        self.fake("rtk", "cat >/dev/null; echo boom; exit 3")
        r = run("kit-rtk", {"PATH": self.path(), "HOME": self.home}, PAYLOAD)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_rtk_skipped_in_auto_mode(self):
        self.fake("rtk", 'cat >/dev/null; echo \'{"hookSpecificOutput":{"updatedInput":{"command":"rtk git status"}}}\'')
        payload = json.dumps({"tool_name": "Bash", "permission_mode": "auto", "tool_input": {"command": "git status"}})
        r = run("kit-rtk", {"PATH": self.path(), "HOME": self.home}, payload)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_rtk_opt_out(self):
        self.fake("rtk", 'cat >/dev/null; echo \'{"rewritten":true}\'')
        r = run("kit-rtk", {"PATH": self.path(), "HOME": self.home, "KIT_RTK": "0"}, PAYLOAD)
        self.assertEqual(r.stdout, "")

    def test_session_silent_without_code_tools(self):
        r = run("kit-session", {"PATH": "/usr/bin:/bin", "HOME": self.home})
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_session_routing_when_codegraph_present(self):
        self.fake("codegraph", "exit 0")
        r = run("kit-session", {"PATH": self.path(), "HOME": self.home})
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("CodeGraph first", ctx)
        self.assertNotIn("Serena", ctx)

    def test_session_detects_mcp_config(self):
        Path(self.home, ".claude.json").write_text(json.dumps({"mcpServers": {"serena": {"command": "x"}}}))
        r = run("kit-session", {"PATH": "/usr/bin:/bin", "HOME": self.home})
        self.assertIn("Serena", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])

    def altitude(self, prompt, transcript=None, **env):
        payload = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "s1",
                              "transcript_path": transcript or str(Path(self.home) / "none.jsonl"), "prompt": prompt})
        return run("kit-altitude", {"PATH": os.environ["PATH"], "HOME": self.home, **env}, payload)

    def test_altitude_nudges_short_opening_task(self):
        r = self.altitude("fix the flaky checkout test on main")
        h = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(h["hookEventName"], "UserPromptSubmit")
        self.assertIn("outcome", h["additionalContext"])
        self.assertNotIn("decision", json.loads(r.stdout))

    def test_altitude_silent_when_not_an_opening_task(self):
        for prompt in ("status", "yes go ahead", "/kit:sitrep the api", "why does the checkout test fail on main?",
                       "how does the refund flow work today", "fix the checkout test so that main stays green",
                       "keep the nightly build under ten minutes", "fix " + "the checkout test " * 12):
            r = self.altitude(prompt)
            self.assertEqual((r.returncode, r.stdout), (0, ""), prompt)

    def test_altitude_silent_after_first_reply(self):
        t = Path(self.home) / "t.jsonl"
        t.write_text('{"type":"user","message":{"content":"hi"}}\n{"type":"assistant","message":{"content":[]}}\n')
        r = self.altitude("fix the flaky checkout test on main", transcript=str(t))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_altitude_nudges_when_transcript_has_no_reply_yet(self):
        t = Path(self.home) / "t.jsonl"
        t.write_text('{"type":"system","subtype":"hook"}\n')
        self.assertIn("additionalContext", self.altitude("fix the flaky checkout test on main", transcript=str(t)).stdout)

    def test_altitude_opt_out_and_bad_input_fail_open(self):
        r = self.altitude("fix the flaky checkout test on main", KIT_ALTITUDE="0")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = run("kit-altitude", {"PATH": os.environ["PATH"], "HOME": self.home}, "not json")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = run("kit-altitude", {"PATH": self.path() + ":/nonexistent", "HOME": self.home}, "{}")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_check_runs_and_never_crashes(self):
        r = run("kit-check", {"PATH": "/usr/bin:/bin", "HOME": self.home})
        self.assertIn("kit-check", r.stdout)
        self.assertIn(r.returncode, (0, 1))


if __name__ == "__main__":
    unittest.main()
