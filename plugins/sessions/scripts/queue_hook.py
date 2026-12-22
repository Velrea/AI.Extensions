"""Keep an orchestrator's queue complete. Python 3.9+, standard library.

A session is an orchestrator once .sessions/<session id>/queue.md exists in the folder
it was opened in. Without that file every event exits and writes nothing. The hook only adds to inbox.jsonl
beside it. The orchestrator alone writes the queue.
"""

import collections
import datetime
import html
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

# A message another session sent, in Claude Code and in Codex, and the wrapper around the
# desktop app's note that a session this one started has finished a turn. Each of these
# tags starts a line. One in the middle of a line is only being mentioned.
TAG = re.compile(r"(?m)^[ \t]*<(/?)(cross-session-message|codex_delegation|system-reminder)\b([^>]{0,1000})>")
NOTE = re.compile(r'The session "[^\n]*? you started \(([^)\s]+)\)')
LIMIT = 6000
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


def find(event):
    """Return this session's folder in .sessions, or None if it isn't an orchestrator."""
    here = Path(event["cwd"])
    above = [here, *here.parents]
    # The current directory can move below the folder the session was opened in. Stop at
    # the top of the worktree. Outside Git there is no top, so look no higher.
    top = next((at for at, place in enumerate(above) if (place / ".git").exists()), 0)
    places = above[:top + 1]
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        places.insert(0, Path(os.environ["CLAUDE_PROJECT_DIR"]))
    for place in places:
        folder = place / ".sessions" / event["session_id"]
        if (folder / "queue.md").is_file():
            return folder
    return None


def linked(path):
    """Is this a symbolic link or a Windows junction?"""
    info = os.lstat(path)
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def clean(current):
    """Delete other sessions' queues that nobody has touched for 30 days, and nothing else."""
    try:
        folders = [] if linked(current.parent) else list(current.parent.iterdir())
    except OSError:
        return
    for folder in folders:
        try:
            if folder.name == current.name or linked(folder) or not folder.is_dir():
                continue
            files = list(folder.iterdir())
            if not files or any(file.name not in ("queue.md", "inbox.jsonl") or linked(file)
                                or not file.is_file() for file in files):
                continue
            if max(file.stat().st_mtime for file in files) < time.time() - KEEP:
                for file in files:
                    file.unlink()
                folder.rmdir()
        except OSError:
            continue


class Queue:
    def __init__(self, folder):
        ignore = folder.parent / ".gitignore"
        # Git can't read the UTF-16 that Windows PowerShell writes, so check for the rule itself.
        if not ignore.exists() or b"*" not in ignore.read_bytes().split():
            ignore.write_text("*\n", encoding="ascii")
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
    folder = find(event)
    if not folder:
        return None
    queue = Queue(folder)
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
        waiting = [line for line in queue.text.splitlines() if line.strip() and not re.match(r"\s*- \[[xX]\]", line)]
        text = f"Your queue, from {queue.path}:\n" + "\n".join(waiting)
        if len(text) > LIMIT:
            text = text[:LIMIT] + "\nCut short here. Read the rest in the file."
        missing = queue.missing()
        if missing:
            text += f"\nNot in it yet, read them in {queue.inbox}: {numbers(e['n'] for e in missing)}"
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
