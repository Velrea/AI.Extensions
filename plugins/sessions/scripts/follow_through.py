"""Sessions queue command and bundled follow-through hooks. Python 3.10+, standard library."""

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import sqlite3
import sys
import time
import uuid
from contextlib import closing

TTL = 300
LIMIT = 2
HELD = {"paused", "stopped", "interrupted"}
PENDING = {"asked", "awaiting_user"}
REPORTS = {"verified", "report"}
OUTSTANDING = REPORTS | {"held_report"}
MODES = {"idle", "speaking", "discussing", "awaiting_user", "inactive"}
TOPIC = re.compile(r"[a-zA-Z0-9_-]{1,64}")
WAIT_TOOL = "mcp__codex_app__wait_threads"
REFRESH = ("Sessions has no current snapshot. Privately check the latest instructions, holds, "
           "current discussion and full Markdown queue. Use standalone show and save and confirm "
           "the hook acknowledgement before waiting or ending. Do not repeat a reply or question.")
RETURNED = ("The worker wait returned. Check actual results and overdue checkpoints now. Remove "
            "finished targets and verify handoffs before another wait. " + REFRESH)
REASONS = {
    "report": "Reconcile the full queue and check what the user already heard. At a safe opening "
              "give one overdue material update on the current topic only. Combine related evidence, "
              "distinguish local work, publication and cleanup, then record actual delivery. "
              "Skip repeats and stay quiet during speech, clarification or a hold.",
    "ready": "Reconcile the private queue and latest user instructions. At a topic boundary, "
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


def scoped(token):
    value, sep, topic = token.partition(":")
    if sep:
        require(TOPIC.fullmatch(topic))
    return value, topic or None


def validate(snapshot):
    require(set(snapshot) == {"generation", "mode", "items"})
    require(type(snapshot["generation"]) is int and snapshot["generation"] >= 0)
    require(scoped(snapshot["mode"])[0] in MODES)
    require(isinstance(snapshot["items"], list))
    seen = set()
    for item in snapshot["items"]:
        fields = {"id", "revision", "state", "priority"}
        state = item["state"]
        require(state in PENDING | OUTSTANDING | {"ready", "result", "working", "done",
                                                  "parked", "answered", "delivered"})
        if "topic" in item:
            fields.add("topic")
            require(TOPIC.fullmatch(item["topic"]))
        if state in OUTSTANDING | {"delivered"}:
            require("topic" in item)
        if state == "ready":
            fields.add("question")
            require(nonempty(item["question"]))
        if state in REPORTS | {"working"}:
            fields.add("due")
            require(type(item["due"]) in (float, int) and math.isfinite(item["due"])
                    and item["due"] > 0)
        require(set(item) == fields)
        require(type(item["revision"]) is int and 0 < item["revision"] <= 2**63 - 1)
        require(type(item["priority"]) is int)
        require(nonempty(item["id"]) and item["id"] not in seen)
        seen.add(item["id"])


def check_pending(previous, items):
    # A worker update cannot erase another topic's question or undelivered outcome.
    by_id = {item["id"]: item for item in items}
    for item in previous:
        if item["state"] not in PENDING | OUTSTANDING:
            continue
        new = by_id[item["id"]]
        if "topic" in item:
            require(new.get("topic") == item["topic"])
        if item["state"] in PENDING:
            require(new["revision"] == item["revision"])
            require(new["state"] in PENDING | {"answered", "parked"})
        else:
            require(new["revision"] >= item["revision"])
            require(new["state"] in OUTSTANDING | {"delivered"})


def record_deliveries(db, items):
    # Lazy creation also upgrades existing queues without losing their holds or retry counts.
    db.execute("CREATE TABLE IF NOT EXISTS delivered(id TEXT PRIMARY KEY, revision INTEGER)")
    sent = False
    for item in items:
        if item["state"] not in OUTSTANDING | {"delivered"}:
            continue
        key, revision = item["id"], item["revision"]
        previous = db.execute("SELECT revision FROM delivered WHERE id=?", (key,)).fetchone()
        if item["state"] == "delivered":
            if not previous or previous[0] < revision:
                db.execute("INSERT OR REPLACE INTO delivered VALUES (?, ?)", (key, revision))
                sent = True
        else:
            require(not previous or previous[0] < revision)
    if sent:
        # A report already took this turn's opening. Do not append another item.
        db.execute("UPDATE queue SET continued=turn")


def record_questions(db, items):
    for item in items:
        state = item["state"]
        if state in PENDING | {"answered"}:
            db.execute("INSERT OR IGNORE INTO surfaced VALUES (?, ?)",
                       (item["id"], item["revision"]))


def choose(db, items, now, focus):
    # The position is a hint only. No worker or transcript text enters the prompt.
    candidates = []
    for pos, item in enumerate(items, 1):
        state = item["state"]
        topic = item.get("topic")
        # Without both labels we cannot safely separate an outstanding question.
        if state in PENDING and (not focus or not topic or topic == focus):
            return None
        if topic != focus:
            continue
        if state == "ready" and db.execute(
                "SELECT 1 FROM surfaced WHERE id=? AND revision=?",
                (item["id"], item["revision"])).fetchone():
            if focus:
                continue
            return None
        if state in REPORTS:
            if item["due"] > now:
                continue
            state = "report"
        if state == "working" and item["due"] <= now:
            state = "due"
        if state in REASONS:
            rank = ("report", "ready", "result", "due", "working").index(state)
            candidates.append((rank, item["priority"], item["id"], pos, state, item))
    if candidates:
        return min(candidates)[3:]


def active_items(row, now, *, recovery=False):
    """Only a recent, explicitly scoped coordinator snapshot can arm automatic recovery."""
    mode, focus = scoped(row["mode"])
    if mode != ("refresh" if recovery else "idle") or not focus or not 0 <= now - row["updated"] < TTL:
        return None
    items = json.loads(row["items"])
    validate(dict(generation=row["generation"], mode="idle", items=items))
    if any(i["state"] in PENDING and i.get("topic") in (None, focus) for i in items):
        return None
    current = [i for i in items if i.get("topic") == focus
               and i["state"] in REPORTS | {"working", "result", "ready"}]
    if current:
        # Keep retries tied to a stable obligation, never to a new turn or deadline.
        return items, min(current, key=lambda i: (i["priority"], i["id"]))


def before_wait(db, row, now, *, native=False):
    """Check the committed snapshot without consuming a Stop continuation."""
    mode, focus = scoped(row["mode"])
    active = active_items(row, now, recovery=mode == "refresh")
    if not active:
        return None
    items, anchor = active
    if mode == "refresh":
        return REFRESH, anchor, "refresh"
    # Check all handoffs and deadlines even if another topic owns the next opening.
    checks = [i for i in items if i["state"] == "result"
              or (i["state"] == "working" and i["due"] <= now)]
    if checks:
        first = min(checks, key=lambda i: (i["priority"], i["id"]))
        return ("Before waiting, privately inspect returned workers and overdue checkpoints. "
                "Verify, reconcile and remove finished targets. Respect holds and the current topic.",
                first, "inspect")
    choice = choose(db, items, now, focus)
    if choice and choice[1] in ("ready", "report") and row["continued"] != row["turn"]:
        return "Before waiting, check the current opening. " + REASONS[choice[1]], choice[2], choice[1]
    if not any(i["state"] == "working" for i in items):
        return "No outstanding worker in the snapshot. Reconcile before waiting.", anchor, "empty"
    # Bind the receipt to this generation only. Recheck deadlines even with a receipt.
    db.execute("CREATE TABLE IF NOT EXISTS checkpoint(slot INTEGER PRIMARY KEY, generation INTEGER)")
    if native:
        if not db.execute("SELECT 1 FROM checkpoint WHERE generation=?", (row["generation"],)).fetchone():
            return ("Missing checkpoint. Reconcile the queue and check the next safe opening "
                    "before waiting. Run checkpoint with the acknowledged generation.", anchor, "receipt")
    else:
        db.execute("INSERT OR REPLACE INTO checkpoint VALUES (1, ?)", (row["generation"],))


def handle(db, row, event):
    name = event["hook_event_name"]
    turn = event["turn_id"]
    require(nonempty(turn))
    if event["session_id"] != row["session"] or event["cwd"] != row["cwd"] or event.get("agent_id"):
        return {}
    if name == "Interrupt" and turn == row["turn"] and row["mode"] not in HELD:
        db.execute("UPDATE queue SET mode='interrupted', generation=generation+1")
        return {}
    now = time.time()
    if name == "UserPromptSubmit":
        # Invalidate even an unexpired snapshot before processing new user input.
        mode = row["mode"] if row["mode"] in HELD else "inactive"
        if active_items(row, now):
            mode = "refresh:" + scoped(row["mode"])[1]
        db.execute("UPDATE queue SET turn=?, mode=?, generation=generation+1", (turn, mode))
        if mode.startswith("refresh:"):
            return context(REFRESH, name)
        return {}
    if turn != row["turn"]:
        return {}
    mode, focus = scoped(row["mode"])
    if name in ("PreToolUse", "PostToolUse") and event.get("tool_name") == WAIT_TOOL:
        if not 0 <= now - row["updated"] < TTL:
            return {}
        if name == "PostToolUse":
            if active_items(row, now):
                db.execute("UPDATE queue SET mode=?, generation=generation+1", ("refresh:" + focus,))
                return context(RETURNED, name)
            return {}
        check = before_wait(db, row, now, native=True)
        if check and claim(db, ("wait", row["generation"], "checkpoint"), 1):
            reason, item, action = check
            if claim(db, (item["id"], item["revision"], "wait-" + action), LIMIT):
                return {"hookSpecificOutput": {"hookEventName": name, "permissionDecision": "deny",
                                               "permissionDecisionReason": reason}}
        return {}
    if (name != "Stop" or mode not in ("idle", "refresh")
            or not 0 <= now - row["updated"] < TTL):
        return {}
    if mode == "refresh":
        # A missing snapshot is never evidence of a conversational opening. Only
        # repair a confirmed empty native turn. Never replay the prior selection.
        active = active_items(row, now, recovery=True)
        if (active and event["stop_hook_active"] is False and row["continued"] != turn
                and event.get("last_assistant_message") == ""
                and claim(db, (active[1]["id"], active[1]["revision"], "refresh"), LIMIT)):
            db.execute("UPDATE queue SET continued=?", (turn,))
            return {"decision": "block", "reason": "Private reconciliation only. " + REFRESH}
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
    choice = choose(db, items, now, focus)
    if not choice:
        return {}
    pos, action, item = choice
    key = (item["id"], item["revision"], action)
    if not claim(db, key, LIMIT):
        return {}
    db.execute("UPDATE queue SET continued=?", (turn,))
    return {"decision": "block", "reason": REASONS[action] + f" Recheck queue position {pos}."}


def claim(db, key, limit):
    # Keep one budget across fresh turn IDs, re-saves and moving deadlines.
    db.execute("INSERT OR IGNORE INTO attempts VALUES (?, ?, ?, 0)", key)
    count, = db.execute("SELECT n FROM attempts WHERE id=? AND revision=? AND action=?", key).fetchone()
    require(type(count) is int and count >= 0)
    if count >= limit:
        return False
    db.execute("UPDATE attempts SET n=n+1 WHERE id=? AND revision=? AND action=?", key)
    return True


def initialize(path, session, cwd, turn):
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
        db.execute("INSERT INTO queue VALUES (?, ?, ?, NULL, 0, 'inactive', 0, '[]')",
                   (session, cwd, turn))


def snapshot(args):
    generation, mode, *fields = args
    items = []
    while fields:
        state, key, revision, priority, *fields = fields
        state, topic = scoped(state)
        item = dict(state=state, id=key, revision=int(revision), priority=int(priority))
        if topic:
            item["topic"] = topic
        if state == "ready":
            item["question"] = fields.pop(0)
        elif state in REPORTS | {"working"}:
            item["due"] = int(fields.pop(0))
        items.append(item)
    data = dict(generation=int(generation), mode=mode, items=items)
    validate(data)
    return data


def digest(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def invocation(event):
    # Only an exact, successful invocation of this installed script can bind.
    # Never read queue commands from tool output or a prompt.
    profile = event.get("tool_profile", {})
    if profile.get("name") == "shell":
        if profile["result"]["exit_code"] != 0 or profile["result"]["output"].strip():
            return None
        cmd = profile["input"]["command"]
    else:
        if event["tool_name"] not in ("Bash", "PowerShell"):
            return None
        result = event.get("tool_result", event.get("tool_response"))
        if isinstance(result, dict):
            if result.get("interrupted") or result.get("exit_code", 0) != 0 or result.get("stderr"):
                return None
            result = result.get("stdout", result.get("output"))
        if not isinstance(result, str) or result.strip():
            return None
        cmd = event["tool_input"]["command"]
    if "follow_through.py" not in cmd:
        return None
    interpreter, isolated, script, *args = shlex.split(cmd)
    if (interpreter not in ("python", "python3") or isolated != "-I" or not args
            or not Path(script).is_absolute() or Path(script) != Path(__file__).resolve()):
        return None
    return args


def context(text, event="PostToolUse"):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def update(db, row, args):
    command, *fields = args
    mode = row["mode"]
    generation = row["generation"]
    require(type(generation) is int and generation >= 0)
    if command == "show":
        mode, _ = scoped(mode)
        require(not fields and mode in HELD | MODES | {"refresh"})
        return context(f"Sessions queue generation {generation}, mode {mode}.")
    if command == "checkpoint":
        require(fields == [str(generation)])
        mode, _ = scoped(mode)
        if mode in HELD:
            return context("Sessions is on hold. Do not wait or restart work.")
        if mode == "inactive":
            return context("Sessions is inactive. Check the latest scope before any wait.")
        if mode == "refresh" or not 0 <= time.time() - row["updated"] < TTL:
            return context(REFRESH)
        check = before_wait(db, row, time.time())
        if check:
            return context(check[0])
        return context("Sessions checkpoint checked. At a safe opening, give one ready update or "
                       "name the pending work and next checkpoint once. Respect holds and discussion. "
                       "Wait only on outstanding workers until the earliest real deadline.")
    if command in ("pause", "stop"):
        require(not fields)
        mode = "stopped" if command == "stop" or mode == "stopped" else "paused"
        db.execute("UPDATE queue SET mode=?, generation=generation+1", (mode,))
    else:
        require(command in ("save", "resume") and (mode in HELD) == (command == "resume"))
        data = snapshot(fields)
        require(data["generation"] == generation)
        check_pending(json.loads(row["items"]), data["items"])
        record_deliveries(db, data["items"])
        record_questions(db, data["items"])
        db.execute("UPDATE queue SET mode=?, updated=?, items=?, generation=generation+1",
                   (data["mode"], time.time(), json.dumps(data["items"])))
    return context(f"Sessions queue saved at generation {generation + 1}.")


def hook(event, directory):
    if event.get("agent_id"):
        return {}
    session, cwd = event["session_id"], event["cwd"]
    turn = event.get("turn_id")
    require(nonempty(session) and nonempty(cwd) and ("turn_id" not in event or nonempty(turn)))
    args = None
    if event["hook_event_name"] == "PostToolUse" and event.get("tool_name") != WAIT_TOOL:
        args = invocation(event)
        if not args:
            return {}
    require(directory.is_absolute())
    path = directory / (digest(session, cwd) + ".db")
    if not path.is_file():
        # The skill first runs show during the turn, after UserPromptSubmit.
        # Never allocate a queue merely because a plugin is installed.
        if args != ["show"]:
            return {}
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        initialize(path, session, cwd, turn or "local:" + uuid.uuid4().hex)
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        row, = db.execute("SELECT * FROM queue")
        # Hosts without turn IDs get a fresh local epoch for each real prompt.
        if turn is None:
            require(row["turn"].startswith("local:"))
            turn = "local:" + uuid.uuid4().hex if event["hook_event_name"] == "UserPromptSubmit" else row["turn"]
            event = dict(event, turn_id=turn)
        if args is None:
            return handle(db, row, event)
        require(session == row["session"] and cwd == row["cwd"] and turn == row["turn"])
        try:
            return update(db, row, args)
        except (ValueError, KeyError, TypeError, IndexError, OverflowError):
            db.rollback()
            return context("Sessions queue unchanged. Run show and reconcile before retrying.")


def dispatch(event, portable):
    directory = Path(os.environ.get("PLUGIN_DATA") or os.environ.get("CLAUDE_PLUGIN_DATA", ""))
    if portable and event["hook_event_name"] == "Stop":
        event = dict(event, stop_hook_active=event["continuation_active"], last_assistant_message=None)
    if portable and event["hook_event_name"] == "PreToolUse":
        return {}
    result = hook(event, directory)
    if portable and result:
        if result.get("decision") == "block":
            return {"decision": "continue", "reason": result["reason"]}
        return {"additional_context": result["hookSpecificOutput"]["additionalContext"]}
    return result


if __name__ == "__main__":
    native = sys.argv[1:] == ["hook"]
    portable = sys.argv[1:] == ["portable"]
    try:
        if native or portable:
            response = dispatch(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")), portable)
            if response or native:
                print(json.dumps(response))
        else:
            command, *fields = sys.argv[1:]
            if command in ("save", "resume"):
                snapshot(fields)
            elif command == "checkpoint":
                require(len(fields) == 1 and int(fields[0]) >= 0)
            else:
                require(command in ("show", "stop", "pause") and not fields)
    except (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, sqlite3.Error,
            OverflowError, RecursionError):
        if native:
            print("{}")
        elif not portable:
            sys.exit("Invalid sessions queue command.")
