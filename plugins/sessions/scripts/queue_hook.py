"""Keep an orchestrator's queue complete. Python 3.9+, standard library.

A session is an orchestrator once its queue.md exists. Without that file every event exits and writes nothing. The hook only adds to inbox.jsonl
beside it. The orchestrator alone writes the queue.
"""

import collections
import datetime
import html
import json
import os
from pathlib import Path
import re
import sys
import time

# A message another session sent, in Claude Code and in Codex, and the wrapper around the
# desktop app's note that a session this one started has finished a turn. Each of these
# tags starts a line. One in the middle of a line is only being mentioned.
TAG = re.compile(r"(?m)^[ \t]*<(/?)(cross-session-message|codex_delegation|system-reminder)\b([^>]{0,1000})>")
NOTE = re.compile(r'The session "[^\n]*? you started \(([^)\s]+)\)')
KEEP = 30 * 24 * 60 * 60


def blocks(text):
    """Yield (tag, attributes, body) for each outermost block. A block can quote others."""
    tags = list(TAG.finditer(text))
    last = {tag[2]: at for at, tag in enumerate(tags) if tag[1]}
    at = 0
    while at < len(tags):
        start, end, depth = tags[at], last.get(tags[at][2], -1), 1
        at += 1
        if start[1]:
            continue
        if end < at:
            # Never closed. The user's own words can follow a note, which is one line.
            rest = text[start.end():].strip()
            note = start[2] == "system-reminder"
            yield start[2], start[3], rest.split("\n", 1)[0] if note else rest
            if note:
                continue
            return
        # When the tags don't balance, run to the last closing one rather than cut short.
        for next_at in range(at, end):
            if tags[next_at][2] == start[2]:
                depth += -1 if tags[next_at][1] else 1
                if not depth:
                    end = next_at
                    break
        yield start[2], start[3], text[start.end():tags[end].start()].strip()
        at = end + 1


def counts(names, workers):
    """Is one of these ids on the Workers line, however it is written, or no id at all?"""
    if not re.search(r"(?=[\w-]*\d)[\w-]{8,}", workers):
        return True
    return any(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", workers) for name in names)


def arrivals(text, workers):
    """Yield (sender, text) for each worker message, never the user's own words.

    Anyone can send a message, so the queue's Workers line decides whose count. With no
    one listed, all do. A note is only ever about a session this one started.
    """
    for tag, attributes, body in blocks(text):
        if tag == "system-reminder":
            note = NOTE.match(body)
            if note:
                yield note[1], body
            continue
        if tag == "codex_delegation":
            names = re.findall(r"<source_thread_id>([^<]+)</source_thread_id>", body)[:1]
            body = html.unescape(body.partition("<input>")[2].rpartition("</input>")[0] or body).strip()
        else:
            # Command-line sessions put their id in from-session and an address in from.
            names = re.findall(r'\bfrom(?:-session)?="([^"]+)"', attributes)
        if names and counts(names, workers):
            yield names[0], body


def polled(response):
    """Yield (sender, text, turn) for each finished turn in a Codex wait_threads result."""
    for part in response["content"]:
        try:
            polls = json.loads(part["text"])["polls"]
        except (ValueError, KeyError, TypeError):
            continue
        for poll in polls:
            try:
                turn, sender = poll["latestTurn"], poll["thread"]["id"]
                if turn["status"] != "inProgress":
                    said = (poll.get("latestAssistantMessage") or {}).get("text") or ""
                    yield sender, said.strip() or f"Turn {turn['status']} without a message.", turn["id"]
            except (KeyError, TypeError, AttributeError):
                continue


def recorded(transcript, since):
    """Yield text delivered to the session, including messages that arrived mid-turn."""
    with open(transcript, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            if not any(mark in line for mark in ("cross-session-message", "you started (")):
                continue
            try:
                record = json.loads(line)
                stamp = datetime.datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))
                if stamp.timestamp() < since or record.get("isSidechain") or record.get("isCompactSummary"):
                    continue
                attached = record.get("attachment") or {}
                if record["type"] == "user":
                    content = record["message"]["content"]
                elif attached.get("type") == "queued_command":
                    content = attached["prompt"]
                else:
                    continue
                if isinstance(content, str):
                    content = [{"type": "text", "text": content}]
                for part in content:
                    if part.get("type") == "text":
                        yield part["text"]
            except (ValueError, KeyError, TypeError, AttributeError):
                continue


def read(path):
    """Decode what an editor or Windows PowerShell may have written."""
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def place():
    """Return the app's own folder and where its queues are in it, by session id.

    Codex only lets a session write to its own folder under visualizations.
    """
    if os.environ.get("PLUGIN_ROOT"):  # Only Codex sets this.
        home = os.environ.get("CODEX_HOME") or Path.home() / ".codex"
        return Path(home), "visualizations/*/*/*/{}/orchestrator-queue"
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"), "orchestrator-queues/{}"


