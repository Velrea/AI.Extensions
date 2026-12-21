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
PROMISES = {"promise", "checked"}
HELD_REPORTS = {"held_report", "held_promise", "held_checked"}
OUTSTANDING = REPORTS | PROMISES | HELD_REPORTS
DETAILS = {
    "ready": ("problem", "scope", "option", "effect", "alternative", "tradeoff",
              "recommendation", "question"),
    "promise": ("work",),
    "report": ("work", "status", "finding", "owner", "action", "when", "intervention"),
    "delivered": ("reference", "message"),
}
BOUNDARIES = {"switch", "resolved", "deferred", "dispatched"}
CHECK_DUE = ("Promised checkpoint overdue. Check the work now even if unchanged. Preserve the "
             "deadline and queue one concrete report. Stay private during discussion, speech, "
             "pending input or another topic. Do not retry the wait until addressed.")
MODES = {"idle", "speaking", "discussing", "awaiting_user", "inactive"}
TOPIC = re.compile(r"[a-zA-Z0-9_-]{1,64}")
WAIT_TOOL = "mcp__codex_app__wait_threads"
REFRESH = ("Sessions has no current snapshot. Privately check the latest instructions, holds, "
           "current discussion and full Markdown queue. Use standalone show and save and confirm "
           "the hook acknowledgement before waiting or ending. Do not repeat a reply or question.")
RETURNED = ("The worker wait returned. Check actual results and overdue checkpoints now. Remove "
            "finished targets and verify handoffs before another wait. " + REFRESH)
