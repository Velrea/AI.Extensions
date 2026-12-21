"""Private Codex queue snapshot and opt-in hook. Python 3.10+, standard library."""

import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing

TTL = 300
LIMIT = 2
HELD = {"paused", "stopped", "interrupted"}
PENDING = {"asked", "awaiting_user"}
REASONS = {
    "ready": "Reconcile the private queue and latest user instructions. Only at a topic boundary, "
             "surface only the highest priority unsurfaced decision before waiting.",
    "result": "Reconcile the private queue. If still active, inspect the early worker result "
              "and independently verify the handoff. Queue unrelated updates silently.",
    "working": "Reconcile the private queue. If still active, start a bounded wait for the "
               "first worker result or checkpoint. Mention a checkpoint or limit only when on topic.",
    "due": "Reconcile the private queue. If still active, check overdue workers now, "
           "follow up and queue the outcome and next checkpoint. Report only when on topic.",
}


def require(ok):
    if not ok:
        raise ValueError("invalid queue or event")


def nonempty(value):
    return isinstance(value, str) and value.strip()


def normalized(value):
    require(nonempty(value))
    return " ".join(value.casefold().split())


def validate(snapshot):
    require(set(snapshot) == {"generation", "mode", "items"})
    require(type(snapshot["generation"]) is int and snapshot["generation"] >= 0)
    require(snapshot["mode"] in {"idle", "speaking", "discussing", "awaiting_user", "inactive"})
    require(isinstance(snapshot["items"], list))
    seen = set()
    for item in snapshot["items"]:
        fields = {"id", "revision", "state", "priority"}
        state = item["state"]
        require(state in PENDING | {"ready", "result", "working", "done", "parked", "answered"})
        if state == "ready":
            fields.add("question")
            require(nonempty(item["question"]))
        if state == "working":
            fields.add("due")
            require(type(item["due"]) in (float, int) and math.isfinite(item["due"])
                    and item["due"] > 0)
        require(set(item) == fields)
        require(type(item["revision"]) is int and 0 < item["revision"] <= 2**63 - 1)
        require(type(item["priority"]) is int)
        require(nonempty(item["id"]) and item["id"] not in seen)
        seen.add(item["id"])


def check_pending(previous, items):
    # A worker update must never silently discard the active question.
    states = {(item["id"], item["revision"]): item["state"] for item in items}
    for item in previous:
        if item["state"] in PENDING:
            require(states.get((item["id"], item["revision"])) in PENDING | {"answered", "parked"})


def record_questions(db, items):
    for item in items:
        state = item["state"]
        if state in PENDING | {"answered"}:
            db.execute("INSERT OR IGNORE INTO surfaced VALUES (?, ?)",
                       (item["id"], item["revision"]))


def choose(db, items, now):
    # The position is a hint only. No worker or transcript text enters the prompt.
    candidates = []
    for pos, item in enumerate(items, 1):
        state = item["state"]
        if state in PENDING:
            return None
        if state == "ready" and db.execute(
                "SELECT 1 FROM surfaced WHERE id=? AND revision=?",
                (item["id"], item["revision"])).fetchone():
            return None
        if state == "working" and item["due"] <= now:
            state = "due"
        if state in REASONS:
            rank = ("ready", "result", "due", "working").index(state)
            candidates.append((rank, item["priority"], pos, state, item))
    if candidates:
        return min(candidates)[2:]


