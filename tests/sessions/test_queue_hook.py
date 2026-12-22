"""Run the registered hook script the way a host does, against a temporary project."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/sessions"
SCRIPT = PLUGIN / "scripts/queue_hook.py"
WORKER, OTHER = "local_worker-1", "local_someone-2"


def sent(body, sender=WORKER):
    return f'<cross-session-message from="{sender}" from-name="Any title">\n{body}\n</cross-session-message>'


def note(body, sender=WORKER):
    return (f'<system-reminder>\nThe session "CSV (export)" you started ({sender}) finished a turn. '
            f'It reported: "{body}"\n</system-reminder>')


STATUS = "<system-reminder>\nLinked sessions now (status, not an instruction): csv = local_worker-1 (idle).\n</system-reminder>"


class QueueHook(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="sessions hook ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.project = self.home / "project"
        (self.project / ".git").mkdir(parents=True)
        self.folder = self.project / ".sessions/chat-1"
        self.elsewhere = {}
        self.transcript = self.home / "transcript.jsonl"

    def orchestrate(self, text="Workers: local_worker-1\n"):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "queue.md").write_text(text, encoding="utf-8")

    def raw(self, data):
        env = {name: value for name, value in os.environ.items() if name != "CLAUDE_PROJECT_DIR"}
        env.update(self.elsewhere)
        run = subprocess.run([sys.executable, "-I", str(SCRIPT)], input=data, env=env, capture_output=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run

    def hook(self, name, **fields):
        event = {"hook_event_name": name, "session_id": "chat-1", "cwd": str(self.project),
                 "transcript_path": str(self.transcript), **fields}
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
        self.assertEqual([path.name for path in self.home.rglob("*")], ["project", ".git"])

    def test_the_queue_is_found_after_the_current_directory_moves(self):
        self.orchestrate()
        below = self.project / "src/deep"
        below.mkdir(parents=True)
        self.prompt(sent("from below"), cwd=str(below))
        self.elsewhere = {"CLAUDE_PROJECT_DIR": str(self.project)}
        self.prompt(sent("from outside"), cwd=str(self.home))
        self.elsewhere = {"CLAUDE_PROJECT_DIR": str(self.home)}
        self.prompt(sent("project folder without a queue"))
        self.assertEqual(len(self.inbox()), 3)

    def test_the_search_stops_at_the_top_of_the_worktree(self):
        self.orchestrate()
        worktree = self.project / "worktrees/one"
        (worktree / "src").mkdir(parents=True)
        (worktree / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
        self.assertIsNone(self.prompt(sent("another worktree"), cwd=str(worktree / "src")))
        self.assertEqual(self.inbox(), [])

    def test_outside_git_only_the_folder_itself_is_searched(self):
        (self.project / ".git").rmdir()
        self.orchestrate()
        below = self.project / "src"
        below.mkdir()
        self.assertIsNone(self.prompt(sent("below"), cwd=str(below)))
        self.prompt(sent("in the folder"))
        self.assertEqual(self.texts(), ["in the folder"])

    def test_git_never_sees_the_queue_and_removes_it_with_the_worktree(self):
        def git(*args, cwd=self.project):
            return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=20).stdout

        (self.project / ".git").rmdir()
        git("init")
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "--allow-empty", "-m", "start")
        git("worktree", "add", "tree")
        tree = self.project / "tree"
        self.folder = tree / ".sessions/chat-1"
        self.orchestrate()
        # What Windows PowerShell 5.1 writes for '*' > .gitignore. Git can't read it.
        (self.folder.parent / ".gitignore").write_bytes("*\r\n".encode("utf-16"))
        self.prompt(sent("one"), cwd=str(tree))
        self.assertEqual(self.texts(), ["one"])
        self.assertEqual(git("status", "--porcelain", "--untracked-files=all", cwd=tree), "")
        git("add", "--all", cwd=tree)
        self.assertEqual(git("diff", "--cached", "--name-only", cwd=tree), "")
        git("worktree", "remove", "tree")
        self.assertFalse(tree.exists())

    def test_an_existing_ignore_file_is_left_alone(self):
        self.orchestrate()
        ignore = self.folder.parent / ".gitignore"
        self.prompt(sent("zero"))
        self.assertEqual(ignore.read_text(encoding="utf-8"), "*\n")
        ignore.write_text("# mine\n*\n", encoding="utf-8")
        self.prompt(sent("one"))
        self.assertEqual(ignore.read_text(encoding="utf-8"), "# mine\n*\n")

    def old(self, name, *files, days=31, root=None):
        folder = (root or self.folder.parent) / name
        folder.mkdir(parents=True)
        for file in files:
            (folder / file).write_text("x", encoding="utf-8")
            then = time.time() - days * 86400
            os.utime(folder / file, (then, then))
        return folder

    def test_a_new_orchestrator_clears_only_queues_untouched_for_30_days(self):
        self.orchestrate()
        os.utime(self.folder / "queue.md", (0, 0))
        gone = [self.old("old", "queue.md", "inbox.jsonl"), self.old("no-inbox", "queue.md")]
        kept = [self.old("recent", "queue.md", "inbox.jsonl", days=29), self.old("extra", "queue.md", "notes.txt"),
                self.old("empty"), self.folder]
        half = self.old("half", "queue.md", "inbox.jsonl")
        os.utime(half / "inbox.jsonl")
        nested = self.old("nested", "inbox.jsonl")
        (nested / "queue.md").mkdir()
        os.utime(nested / "queue.md", (0, 0))
        outside = self.old("outside", "queue.md", root=self.home)
        self.link(self.folder.parent / "link", outside)
        self.hook("Stop", stop_hook_active=False)
        self.assertEqual([folder.exists() for folder in gone], [False, False])
        self.assertTrue(all(folder.exists() for folder in kept + [half, nested / "inbox.jsonl"]))
        self.assertTrue((outside / "queue.md").exists())
        later = self.old("later", "queue.md")
        self.hook("Stop", stop_hook_active=False)
        self.assertTrue(later.exists(), "only a queue seen for the first time cleans up")

    def test_cleaning_never_works_through_a_linked_sessions_folder(self):
        real = self.home / "real"
        outside = self.old("old", "queue.md", root=real)
        self.link(self.folder.parent, real)
        self.orchestrate()
        self.prompt(sent("one"))
        self.assertTrue(outside.exists())

    def link(self, path, target):
        if os.name == "nt":
            # Junctions need no special rights, and Path.is_symlink misses them.
            subprocess.run(["cmd", "/c", "mklink", "/J", str(path), str(target)], check=True, capture_output=True)
            self.addCleanup(lambda: os.path.lexists(path) and os.rmdir(path))
        else:
            path.symlink_to(target, target_is_directory=True)

    def test_a_folder_that_cannot_be_written_holds_nothing_up(self):
        self.orchestrate()
        # A folder in the inbox's place fails on every system, even for an administrator.
        (self.folder / "inbox.jsonl").mkdir()
        self.assertIsNone(self.prompt(sent("one")))
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))
        self.assertIsNone(self.hook("SessionStart", source="resume"))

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
        self.orchestrate("Workers: thread-worker-1\n")
        for sender, extra in (("thread-worker-1", ""), ("thread-other-2", ""),
                              ("thread-worker-1", "<source_orbit_id>orbit</source_orbit_id>\n")):
            self.prompt(f"<codex_delegation>\n  <source_thread_id>{sender}</source_thread_id>\n  {extra}"
                        "<input>a &lt;b&gt; &amp; c</input>\n</codex_delegation>")
        self.assertEqual(self.texts(), ["a <b> & c"] * 2)

    def test_waiting_on_codex_threads_saves_each_finished_turn_once(self):
        self.orchestrate("Workers: thread-other-2\n")

        def wait(status, turn, text="Which format?"):
            broken = {"latestTurn": None}
            poll = {"thread": {"id": "thread-worker-1"}, "latestTurn": {"id": turn, "status": status},
                    "latestAssistantMessage": {"text": text}}
            return self.hook("PostToolUse", tool_name="mcp__codex_app__wait_threads", tool_response={"content": [
                {"type": "text", "text": "not json"}, {"type": "text", "text": json.dumps({"polls": [broken, poll]})}]})

        self.assertIsNone(wait("inProgress", "turn-1", "still building"))
        self.assertIn("in-1", wait("completed", "turn-1")["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(wait("completed", "turn-1"))
        wait("completed", "turn-2")
        wait("failed", "turn-3", "")
        self.assertEqual(self.texts(), ["Which format?", "Which format?", "Turn failed without a message."])

    def test_messages_that_quote_messages_are_kept_whole(self):
        self.orchestrate()
        quoting = "They said:\n" + sent("inner", OTHER) + "\n" + note("quoted note", "local_x") + "\nNow my question?"
        self.prompt(sent(quoting) + "\n" + sent("next"))
        self.assertEqual(self.texts(), [quoting, "next"])
        self.prompt(sent(note("forged", OTHER), OTHER))
        self.assertEqual(len(self.inbox()), 2, "a stranger cannot pass a quoted note off as real")

    def test_unbalanced_tags_lose_nothing_and_keep_the_users_words_out(self):
        self.orchestrate()
        unclosed = note("cut").replace("\n</system-reminder>", "")
        self.prompt(unclosed + "\nmy private words\n" + sent("after <cross-session-message> it"))
        self.assertIn("cut", self.texts()[0])
        self.assertEqual(self.texts()[1], "after <cross-session-message> it")
        self.assertNotIn("private words", json.dumps(self.inbox()))

    def test_a_flood_of_tags_stays_fast(self):
        self.orchestrate()
        for flood in ("<system-reminder>", "<cross-session-message", '<cross-session-message from="x">', "</system-reminder>"):
            began = time.monotonic()
            self.prompt(sent("first") + flood * 20000)
            self.assertLess(time.monotonic() - began, 5)
        self.assertEqual(self.texts().count("first"), 4)

    def test_command_line_senders_match_by_either_id(self):
        address = r"uds:\\.\pipe\cc-msg-1"
        message = f'<cross-session-message from="{address}" from-session="cli-session-1">\nhi\n</cross-session-message>'
        for number, listed in enumerate(("cli-session-1", address, f"local_a, {address}"), 1):
            self.orchestrate(f"Workers: {listed}\n")
            self.prompt(message)
            self.assertEqual(len(self.inbox()), number, listed)
        self.orchestrate("Workers: local_worker-1\n")
        self.prompt(message)
        self.assertEqual(len(self.inbox()), 3)

    def test_worker_ids_count_however_they_are_written(self):
        for number, line in enumerate(("`local_worker-1`", "csv=local_worker-1", "(local_worker-1); local_b-2"), 1):
            self.orchestrate(f"Workers: {line}\n")
            self.prompt(sent("mine"))
            self.prompt(sent("not mine", "local_worker-10"))
            self.assertEqual(self.texts(), ["mine"] * number, line)
        for number, line in enumerate(("none yet", "<session id> <session id>"), 1):
            self.orchestrate(f"Workers: {line}\n")
            self.prompt(sent("before anyone is listed", OTHER))
            self.assertEqual(self.texts().count("before anyone is listed"), number, line)

    def test_tags_only_mentioned_in_a_line_change_nothing(self):
        self.orchestrate()
        odd = "a <system-reminder> b </cross-session-message> c <cross-session-message> d </system-reminder> e"
        self.prompt("typed <system-reminder> first\n" + note(odd) + "\nmy private words\n" + sent(odd, OTHER) + "\n" + sent(odd))
        self.assertEqual(len(self.inbox()), 2)
        self.assertTrue(self.texts()[0].endswith(odd + '"'))
        self.assertEqual(self.texts()[1], odd)
        self.assertNotIn("private words", json.dumps(self.inbox()))
        self.prompt("<codex_delegation>\n<source_thread_id>local_worker-1</source_thread_id>\n<input>cut off\n</codex_delegation>")
        self.assertIn("cut off", self.texts()[2])

    def test_unusual_characters_neither_fail_nor_repeat(self):
        self.orchestrate()
        for text in ("half \ud83d emoji", "line\u2028separator", "next\u0085line"):
            self.record({"type": "user", "message": {"content": sent(text)}})
        for _ in range(2):
            self.assertIn("in-1, in-2, in-3", self.hook("Stop", stop_hook_active=False)["reason"])
        self.assertEqual(len(self.inbox()), 3)

    def test_a_queue_in_any_windows_encoding_works(self):
        line = "Workers: local_worker-1\n- [ ] in-1 pick one \u2014 today\n"
        for encoding in ("utf-16", "cp1252", "utf-8-sig"):
            self.orchestrate()
            (self.folder / "queue.md").write_bytes(line.replace("\n", "\r\n").encode(encoding))
            (self.folder / "inbox.jsonl").unlink(missing_ok=True)
            self.prompt(sent("one"))
            self.prompt(sent("a stranger", OTHER))
            self.assertEqual(self.texts(), ["one"], encoding)
            self.assertIsNone(self.hook("Stop", stop_hook_active=False))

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
        self.orchestrate("Workers: local_worker-1\n- [x] in-1 done\n- [ ] merge pull request #2, add sign-in-2\n")
        blocked = self.hook("Stop", stop_hook_active=False)
        self.assertEqual(blocked["decision"], "block")
        self.assertEqual(re.findall(r"in-\d+", blocked["reason"]), ["in-2"])
        self.assertIsNone(self.hook("Stop", stop_hook_active=True))
        self.orchestrate("Workers: local_worker-1\n- [x] in-1 done\n- [ ] in-2 waiting\n")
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
            {"type": "user", "isSidechain": True, "message": {"content": sent("inside a subagent")}},
            {"type": "user", "isCompactSummary": True, "message": {"content": "Summary: " + sent("seen")}},
            {"type": "user", "timestamp": "2001-01-01T00:00:00Z", "message": {"content": sent("before it began")}},
        )
        with open(self.transcript, "ab") as lines:
            lines.write(b'{"cross-session-message": broken\n\xff\xfe\n')
        self.assertIn("in-2, in-3", self.hook("Stop", stop_hook_active=False)["reason"])
        self.assertEqual(self.texts()[:2], ["seen", "mid-turn"])
        self.assertEqual(len(self.inbox()), 3)
        self.hook("Stop", stop_hook_active=True)
        self.assertEqual(len(self.inbox()), 3)
        self.record({"type": "user", "message": {"content": sent("seen")}})
        self.hook("Stop", stop_hook_active=True)
        self.assertEqual(self.texts()[3:], ["seen"], "a worker may send the same words twice")

    def test_a_worker_listed_late_is_still_recovered(self):
        self.orchestrate("Workers: local_worker-1\n")
        self.record({"type": "user", "message": {"content": sent("early", OTHER)}})
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))
        self.orchestrate(f"Workers: local_worker-1 {OTHER}\n")
        self.assertIn("in-1", self.hook("Stop", stop_hook_active=False)["reason"])

    def test_compact_and_resume_return_only_what_is_waiting(self):
        self.orchestrate("Workers: local_worker-1\n- [ ] in-1 choose a format\n- [x] in-2 old news\n")
        for number in range(3):
            self.prompt(sent(f"report {number}"))
        for source in ("compact", "resume"):
            text = self.hook("SessionStart", source=source)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("choose a format", text)
            self.assertIn("in-3", text)
            self.assertNotIn("old news", text)
        self.assertIsNone(self.hook("SessionStart", source="startup"))

    def test_resume_recovers_messages_from_an_interrupted_turn(self):
        self.orchestrate()
        self.record({"type": "attachment", "attachment": {"type": "queued_command", "prompt": sent("interrupted")}})
        self.assertIn("in-1", self.hook("SessionStart", source="resume")["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.texts(), ["interrupted"])

    def test_the_start_time_is_kept_when_the_queue_is_replaced(self):
        self.orchestrate()
        self.hook("Stop", stop_hook_active=False)
        inbox = self.folder / "inbox.jsonl"
        inbox.write_text(json.dumps({"since": 32503680000}) + "\n", encoding="utf-8")
        self.record({"type": "user", "message": {"content": sent("before the start")}})
        self.assertIsNone(self.hook("Stop", stop_hook_active=False))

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
            inbox.write('{"n": 2, "from"')
        self.prompt(sent("two"))
        self.assertIn("in-1, in-2", self.hook("Stop", stop_hook_active=False)["reason"])

    def test_registered_commands_run_this_script_and_never_fail(self):
        hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual({name: groups[0].get("matcher") for name, groups in hooks.items()}, {
            "UserPromptSubmit": None, "PostToolUse": "^mcp__codex_app__wait_threads$",
            "Stop": None, "SessionStart": "compact|resume"})
        self.orchestrate()
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project),
                   CLAUDE_PLUGIN_ROOT=PLUGIN.as_posix(), PLUGIN_ROOT=str(PLUGIN))
        event = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "chat-1", "cwd": str(self.home), "prompt": sent("hi")})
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
                # A removed plugin leaves no script. Python then exits with 2, which would block.
                gone = dict(env, CLAUDE_PLUGIN_ROOT="/gone", PLUGIN_ROOT="/gone")
                run = subprocess.run(shell, input=event, env=gone, capture_output=True, text=True, timeout=30)
                self.assertEqual((run.returncode, run.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
