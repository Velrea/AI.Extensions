"""Replay committed queue transitions with a fixed clock, without a live conversation."""

import importlib.util
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/sessions/scripts/follow_through.py"
spec = importlib.util.spec_from_file_location("follow_through", SCRIPT)
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)

DISCUSSION = "discussing:engineering"
OPEN = "idle:engineering"
PENDING = "asked:engineering label 1 1"
WORK = "working:engineering screen 1 1 1200"
PROMISE = "promise:engineering check 1 1 1030 'Research Progress'"
REPORT = ("checked:engineering check 1 1 1030 'Research Progress|unchanged|still shows the old label|"
          "The designer|will verify the correction|after the next preview|none'")
MESSAGE = ("Research Progress is unchanged and still shows the old label. "
           "The designer will verify the correction after the next preview.")
RECEIPT = f"delivered:engineering check 1 1 'message-1|{MESSAGE}'"
DECISION = ("ready:combat publish 1 1 'The fixed enemy hit points and shared fight path are local only|"
            "Advance review to tested revision abc1234 and update draft 12 on origin/review without merging|"
            "Fast-forward and push without force|Reviewers can inspect the tested changes|"
            "Keep the changes local|The draft stays out of date|"
            "Publish the tested revision for review|"
            "May I fast-forward the review branch and push without force to the existing draft, leaving it unmerged?'")
ASKED = "asked:combat publish 1 1"


