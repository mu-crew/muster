"""Tests for muster's Rex session listing, switching, creation, preview, and kill."""

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support  # noqa: F401
from test_muster import ANSI, MUSTER, muster


def make_fake_rex(directory: Path, log_path: Path) -> Path:
    script = directory / "fake-rex"
    script.write_text(
        f"""#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open({str(log_path)!r}, "a") as fh:
    fh.write(json.dumps(args) + "\\n")
ambiguous = os.environ.get("FAKE_REX_AMBIGUOUS")
if ambiguous and "session.select" in args and "-C" not in args:
    print("Error: client target default is ambiguous: multiple app clients are connected",
          file=sys.stderr)
    sys.exit(1)
if "client" in args and "ls" in args:
    kind = os.environ.get("FAKE_REX_CLIENT_KIND", "app")
    clients = [
        {{"client_id": "client:cli", "info": {{"kind": "cli"}}}},
        {{"client_id": "client:01ab", "info": {{"kind": kind, "label": "mac"}},
          "principal": {{"pid": 111}}}},
    ]
    # FAKE_REX_AMBIGUOUS adds FAKE_REX_REMOTES other machines' app clients.
    remotes = int(os.environ.get("FAKE_REX_REMOTES", "1")) if ambiguous else 0
    for i in range(remotes):
        clients.append({{
            "client_id": f"client:02{{i}}",
            "info": {{"kind": "app", "label": f"other{{i}}"}},
            "principal": {{"pid": 222 + i}},
        }})
    print(json.dumps({{"clients": clients}}))
elif "ls" in args:
    print(json.dumps({{"sessions": [
        {{"session_id": "session:r1", "label": "dotfiles"}},
        {{"session_id": "session:r2", "label": "murmur"}},
    ]}}))
elif "new" in args and "window" in args:
    print(json.dumps({{"window_id": "window:newtab", "block_ids": ["block:newb"]}}))
elif "new" in args and "window" not in args:
    print(json.dumps({{
        "session_id": "session:created",
        "initial_windows": [{{"window_id": "window:w0", "block_ids": ["block:b0"]}}],
    }}))
elif "inspect" in args:
    print(json.dumps({{
        "session_id": "session:r1",
        "label": "dotfiles",
        "active_window_id": "window:w1",
        "windows": [
            {{"window_id": "window:w1", "label": "editor", "focused_block_id": "block:b1"}}
        ],
    }}))
elif "capture" in args:
    print("captured rex pane output")
""",
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return script


CLIENT_LS = ["--autostart=false", "--timeout", "1s", "client", "ls", "--json"]


class RexIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="muster-rex-"))
        self.log = self.tmp / "rex.log"
        self.fake_rex = make_fake_rex(self.tmp, self.log)
        self.cfg = self.tmp / "config.toml"
        self.cfg.write_text("")
        self.saved = {
            k: os.environ.get(k)
            for k in (
                "MUSTER_REX",
                "MUSTER_CONFIG",
                "TERM_PROGRAM",
                "REX_BLOCK",
                "TMUX",
            )
        }
        os.environ["MUSTER_REX"] = str(self.fake_rex)
        os.environ["MUSTER_CONFIG"] = str(self.cfg)
        # The fake server's app client (pid 111) is this machine's Rex.app.
        self.local_app = mock.patch.object(
            muster, "pid_runs_rex_app", side_effect=lambda pid: pid == 111
        )
        self.local_app.start()

    def tearDown(self):
        self.local_app.stop()
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def rex_calls(self) -> list[list[str]]:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_sessions_view_lists_rex_sessions(self):
        entries = muster.build_entries("sessions", live={})
        rex_rows = [e for e in entries if e.kind == "rex"]
        self.assertEqual([e.name for e in rex_rows], ["dotfiles", "murmur"])
        self.assertEqual([e.session_id for e in rex_rows], ["session:r1", "session:r2"])
        self.assertEqual(rex_rows[0].counts, "rex")
        # Not the current-row marker, which sits one column to the left.
        self.assertEqual(rex_rows[0].icon, "■")
        self.assertNotEqual(rex_rows[0].icon, muster.CURRENT_MARK)
        self.assertIn("dotfiles", ANSI.sub("", rex_rows[0].visible_text()))

    def test_sessions_hidden_without_a_rex_app(self):
        # A headless Rex server (Linux, no app): nothing could show them.
        os.environ["FAKE_REX_CLIENT_KIND"] = "cli"
        try:
            entries = muster.build_entries("sessions", live={})
        finally:
            os.environ.pop("FAKE_REX_CLIENT_KIND", None)
        self.assertEqual([e for e in entries if e.kind == "rex"], [])

    def test_rex_client_must_match_when_named(self):
        os.environ["REX_CLIENT"] = "ipad"
        try:
            self.assertFalse(muster.rex_has_app())
            os.environ["REX_CLIENT"] = "mac"
            self.assertTrue(muster.rex_has_app())
        finally:
            os.environ.pop("REX_CLIENT", None)

    def test_in_rex_detection_from_rex_block(self):
        self.assertTrue(muster.in_rex({"TERM_PROGRAM": "rex", "REX_BLOCK": "block:1"}))
        self.assertTrue(
            muster.in_rex({"TERM_PROGRAM": "rex", "REX_SESSION": "session:1"})
        )
        self.assertFalse(muster.in_rex({"TERM_PROGRAM": "rex"}))
        self.assertFalse(
            muster.in_rex(
                {"TMUX": "/tmp/s,1,0", "TERM_PROGRAM": "rex", "REX_BLOCK": "block:1"}
            )
        )

    def test_murmur_jump_env_backfills_rex_session_from_rex_block(self):
        env = muster.murmur_jump_env({"TERM_PROGRAM": "rex", "REX_BLOCK": "block:1"})
        self.assertEqual(env["REX_SESSION"], "block:1")
        kept = muster.murmur_jump_env(
            {"TERM_PROGRAM": "rex", "REX_BLOCK": "block:1", "REX_SESSION": "session:s"}
        )
        self.assertEqual(kept["REX_SESSION"], "session:s")
        self.assertNotIn(
            "REX_SESSION", muster.murmur_jump_env({"REX_BLOCK": "block:1"})
        )
        self.assertNotIn(
            "REX_SESSION",
            muster.murmur_jump_env(
                {"TMUX": "/tmp/s,1,0", "TERM_PROGRAM": "rex", "REX_BLOCK": "block:1"}
            ),
        )

    def _agent_jump(self, before, after):
        os.environ["TERM_PROGRAM"] = "rex"
        os.environ["REX_BLOCK"] = "block:float"
        os.environ.pop("TMUX", None)
        os.environ["MUSTER_MURMUR"] = "/usr/bin/true"
        selected = []
        payload = muster.EntryPayload(
            session_name="s", kind="agent", jump_target="j1:abc"
        )
        with (
            mock.patch.object(
                muster, "rex_session_windows", side_effect=[before, after]
            ),
            mock.patch.object(
                muster,
                "rex_select_session",
                side_effect=lambda s, w="": selected.append((s, w)) or 0,
            ),
        ):
            rc = muster.connect_agent(payload)
        os.environ.pop("MUSTER_MURMUR", None)
        return rc, selected

    def test_agent_jump_in_rex_selects_the_tab_it_opened(self):
        rc, selected = self._agent_jump(
            ("session:s", ["window:a"]), ("session:s", ["window:a", "window:new"])
        )
        self.assertEqual(rc, 0)
        self.assertEqual(selected, [("session:s", "window:new")])

    def test_agent_jump_in_rex_without_a_new_tab_selects_nothing(self):
        # A Rex agent: murmur focuses and selects it itself; no window is added.
        rc, selected = self._agent_jump(
            ("session:s", ["window:a"]), ("session:s", ["window:a"])
        )
        self.assertEqual(rc, 0)
        self.assertEqual(selected, [])

    def test_select_rex_session(self):
        rc = muster.rex_select_session("session:r1")
        self.assertEqual(rc, 0)
        self.assertEqual(
            self.rex_calls(),
            [
                CLIENT_LS,
                ["--autostart=false", "do", "session.select", "session_id=session:r1"],
            ],
        )

    def test_select_refuses_a_lone_rex_app_that_is_not_on_this_machine(self):
        # The only app client is another machine's: showing there would steer its screen.
        with (
            mock.patch.object(muster, "pid_runs_rex_app", return_value=False),
            mock.patch.object(muster, "report_failure") as report,
        ):
            self.assertEqual(muster.rex_select_session("session:r1"), 1)
        self.assertIn("not connected", report.call_args.args[0])
        self.assertEqual(self.rex_calls(), [CLIENT_LS])

    def test_has_app_needs_a_rex_app_on_this_machine(self):
        with mock.patch.object(muster, "pid_runs_rex_app", return_value=False):
            self.assertFalse(muster.rex_has_app())
        self.assertTrue(muster.rex_has_app())

    def _ambiguous_select(self, local_pids=(111,), remotes=1):
        os.environ["FAKE_REX_AMBIGUOUS"] = "1"
        os.environ["FAKE_REX_REMOTES"] = str(remotes)
        try:
            with (
                mock.patch.object(
                    muster, "pid_runs_rex_app", side_effect=lambda p: p in local_pids
                ),
                mock.patch.object(muster, "raise_rex_app"),
            ):
                return muster.rex_select_session("session:r1")
        finally:
            os.environ.pop("FAKE_REX_AMBIGUOUS", None)
            os.environ.pop("FAKE_REX_REMOTES", None)

    def test_select_finds_the_local_app_among_three_connected(self):
        # Two other machines' Rex.apps over ssh, and this one.
        self.assertEqual(self._ambiguous_select(remotes=2), 0)
        self.assertEqual(
            self.rex_calls()[-1],
            [
                "--autostart=false",
                "-C",
                "client:01ab",
                "do",
                "session.select",
                "session_id=session:r1",
            ],
        )

    def test_select_retries_at_the_local_app_when_several_apps_are_connected(self):
        # Another Mac's Rex.app attached over ssh is a second app client; only
        # the one whose process is a local Rex.app is this machine's, pinned
        # directly with -C without a wasted untargeted attempt.
        self.assertEqual(self._ambiguous_select(), 0)
        select = ["do", "session.select", "session_id=session:r1"]
        self.assertEqual(
            self.rex_calls(),
            [
                CLIENT_LS,
                ["--autostart=false", "-C", "client:01ab", *select],
            ],
        )

    def test_select_reports_several_local_apps_instead_of_guessing(self):
        with mock.patch.object(muster, "report_failure") as report:
            self.assertEqual(self._ambiguous_select(local_pids=(111, 222)), 1)
        self.assertIn("REX_CLIENT", report.call_args.args[0])
        self.assertEqual(self.rex_calls(), [CLIENT_LS])  # no select attempted

    def test_rex_client_env_skips_the_ambiguity_retry(self):
        os.environ["REX_CLIENT"] = "other"
        try:
            self.assertEqual(self._ambiguous_select(), 0)
        finally:
            os.environ.pop("REX_CLIENT", None)
        self.assertEqual(
            self.rex_calls(),
            [
                [
                    "--autostart=false",
                    "-C",
                    "other",
                    "do",
                    "session.select",
                    "session_id=session:r1",
                ]
            ],
        )

    def test_open_tmux_session_from_rex_opens_new_tab(self):
        os.environ["TERM_PROGRAM"] = "rex"
        os.environ["REX_BLOCK"] = "block:here"
        os.environ.pop("TMUX", None)
        rc = muster.rex_open_tmux_tab("work", "=work")
        self.assertEqual(rc, 0)
        self.assertEqual(
            self.rex_calls(),
            [
                [
                    "--autostart=false",
                    "window",
                    "new",
                    "-s",
                    "block:here",
                    "--json",
                    "work",
                    "--",
                    "tmux",
                    "attach-session",
                    "-t",
                    "=work",
                ],
                [
                    "--autostart=false",
                    "--timeout",
                    "1s",
                    "session",
                    "inspect",
                    "block:here",
                    "--json",
                ],
                CLIENT_LS,
                [
                    "--autostart=false",
                    "do",
                    "session.select",
                    "session_id=session:r1",
                    "window_id=window:newtab",
                ],
            ],
        )

    def test_connect_resolved_in_rex_creates_named_rex_session(self):
        os.environ["TERM_PROGRAM"] = "rex"
        os.environ["REX_BLOCK"] = "block:here"
        os.environ.pop("TMUX", None)
        project = self.tmp / "newproj"
        project.mkdir()
        rc = muster.connect_resolved("newproj", str(project), None, "")
        self.assertEqual(rc, 0)
        calls = self.rex_calls()
        self.assertEqual(calls[1], CLIENT_LS)
        self.assertEqual(
            calls[0], ["--autostart=false", "--timeout", "1s", "ls", "--json"]
        )
        self.assertEqual(
            calls[2],
            [
                "--autostart=false",
                "new",
                "newproj",
                "-c",
                os.path.realpath(project),
                "--json",
            ],
        )
        self.assertEqual(
            calls[3],
            CLIENT_LS,
        )
        self.assertEqual(
            calls[4],
            [
                "--autostart=false",
                "do",
                "session.select",
                "session_id=session:created",
                "window_id=window:w0",
            ],
        )

    def test_connect_resolved_in_rex_honors_startup_and_split(self):
        os.environ["TERM_PROGRAM"] = "rex"
        os.environ["REX_BLOCK"] = "block:here"
        os.environ.pop("TMUX", None)
        project = self.tmp / "splitproj"
        project.mkdir()
        rc = muster.connect_resolved("splitproj", str(project), "nvim", "vertical")
        self.assertEqual(rc, 0)
        calls = self.rex_calls()
        self.assertEqual(calls[1], CLIENT_LS)
        self.assertEqual(
            calls[3],
            ["--autostart=false", "send", "-b", "block:b0", "--", "nvim\r"],
        )
        self.assertEqual(
            calls[4],
            [
                "--autostart=false",
                "split",
                "-b",
                "block:b0",
                "--split=right",
                "-c",
                os.path.realpath(project),
            ],
        )
        self.assertEqual(calls[5], CLIENT_LS)
        self.assertEqual(
            calls[6],
            [
                "--autostart=false",
                "do",
                "session.select",
                "session_id=session:created",
                "window_id=window:w0",
            ],
        )

    def test_connect_resolved_in_rex_reuses_existing_rex_session(self):
        os.environ["TERM_PROGRAM"] = "rex"
        os.environ["REX_BLOCK"] = "block:here"
        os.environ.pop("TMUX", None)
        project = self.tmp / "dotfiles"
        project.mkdir()
        rc = muster.connect_resolved("dotfiles", str(project), None, "")
        self.assertEqual(rc, 0)
        calls = self.rex_calls()
        self.assertEqual(calls[1], CLIENT_LS)
        self.assertEqual(calls[2], CLIENT_LS)
        self.assertEqual(
            calls[3],
            ["--autostart=false", "do", "session.select", "session_id=session:r1"],
        )

    def test_kill_rex_session(self):
        rc = muster.kill("rex", "session:r2")
        self.assertEqual(rc, 0)
        self.assertEqual(
            self.rex_calls(), [["--autostart=false", "kill", "session:r2"]]
        )

    def test_preview_rex_session(self):
        out = subprocess.run(
            [str(MUSTER), "preview", "--kind", "rex", "--session-id", "session:r1"],
            env={**os.environ, "MUSTER_REX": str(self.fake_rex)},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("rex session: dotfiles", out.stdout)
        self.assertIn("* editor", out.stdout)
        self.assertIn("captured rex pane output", out.stdout)
