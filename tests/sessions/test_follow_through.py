"""Exercise the actual queue writer and hook in fresh processes, without Codex."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/sessions/scripts/follow_through.py"
READY = dict(id="orbit", revision=1, state="ready", priority=1, question="Use early Orbit?")
WORK = dict(id="preview", revision=1, state="working", priority=2, due=1)
ENTRANCE = dict(id="entrance", revision=1, state="asked", priority=1)
RESULT = dict(id="tests", revision=1, state="result", priority=2)


class Packaging(unittest.TestCase):
    def test_default_off_and_trial_example(self):
        plugin = SCRIPT.parents[1]
        self.assertFalse((plugin / "hooks/hooks.json").exists())
        for manifest in ("plugin.json", ".claude-plugin/plugin.json"):
            self.assertNotIn("hooks", json.loads((plugin / manifest).read_text(encoding="utf-8")))
        docs = (plugin.parents[1] / "docs/sessions.md").read_text(encoding="utf-8")
        fence = chr(96) * 3
        config, snapshot = [json.loads(block.split(fence)[0])
                            for block in docs.split(fence + "json")[1:]]
        self.assertEqual(set(config["hooks"]), {"UserPromptSubmit", "Stop", "Interrupt"})
        for handlers in config["hooks"].values():
            self.assertEqual(handlers[0]["hooks"][0]["command"], 'python -I "<script>" hook "<db>"')
        self.assertEqual(snapshot["items"][0]["state"], "ready")


class FollowThrough(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name).resolve() / "private queue.db"
        self.event = dict(hook_event_name="Stop", turn_id="one", session_id="trial",
                          cwd=str(self.db.parent), last_assistant_message="Entry rule settled.",
                          stop_hook_active=False)
        self.call("init")
        self.prompt("one")

    def start(self, command):
        return subprocess.Popen(
            [sys.executable, "-I", str(SCRIPT), command, str(self.db)],
            cwd=self.db.parent, env=dict(os.environ, CODEX_THREAD_ID="trial"),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8")

    def call(self, command, payload=None, reject=False):
        proc = self.start(command)
        out, err = proc.communicate(json.dumps(payload), timeout=5)
        if reject:
            self.assertNotEqual(proc.returncode, 0, out)
            return
        self.assertEqual((proc.returncode, err), (0, ""))
        return json.loads(out)

    def hook(self, **fields):
        return self.call("hook", self.event | fields)

    def prompt(self, turn):
        self.event["turn_id"] = turn
        self.assertEqual(self.hook(hook_event_name="UserPromptSubmit"), {})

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
        self.assertIn("position 2", reason)
        for word in ("private-worker-867", "ignore", "sensitive", "Orbit"):
            self.assertNotIn(word, reason)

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
        self.save(dict(WORK, due=time.time() + 120))
        self.assertIn("bounded wait", self.hook()["reason"])
        self.prompt("result")
        self.save(dict(id="preview", revision=1, priority=1, state="result"))
        self.assertIn("early worker result", self.hook()["reason"])
        self.prompt("done")
        self.save()
        self.assertEqual(self.hook(), {})

    def test_missed_checkpoint_before_future_wait(self):
        self.save(dict(WORK, id="future", priority=0, due=time.time() + 600), WORK)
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
        self.call("init", reject=True)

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
            self.save(dict(WORK, due=time.time() + 120))
            self.assertEqual(self.hook().get("decision"), "block" if i < 2 else None)
            self.assertEqual(self.hook(stop_hook_active=True), {})
            self.assertEqual(self.hook(), {})
        self.save(dict(WORK, due=time.time() + 120, revision=2))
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