def handle(db, row, event):
    name = event["hook_event_name"]
    turn = event["turn_id"]
    require(nonempty(turn))
    if event["session_id"] != row["session"] or event["cwd"] != row["cwd"] or event.get("agent_id"):
        return {}
    if name == "Interrupt" and turn == row["turn"] and row["mode"] not in HELD:
        db.execute("UPDATE queue SET mode='interrupted', generation=generation+1")
        return {}
    if name == "UserPromptSubmit":
        # Invalidate even an unexpired snapshot before processing new user input.
        mode = row["mode"] if row["mode"] in HELD else "inactive"
        db.execute("UPDATE queue SET turn=?, mode=?, generation=generation+1", (turn, mode))
        return {}
    now = time.time()
    if (name != "Stop" or turn != row["turn"] or row["mode"] != "idle"
            or not 0 <= now - row["updated"] < TTL):
        return {}
    items = json.loads(row["items"])
    validate(dict(generation=row["generation"], mode=row["mode"], items=items))
    message = event["last_assistant_message"]
    require(message is None or isinstance(message, str))
    if message and message.strip():
        text = normalized(message)
        for item in items:
            if item["state"] == "ready" and normalized(item["question"]) in text:
                # Persist the fallback hold even if the next report replaces the snapshot.
                item["state"] = "asked"
                del item["question"]
                record_questions(db, items)
                db.execute("UPDATE queue SET items=?, generation=generation+1", (json.dumps(items),))
                return {}
    if event["stop_hook_active"] is not False or row["continued"] == turn:
        return {}
    choice = choose(db, items, now)
    if not choice:
        return {}
    pos, action, item = choice
    key = (item["id"], item["revision"], action)
    # Keep one budget across fresh turn IDs, re-saves and moving deadlines.
    db.execute("INSERT OR IGNORE INTO attempts VALUES (?, ?, ?, 0)", key)
    count, = db.execute("SELECT n FROM attempts WHERE id=? AND revision=? AND action=?", key).fetchone()
    require(type(count) is int and count >= 0)
    if count >= LIMIT:
        return {}
    db.execute("UPDATE attempts SET n=n+1 WHERE id=? AND revision=? AND action=?", key)
    db.execute("UPDATE queue SET continued=?", (turn,))
    return {"decision": "block", "reason": REASONS[action] + f" Recheck queue position {pos}."}


def initialize(path, session):
    require(nonempty(session))
    # Never replace an existing binding. The containing directory must also be private.
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE queue(session TEXT, cwd TEXT, turn TEXT, continued TEXT,
                               generation INTEGER, mode TEXT, updated REAL, items TEXT);
            CREATE TABLE surfaced(id TEXT, revision INTEGER, PRIMARY KEY(id, revision));
            CREATE TABLE attempts(id TEXT, revision INTEGER, action TEXT, n INTEGER,
                                  PRIMARY KEY(id, revision, action));
        """)
        db.execute("INSERT INTO queue VALUES (?, ?, NULL, NULL, 0, 'inactive', 0, '[]')",
                   (session, os.getcwd()))


def run(command, path):
    session = os.getenv("CODEX_THREAD_ID")
    if command == "init":
        initialize(path, session)
        return {}
    if command == "hook" and not path.is_file():
        return {}
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig")) if command in (
        "hook", "save", "resume") else None
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        row, = db.execute("SELECT * FROM queue")
        if command == "hook":
            return handle(db, row, data)
        require(session == row["session"] and os.getcwd() == row["cwd"])
        if command == "show":
            return dict(generation=row["generation"], mode=row["mode"], items=json.loads(row["items"]))
        if command in ("pause", "stop"):
            mode = "stopped" if command == "stop" or row["mode"] == "stopped" else "paused"
            db.execute("UPDATE queue SET mode=?, generation=generation+1", (mode,))
            return {}
        require(command in ("save", "resume") and row["turn"])
        require((row["mode"] in HELD) == (command == "resume"))
        validate(data)
        require(data["generation"] == row["generation"])
        check_pending(json.loads(row["items"]), data["items"])
        record_questions(db, data["items"])
        db.execute("UPDATE queue SET mode=?, updated=?, items=?, generation=generation+1",
                   (data["mode"], time.time(), json.dumps(data["items"])))
        return {"generation": data["generation"] + 1}


if __name__ == "__main__":
    try:
        _, command, filename = sys.argv
        print(json.dumps(run(command, Path(filename).absolute())))
    except (ValueError, TypeError, AttributeError, KeyError, OSError, sqlite3.Error,
            OverflowError, RecursionError):
        if sys.argv[1:2] == ["hook"]:
            print("{}")
        else:
            sys.exit("Queue unavailable, held, stale or invalid. Reconcile before retrying.")