class Replay(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.event = dict(session_id="chat", cwd=str(self.root), turn_id="start")
        clock = patch.object(queue.time, "time", return_value=1000)
        self.addCleanup(clock.stop)
        self.clock = clock.start()
        self.assertEqual(self.wait(), {})
        self.assertFalse(list(self.root.iterdir()))
        self.assertIn("generation 0", self.command("show"))
        self.generation = 0

    def hook(self, event, **fields):
        result = queue.hook(dict(self.event, hook_event_name=event, **fields), self.root)
        for private in ("Research Progress", "designer", "combat", "push without force", "message-1"):
            self.assertNotIn(private, str(result))
        return result

    def command(self, command):
        result = self.hook("PostToolUse", tool_name="PowerShell", tool_response="",
                           tool_input=dict(command=f'python -I "{SCRIPT.as_posix()}" {command}'))
        return result["hookSpecificOutput"]["additionalContext"]

    def save(self, mode, *items, reject=False, command="save"):
        reply = self.command(f"{command} {self.generation} {mode} " + " ".join(items))
        if reject:
            self.assertIn("queue unchanged", reply)
        else:
            self.generation += 1
            self.assertIn(f"saved at generation {self.generation}.", reply)
        return reply

    def prompt(self, turn):
        self.event["turn_id"] = turn
        self.hook("UserPromptSubmit")
        self.generation += 1

    def wait(self, timeout=1000):
        return self.hook("PreToolUse", tool_name=queue.WAIT_TOOL, tool_input={"timeoutMs": timeout})

    def stop(self):
        return self.hook("Stop", stop_hook_active=False, last_assistant_message="")

    def test_receipt_is_single_use_and_wait_cannot_outlast_promise(self):
        self.save(OPEN, PROMISE, WORK)
        for timeout in (None, 30001, -1, True, "10000"):
            self.command("checkpoint 1")
            self.assertIn("explicit timeout", str(self.wait(timeout)))
        self.command("checkpoint 1")
        self.assertEqual(self.wait(25000), {})
        self.assertIn("Missing checkpoint", str(self.wait()))
        self.command("checkpoint 1")
        self.save(OPEN, WORK, PROMISE)
        self.assertIn("Missing checkpoint", str(self.wait()))
        self.assertIn("queue unchanged", self.command("checkpoint 1"))

    def test_research_progress_checkpoint_then_combat_publication(self):
        self.save(DISCUSSION, PENDING, PROMISE, WORK)
        self.assertIn("checkpoint checked", self.command("checkpoint 1"))
        self.assertEqual(self.wait(), {})
        self.clock.return_value = 1030
        # Even a previously valid receipt cannot authorize this wait.
        for _ in range(4):
            self.assertIn("deny", str(self.wait()))
        self.prompt("clarify the wording")
        result = "result:combat branch 1 2"
        self.save("idle:combat", PENDING, PROMISE, result, DECISION, reject=True)
        self.save("idle:combat '@dispatched'", PENDING, PROMISE, result, DECISION, reject=True)
        self.save(DISCUSSION, PENDING, result, DECISION, reject=True)
        self.save(DISCUSSION, PENDING, PROMISE.replace("1030", "1060"), DECISION, reject=True)
        self.assertIn("report due", self.save(DISCUSSION, PENDING, PROMISE, result, DECISION))
        self.assertEqual(self.stop(), {})
        self.assertIn("privately", self.command(f"checkpoint {self.generation}"))
        self.save(DISCUSSION, PENDING, REPORT, DECISION)
        self.save(DISCUSSION, PENDING, REPORT, reject=True)
        self.save(DISCUSSION, PENDING, REPORT, ASKED, reject=True)
        self.save("speaking:engineering", PENDING, REPORT, DECISION)
        self.assertEqual(self.stop(), {})
        self.assertIn("deny", str(self.wait()))
        self.prompt("correction accepted")
        answered = "answered:engineering label 1 1"
        self.save(OPEN, answered, REPORT, DECISION, reject=True)
        self.save("idle:combat '@resolved'", answered, REPORT, DECISION, reject=True)
        self.save(OPEN + " '@resolved'", answered, REPORT, DECISION)
        self.assertIn("unchanged", self.stop()["reason"])
        self.assertEqual(self.stop(), {})
        self.assertIn("deny", str(self.wait()))
        self.save(OPEN, RECEIPT, DECISION)
        self.assertEqual(self.stop(), {})
        self.save(OPEN, PROMISE, DECISION, reject=True)
        self.save(OPEN, PROMISE.replace("check 1", "check 2"), DECISION, reject=True)
        self.save("idle:combat '@dispatched'", DECISION)
        self.assertEqual(self.stop(), {})
        self.save("awaiting_user:combat", ASKED, reject=True)
        self.prompt("next opening")
        self.save("idle:combat", DECISION)
        self.assertIn("highest priority", self.stop()["reason"])
        self.save("awaiting_user:combat", ASKED)
        self.prompt("explain the draft")
        self.save("discussing:combat", ASKED)
        self.assertEqual(self.stop(), {})
        self.save(OPEN + " '@switch'", ASKED, "result:engineering revised 2 1")
        self.assertIn("independently verify", self.stop()["reason"])
        self.save(OPEN, reject=True)

    def test_defer_preserves_priority_and_does_not_replace_the_request(self):
        second = DECISION.replace("publish 1 1", "backup 1 2").replace("May I", "Should I")
        self.save(DISCUSSION, PENDING, DECISION, second)
        self.save(DISCUSSION, PENDING, DECISION.replace("May I", "Can I"), second, reject=True)
        self.save("idle:combat '@deferred'", "parked:engineering label 1 1", second, DECISION)
        self.save("idle:combat", "asked:combat backup 1 2", DECISION, reject=True)
        self.save("idle:combat", ASKED, second)
        self.assertEqual(self.stop(), {})

    def test_delivery_requires_prior_check_due_time_and_matching_sent_facts(self):
        self.save(OPEN, RECEIPT, reject=True)
        self.save(OPEN, REPORT, reject=True)
        self.save(OPEN, PROMISE)
        self.save(OPEN, REPORT, reject=True)
        self.save(OPEN, RECEIPT, reject=True)
        self.clock.return_value = 1031
        self.save(OPEN, RECEIPT, reject=True)
        self.save(OPEN, REPORT)
        for receipt in (RECEIPT.split(" '")[0], RECEIPT.replace(MESSAGE, "report delivered"),
                        RECEIPT.replace("check 1", "check 2"), RECEIPT.replace("designer", "owner"),
                        RECEIPT.replace("unchanged", "changed"), RECEIPT.replace("after", "before"),
                        RECEIPT.replace("message-1", ""), RECEIPT.replace("engineering", "combat")):
            self.save(OPEN, receipt, reject=True)
        self.save(OPEN, RECEIPT)
        self.prompt("another promise")
        self.save(OPEN, PROMISE.replace("check", "another"))
        self.save(OPEN, REPORT.replace("check 1", "another 1"))
        self.save(OPEN, RECEIPT.replace("check", "another"), reject=True)
        self.save(OPEN, RECEIPT.replace("check", "another").replace("message-1", "message-2"))

    def test_stale_refresh_interrupt_stop_and_restart_preserve_deadline(self):
        self.save(OPEN, PROMISE, WORK)
        self.clock.return_value = 1400
        self.assertEqual(self.stop(), {})
        self.assertIn("deny", str(self.wait()))
        self.prompt("late")
        self.assertIn("report due", self.command("show"))
        self.assertIn("deny", str(self.wait()))
        self.assertIn("unchanged", self.command("checkpoint 1"))
        for hold in ("stop", "pause", "Interrupt"):
            if hold == "Interrupt":
                self.hook(hold)
            else:
                self.command(hold)
            self.generation += 1
            self.prompt(hold)
            self.assertEqual(self.stop(), {})
            self.save(OPEN, PROMISE, reject=True)
            self.save(OPEN, PROMISE.replace("1030", "1430"), command="resume", reject=True)
            self.save(OPEN, PROMISE, command="resume")
        self.save(OPEN, "held_" + PROMISE)
        self.assertEqual(self.stop(), {})
        self.save(OPEN, PROMISE, reject=True)
        self.save(OPEN + " '@release'", PROMISE)
        for attempt in range(4):
            self.prompt(f"retry-{attempt}")
            self.save(OPEN, PROMISE, WORK.replace("screen", f"worker-{attempt}"))
            self.assertEqual(bool(self.stop()), attempt < 2)
            self.assertIn("deny", str(self.wait()))

    def test_structured_fields_and_legacy_snapshot_recovery(self):
        for record in (REPORT.replace("checked:", "report:"), DECISION):
            prefix, details = record.rstrip("'").split(" '")
            self.save(OPEN, prefix, reject=True)
            for n in range(len(details.split("|"))):
                fields = details.split("|")
                fields[n] = " "
                self.save(OPEN, prefix + " '" + "|".join(fields) + "'", reject=True)
        for invalid in (DECISION.replace("Keep the changes local", "Fast-forward and push without force"),
                        DECISION.replace("unmerged?", "unmerged."), REPORT.replace("unchanged", "maybe"),
                        REPORT.replace("after the next preview", "some time"),
                        REPORT.replace("after the next preview", "at 25:99"), REPORT.replace("Research Progress", "check")):
            self.save(OPEN, invalid.replace("checked:", "report:"), reject=True)
        # A pre-upgrade ID-only report must be enriched before it can be selected or delivered.
        path, = self.root.glob("*.db")
        db = sqlite3.connect(path)
        try:
            with db:
                db.execute("UPDATE queue SET mode='idle:engineering', updated=1000, items=?",
                           ('[{"state":"report","topic":"engineering","id":"check",'
                            '"revision":1,"priority":1,"due":1000}]',))
        finally:
            db.close()
        self.prompt("upgrade")
        self.save(OPEN, reject=True)
        self.save(OPEN, RECEIPT, reject=True)
        self.save(OPEN, REPORT.replace("checked:", "report:").replace("1030", "1000"))
        self.assertIn("material update", self.stop()["reason"])
