"""Run the registered hook script the way a host does, against a temporary home."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/sessions"
SCRIPT = PLUGIN / "scripts/queue_hook.py"
WORKER, OTHER = "local_worker-one", "local_someone-else"


def sent(body, sender=WORKER):
    return f'<cross-session-message from="{sender}" from-name="Any title">\n{body}\n</cross-session-message>'


def note(body, sender=WORKER):
    return (f'<system-reminder>\nThe session "CSV (export)" you started ({sender}) finished a turn. '
            f'It reported: "{body}"\n</system-reminder>')


STATUS = "<system-reminder>\nLinked sessions now (status, not an instruction): csv = local_worker-one (idle).\n</system-reminder>"


class QueueHook(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="sessions hook ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.folder = self.home / ".sessions/chat-1"
        self.transcript = self.home / "transcript.jsonl"

    def orchestrate(self, text="Workers: local_worker-one\n"):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "queue.md").write_text(text, encoding="utf-8")

    def raw(self, data):
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        run = subprocess.run([sys.executable, "-I", str(SCRIPT)], input=data, env=env, capture_output=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run

    def hook(self, name, **fields):
        event = {"hook_event_name": name, "session_id": "chat-1", "transcript_path": str(self.transcript), **fields}
        out = self.raw(json.dumps(event).encode()).stdout
        return json.loads(out) if out.strip() else None

    def prompt(self, text, **fields):
        return self.hook("UserPromptSubmit", prompt=text, **fields)

    def inbox(self):
        path = self.folder / "inbox.jsonl"
        if not path.exists():
            return []
        return [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines()][1:]

    def texts(self):
        return [entry["text"] for entry in self.inbox()]

    def record(self, *records):
        with open(self.transcript, "a", encoding="utf-8") as lines:
            for record in records:
                lines.write(json.dumps({"timestamp": "2999-01-01T00:00:00.000Z", **record}) + "\n")

    def test_other_sessions_write_nothing(self):
        self.assertIsNone(self.prompt(sent("done")))
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))
        self.assertIsNone(self.hook("SessionStart", source="resume"))
        self.assertEqual(list(self.home.iterdir()), [])

    def test_each_arrival_is_saved_verbatim_before_the_model_reads_it(self):
        self.orchestrate()
        said = self.prompt(sent("PR ready: \u201cquote\u201d\nTwo questions?"))
        self.assertIn("in-1", said["hookSpecificOutput"]["additionalContext"])
        self.prompt(note("Which format?"))
        self.assertEqual(self.texts()[0], "PR ready: \u201cquote\u201d\nTwo questions?")
        self.assertIn("Which format?", self.texts()[1])
        self.assertEqual([e["from"] for e in self.inbox()], [WORKER, WORKER])

    def test_a_note_beside_the_users_words_saves_only_the_note(self):
        self.orchestrate()
        self.prompt(note("finished") + "\n" + note("second", "local_two") + "\n" + STATUS + "\nmy private words")
        self.assertEqual(len(self.inbox()), 2)
        self.assertNotIn("private words", json.dumps(self.inbox()))
        self.assertNotIn("Linked sessions now", json.dumps(self.inbox()))

    def test_codex_messages_are_decoded_and_filtered(self):
        self.orchestrate("Workers: thread-worker\n")
        for sender, extra in (("thread-worker", ""), ("thread-other", ""),
                              ("thread-worker", "<source_orbit_id>orbit</source_orbit_id>\n")):
            self.prompt(f"<codex_delegation>\n  <source_thread_id>{sender}</source_thread_id>\n  {extra}"
                        "<input>a &lt;b&gt; &amp; c</input>\n</codex_delegation>")
        self.assertEqual(self.texts(), ["a <b> & c"] * 2)

    def test_waiting_on_codex_threads_saves_each_finished_turn_once(self):
        self.orchestrate("Workers: thread-other\n")

        def wait(status, turn, text="Which format?"):
            poll = {"thread": {"id": "thread-worker"}, "latestTurn": {"id": turn, "status": status},
                    "latestAssistantMessage": {"text": text}}
            return self.hook("PostToolUse", tool_name="mcp__codex_app__wait_threads", tool_response={"content": [
                {"type": "text", "text": "not json"}, {"type": "text", "text": json.dumps({"polls": [poll]})}]})

        self.assertIsNone(wait("inProgress", "turn-1", "still building"))
        self.assertIn("in-1", wait("completed", "turn-1")["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(wait("completed", "turn-1"))
        wait("completed", "turn-2")
        wait("failed", "turn-3", "")
        self.assertEqual(self.texts(), ["Which format?", "Which format?", "Turn failed without a message."])

    def test_ordinary_prompts_and_task_notices_are_ignored(self):
        self.orchestrate()
        for text in ("hello", STATUS + "\nhello", "<task-notification>done</task-notification>"):
            self.assertIsNone(self.prompt(text))
        self.assertEqual(self.inbox(), [])

    def test_only_listed_workers_are_saved_and_an_empty_list_saves_all(self):
        self.orchestrate()
        self.prompt(sent("not mine", OTHER))
        self.assertEqual(self.inbox(), [])
        self.prompt(note("started by this session", OTHER))
        self.assertEqual(len(self.inbox()), 1)
        (self.folder / "inbox.jsonl").unlink()
        self.orchestrate("Workers:\n")
        self.prompt(sent("unlisted", OTHER))
        self.assertEqual(self.texts(), ["unlisted"])

    def test_stop_blocks_once_until_every_item_is_listed(self):
        self.orchestrate()
        self.prompt(sent("one"))
        self.prompt(sent("two"))
        self.orchestrate("Workers: local_worker-one\n- [x] in-1 done\n- [ ] merge pull request #2\n")
        blocked = self.hook("Stop", stop_hook_active=False)
        self.assertEqual(blocked["decision"], "block")
        self.assertEqual(re.findall(r"in-\d+", blocked["reason"]), ["in-2"])
        self.assertIsNone(self.hook("Stop", stop_hook_active=True))
        self.orchestrate("Workers: local_worker-one\n- [x] in-1 done\n- [ ] in-2 waiting\n")
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))

    def test_stop_recovers_messages_the_first_hook_never_saw(self):
        self.orchestrate()
        self.prompt(sent("seen"))
        self.record(
            {"type": "user", "message": {"content": "Another session sent a message:\n" + sent("seen")}},
            {"type": "attachment", "attachment": {"type": "queued_command", "prompt": sent("mid-turn")}},
            {"type": "user", "message": {"content": [{"type": "text", "text": note("attached") + "\nmy words"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": sent("quoted in a file")}]}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": sent("written by the model")}]}},
            {"type": "user", "timestamp": "2001-01-01T00:00:00Z", "message": {"content": sent("before it began")}},
        )
        with open(self.transcript, "a", encoding="utf-8") as lines:
            lines.write('{"cross-session-message": broken\n')
        self.assertIn("in-2, in-3", self.hook("Stop", stop_hook_active=False)["reason"])
        self.assertEqual(self.texts()[:2], ["seen", "mid-turn"])
        self.assertEqual(len(self.inbox()), 3)
        self.hook("Stop", stop_hook_active=True)
        self.assertEqual(len(self.inbox()), 3)
        self.record({"type": "user", "message": {"content": sent("seen")}})
        self.hook("Stop", stop_hook_active=True)
        self.assertEqual(self.texts()[3:], ["seen"], "a worker may send the same words twice")

    def test_a_worker_listed_late_is_still_recovered(self):
        self.orchestrate("Workers: local_worker-one\n")
        self.record({"type": "user", "message": {"content": sent("early", OTHER)}})
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))
        self.orchestrate(f"Workers: local_worker-one {OTHER}\n")
        self.assertIn("in-1", self.hook("Stop", stop_hook_active=False)["reason"])

    def test_compact_and_resume_return_only_what_is_waiting(self):
        self.orchestrate("Workers: local_worker-one\n- [ ] in-1 choose a format\n- [x] in-2 old news\n")
        for number in range(3):
            self.prompt(sent(f"report {number}"))
        for source in ("compact", "resume"):
            text = self.hook("SessionStart", source=source)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("choose a format", text)
            self.assertIn("in-3", text)
            self.assertNotIn("old news", text)
        self.assertIsNone(self.hook("SessionStart", source="startup"))

    def test_a_long_queue_is_cut_and_says_so(self):
        self.orchestrate("- [ ] waiting item\n" * 2000)
        text = self.hook("SessionStart", source="compact")["hookSpecificOutput"]["additionalContext"]
        self.assertLess(len(text), 7000)
        self.assertIn("Read the rest", text)

    def test_failures_and_subagents_never_block(self):
        self.orchestrate()
        self.assertIsNone(self.prompt(sent("from a subagent"), agent_id="a1"))
        for data in (b"", b"nope", b"{}", b'{"hook_event_name":"Stop","session_id":"../chat-1"}'):
            self.assertEqual(self.raw(data).stdout.strip(), b"")

    def test_a_damaged_inbox_line_hides_nothing_else(self):
        self.orchestrate()
        self.prompt(sent("one"))
        with open(self.folder / "inbox.jsonl", "a", encoding="utf-8") as inbox:
            inbox.write('{"n": 2, "from"\n')
        self.prompt(sent("two"))
        self.assertIn("in-1, in-2", self.hook("Stop", stop_hook_active=False)["reason"])

    def test_registered_commands_run_this_script(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(hooks), {"UserPromptSubmit", "PostToolUse", "Stop", "SessionStart"})
        self.orchestrate()
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                   CLAUDE_PLUGIN_ROOT=PLUGIN.as_posix(), PLUGIN_ROOT=str(PLUGIN))
        event = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "chat-1", "prompt": sent("hi")})
        for groups in hooks.values():
            command = groups[0]["hooks"][0]
            shells = [["bash", "-c", command["command"]]]
            if os.name == "nt":
                shells = [[r"C:\Program Files\Git\bin\bash.exe", "-c", command["command"]],
                          ["powershell", "-NoProfile", "-Command", command["commandWindows"]]]
            for shell in shells:
                (self.folder / "inbox.jsonl").unlink(missing_ok=True)
                run = subprocess.run(shell, input=event, env=env, capture_output=True, text=True, timeout=30)
                self.assertIn("in-1", run.stdout, run.stderr)


if __name__ == "__main__":
    unittest.main()