REASONS = {
    "promise": CHECK_DUE,
    "report": "Reconcile the full queue and check what the user already heard. At a safe opening "
              "give one overdue material update or promised unchanged report on this topic. Combine related evidence, "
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


def detail_fields(state):
    base = state.removeprefix("held_")
    return DETAILS.get("report" if base in REPORTS | {"checked"} else base, ())


def validate_details(item):
    for field in detail_fields(item["state"]):
        value = normalized(item[field])
        require(item[field].isprintable() and "|" not in value and len(value) <= 1200)
        if field == "status":
            require(item[field] in ("changed", "unchanged"))
        elif field == "when":
            require(re.fullmatch(r"(?:after|when|once|on|before) \S.+|at (?:[01]?\d|2[0-3]):[0-5]\d(?: .+)?", value))
        elif field == "reference":
            require(TOPIC.fullmatch(item[field]))
        elif field == "intervention" and value == "none":
            continue
        else:
            require(value not in {"none", "unknown", "tbd", "pending", "n/a", "later", "soon",
                                  "delivered", normalized(item["id"])})
            if field != "owner":
                require(len(value.split()) >= 2)
    if item["state"] == "ready":
        require(item["question"].rstrip().endswith("?"))
        require(normalized(item["option"]) != normalized(item["alternative"]))
        require(normalized(item["effect"]) != normalized(item["tradeoff"]))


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
        if state in OUTSTANDING | {"working"}:
            fields.add("due")
            require(type(item["due"]) in (float, int) and math.isfinite(item["due"])
                    and item["due"] > 0)
        require(set(item) == fields.union(detail_fields(state)))
        require(type(item["revision"]) is int and 0 < item["revision"] <= 2**63 - 1)
        require(type(item["priority"]) is int)
        require(TOPIC.fullmatch(item["id"]) and item["id"] not in seen)
        validate_details(item)
        seen.add(item["id"])


def check_focus(old_mode, new_mode, boundary, items, now):
    old, focus = scoped(old_mode)
    mode, target = scoped(new_mode)
    if not focus:
        return
    require(target)
    if focus != target or (old != "idle" and mode == "idle"):
        require(boundary in BOUNDARIES)
    if boundary in BOUNDARIES - {"switch"}:
        # A natural opening requires the old discussion to have ended.
        require(not any(i["state"] in PENDING and i.get("topic") in (focus, None) for i in items))
        if focus != target:
            require(not any(i["state"] in REPORTS | PROMISES and i["topic"] == focus
                            and i["due"] <= now for i in items))


def check_pending(previous, items, now, release):
    by_id = {item["id"]: item for item in items}
    for item in previous:
        state = item["state"]
        if state not in PENDING | OUTSTANDING | {"ready"}:
            continue
        new = by_id[item["id"]]
        if "topic" in item:
            require(new.get("topic") == item["topic"])
        if state in PENDING | {"ready"}:
            require(new["revision"] == item["revision"])
            if state == new["state"] == "ready":
                # Allow legacy questions to gain detail, never to be silently replaced.
                require(all(new[k] == item[k] for k in DETAILS["ready"] if k in item))
            else:
                require(new["state"] in PENDING | {"answered", "parked"})
            continue
        if state in HELD_REPORTS:
            require(release or new["state"] in HELD_REPORTS)
        base = state.removeprefix("held_")
        target = new["state"].removeprefix("held_")
        if target == "delivered":
            require(state in REPORTS | {"checked"})
            continue
        if base in PROMISES:
            require(new["revision"] == item["revision"] and new["due"] == item["due"])
            require(new["work"] == item["work"])
            require(target == base or (base == "promise" and target == "checked"
                                       and state == "promise" and now >= item["due"]))
        else:
            require(target in REPORTS and new["revision"] >= item["revision"])
            # Old held reports had no deadline. Reconstruct it from Markdown on upgrade.
            require("due" not in item or new["due"] <= item["due"])


def record_deliveries(db, row, previous, items, mode, now):
    db.execute("CREATE TABLE IF NOT EXISTS delivered(id TEXT PRIMARY KEY, revision INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS receipts(reference TEXT PRIMARY KEY, id TEXT, revision INTEGER)")
    old = {i["id"]: i for i in previous}
    opening, focus = scoped(mode)
    sent = False
    for item in items:
        state = item["state"]
        key, revision = item["id"], item["revision"]
        prior = old.get(key, {})
        if state in PENDING and prior.get("state") == "ready":
            require(not sent and item.get("topic") == focus and opening in ("idle", "awaiting_user"))
            require(scoped(row["conversation"]) == ("idle", focus))
            choice = choose(db, previous, now, focus)
            require(choice and choice[1] == "ready" and choice[2]["id"] == key)
            require(not any(i["state"] in PENDING and i.get("topic") in (None, focus)
                            and i["id"] != key for i in items))
            require(not any(i["state"] in REPORTS | PROMISES and i["topic"] == focus
                            and i["due"] <= now for i in items))
            sent = True
        if state not in OUTSTANDING | {"delivered"}:
            continue
        last = db.execute("SELECT revision FROM delivered WHERE id=?", (key,)).fetchone()
        if state == "delivered" and item == prior:
            continue
        require(not last or (last[0] < revision and state.removeprefix("held_") not in PROMISES))
        if state == "delivered":
            require(not sent and opening == "idle" and focus == item["topic"])
            require(prior["revision"] == revision and prior["state"] in REPORTS | {"checked"})
            require(now >= prior["due"])
            require(not any(i["state"] in PENDING and i.get("topic") in (None, focus) for i in items))
            # Require a reference and the actual sent wording covering this saved report.
            # The host cannot attest to the message or to hearing it.
            message = normalized(item["message"])
            for field in DETAILS["report"]:
                if field == "status" and prior[field] == "changed":
                    continue
                if field == "intervention" and prior[field] == "none":
                    continue
                require(normalized(prior[field]) in message)
            require(db.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?, ?)",
                               (item["reference"], key, revision)).rowcount)
            db.execute("INSERT OR REPLACE INTO delivered VALUES (?, ?)", (key, revision))
            sent = True
        elif state.removeprefix("held_") == "checked":
            require(prior.get("state") in PROMISES | {"held_checked"})
    if sent:
        require(row["presented"] != row["turn"])
        db.execute("UPDATE queue SET continued=turn, presented=turn")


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
        if state in REPORTS | PROMISES:
            if item["due"] > now:
                continue
            if state != "promise":
                state = "report"
        if state == "working" and item["due"] <= now:
            state = "due"
        if state in REASONS:
            rank = ("promise", "report", "ready", "result", "due", "working").index(state)
            candidates.append((rank, item["priority"], item["id"], pos, state, item))
    if candidates:
        return min(candidates)[3:]


