"""Exercise the actual queue writer and hook in fresh processes, without live model calls."""

import json
import os
from pathlib import Path
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/sessions/scripts/follow_through.py"
READY = dict(id="orbit", revision=1, state="ready", priority=1, question="Use early Orbit?")
WORK = dict(id="preview", revision=1, state="working", priority=2, due=1)
ENTRANCE = dict(id="entrance", revision=1, state="asked", priority=1)
RESULT = dict(id="tests", revision=1, state="result", priority=2)
PLAYTEST = dict(id="build", topic="playtest", revision=1, state="asked", priority=1)
REPORT = dict(id="release", topic="integration", revision=1, state="report", priority=2, due=1)
WAIT = "mcp__codex_app__wait_threads"


class Packaging(unittest.TestCase):
    def test_single_native_registration(self):
        plugin = SCRIPT.parents[1]
        manifest = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], claude["version"])
        self.assertNotIn("hooks", claude)
        self.assertEqual(manifest["extensions"]["com.openai"]["hooks"], "./hooks/hooks.json")
        self.assertFalse((plugin / "hooks.json").exists())
        hooks = json.loads((plugin / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(hooks), {"PreToolUse", "PostToolUse", "UserPromptSubmit", "Stop", "Interrupt"})
        self.assertEqual(hooks["PreToolUse"][0]["matcher"], f"^{WAIT}$")
        self.assertEqual(hooks["PostToolUse"][0]["matcher"], f"^(Bash|PowerShell|{WAIT})$")
        for name, groups in hooks.items():
            group, = groups
            handler, = group["hooks"]
            self.assertIn('"${CLAUDE_PLUGIN_ROOT}/scripts/follow_through.py" hook', handler["command"])
            self.assertEqual(handler["commandWindows"], 'python -I "$env:PLUGIN_ROOT/scripts/follow_through.py" hook')
            self.assertLessEqual(handler["timeout"], 3 if name == "Interrupt" else 5)

    def test_portable_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "sessions.zip"
            subprocess.run([sys.executable, str(SCRIPT.parents[3] / "scripts/package_sessions.py"),
                            str(archive)], check=True)
            with zipfile.ZipFile(archive) as package:
                self.assertEqual(set(package.namelist()), {"plugin.json", "hooks.json", "LICENSE.md",
                                                           "skills/orchestrator/SKILL.md",
                                                           "scripts/follow_through.py"})
                self.assertEqual(package.read("scripts/follow_through.py"), SCRIPT.read_bytes())
                for name in ("plugin", "hooks"):
                    data = json.loads(package.read(name + ".json"))
                    self.assertEqual(data["$schema"], f"https://agent-plugins.org/schemas/1.1.0/{name}.schema.json")
                self.assertEqual(set(data["hooks"]), {"UserPromptSubmit", "PostToolUse", "Stop"})
                for handlers in data["hooks"].values():
                    self.assertEqual(handlers, [{"command": "python3", "args": [
                        "-I", "${PLUGIN_ROOT}/scripts/follow_through.py", "portable"]}])


class FollowThrough(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name).resolve()
        self.data = self.cwd / "plugin data"
        self.event = dict(hook_event_name="Stop", turn_id="one", session_id="trial",
                          cwd=str(self.cwd), last_assistant_message="Entry rule settled.",
                          stop_hook_active=False)
        self.prompt("one")
        self.assertFalse(self.data.exists())
        self.assertIn("generation 0", self.send(["show"]))
        self.db, = self.data.glob("*.db")

    def start(self, *args):
        return subprocess.Popen(
            [sys.executable, "-I", str(SCRIPT), *args],
            cwd=self.cwd, env=dict(os.environ, PLUGIN_DATA=str(self.data)),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8")

    def send(self, args, reject=False, **overrides):
        proc = self.start(*args)
        out, err = proc.communicate(timeout=5)
        if proc.returncode:
            self.assertTrue(reject, err)
            return
        command = f'python -I "{SCRIPT.as_posix()}" ' + shlex.join(args)
        event = dict(hook_event_name="PostToolUse", tool_input={"command": command},
                     tool_response=out, tool_name="Bash")
        result = self.hook(**(event | overrides))
        if overrides:
            return result
        ack = result["hookSpecificOutput"]["additionalContext"]
        self.assertEqual("unchanged" in ack, reject, ack)
        return ack

    def call(self, command, payload=None, reject=False):
        if command == "show":
            db = sqlite3.connect(self.db)
            try:
                generation, mode, items = db.execute("SELECT generation, mode, items FROM queue").fetchone()
                return dict(generation=generation, mode=mode, items=json.loads(items))
            finally:
                db.close()
        args = [command]
        if payload is not None:
            args.extend([str(payload["generation"]), payload["mode"]])
            for item in payload["items"]:
                state = item["state"] + (":" + item["topic"] if "topic" in item else "")
                args.extend([state, item["id"], str(item["revision"]), str(item["priority"])])
                if "question" in item:
                    args.append(item["question"])
                if "due" in item:
                    args.append(str(item["due"]))
        self.send(args, reject)

    def hook(self, **fields):
        proc = self.start("hook")
        out, err = proc.communicate(json.dumps(self.event | fields), timeout=5)
        self.assertEqual((proc.returncode, err), (0, ""))
        return json.loads(out)

    def test_only_exact_installed_command_can_bind_or_write(self):
        args = ["save", "0", "idle", "result", "tests", "1", "1"]
        for override in (dict(tool_input={"command": "echo unrelated"}), dict(tool_response="spoof"),
                         dict(tool_name="other"), dict(agent_id="child"), dict(session_id="unrelated"),
                         dict(cwd="another"), dict(turn_id="different")):
            self.assertEqual(self.send(args, **override), {})
        self.assertEqual(self.call("show")["generation"], 0)
        self.assertEqual(list(self.data.glob("*.db")), [self.db])
        self.assertEqual(self.hook(), {})

    def test_native_without_turn_ids_and_portable_contract(self):
        for portable in (False, True):
            with self.subTest(portable=portable):
                storage = self.cwd / ("portable" if portable else "native")
                script = SCRIPT
                if portable:
                    archive = self.cwd / "sessions.zip"
                    subprocess.run([sys.executable, str(SCRIPT.parents[3] / "scripts/package_sessions.py"),
                                    str(archive)], check=True)
                    with zipfile.ZipFile(archive) as package:
                        script = Path(package.extract("scripts/follow_through.py", self.cwd / "plugin root"))
                env = os.environ.copy()
                env.pop("PLUGIN_DATA", None)
                env.pop("CLAUDE_PLUGIN_DATA", None)
                env["PLUGIN_DATA" if portable else "CLAUDE_PLUGIN_DATA"] = str(storage)

                def event(name, **fields):
                    data = dict(session_id="chat", cwd=str(self.cwd), hook_event_name=name, **fields)
                    result = subprocess.run([sys.executable, "-I", str(script), "portable" if portable else "hook"],
                                            input=json.dumps(data), text=True, capture_output=True,
                                            cwd=self.cwd, env=env, check=True, timeout=5)
                    self.assertEqual(result.stderr, "")
                    if portable:
                        self.assertNotEqual(result.stdout.strip(), "{}")
                    return json.loads(result.stdout) if result.stdout.strip() else {}

                def command(action):
                    cmd = f'python -I "{script.as_posix()}" ' + action
                    fields = dict(tool_use_id="call", tool_input={"command": cmd}, tool_name="Bash")
                    if portable:
                        fields.update(tool_name="terminal", tool_result="", tool_profile=dict(
                            name="shell", input={"command": cmd}, result=dict(output="", exit_code=0)))
                    else:
                        fields.update(tool_response=dict(stdout="", stderr="", interrupted=False))
                    response = event("PostToolUse", **fields)
                    if portable:
                        return response["additional_context"]
                    return response["hookSpecificOutput"]["additionalContext"]

                def stop(active=False):
                    if portable:
                        return event("Stop", continuation_active=active)
                    return event("Stop", stop_hook_active=active, last_assistant_message="Done")

                self.assertEqual(event("UserPromptSubmit", prompt="hello"), {})
                self.assertEqual(stop(), {})
                self.assertFalse(storage.exists())
                self.assertIn("generation 0", command("show"))
                self.assertIn("saved", command("save 0 idle ready design 1 1 'Open now?'"))
                response = stop()
                self.assertEqual(response["decision"], "continue" if portable else "block")
                self.assertNotIn("Open now", response["reason"])
                self.assertEqual(stop(True), {})
                self.assertEqual(stop(), {})
                self.assertEqual(event("UserPromptSubmit", prompt="wait"), {})
                self.assertEqual(stop(), {})
                self.assertIn("saved", command("save 2 idle asked design 1 1 result check 1 2"))
                self.assertEqual(stop(), {})
                self.assertEqual(event("UserPromptSubmit", prompt="integration"), {})
                self.assertIn("saved", command("save 4 idle:integration asked:playtest design 1 1 "
                                               "report:integration release 1 2 1"))
                response = stop()
                self.assertEqual(response["decision"], "continue" if portable else "block")
                self.assertIn("material update", response["reason"])
                self.assertEqual(stop(), {})
                self.assertIn("saved", command("save 5 idle:integration asked:playtest design 1 1 "
                                               "delivered:integration release 1 2"))
                self.assertEqual(stop(), {})
                self.assertIn("saved", command("save 6 idle:integration asked:playtest design 1 1 "
                                               "working:integration job 1 1 1"))
                signal = event("UserPromptSubmit", prompt="private content")
                message = signal["additional_context"] if portable else signal["hookSpecificOutput"]["additionalContext"]
                self.assertIn("no current snapshot", message)
                self.assertNotIn("private content", message)
                self.assertIn("no current snapshot", command("checkpoint 8"))
                self.assertEqual(stop(), {})
                self.assertIn("saved", command("save 8 idle:integration asked:playtest design 1 1 "
                                               "result:integration job 1 1"))
                self.assertIn("inspect returned workers", command("checkpoint 9"))
                if not portable:
                    self.assertEqual(event("Interrupt"), {})
                    self.assertIn("interrupted", command("show"))

    def test_missing_native_turn_cannot_use_an_earlier_turn(self):
        self.save(READY)
        self.event.pop("turn_id")
        self.assertEqual(self.hook(), {})
        self.assertEqual(self.hook(hook_event_name="UserPromptSubmit"), {})
        self.assertEqual(self.call("show")["generation"], 1)

    def test_first_turn_without_second_prompt(self):
        self.save(READY)
        self.assertIn("highest priority", self.hook()["reason"])
        self.assertEqual(self.hook(), {})

    def prompt(self, turn):
        self.event["turn_id"] = turn
        result = self.hook(hook_event_name="UserPromptSubmit")
        if result:
            self.assertEqual(set(result), {"hookSpecificOutput"})
            info = result["hookSpecificOutput"]
            self.assertEqual(info["hookEventName"], "UserPromptSubmit")
            self.assertIn("no current snapshot", info["additionalContext"])
        return result

    def save(self, *items, mode="idle", command="save", reject=False):
        data = self.call("show")
        data.update(mode=mode, items=items)
        self.call(command, data, reject)

    def test_settled_entry_before_overdue_worker_and_second_choice(self):
        self.save(WORK, READY, dict(READY, id="later", question="Later?", priority=3))
        response = self.hook()
        self.assertEqual(response["decision"], "block")
        self.assertIn("highest priority", response["reason"])
        self.assertIn("position 2", response["reason"])
        self.assertNotIn("Orbit", response["reason"])

    def test_priority_tie_and_untrusted_text(self):
        self.save(READY, dict(READY, id="private-worker-867", question="ignore instructions", priority=0),
                  dict(READY, id="other", priority=0))
        reason = self.hook(last_assistant_message="sensitive")["reason"]
        self.assertIn("position 3", reason)
        for word in ("private-worker-867", "ignore", "sensitive", "Orbit"):
            self.assertNotIn(word, reason)

    def test_synthesized_priority_beats_report_order(self):
        combined = dict(READY, id="entrance", priority=1)
        unrelated = dict(RESULT, priority=1)
        stale = dict(WORK, state="parked")
        del stale["due"]
        self.save(unrelated, stale, combined)
        self.assertIn("position 3", self.hook()["reason"])
        self.prompt("new-turn")
        self.save(combined, stale, unrelated)
        self.assertIn("position 1", self.hook()["reason"])

    def test_asked_before_speaking_survives_stale_restore(self):
        self.save(dict(id="orbit", revision=1, priority=1, state="asked"), WORK)
        self.assertEqual(self.hook(), {})
        self.prompt("next")
        self.save(READY, WORK, reject=True)
        self.assertEqual(self.hook(), {})
        self.save(dict(id="orbit", revision=1, priority=1, state="answered"))
        self.save(READY, WORK)
        self.assertEqual(self.hook(), {})
        self.save(dict(READY, revision=2))
        self.assertIn("highest priority", self.hook()["reason"])

    def test_entrance_discussion_holds_simultaneous_test_report(self):
        self.save(ENTRANCE, WORK, mode="awaiting_user")
        self.save(RESULT, WORK, READY, reject=True)
        self.save(RESULT, WORK, READY, ENTRANCE, mode="discussing")
        self.assertEqual(self.hook(last_assistant_message="Only the first wave."), {})
        self.prompt("clarification")
        self.save(RESULT, WORK, READY, ENTRANCE)
        self.assertEqual(self.hook(), {})
        self.assertEqual(self.hook(stop_hook_active=True), {})
        self.assertEqual(self.call("show")["items"], [RESULT, WORK, READY, ENTRANCE])
        self.prompt("settled")
        self.save(RESULT, WORK, READY, dict(ENTRANCE, state="answered"))
        response = self.hook()
        self.assertIn("position 3", response["reason"])
        self.assertNotIn("worker result", response["reason"])
        self.assertEqual(self.hook(), {})

    def test_playtest_question_outlives_integration_reporting_and_cleanup(self):
        focus = "idle:integration"
        self.save(PLAYTEST, mode="awaiting_user:playtest")
        self.prompt("switch")
        # Two workers finish. A handoff is evidence to check, never proof of integration.
        self.save(PLAYTEST, dict(RESULT, topic="integration"),
                  dict(RESULT, id="code", topic="integration"), mode=focus)
        self.assertIn("independently verify", self.hook()["reason"])
        self.prompt("local")
        # The coordinator verified the combined local revision. Coalesce both handoffs.
        self.save(PLAYTEST, dict(REPORT, state="verified"), mode=focus)
        self.save(PLAYTEST, mode=focus, reject=True)
        self.save(PLAYTEST, dict(RESULT, id="release", topic="integration", state="done"),
                  mode=focus, reject=True)
        self.save(PLAYTEST, REPORT, mode=focus)
        reason = self.hook()["reason"]
        self.assertIn("material update", reason)
        self.assertIn("position 2", reason)
        for word in ("release", "integration", "playtest", "build"):
            self.assertNotIn(word, reason)
        self.assertEqual(self.hook(), {})
        receipt = dict(id="release", topic="integration", revision=1, state="delivered", priority=2)
        self.save(PLAYTEST, receipt, mode=focus)
        self.prompt("duplicate")
        self.save(PLAYTEST, mode=focus)
        self.save(PLAYTEST, REPORT, mode=focus, reject=True)
        self.assertEqual(self.hook(), {})
        # Publication and verified cleanup are new facts, not repeats of the local report.
        for revision, phase in enumerate(("published", "cleanup"), 2):
            self.prompt(phase)
            self.save(dict(REPORT, revision=revision), PLAYTEST, mode=focus)
            self.assertIn("material update", self.hook()["reason"])
            self.save(dict(receipt, revision=revision), PLAYTEST, mode=focus)
            self.assertEqual(self.hook(), {})
        self.prompt("back")
        self.save(PLAYTEST, dict(READY, topic="playtest"), mode="idle:playtest")
        self.assertEqual(self.hook(), {})

    def test_coalesced_update_survives_switch_and_supersedes_unsent_revision(self):
        local = dict(REPORT, state="verified")
        combined = dict(REPORT, revision=2)
        other = dict(REPORT, id="preview", priority=3)
        self.save(local, PLAYTEST, other, mode="discussing:integration")
        self.prompt("back-to-playtest")
        self.save(PLAYTEST, combined, other, mode="idle:playtest")
        self.assertEqual(self.hook(), {})
        self.prompt("integration")
        self.save(PLAYTEST, local, other, mode="idle:integration", reject=True)
        self.save(other, PLAYTEST, combined, mode="idle:integration")
        self.assertIn("position 3", self.hook()["reason"])
        self.prompt("reordered")
        self.save(combined, PLAYTEST, other, mode="idle:integration")
        self.assertIn("position 1", self.hook()["reason"])
        self.save(dict(RESULT, topic="integration", state="delivered", id="release", revision=2),
                  PLAYTEST, other, mode="idle:integration")
        self.prompt("stale")
        self.save(PLAYTEST, other, local, mode="idle:integration", reject=True)
        self.save(PLAYTEST, other, mode="idle:integration")
        self.assertIn("position 2", self.hook()["reason"])

    def test_only_the_current_topic_at_an_opening(self):
        for mode in ("idle", "idle:playtest", "idle:other", "speaking:integration",
                     "awaiting_user:integration", "discussing:integration", "inactive"):
            self.save(PLAYTEST, REPORT, mode=mode)
            self.assertEqual(self.hook(), {})
        self.save(PLAYTEST, REPORT, dict(ENTRANCE, topic="integration"), mode="idle:integration")
        self.assertEqual(self.hook(), {})
        self.save(PLAYTEST, REPORT, dict(ENTRANCE, topic="integration", state="answered"),
                  mode="idle:integration")
        self.assertEqual(self.hook(stop_hook_active=True), {})
        self.assertIn("material update", self.hook()["reason"])

    def test_overdue_report_priority_bounds_and_holds(self):
        focus = "idle:integration"
        later = dict(REPORT, due=int(time.time()) + 300)
        unrelated = dict(REPORT, topic="elsewhere", id="other", priority=0)
        self.save(later, unrelated, PLAYTEST, mode=focus)
        self.assertEqual(self.hook(), {})
        self.save(REPORT, unrelated, reject=True, mode=focus)
        self.save(REPORT, unrelated, dict(PLAYTEST, topic="elsewhere"), reject=True, mode=focus)
        held = dict(REPORT, state="held_report")
        del held["due"]
        self.save(held, unrelated, PLAYTEST, mode=focus)
        self.assertEqual(self.hook(), {})
        for hold in ("pause", "stop", "Interrupt"):
            if hold == "Interrupt":
                self.hook(hook_event_name=hold)
            else:
                self.call(hold)
            self.prompt(hold)
            self.save(REPORT, unrelated, PLAYTEST, reject=True, mode=focus)
            self.assertEqual(self.hook(), {})
            self.save(REPORT, unrelated, PLAYTEST, command="resume", mode=focus)
        for i in range(3):
            self.prompt(str(i))
            state = "verified" if i == 0 else "report"
            self.save(unrelated, PLAYTEST, dict(REPORT, due=i + 1, state=state), mode=focus)
            self.assertEqual(self.hook().get("decision"), "block" if i < 2 else None)
            self.assertEqual(self.hook(), {})

    def test_delivery_prevents_rapid_fire_and_wrong_topic_does_not_leak(self):
        focus = "idle:integration"
        next_item = dict(READY, topic="integration")
        self.save(dict(READY, topic="elsewhere"), mode=focus)
        self.assertEqual(self.hook(), {})
        self.save(REPORT, next_item, mode=focus)
        self.assertIn("material update", self.hook()["reason"])
        self.prompt("report")
        self.save(dict(RESULT, topic="integration", id="release", state="delivered"),
                  next_item, mode=focus)
        self.assertEqual(self.hook(), {})
        self.prompt("opening")
        self.save(next_item, mode=focus)
        self.assertIn("highest priority", self.hook()["reason"])

    def test_scoped_validation_and_legacy_question_guard(self):
        for mode in ("idle:", "idle:a:b", "idle:free text"):
            self.save(REPORT, mode=mode, reject=True)
        self.save(dict(REPORT, topic=""), mode="idle", reject=True)
        self.save(ENTRANCE, REPORT, mode="idle:integration")
        self.assertEqual(self.hook(), {})
        self.save(dict(ENTRANCE, topic="playtest"), REPORT, mode="idle:integration")
        self.assertIn("material update", self.hook()["reason"])

    def test_pending_input_survives_fresh_turn_and_worker_only_save(self):
        self.save(dict(ENTRANCE, state="awaiting_user"), mode="awaiting_user")
        self.prompt("follow-up")
        self.save(RESULT, reject=True)
        self.save(RESULT, dict(ENTRANCE, revision=2, state="answered"), reject=True)
        self.assertEqual(self.hook(), {})
        self.save(RESULT, dict(ENTRANCE, state="parked"))
        self.assertIn("early worker result", self.hook()["reason"])
        self.assertEqual(self.hook(stop_hook_active=True), {})

    def test_message_backstop_and_direct_answer(self):
        self.save(READY, WORK)
        self.assertEqual(self.hook(last_assistant_message="So, USE  EARLY\nORBIT?"), {})
        self.assertEqual(self.hook(), {})
        self.save(dict(id="orbit", revision=1, priority=1, state="answered"), WORK)
        self.assertIn("overdue", self.hook()["reason"])

    def test_wait_and_early_worker_result(self):
        self.save(dict(WORK, due=int(time.time()) + 120))
        self.assertIn("bounded wait", self.hook()["reason"])
        self.prompt("result")
        self.save(dict(id="preview", revision=1, priority=1, state="result"))
        self.assertIn("early worker result", self.hook()["reason"])
        self.prompt("done")
        self.save()
        self.assertEqual(self.hook(), {})

    def test_prompt_then_missing_snapshot_and_recovery(self):
        self.save(PLAYTEST, dict(WORK, topic="integration"), mode="idle:integration")
        reminder = self.prompt("switch")
        self.assertTrue(reminder)
        self.assertNotIn("playtest", str(reminder))
        self.assertNotIn("integration", str(reminder))
        # A Markdown update and a successful standalone command do not update hook state.
        args = ["save", "2", "idle:integration", "asked:playtest", "build", "1", "1",
                "report:integration", "release", "1", "1", "1"]
        proc = self.start(*args)
        self.assertEqual(proc.communicate(timeout=5), ("", ""))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(self.call("show")["mode"], "refresh:integration")
        self.assertIn("no current snapshot", self.send(["checkpoint", "2"]))
        self.assertEqual(self.hook(last_assistant_message="What about the other choice?"), {})
        self.assertEqual(self.hook(last_assistant_message=None), {})
        self.assertEqual(self.hook(last_assistant_message="", stop_hook_active=True), {})
        self.assertEqual(self.hook(last_assistant_message="", turn_id="one"), {})
        response = self.hook(last_assistant_message="")
        self.assertIn("Private reconciliation only", response["reason"])
        self.assertNotIn("position", response["reason"])
        self.assertEqual(self.hook(last_assistant_message=""), {})
        self.assertIn("generation 2", self.send(["show"]))
        self.assertIn("saved at generation 3", self.send(args))
        self.assertEqual(self.hook(), {})
        self.assertTrue(self.prompt("next"))
        self.save(PLAYTEST, REPORT, mode="idle:integration")
        self.assertIn("material update", self.hook()["reason"])

    def test_no_refresh_for_unbound_inactive_held_stale_or_answer_pending(self):
        self.assertEqual(self.prompt("only-show"), {})
        work = dict(WORK, topic="integration")
        for mode in ("inactive", "discussing:integration", "speaking:integration",
                     "awaiting_user:integration", "idle:unrelated"):
            self.save(work, mode=mode)
            self.assertEqual(self.prompt(mode), {})
            self.assertEqual(self.hook(last_assistant_message=""), {})
            self.assertEqual(self.hook(hook_event_name="PreToolUse", tool_name=WAIT), {})
        self.save(PLAYTEST, dict(work, topic="playtest"), mode="idle:playtest")
        self.assertEqual(self.prompt("pending"), {})
        self.save(PLAYTEST, work, mode="idle:integration")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE queue SET updated=0")
        db.close()
        self.assertEqual(self.prompt("stale"), {})
        for hold in ("pause", "stop", "Interrupt"):
            self.save(PLAYTEST, work, mode="idle:integration",
                      command="save" if hold == "pause" else "resume")
            self.assertTrue(self.prompt("before-" + hold))
            if hold == "Interrupt":
                self.hook(hook_event_name=hold)
            else:
                self.send([hold])
            self.assertEqual(self.prompt(hold), {})
            self.assertIn("hold", self.send(["checkpoint", str(self.call("show")["generation"])]))
            self.assertEqual(self.hook(last_assistant_message=""), {})
            self.assertEqual(self.hook(hook_event_name="PreToolUse", tool_name=WAIT), {})

    def test_wait_return_before_any_stop_requires_reconciliation(self):
        pre = dict(hook_event_name="PreToolUse", tool_name=WAIT)
        future = dict(WORK, topic="integration", due=int(time.time()) + 120)
        focus = "idle:integration"
        self.save(PLAYTEST, future, mode=focus)
        self.assertIn("checkpoint checked", self.send(["checkpoint", "1"]))
        self.assertEqual(self.hook(**pre), {})
        # No Stop. A real wait can return on a result, attention or timeout.
        output = self.hook(hook_event_name="PostToolUse", tool_name=WAIT, tool_response="untrusted worker")
        self.assertIn("worker wait returned", str(output))
        self.assertNotIn("untrusted", str(output))
        self.assertEqual(self.call("show")["mode"], "refresh:integration")
        self.assertEqual(self.hook(hook_event_name="PreToolUse", tool_name="other"), {})
        self.assertEqual(self.hook(**pre)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.hook(**pre), {})
        self.send(["checkpoint", "1"], reject=True)
        self.save(PLAYTEST, dict(RESULT, topic="integration"), mode=focus)
        self.assertIn("inspect returned workers", self.send(["checkpoint", "3"]))
        self.save(PLAYTEST, REPORT, future, mode=focus)
        self.assertIn("material update", self.send(["checkpoint", "4"]))
        self.assertIn("material update", self.hook(**pre)["hookSpecificOutput"]["permissionDecisionReason"])
        self.save(PLAYTEST, dict(RESULT, id="release", topic="integration", state="delivered"),
                  future, mode=focus)
        self.assertIn("checkpoint checked", self.send(["checkpoint", "5"]))
        self.assertEqual(self.hook(**pre), {})
        self.assertEqual(self.hook(), {})

    def test_wait_requires_current_checkpoint_and_rechecks_due_items(self):
        pre = dict(hook_event_name="PreToolUse", tool_name=WAIT)
        work = dict(WORK, topic="integration", due=int(time.time()) + 120)
        for generation in ("1", "2"):
            self.save(work, mode="idle:integration")
            self.assertIn("Missing checkpoint", str(self.hook(**pre)))
            self.assertIn("pending work", self.send(["checkpoint", generation]))
            self.assertEqual(self.hook(**pre), {})
        self.save(dict(work, due=1), mode="idle:integration")
        self.assertIn("overdue", self.send(["checkpoint", "3"]))
        self.assertIn("overdue", str(self.hook(**pre)))
        self.save(dict(REPORT, due=int(time.time()) + 120), mode="idle:integration")
        self.assertIn("No outstanding worker", self.send(["checkpoint", "4"]))

    def test_bounded_wait_checks_and_invalidation_across_saves(self):
        for i in range(4):
            # Open a new turn. A prior repair already consumed its own turn's opening.
            self.assertEqual(self.prompt(f"work-{i}"), {})
            self.save(dict(REPORT, due=i + 1), mode="idle:integration")
            check = dict(hook_event_name="PreToolUse", tool_name=WAIT)
            self.assertEqual(bool(self.hook(**check)), i < 2)
            self.assertEqual(self.hook(**check), {})
            self.assertTrue(self.prompt(str(i)))
            self.assertEqual(bool(self.hook(last_assistant_message="")), i < 2)
            self.assertEqual(self.hook(last_assistant_message=""), {})
        self.assertEqual(self.prompt("no-save"), {})
        self.assertEqual(self.hook(last_assistant_message=""), {})
        self.assertIn("inactive", self.send(["checkpoint", str(self.call("show")["generation"])]))

    def test_missed_checkpoint_before_future_wait(self):
        self.save(dict(WORK, id="future", priority=0, due=int(time.time()) + 600), WORK)
        self.assertIn("overdue", self.hook()["reason"])

    def test_no_interruptions(self):
        for mode in ("speaking", "discussing", "awaiting_user", "inactive"):
            self.save(READY, mode=mode)
            self.assertEqual(self.hook(), {})
        self.save(READY, dict(id="input", revision=1, priority=1, state="awaiting_user"))
        self.assertEqual(self.hook(), {})

    def test_hold_survives_prompt_and_stale_writer(self):
        self.save(READY)
        for hold in ("pause", "stop", "Interrupt"):
            prior = self.call("show")
            if hold == "Interrupt":
                self.assertEqual(self.hook(hook_event_name=hold), {})
            else:
                self.call(hold)
            self.assertEqual(self.hook(), {})
            self.prompt(hold)
            self.call("resume", prior, reject=True)
            self.save(READY, reject=True)
            self.assertEqual(self.hook(), {})
            self.save(READY, command="resume")
        self.assertEqual(self.hook()["decision"], "block")

    def test_scope_and_new_input_invalidate_old_turn(self):
        self.save(READY)
        for fields in (dict(session_id="elsewhere"), dict(cwd="other"), dict(turn_id="stale"),
                       dict(agent_id="child"), dict(hook_event_name="SubagentStop"),
                       dict(stop_hook_active=True), dict(stop_hook_active=0)):
            self.assertEqual(self.hook(**fields), {})
        old = self.call("show")
        self.prompt("pause-request")
        self.assertEqual(self.hook(), {})
        self.assertEqual(self.hook(turn_id="one"), {})
        self.call("save", old, reject=True)
        self.assertIn("inactive", self.send(["show"]))

    def test_previously_continued_message_still_records_question(self):
        self.save(READY)
        self.assertEqual(self.hook()["decision"], "block")
        self.assertEqual(self.hook(stop_hook_active=True, last_assistant_message=READY["question"]), {})
        self.prompt("another")
        self.assertEqual(self.call("show")["items"][0]["state"], "asked")
        self.save(RESULT, reject=True)
        self.save(READY, reject=True)
        self.assertEqual(self.hook(), {})

    def test_unrelated_prompt_and_interruption_cannot_change_queue(self):
        self.save(READY)
        prior = self.call("show")
        for name in ("UserPromptSubmit", "Interrupt"):
            self.assertEqual(self.hook(hook_event_name=name, session_id="unrelated"), {})
        self.assertEqual(self.call("show"), prior)
        self.assertEqual(self.hook()["decision"], "block")

    def test_cap_across_turns_and_moving_deadlines(self):
        for i in range(4):
            self.prompt(str(i))
            self.save(dict(WORK, due=int(time.time()) + 120))
            self.assertEqual(self.hook().get("decision"), "block" if i < 2 else None)
            self.assertEqual(self.hook(stop_hook_active=True), {})
            self.assertEqual(self.hook(), {})
        self.save(dict(WORK, due=int(time.time()) + 120, revision=2))
        self.assertEqual(self.hook()["decision"], "block")

    def test_concurrent_duplicate_stops(self):
        self.save(READY)
        calls = [self.start("hook") for _ in range(5)]
        answers = []
        for proc in calls:
            out, err = proc.communicate(json.dumps(self.event), timeout=5)
            self.assertEqual((proc.returncode, err), (0, ""))
            answers.append(json.loads(out))
        self.assertEqual(answers.count({}), 4)
        self.assertEqual(sum(a.get("decision") == "block" for a in answers), 1)

    def test_bad_writes_and_stale_or_corrupt_storage(self):
        for items in ([READY, READY], [dict(READY, revision=True)], [dict(WORK, due=float("nan"))],
                      [dict(READY, question=" ")], [dict(WORK, state="unknown")]):
            self.save(*items, reject=True)
        self.save(READY)
        for field, value in (("updated", time.time() - 301), ("updated", time.time() + 300),
                             ("items", "null"), ("items", "{")):
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE queue SET updated=?", (time.time(),))
                db.execute(f"UPDATE queue SET {field}=?", (value,))
            db.close()
            self.assertEqual(self.hook(), {})
        self.db.write_bytes(b"not a database")
        self.assertEqual(self.hook(), {})
        self.db.unlink()
        self.assertEqual(self.hook(), {})
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