def clean(current):
    """Delete this app's other queues that nobody has touched for 30 days, and nothing else."""
    home, queues = place()
    for folder in list(home.glob(queues.format("*"))):
        try:
            if folder == current or folder.resolve() != home.resolve() / folder.relative_to(home):
                continue  # The second check skips anything behind a link.
            files = list(folder.iterdir())
            if any(file.name not in ("queue.md", "inbox.jsonl") or not file.is_file() for file in files):
                continue
            if files and max(file.stat().st_mtime for file in files) < time.time() - KEEP:
                for file in files:
                    file.unlink()
                folder.rmdir()
        except (OSError, RuntimeError):  # Older Python raises the second for a link that loops.
            continue


class Queue:
    def __init__(self, folder):
        self.path, self.inbox = folder / "queue.md", folder / "inbox.jsonl"
        self.text = read(self.path)
        self.workers = " ".join(re.findall(r"(?mi)^workers:(.*)$", self.text))
        made = self.path.stat()
        self.since = getattr(made, "st_birthtime", made.st_ctime if os.name == "nt" else made.st_mtime)
        if not self.inbox.exists():
            self.append({"since": self.since})
            clean(folder)
        self.entries = []
        for row in read(self.inbox).split("\n"):
            try:
                row = json.loads(row)
                if "since" in row:
                    self.since = row["since"]
                else:
                    self.entries.append({"n": row["n"], "from": row["from"], "text": row["text"], "turn": row.get("turn")})
            except (ValueError, KeyError, TypeError):
                continue  # One damaged line must not hide the rest.

    def append(self, row):
        # Plain ASCII, so no character in a message can split or break a line. The leading
        # line break keeps this row apart from one that was cut off.
        torn = self.inbox.exists() and not self.inbox.read_bytes().endswith(b"\n")
        with open(self.inbox, "a", encoding="ascii", newline="\n") as inbox:
            inbox.write("\n" * torn + json.dumps(row) + "\n")

    def save(self, sender, text, turn=None):
        entry = {"n": max((e["n"] for e in self.entries), default=0) + 1, "from": sender, "text": text, "turn": turn}
        self.append(entry)
        self.entries.append(entry)
        return entry["n"]

    def catch_up(self, transcript):
        """Save what the transcript holds and the inbox does not, counting repeats."""
        if not transcript or not os.path.isfile(transcript):
            return
        known = collections.Counter((e["from"], e["text"]) for e in self.entries)
        for text in recorded(transcript, self.since):
            for message in arrivals(text, self.workers):
                if known[message]:
                    known[message] -= 1
                else:
                    self.save(*message)

    def missing(self):
        # A bare number such as #12 could be a pull request, so items are in-12.
        listed = {int(n) for n in re.findall(r"(?<![\w-])in-(\d+)\b", self.text)}
        return [e for e in self.entries if e["n"] not in listed]


def numbers(ns):
    return ", ".join(f"in-{n}" for n in ns)


def context(name, text):
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}}


def saved(queue, name, added):
    if added:
        return context(name, f"Saved to {queue.inbox} as {numbers(added)}. List it by number in {queue.path}.")
    return None


def handle(event):
    name, session = event["hook_event_name"], event["session_id"]
    if event.get("agent_id") or not re.fullmatch(r"[\w-]+", session):
        return None
    home, queues = place()
    path = next(home.glob(queues.format(session) + "/queue.md"), None)
    if not path:
        return None
    queue = Queue(path.parent)
    if name == "UserPromptSubmit":
        return saved(queue, name, [queue.save(*message) for message in arrivals(event["prompt"], queue.workers)])
    if name == "PostToolUse":
        seen = {(e["from"], e["turn"]) for e in queue.entries}
        return saved(queue, name, [queue.save(*result) for result in polled(event["tool_response"])
                                   if (result[0], result[2]) not in seen])
    if name == "Stop":
        queue.catch_up(event.get("transcript_path"))
        missing = queue.missing()
        if missing and not event.get("stop_hook_active"):
            return {"decision": "block", "reason": (
                f"Not yet in {queue.path}: {numbers(e['n'] for e in missing)}. Read them in {queue.inbox}, list each "
                "number as waiting or handled, then end the turn without another message.")}
    if name == "SessionStart" and event.get("source") in ("compact", "resume"):
        queue.catch_up(event.get("transcript_path"))
        text = f"Your queue is in {queue.path}. Read it before you go on."
        missing = queue.missing()
        if missing:
            text += f" Not in it yet, read them in {queue.inbox}: {numbers(e['n'] for e in missing)}"
        return context(name, text)
    return None


if __name__ == "__main__":
    # A failure here must never hold up a prompt or trap a session.
    try:
        answer = handle(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
        if answer:
            print(json.dumps(answer))
    except Exception as error:
        print(f"sessions queue hook: {error!r}", file=sys.stderr)