def active_items(row, now, *, recovery=False):
    """Only a recent, explicitly scoped coordinator snapshot can arm automatic recovery."""
    mode, focus = scoped(row["mode"])
    if recovery and scoped(row["conversation"])[0] != "idle":
        return None
    if mode != ("refresh" if recovery else "idle") or not focus or not 0 <= now - row["updated"] < TTL:
        return None
    items = json.loads(row["items"])
    validate(dict(generation=row["generation"], mode="idle", items=items))
    if any(i["state"] in PENDING and i.get("topic") in (None, focus) for i in items):
        return None
    current = [i for i in items if i.get("topic") == focus
               and i["state"] in REPORTS | PROMISES | {"working", "result", "ready"}]
    if current:
        # Keep retries tied to a stable obligation, never to a new turn or deadline.
        return items, min(current, key=lambda i: (i["priority"], i["id"]))


def before_wait(db, row, now, *, event=None):
    """Check the committed snapshot without consuming a Stop continuation."""
    mode, focus = scoped(row["mode"])
    items = json.loads(row["items"])
    if mode in HELD:
        return "Sessions is on hold. Do not wait or restart work."
    if not items and mode == "inactive":
        return None
    validate(dict(generation=row["generation"], mode="idle", items=items))
    if any(i["state"] in PROMISES | REPORTS and i["due"] <= now for i in items):
        if mode == "idle" and row["presented"] != row["turn"]:
            choice = choose(db, items, now, focus)
            if choice and choice[1] in ("promise", "report") and 0 <= now - row["updated"] < TTL:
                return "Before waiting, check the current opening. " + REASONS[choice[1]]
        return ("Overdue report pending. Check privately. Do not interrupt or switch topics. "
                "Wait only after reporting at a safe opening. Do not retry this wait.")
    if mode == "inactive":
        return REFRESH if any(i["state"] in PROMISES | REPORTS for i in items) else None
    if mode == "refresh" or not 0 <= now - row["updated"] < TTL:
        return REFRESH
    # Check all handoffs and deadlines even if another topic owns the next opening.
    checks = [i for i in items if i["state"] == "result"
              or (i["state"] == "working" and i["due"] <= now)]
    if checks:
        return ("Before waiting, privately inspect returned workers and overdue checkpoints. "
                "Verify, reconcile and remove finished targets. Respect holds and the current topic."
                " Do not retry until reconciled.")
    choice = choose(db, items, now, focus)
    if mode == "idle" and choice and choice[1] == "ready" and row["presented"] != row["turn"]:
        return "Before waiting, check the current opening. " + REASONS[choice[1]]
    if not any(i["state"] == "working" for i in items):
        return "No outstanding worker in the snapshot. Reconcile before waiting."
    # Bind the receipt to this generation only. Recheck deadlines even with a receipt.
    db.execute("CREATE TABLE IF NOT EXISTS checkpoint(slot INTEGER PRIMARY KEY, generation INTEGER)")
    if event is not None:
        if not db.execute("DELETE FROM checkpoint WHERE generation=?", (row["generation"],)).rowcount:
            return ("Missing checkpoint. Reconcile the queue and check the next safe opening "
                    "before waiting. Run checkpoint with the acknowledged generation.")
        promises = [i["due"] for i in items if i["state"] == "promise"]
        if promises:
            inputs = event.get("tool_input")
            timeout = inputs.get("timeoutMs") if isinstance(inputs, dict) else None
            if type(timeout) is not int or not 0 < timeout <= (min(promises) - now) * 1000:
                return ("A promised checkpoint requires an explicit timeout within the remaining "
                        "time. Reconcile and shorten the wait or use a confirmed wake mechanism.")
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
        try:
            active = active_items(row, now)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            # A legacy or malformed snapshot must never prevent turn invalidation.
            active = None
        if active:
            mode = "refresh:" + scoped(row["mode"])[1]
        db.execute("UPDATE queue SET turn=?, mode=?, generation=generation+1", (turn, mode))
        if mode.startswith("refresh:"):
            return context(REFRESH, name)
        return {}
    if turn != row["turn"]:
        return {}
    mode, focus = scoped(row["mode"])
    if name in ("PreToolUse", "PostToolUse") and event.get("tool_name") == WAIT_TOOL:
        if name == "PostToolUse":
            if mode not in HELD | {"inactive", "refresh"} and json.loads(row["items"]):
                refresh = "refresh:" + focus if focus else "inactive"
                db.execute("UPDATE queue SET mode=?, generation=generation+1", (refresh,))
                return context(RETURNED, name)
            return {}
        # A refusal is passive. Never grant a wait just because a retry budget ran out.
        reason = before_wait(db, row, now, event=event)
        if reason:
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
            if (item["state"] == "ready" and item.get("topic") == focus
                    and normalized(item["question"]) in text):
                # Persist the fallback hold even if the next report replaces the snapshot.
                item["state"] = "asked"
                for field in DETAILS["ready"]:
                    del item[field]
                record_questions(db, items)
                db.execute("UPDATE queue SET items=?, generation=generation+1, continued=turn, presented=turn",
                           (json.dumps(items),))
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
    boundary = None
    if fields and fields[0].startswith("@"):
        boundary = fields.pop(0)[1:]
        require(boundary in BOUNDARIES | {"release"})
    items = []
    while fields:
        state, key, revision, priority, *fields = fields
        state, topic = scoped(state)
        item = dict(state=state, id=key, revision=int(revision), priority=int(priority))
        if topic:
            item["topic"] = topic
        if state in OUTSTANDING | {"working"}:
            item["due"] = int(fields.pop(0))
        details = detail_fields(state)
        if details:
            item.update(zip(details, fields.pop(0).split("|"), strict=True))
        items.append(item)
    data = dict(generation=int(generation), mode=mode, items=items)
    validate(data)
    return data, boundary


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
        return context(f"Sessions queue generation {generation}, mode {mode}." + due_notice(row))
    if command == "checkpoint":
        require(fields == [str(generation)])
        mode, _ = scoped(mode)
        check = before_wait(db, row, time.time())
        if check:
            return context(check)
        if mode == "inactive":
            return context("Sessions is inactive. Check the latest scope before any wait.")
        return context("Sessions checkpoint checked. At a safe opening, give one ready update or "
                       "name the pending work and next checkpoint once. Respect holds and discussion. "
                       "Wait only on outstanding workers until the earliest real deadline.")
    if command in ("pause", "stop"):
        require(not fields)
        mode = "stopped" if command == "stop" or mode == "stopped" else "paused"
        db.execute("UPDATE queue SET mode=?, generation=generation+1", (mode,))
    else:
        require(command in ("save", "resume") and (mode in HELD) == (command == "resume"))
        data, boundary = snapshot(fields)
        require(data["generation"] == generation)
        previous = json.loads(row["items"])
        items, new_mode = data["items"], data["mode"]
        now = time.time()
        check_focus(row["conversation"], new_mode, boundary, items, now)
        check_pending(previous, items, now, boundary == "release" or command == "resume")
        record_deliveries(db, row, previous, items, new_mode, now)
        record_questions(db, items)
        db.execute("UPDATE queue SET mode=?, conversation=?, updated=?, items=?, generation=generation+1",
                   (new_mode, new_mode, now, json.dumps(items)))
    saved = db.execute("SELECT mode, items FROM queue").fetchone()
    return context(f"Sessions queue saved at generation {generation + 1}." + due_notice(saved))


def due_notice(row):
    if row["mode"] in HELD:
        return ""
    items = json.loads(row["items"])
    if any(i["state"] in PROMISES and i["due"] <= time.time() for i in items):
        return " Promised report due. Reconcile privately and keep the current topic."
    return ""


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
        # Preserve the last explicit conversation through prompt invalidation and holds.
        if "conversation" not in {c["name"] for c in db.execute("PRAGMA table_info(queue)")}:
            db.execute("ALTER TABLE queue ADD COLUMN conversation TEXT")
            db.execute("ALTER TABLE queue ADD COLUMN presented TEXT")
            db.execute("UPDATE queue SET conversation=mode")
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
