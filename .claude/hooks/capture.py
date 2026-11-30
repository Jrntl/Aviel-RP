#!/usr/bin/env python3
"""Campaign transcript capture hook (CLAUDE.md §8, Capture).

Registered in .claude/settings.json for UserPromptSubmit, Stop, StopFailure,
PostCompact and SessionStart. It does nothing unless `.capture/mode` contains
"play", which only `scripts/campaign.py play` writes. It never touches git:
`.capture/` is gitignored, and `scripts/campaign.py save` moves captured
exchanges into the chapter files and commits them.

Records appended to `.capture/buffer.jsonl`:
  exchange    player text (UserPromptSubmit `prompt`) + GM text
              (Stop `last_assistant_message`); a repeated Stop for the same
              prompt adds a further part
  interrupted a prompt that never got a Stop (user interrupt) or got a
              StopFailure (API error)
  compaction  a PostCompact marker (the summary itself is not stored)
  resume      the machine restarted since `campaign.py play` (boot id changed)

On each prompt while play is on, it also prints a reminder into the GM's
context when the session resumed after a restart or a compaction, or when the
local capture state is incomplete. This does not depend on SessionStart, which
did not fire on a platform resume (TEST 7).

Any failure is swallowed: a capture hook must never block play.
"""

import datetime
import json
import os
import sys


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def root(payload):
    return os.environ.get("CAMPAIGN_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def append(cap, record):
    record.setdefault("time", now())
    with open(os.path.join(cap, "buffer.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def resume_reminder(cap):
    """Return reminder lines for this prompt (CLAUDE.md §8, Capture; §9)."""
    notes = []
    state = read_json(os.path.join(cap, "state.json"))
    boot = boot_id()
    if not state:
        notes.append("the local capture state (.capture/state.json) is missing")
    elif boot and state.get("boot_id") and state["boot_id"] != boot:
        rid = "resume:" + boot
        if rid not in {r.get("id") for r in records(cap)}:
            append(cap, {"kind": "resume", "id": rid, "reason": "machine restarted (boot id changed)"})
        notes.append("the machine restarted since play started")
    if "compaction" in {r.get("kind") for r in records(cap)}:
        notes.append("the conversation was compacted since the last save")
    if not notes:
        return None
    return ("Campaign capture check: " + "; ".join(notes) + ". Before narrating, run "
            "`python3 scripts/campaign.py save` and stop if it prints STOP; then re-read campaign/state.md, "
            "the end of the current chapter file and the records of NPCs present (CLAUDE.md §9). "
            "Never reconstruct missing exchanges.")


def records(cap):
    out = []
    try:
        with open(os.path.join(cap, "buffer.jsonl"), encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def interrupted(cap, pending, reason):
    append(cap, {
        "kind": "interrupted",
        "prompt_id": pending.get("prompt_id"),
        "player": pending.get("prompt", ""),
        "reason": reason,
        "prompt_time": pending.get("time"),
    })


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return
    cap = os.path.join(root(payload), ".capture")
    try:
        with open(os.path.join(cap, "mode"), encoding="utf-8") as f:
            if f.read().strip() != "play":
                return
    except OSError:
        return  # capture off: no file, nothing recorded

    pending_path = os.path.join(cap, "pending.json")
    pending = read_json(pending_path)

    if event == "user-prompt":
        if pending and not pending.get("answered"):
            interrupted(cap, pending, "no Stop event (turn interrupted)")
        write_json(pending_path, {
            "prompt_id": payload.get("prompt_id"),
            "session_id": payload.get("session_id"),
            "transcript_path": payload.get("transcript_path"),
            "prompt": payload.get("prompt", ""),
            "time": now(),
            "answered": False,
            "parts": 0,
        })
        note = resume_reminder(cap)
        if note:
            print(note)  # UserPromptSubmit stdout is added to the GM's context

    elif event == "stop":
        if not pending:
            return  # the prompt arrived while capture was off
        if pending.get("prompt_id") != payload.get("prompt_id"):
            return  # Stop for a prompt we did not capture
        if "last_assistant_message" not in payload:
            interrupted(cap, pending, "Stop input had no last_assistant_message")
            pending["answered"] = True
            write_json(pending_path, pending)
            return
        part = pending.get("parts", 0) + 1
        append(cap, {
            "kind": "exchange",
            "prompt_id": pending.get("prompt_id"),
            "part": part,
            "stop_hook_active": bool(payload.get("stop_hook_active")),
            "player": pending.get("prompt", ""),
            "gm": payload.get("last_assistant_message") or "",
            "transcript_path": payload.get("transcript_path") or pending.get("transcript_path"),
            "prompt_time": pending.get("time"),
        })
        pending["answered"] = True
        pending["parts"] = part
        write_json(pending_path, pending)

    elif event == "stop-failure":
        if pending and not pending.get("answered") and pending.get("prompt_id") == payload.get("prompt_id"):
            interrupted(cap, pending, "API error: " + str(payload.get("error", "unknown")))
            pending["answered"] = True
            write_json(pending_path, pending)

    elif event == "post-compact":
        t = now()
        append(cap, {"kind": "compaction", "id": f"compaction:{payload.get('session_id')}:{t}",
                     "trigger": payload.get("trigger"), "time": t})

    elif event == "session-start":
        if payload.get("source") in ("compact", "resume"):
            print("Campaign capture is ON (play mode). Before the next turn, re-read campaign/state.md, "
                  "the end of the current chapter file and the records of NPCs present (CLAUDE.md §9). "
                  "Never reconstruct missing exchanges: `python3 scripts/campaign.py save` writes gap notes.")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 — capture must never block play
        pass
