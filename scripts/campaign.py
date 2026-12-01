#!/usr/bin/env python3
"""Campaign save/resume tool (CLAUDE.md §8 Capture, Exchange numbering, Git workflow).

Usage: python3 scripts/campaign.py <command> [args]

  status                 RESUME preflight (read-only apart from `git fetch`). Exit 1 on any STOP.
  check                  Validate exchange numbering, ids, hashes, labels and markers.
  save                   Move captured exchanges into the current chapter, check, commit, push.
  play [--new-chapter]   Preflight, set the session marker active, turn capture on, commit, push.
  pause                  Save, set the session marker paused, turn capture off, check, commit, push.
  end-chapter            Save, mark the chapter's Transcript Status complete, pause the marker, commit, push.
  scene <label>          Append a "### Scene N — <label>" heading to the current chapter.
  confirm <n>            Label exchange n player-confirmed (the player compared it with the app).
  review <n> <note>      Record the player's decision on a needs-review exchange (label player-reviewed).
  sync                   Fast-forward this branch to origin/main (never rewrites history).
  integrity              Exit 1 if a protected file has changed without authorization.
  propose <path> <file>  Stage a change to a protected file: prints the diff and a proposal id (30 minutes).
  apply <id>             Write, commit and push a proposal, after the player approves it at the prompt.
  authorize <minutes> <reason> <path>...
                         Player-approved, time-limited (at most 120 minutes) write access to protected
                         paths. Never the character dossier.
  revoke                 End every authorization now.
  recover [--none-lost]  Player-guided recovery when the local capture state is missing or inconsistent:
                         saves what was captured, records a possible gap, turns capture off.
  force-unlock [--none-lost]
                         Clear a stale session marker from another session, recording a possible gap.
                         Only on the player's explicit FORCE UNLOCK.
  anchor <label>         Return by Death: snapshot the world records as a new anchor (GM-only, play only).
  loop <how she died>    Return by Death: save, archive the erased loop's records, restore the world to the
                         current anchor, log the loop, head the transcript, stage the dossier's body reset.

The session marker (campaign/session.md) is cooperative, not an atomic lock: it is
pushed before capture starts so other sessions can see it, but two sessions started
at the same moment could both pass the preflight before either marker is pushed.
"""

import datetime
import hashlib
import shutil
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.environ.get("CAMPAIGN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPTURE = os.path.join(ROOT, ".capture")
CAMPAIGN_PATHS = ["campaign", "chapters", "chronicle", "characters", "factions", "locations", "secrets", "world", "player",
                  "loops"]
# Protected files (CLAUDE.md §8, Protected files); .claude/hooks/guard.py enforces them on tool calls.
PROTECTED = ("player/", "world/", "chapters/", "campaign/", "chronicle/", "secrets/", "loops/",
             "CLAUDE.md", ".claude/", "scripts/", ".capture/")
# The GM's own records, writable during play. Anchor snapshots and erased loops are written only by campaign.py.
RECORDS = ("campaign/state.md", "chronicle/", "secrets/", "loops/log.md", "loops/divergences.md",
           "loops/aftermaths.md")
DOSSIER = "player/character.md"
AUTH = os.path.join(ROOT, ".capture", "auth")
PROPOSAL_MINUTES = 30
GRANT_MAX_MINUTES = 120
LABELS = ("captured", "jsonl-match", "player-confirmed", "needs-review", "player-reviewed", "gap", "unverified")
KINDS = ("transcribed", "ooc", "control", "gap")
CONTROL_WORDS = {"play", "save", "pause", "resume", "end chapter", "session zero", "force unlock"}
SEP = "\n␞\n"  # separates player and GM text inside the hash input

GAP_NOTE = ("> **[GAP — NOT VERBATIM]** The GM response to this message was not captured ({reason}). "
            "Part or all of a GM response may have been visible in the app, but it was not captured "
            "and has not been reconstructed here.")
REVIEW_TAG = "> **[REVIEW REQUIRED — NOT FULLY VERIFIED]**"
POSSIBLE_GAP_TAG = "> **[POSSIBLE GAP — NOT VERBATIM]**"
MARKER_RE = re.compile(r"^<!-- (context compaction|session resumed|recovery)\b.*?-->$", re.M)
MARKER_ID_RE = re.compile(r"\| marker-id: (\S+) ")
LEGACY_COMPACTION_RE = re.compile(r"^<!-- context compaction \((\S*)\) at (\S+);", re.M)

HEAD_RE = re.compile(r"^#### Exchange (\d{4})\b.*$", re.M)
META_RE = re.compile(
    r"^<!-- exchange: (\d+) \| id: (.*?) \| kind: (\S+) \| label: (\S+) \| sha256:\s*([0-9a-f]*)\s*\| time: (\S*) -->$", re.M)
END_NOTES = "\n---\n\n## End-of-Chapter Notes"


class Stop(Exception):
    pass


# ---------- helpers ----------

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def path(*parts):
    return os.path.join(ROOT, *parts)


def read(rel):
    with open(path(rel), encoding="utf-8") as f:
        return f.read()


def write(rel, text):
    with open(path(rel), "w", encoding="utf-8") as f:
        f.write(text)


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise Stop(f"git {' '.join(args)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r


def branch():
    return git("branch", "--show-current").stdout.strip()


def field(text, name):
    m = re.search(r"\*\*" + re.escape(name) + r":\*\*[ \t]*(.*)", text)
    return re.sub(r"<!--.*?-->", "", m.group(1)).strip() if m else ""


def set_field(text, name, value):
    pat = re.compile(r"(\*\*" + re.escape(name) + r":\*\*)[ \t]*.*")
    if not pat.search(text):
        raise Stop(f"field '{name}' not found")
    return pat.sub(lambda m: m.group(1) + " " + value, text, count=1)


def sha(player, gm):
    return hashlib.sha256((player + SEP + gm).encode("utf-8")).hexdigest()


# ---------- session marker and state ----------

def session():
    t = read("campaign/session.md")
    return {"status": field(t, "Status").lower(), "branch": field(t, "Branch"),
            "chapter": field(t, "Current chapter"), "since": field(t, "Since")}


def set_session(status, chapter=None, note=""):
    t = read("campaign/session.md")
    t = set_field(t, "Status", status)
    t = set_field(t, "Branch", branch() if status == "active" else "—")
    t = set_field(t, "Since", now())
    if chapter is not None:
        t = set_field(t, "Current chapter", chapter)
    row = f"| {now()} | {status} | {branch()} | {note} |"
    t = t.rstrip("\n") + "\n" + row + "\n"
    write("campaign/session.md", t)


def last_saved():
    v = field(read("campaign/state.md"), "Last saved exchange")
    return int(v) if v.isdigit() else 0


def chapter_files():
    d = path("chapters")
    return sorted(f for f in os.listdir(d) if re.fullmatch(r"chapter-\d{3}\.md", f))


def current_chapter():
    ch = session()["chapter"]
    if not re.fullmatch(r"chapter-\d{3}\.md", ch or ""):
        raise Stop("No current chapter in campaign/session.md. Start one with `play --new-chapter`.")
    return "chapters/" + ch


def rules():
    return read("world/rules.md")


def session_zero_open():
    t = rules()
    sec = t.split("## Session Zero", 1)[1].split("\n## ", 1)[0]
    open_items = []
    for line in sec.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[1] == "Yes" and not re.search(r"\bDecided\b", cells[2]):
            open_items.append(cells[0])
    return open_items


def deployed():
    return field(rules(), "Campaign infrastructure deployed").lower().startswith("yes")


def ooc_full():
    # The rules file records this as "**OOC in transcripts (decided <date>):** full.", so the
    # label may carry a parenthetical before the colon; field() alone would never match it.
    m = re.search(r"\*\*OOC in transcripts(?: \([^)]*\))?:\*\*[ \t]*(.*)", rules())
    value = re.sub(r"<!--.*?-->", "", m.group(1)).strip() if m else ""
    return value.lower().startswith("full")


# ---------- parsing transcripts ----------

def parse_entries(rel):
    """Yield dicts for every exchange entry in a chapter file."""
    text = read(rel)
    heads = list(HEAD_RE.finditer(text))
    for i, h in enumerate(heads):
        stop = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = text[h.start():stop]
        e = {"file": rel, "head": int(h.group(1)), "block": block}
        m = META_RE.search(block)
        if m:
            e.update(n=int(m.group(1)), id=m.group(2), kind=m.group(3), label=m.group(4),
                     sha=m.group(5), time=m.group(6))
        num = h.group(1)
        e["closed"] = f"<!-- /exchange {num} -->" in block
        body = block.split("-->\n", 1)[1] if m else ""
        body = body.split(f"<!-- /exchange {num} -->", 1)[0]
        e["player"], e["gm"] = split_body(body)
        yield e


def split_body(body):
    if "**Player:**\n\n" not in body:
        return None, None
    rest = body.split("**Player:**\n\n", 1)[1]
    lines, gm_lines, in_gm = [], [], False
    for line in rest.split("\n"):
        if not in_gm and (line.startswith("> ") or line == ">"):
            lines.append(line[2:] if line.startswith("> ") else "")
            continue
        if not in_gm and line == "**GM:**":
            in_gm = True
            continue
        if in_gm:
            gm_lines.append(line)
    gm = "\n".join(gm_lines)
    if gm.startswith("\n"):
        gm = gm[1:]
    if gm.endswith("\n\n"):
        gm = gm[:-2]
    return "\n".join(lines), gm


def all_entries():
    out = []
    for f in chapter_files():
        out.extend(parse_entries("chapters/" + f))
    return out


# ---------- rendering ----------

def quote(text):
    return "\n".join("> " + l if l else ">" for l in text.split("\n"))


def render(n, rid, kind, label, player, gm, t, notes=()):
    num = f"{n:04d}"
    if kind in ("ooc", "control") and not (kind == "ooc" and ooc_full()):
        title = "OOC" if kind == "ooc" else "control command"
        return (f"#### Exchange {num} — {title}, not transcribed\n"
                f"<!-- exchange: {n} | id: {rid} | kind: {kind} | label: {label} | sha256: | time: {t} -->\n"
                f"<!-- /exchange {num} -->\n\n")
    review = (REVIEW_TAG + "\n" + "\n".join("> - " + x for x in notes) + "\n\n") if notes else ""
    return (f"#### Exchange {num}\n"
            f"<!-- exchange: {n} | id: {rid} | kind: {kind} | label: {label} | sha256: {sha(player, gm)} | time: {t} -->\n\n"
            f"{review}**Player:**\n\n{quote(player)}\n\n**GM:**\n\n{gm}\n\n"
            f"<!-- /exchange {num} -->\n\n")


def classify(player):
    s = player.strip()
    word = s.lstrip("/").rstrip(".!").strip().lower()
    if word in CONTROL_WORDS:
        return "control"
    if s.startswith("((") or re.match(r"(?i)^OOC:", s):
        return "ooc"
    return "transcribed"


# ---------- JSONL cross-check (best effort: the format is undocumented) ----------

def jsonl_turn(tpath, prompt_id, player):
    """Return (player_text, visible_text_blocks) for one turn of the session transcript, or None.

    The blocks are every assistant text block of the turn in order, including text written
    before tool calls and after a Stop hook block: the app shows all of them, while the
    hooks capture only the final block of each stop.
    """
    if not tpath or not os.path.exists(tpath):
        return None
    try:
        entries = [json.loads(l) for l in open(tpath, encoding="utf-8") if l.strip()]
    except (OSError, ValueError):
        return None

    def is_prompt(e):
        return (e.get("type") == "user" and isinstance((e.get("message") or {}).get("content"), str)
                and not e.get("isMeta"))

    start = None
    for i, e in enumerate(entries):
        if is_prompt(e) and ((prompt_id and e.get("promptId") == prompt_id) or e["message"]["content"] == player):
            start = i
    if start is None:
        return None
    blocks = []
    for e in entries[start + 1:]:
        if is_prompt(e) and not (prompt_id and e.get("promptId") == prompt_id):
            break  # the next player message: hook feedback shares this turn's prompt id
        msg = e.get("message") or {}
        if e.get("type") == "assistant" and isinstance(msg.get("content"), list):
            blocks.extend(b.get("text", "") for b in msg["content"] if b.get("type") == "text")
    return entries[start]["message"]["content"], blocks


def match_parts(parts, blocks):
    """Find each captured part, in order, as one block or a run of adjacent blocks.

    Returns the indices of blocks not covered by any part, or None if a part is missing.
    """
    used, i = set(), 0
    for part in parts:
        found = None
        for a in range(i, len(blocks)):
            for b in range(a + 1, len(blocks) + 1):
                run = blocks[a:b]
                if part in {"".join(run), "\n".join(run), "\n\n".join(run)}:
                    found = (a, b)
                    break
            if found:
                break
        if not found:
            return None
        used.update(range(*found))
        i = found[1]
    return [k for k in range(len(blocks)) if k not in used and blocks[k].strip()]


def verify(rec_player, gm_parts, prompt_id, tpath):
    """Return (label, review_notes, warning) for a captured exchange (CLAUDE.md §8, Verification labels)."""
    notes = []
    if len(gm_parts) > 1:
        which = "Part 2 below was" if len(gm_parts) == 2 else f"Parts 2–{len(gm_parts)} below were"
        notes.append(f"{which} written after a Stop hook blocked the end of the turn. It is recorded exactly, "
                     "but may be technical text rather than narration; the player decides.")
    got = jsonl_turn(tpath, prompt_id, rec_player)
    if got is None or not got[1]:
        warning = "no session transcript to cross-check, so text shown before tool calls could not be checked"
        return ("needs-review" if notes else "captured"), notes, warning
    p, blocks = got
    missing = match_parts(gm_parts, blocks)
    if p != rec_player or missing is None:
        return "unverified", notes, None
    if missing:
        chars = sum(len(blocks[k]) for k in missing)
        notes.insert(0, f"The app showed {len(missing)} more text block(s) in this turn ({chars} characters), "
                        "written before a tool call or between parts. They are not in this transcript and have "
                        "not been copied or reconstructed. Only the text below matched the session transcript.")
    return ("needs-review" if notes else "jsonl-match"), notes, None


# ---------- buffer transfer ----------

def norm_newlines(s):
    """Text files are read with universal newlines, so a stray CR in captured text would turn into a line
    break on the next read and break the saved hash. Normalise CR/CRLF to LF before rendering and hashing."""
    return s.replace("\r\n", "\n").replace("\r", "\n") if isinstance(s, str) else s


def load_buffer():
    bp = os.path.join(CAPTURE, "buffer.jsonl")
    if not os.path.exists(bp):
        return []
    out = []
    for line in open(bp, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        for k in ("player", "gm"):
            if k in r:
                r[k] = norm_newlines(r[k])
        out.append(r)
    return out


def rec_id(r):
    return r.get("prompt_id") or ("t:" + str(r.get("prompt_time")))


def marker_ids():
    """Ids of the compaction, resume and recovery markers already in the transcripts."""
    ids = []
    for f in chapter_files():
        text = read("chapters/" + f)
        for m in MARKER_RE.finditer(text):
            line = m.group(0)
            mid = MARKER_ID_RE.search(line)
            legacy = LEGACY_COMPACTION_RE.match(line)
            ids.append(mid.group(1) if mid else f"legacy-compaction:{legacy.group(1)}:{legacy.group(2)}"
                       if legacy else line)
    return ids


def marker_id(r):
    return r.get("id") or f"legacy-compaction:{r.get('trigger')}:{r.get('time')}"


def render_marker(r):
    mid = marker_id(r)
    if r.get("kind") == "compaction":
        return (f"<!-- context compaction ({r.get('trigger')}) at {r.get('time')} | marker-id: {mid} | "
                "later exchanges were captured by hook, not copied from context -->\n\n")
    return (f"<!-- session resumed at {r.get('time')} | marker-id: {mid} | {r.get('reason')}; "
            "the capture hook kept recording -->\n\n")


def transfer():
    """Append buffered records to the current chapter. Returns (count, first, last)."""
    recs = load_buffer()
    if not recs:
        return 0, None, None
    rel = current_chapter()
    known = {e.get("id") for e in all_entries()}
    seen_markers = set(marker_ids())
    groups, order = {}, []
    for r in recs:
        if r.get("kind") in ("compaction", "resume"):
            if marker_id(r) not in seen_markers:  # replaying a buffer must not repeat a marker
                seen_markers.add(marker_id(r))
                order.append(("marker", r))
            continue
        k = rec_id(r)
        if k in known:
            continue
        if k not in groups:
            groups[k] = []
            order.append(("id", k))
        groups[k].append(r)
    n = last_saved()
    first = None
    chunks = []
    for typ, v in order:
        if typ == "marker":
            chunks.append(render_marker(v))
            continue
        rs = groups[v]
        ex = [r for r in rs if r.get("kind") == "exchange"]
        n += 1
        first = first or n
        if ex:
            player = ex[0].get("player", "")
            parts = [r.get("gm", "") for r in sorted(ex, key=lambda r: r.get("part", 1))]
            gm = parts[0] if len(parts) == 1 else "".join(
                (f"\n\n**GM — part {i + 1}, continuation after a Stop hook (player review required; "
                 f"may be technical text, not narration):**\n\n" if i else "") + p
                for i, p in enumerate(parts))
            kind = classify(player)
            label, notes, warning = verify(player, parts, ex[0].get("prompt_id"), ex[0].get("transcript_path"))
            if kind != "transcribed":
                label, notes = "captured", []
            elif warning:
                print(f"WARN  Exchange {n:04d}: {warning}.")
            if notes:
                print(f"WARN  Exchange {n:04d} needs the player's review: " + " ".join(notes))
            chunks.append(render(n, v, kind, label, player, gm, ex[0].get("time", now()), notes))
        else:
            r = rs[0]
            player = r.get("player", "")
            kind = classify(player)
            if kind != "transcribed":
                chunks.append(render(n, v, kind, "captured", player, "", r.get("time", now())))
                continue
            chunks.append(render(n, v, "gap", "gap", player, GAP_NOTE.format(reason=r.get("reason")),
                                 r.get("time", now())))
    if not chunks:
        return 0, None, None
    insert(rel, "".join(chunks))
    update_markers(rel, n)
    return (n - first + 1 if first else 0), first, n


def insert(rel, chunk):
    """Insert transcript text before the chapter's End-of-Chapter Notes."""
    text = read(rel)
    if END_NOTES not in text:
        raise Stop(f"{rel} has no End-of-Chapter Notes section to insert before")
    text = text.replace(END_NOTES, "\n" + chunk.rstrip("\n") + "\n" + END_NOTES, 1)
    text = text.replace("\n\n\n" + "#### Exchange", "\n\n#### Exchange")
    write(rel, text)


def update_markers(rel, n):
    st = read("campaign/state.md")
    st = set_field(st, "Last saved exchange", str(n))
    st = set_field(st, "Last checkpoint", f"Exchange {n:04d}, {now()}")
    write("campaign/state.md", st)
    ch = read(rel)
    gaps = [f"{e['head']:04d}" for e in parse_entries(rel) if e.get("kind") == "gap"]
    possible = re.findall(r"^<!-- recovery .*?\| after exchange: (\d+) ", ch, re.M)
    listed = (["Exchanges " + ", ".join(gaps)] if gaps else []) + [f"possible gap after Exchange {x}" for x in possible]
    ch = set_field(ch, "Last checkpoint", f"Exchange {n:04d}, {now()}")
    ch = set_field(ch, "Gaps", ("; ".join(listed) + " (see gap notes)") if listed else "none")
    write(rel, ch)


def archive_buffer():
    bp = os.path.join(CAPTURE, "buffer.jsonl")
    if os.path.exists(bp):
        with open(bp, encoding="utf-8") as src, open(os.path.join(CAPTURE, "archive.jsonl"), "a", encoding="utf-8") as dst:
            dst.write(src.read())
        os.remove(bp)


# ---------- check ----------

def check(verbose=True):
    errors, warnings = [], []
    entries = all_entries()
    expect, ids, hashes = 1, {}, {}
    for e in entries:
        where = f"{e['file']} exchange {e['head']:04d}"
        if "n" not in e:
            errors.append(f"{where}: missing or malformed metadata comment")
            expect = e["head"] + 1
            continue
        if e["n"] != e["head"]:
            errors.append(f"{where}: header number differs from metadata ({e['n']})")
        if e["head"] != expect:
            errors.append(f"{where}: expected exchange {expect:04d} (missing or duplicate entry)")
        expect = e["head"] + 1
        if not e["closed"]:
            errors.append(f"{where}: no closing marker")
        if e["kind"] not in KINDS:
            errors.append(f"{where}: unknown kind '{e['kind']}'")
        if e["label"] not in LABELS:
            errors.append(f"{where}: unknown label '{e['label']}'")
        if (e["kind"] == "gap") != (e["label"] == "gap"):
            errors.append(f"{where}: kind and label disagree about a gap")
        if e["kind"] == "gap" and "[GAP — NOT VERBATIM]" not in e["block"]:
            errors.append(f"{where}: gap entry without a gap note")
        if e["label"] in ("needs-review", "player-reviewed") and REVIEW_TAG not in e["block"]:
            errors.append(f"{where}: {e['label']} entry without its review note")
        if e["label"] == "needs-review":
            warnings.append(f"{where}: needs the player's review (not fully verified); see its review note")
        if e["id"]:
            if e["id"] in ids:
                errors.append(f"{where}: duplicate id (also {ids[e['id']]})")
            ids[e["id"]] = where
        if e["sha"]:
            if e["player"] is None or sha(e["player"], e["gm"]) != e["sha"]:
                errors.append(f"{where}: text no longer matches its saved hash (edited after saving?)")
            if e["sha"] in hashes and e["kind"] != "gap":
                warnings.append(f"{where}: same text as {hashes[e['sha']]} (possible duplicate)")
            hashes[e["sha"]] = where
    seen = {}
    for f in chapter_files():
        text = read("chapters/" + f)
        for m in MARKER_RE.finditer(text):
            mid = MARKER_ID_RE.search(m.group(0))
            legacy = LEGACY_COMPACTION_RE.match(m.group(0))
            key = mid.group(1) if mid else (f"{legacy.group(1)}:{legacy.group(2)}" if legacy else m.group(0))
            if key in seen:
                errors.append(f"chapters/{f}: duplicate {m.group(1)} marker ({key}; also in {seen[key]})")
            seen[key] = "chapters/" + f
            if m.group(1) == "recovery" and not text[m.end():].lstrip("\n").startswith(POSSIBLE_GAP_TAG):
                errors.append(f"chapters/{f}: recovery marker without its possible-gap note")
    last = entries[-1]["head"] if entries else 0
    if last != last_saved():
        errors.append(f"campaign/state.md Last saved exchange is {last_saved()}, transcripts end at {last}")
    tl = read("chronicle/timeline.md")
    if "How the PC knows" not in tl or re.search(r"\|\s*No\s*\|\s*$", tl, re.M):
        errors.append("chronicle/timeline.md must hold only events known to the player character (column 'How the PC knows')")
    if session()["status"] not in ("inactive", "active", "paused"):
        errors.append("campaign/session.md Status must be inactive, active or paused")
    if verbose:
        for w in warnings:
            print("WARN  " + w)
        for er in errors:
            print("ERROR " + er)
        print(f"check: {len(entries)} exchange(s), last {last:04d}, {len(errors)} error(s), {len(warnings)} warning(s)")
    return not errors


# ---------- protected files ----------

def under(r, prefix):
    return r == prefix.rstrip("/") or (prefix.endswith("/") and r.startswith(prefix))


def is_protected(r):
    return r is not None and (r == "" or any(under(r, p) for p in PROTECTED))


def repo_rel(p, cwd=None):
    """A path relative to the repository root ('' for the root), or None if outside it."""
    full = os.path.realpath(os.path.join(cwd or os.getcwd(), os.path.expanduser(p)))
    r = os.path.realpath(ROOT)
    if full == r:
        return ""
    return os.path.relpath(full, r).replace(os.sep, "/") if full.startswith(r + os.sep) else None


def play_scope():
    s, b = session(), branch()
    return b != "" and s["status"] == "active" and s["branch"] == b and os.path.exists(os.path.join(CAPTURE, "mode"))


def load_json(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def active_grants():
    return [g for g in load_json(os.path.join(AUTH, "grants.json"), [])
            if isinstance(g, dict) and g.get("expires", 0) > time.time()]


def authorized(r):
    """May this protected path change right now, outside campaign.py itself?"""
    if r == "" or under(r, ".capture/auth/"):
        return False
    if any(under(r, p) for p in RECORDS) and play_scope():
        return True
    if r == DOSSIER:
        return False  # only through propose/apply, after the player approves the content
    return any(under(r, p) for g in active_grants() for p in g.get("paths", []))


def integrity_problems():
    """Protected files changed in the working tree without an authorization (a backstop to the guard)."""
    paths = [p.rstrip("/") for p in PROTECTED if p != ".capture/" and os.path.exists(path(p.rstrip("/")))]
    out = git("status", "--porcelain=v1", "--untracked-files=all", "--", *paths).stdout
    problems = []
    for line in out.splitlines():
        for f in line[3:].split(" -> "):
            f = f.strip().strip('"')
            if not authorized(f):
                problems.append(f"{f} changed without authorization ({line[:2].strip()})")
    return problems


def integrity_stops():
    probs = integrity_problems()
    if not probs:
        return []
    return ["Protected files changed without authorization:\n  " + "\n  ".join(probs)
            + "\n  -> Do not save or play. Show the player the change (`git diff`). If they want it, re-make it "
              "through `campaign.py propose`/`apply`; otherwise they decide how to undo it."]


def cmd_integrity():
    probs = integrity_problems()
    for p in probs:
        print("STOP  " + p)
    grants = active_grants()
    for g in grants:
        left = int((g["expires"] - time.time()) / 60)
        print(f"GRANT {g['id']}: {', '.join(g['paths'])} for {left} more minute(s) ({g['reason']})")
    print("INTEGRITY: " + ("STOP" if probs else "OK"))
    return not probs


def commit_paths(paths, message):
    b = branch()
    if b in ("main", "master", ""):
        raise Stop("Refusing to commit on main or a detached HEAD.")
    git("add", "--", *paths)
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("Nothing new to commit.")
    else:
        git("commit", "-q", "-m", message, "--", *paths)
        print("Committed: " + message)
    for delay in (0, 2, 4, 8, 16):
        time.sleep(delay)
        if git("push", "-u", "origin", b, check=False).returncode == 0:
            print(f"Pushed to origin/{b}.")
            return
    raise Stop("Push failed after retries; the commit is local only.")


def cmd_propose(target, source):
    r = repo_rel(target)
    if not is_protected(r) or r == "" or under(r, ".capture/"):
        raise Stop(f"{target} is not a protected campaign file; propose is only for protected files.")
    try:
        with open(source, encoding="utf-8") as f:
            content = f.read()
    except OSError as e:
        raise Stop(f"Cannot read {source}: {e}")
    old = read(r) if os.path.exists(path(r)) else None
    if r.startswith("chapters/") and old is not None and END_NOTES in old:
        if END_NOTES not in content or content.split(END_NOTES, 1)[0] != old.split(END_NOTES, 1)[0]:
            raise Stop("Transcripts are append-only: a chapter change may only alter the End-of-Chapter Notes.")
    base = hashlib.sha256(old.encode("utf-8")).hexdigest() if old is not None else ""
    pid = hashlib.sha256((r + "\0" + base + "\0" + content).encode("utf-8")).hexdigest()[:12]
    os.makedirs(os.path.join(AUTH, "proposals"), exist_ok=True)
    with open(os.path.join(AUTH, "proposals", pid + ".json"), "w", encoding="utf-8") as f:
        json.dump({"target": r, "base": base, "content": content,
                   "expires": time.time() + PROPOSAL_MINUTES * 60, "created": now()}, f)
    import difflib
    diff = "".join(difflib.unified_diff((old or "").splitlines(True), content.splitlines(True),
                                        f"a/{r}", f"b/{r}"))
    print(diff or "(no change)")
    print(f"PROPOSAL {pid}: {r} ({'new file' if old is None else 'change'}), expires in {PROPOSAL_MINUTES} minutes.")
    if r == DOSSIER:
        print("CHARACTER DOSSIER: show the player this whole change and wait for their explicit approval of the "
              "content in chat before running apply.")
    print(f"Apply only after the player approves: python3 scripts/campaign.py apply {pid}")


def cmd_apply(pid):
    if not re.fullmatch(r"[0-9a-f]{12}", pid):
        raise Stop("A proposal id is 12 hexadecimal characters.")
    pp = os.path.join(AUTH, "proposals", pid + ".json")
    prop = load_json(pp, None)
    if not prop:
        raise Stop(f"No proposal {pid} (already applied, expired or never made).")
    os.remove(pp)  # single use, whatever happens next
    if prop["expires"] < time.time():
        raise Stop(f"Proposal {pid} expired; propose the change again.")
    r = prop["target"]
    old = read(r) if os.path.exists(path(r)) else None
    if (hashlib.sha256(old.encode("utf-8")).hexdigest() if old is not None else "") != prop["base"]:
        raise Stop(f"{r} changed after proposal {pid} was made; propose the change again.")
    os.makedirs(os.path.dirname(path(r)) or ROOT, exist_ok=True)
    write(r, prop["content"])
    log = "campaign/changes.md"
    if not os.path.exists(path(log)):
        write(log, "# Approved Protected-File Changes\n\n> Written only by `scripts/campaign.py apply` after the "
                   "player approved each change (CLAUDE.md §8, Protected files).\n\n| Time (UTC) | File | Proposal |\n"
                   "|------------|------|----------|\n")
    write(log, read(log) + f"| {now()} | `{r}` | {pid} |\n")
    commit_paths([r, log], f"Approved change: {r} (proposal {pid})")


def cmd_authorize(minutes, reason, targets):
    if not minutes.isdigit() or not 1 <= int(minutes) <= GRANT_MAX_MINUTES:
        raise Stop(f"Authorization lasts 1 to {GRANT_MAX_MINUTES} minutes.")
    paths = []
    for t in targets:
        r = repo_rel(t)
        if not is_protected(r) or r == "":
            raise Stop(f"{t} is not a protected path inside the repository.")
        if r == DOSSIER or under(r, ".capture/auth/") or under(DOSSIER, r + "/") or under(".capture/auth/", r + "/"):
            raise Stop(f"{t} cannot be authorized: the character dossier changes only through propose/apply, "
                       "and the authorization store never.")
        paths.append(r + "/" if os.path.isdir(path(r)) or t.endswith("/") else r)
    if not paths:
        raise Stop("Name at least one path.")
    grants = active_grants()
    g = {"id": hashlib.sha256((now() + reason + " ".join(paths)).encode()).hexdigest()[:8], "paths": paths,
         "reason": reason, "created": now(), "expires": time.time() + int(minutes) * 60}
    os.makedirs(AUTH, exist_ok=True)
    with open(os.path.join(AUTH, "grants.json"), "w", encoding="utf-8") as f:
        json.dump(grants + [g], f)
    print(f"GRANT {g['id']}: write access to {', '.join(paths)} for {minutes} minute(s): {reason}. "
          "Commit the work before it expires; `campaign.py revoke` ends it early.")


def cmd_revoke():
    os.makedirs(AUTH, exist_ok=True)
    with open(os.path.join(AUTH, "grants.json"), "w", encoding="utf-8") as f:
        json.dump([], f)
    print("All authorizations ended.")
    cmd_integrity()


# ---------- git workflow ----------

def commit_and_push(message):
    b = branch()
    if b in ("main", "master", ""):
        raise Stop("Refusing to commit on main or a detached HEAD; play happens on the session branch.")
    git("add", "--", *[p for p in CAMPAIGN_PATHS if os.path.exists(path(p))])
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print("Nothing new to commit.")
    else:
        git("commit", "-q", "-m", message)
        print("Committed: " + message)
    for delay in (0, 2, 4, 8, 16):
        time.sleep(delay)
        r = git("push", "-u", "origin", b, check=False)
        if r.returncode == 0:
            print(f"Pushed to origin/{b}.")
            return
    raise Stop("Push failed after retries; the commit is local only. Run save again before ending the session.")


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def capture_state():
    try:
        with open(os.path.join(CAPTURE, "state.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_capture_state():
    with open(os.path.join(CAPTURE, "state.json"), "w", encoding="utf-8") as f:
        json.dump({"branch": branch(), "boot_id": boot_id(), "since": now()}, f)


def capture_issue():
    """Short reason when the pushed session marker and the local capture state disagree, else None.

    Only local files are inspected, so this is reliable after a restart whether or not any hook fired.
    """
    s, b = session(), branch()
    mode = os.path.exists(os.path.join(CAPTURE, "mode"))
    state = capture_state()
    mine = s["status"] == "active" and s["branch"] == b
    if mine and not mode:
        return "session marked active on this branch, but local capture is off"
    if mode and not mine:
        return f"local capture is on, but the session marker says {s['status']} ({s['branch']})"
    if mode and (not state or state.get("branch") != b):
        return "local capture is on, but its state file is missing or names another branch"
    return None


def capture_problems():
    """STOP lines for an inconsistent capture state (CLAUDE.md §8, Recovery)."""
    issue = capture_issue()
    if not issue:
        return []
    out = [f"Capture state inconsistent: {issue}."]
    if issue.startswith("session marked active"):
        out[0] += (f" The container may have been replaced: exchanges played after Exchange {last_saved():04d} "
                   "may have been lost, and this cannot be checked.")
    out.append("Do not continue play. Recover with the player: `campaign.py recover` (see the resume skill).")
    return out


def restarted():
    """True when capture is on and the machine has rebooted since play started or the last save."""
    state = capture_state()
    return bool(os.path.exists(os.path.join(CAPTURE, "mode")) and state and state.get("boot_id")
                and boot_id() and state["boot_id"] != boot_id())


def preflight(for_play=False, allow_dirty=False):
    """Return (stops, warns, not_ready): repository and capture problems, notes, and reasons play is off."""
    stops, warns, not_ready = [], [], []
    b = branch()
    if b in ("main", "master", ""):
        stops.append(f"On '{b or 'detached HEAD'}'; play must run on the session branch.")
    dirty = git("status", "--porcelain", "--", *CAMPAIGN_PATHS).stdout.rstrip()
    if dirty and not allow_dirty:
        stops.append("Uncommitted campaign changes:\n" + dirty + "\n  -> SAVE them first.")
    if git("fetch", "-q", "origin", "--prune", check=False).returncode != 0:
        stops.append("Could not reach origin, so unmerged work cannot be ruled out.")
    elif git("rev-parse", "-q", "--verify", "origin/main", check=False).returncode == 0:
        if git("merge-base", "--is-ancestor", "origin/main", "HEAD", check=False).returncode != 0:
            stops.append("This branch does not contain the latest origin/main. Run `campaign.py sync`.")
        refs = git("for-each-ref", "refs/remotes/origin", "--format=%(refname:short)").stdout.split()
        for ref in refs:
            if ref in ("origin/HEAD", "origin/main", "origin", f"origin/{b}"):
                continue
            ahead = git("log", "--format=%h %s", f"origin/main..{ref}", "--", *CAMPAIGN_PATHS).stdout.strip()
            if ahead:
                n = len(ahead.splitlines())
                stops.append(f"Unmerged campaign changes on {ref} ({n} commit(s)). Merge its PR or close it "
                             "and delete the branch before playing.")
        try:
            main_marker = git("show", "origin/main:campaign/session.md", check=False).stdout
            if field(main_marker, "Status").lower() == "active" and field(main_marker, "Branch") != b:
                stops.append(f"origin/main shows a session marked active on {field(main_marker, 'Branch')}.")
        except Stop:
            pass
    s = session()
    if s["status"] == "active" and s["branch"] != b:
        stops.append(f"campaign/session.md is marked active on {s['branch']} since {s['since']}. "
                     "If that session is truly over, the player may say FORCE UNLOCK.")
    if not check(verbose=False):
        stops.append("Transcript check failed; run `campaign.py check` for details.")
    stops.extend(capture_problems())
    stops.extend(integrity_stops())
    if restarted():
        warns.append("The machine restarted since play started; `save` re-runs this preflight before play continues.")
    if load_buffer():
        warns.append("Captured exchanges not yet saved in .capture/ - run SAVE.")
    review = [f"{e['head']:04d}" for e in all_entries() if e.get("label") == "needs-review"]
    if review:
        warns.append("Exchanges needing the player's review: " + ", ".join(review))
    open_items = session_zero_open()
    if open_items:
        not_ready.append("Session Zero incomplete: " + "; ".join(open_items))
    if not deployed():
        not_ready.append("Campaign infrastructure not deployed (world/rules.md)")
    return stops, warns, not_ready


def cmd_status(for_play=False):
    stops, warns, not_ready = preflight(for_play)
    s = session()
    mode = "on" if os.path.exists(os.path.join(CAPTURE, "mode")) else "off"
    print(f"Branch: {branch()} | session marker: {s['status']} ({s['branch']}) | chapter: {s['chapter'] or '—'} | "
          f"last saved exchange: {last_saved():04d} | capture: {mode}")
    for w in warns:
        print("WARN  " + w)
    for st in stops:
        print("STOP  " + st)
    print("REPOSITORY AND CAPTURE STATE: " + ("STOP - resolve the STOP items above." if stops else "OK"))
    if stops or not_ready:
        print("READY TO PLAY: NO - " + "; ".join((["repository or capture state has STOP items"] if stops else [])
                                                + not_ready))
    else:
        print("READY TO PLAY: YES")
    if for_play:
        return not stops and not not_ready
    return not stops


def new_chapter():
    nums = [int(f[8:11]) for f in chapter_files()]
    n = (max(nums) + 1) if nums else 1
    name = f"chapter-{n:03d}.md"
    tpl = read("chapters/_template.md").replace("# Chapter XXX", f"# Chapter {n:03d}", 1)
    tpl = set_field(tpl, "Status", "in progress")
    write("chapters/" + name, tpl)
    return name


def cmd_play(args):
    if not cmd_status(for_play=True):
        raise Stop("Preflight failed; capture stays off.")
    chapter = None
    if "--new-chapter" in args:
        chapter = new_chapter()
    elif not re.fullmatch(r"chapter-\d{3}\.md", session()["chapter"] or ""):
        raise Stop("No current chapter. Use `play --new-chapter`.")
    set_session("active", chapter, "play started")
    commit_and_push(f"Session marker: active on {branch()}")
    os.makedirs(CAPTURE, exist_ok=True)
    for f in ("pending.json",):
        if os.path.exists(os.path.join(CAPTURE, f)):
            os.remove(os.path.join(CAPTURE, f))
    write_capture_state()
    with open(os.path.join(CAPTURE, "mode"), "w") as f:
        f.write("play\n")
    print("Capture ON. The player's next message is the first captured exchange.")


def cmd_save(label="checkpoint"):
    problems = integrity_stops() + capture_problems()
    if problems:
        raise Stop("\nSTOP  ".join(problems))
    resumed = restarted()
    if resumed:
        stops, _, not_ready = preflight(for_play=True, allow_dirty=True)  # save commits record updates
        if stops or not_ready:
            raise Stop("The machine restarted since play started, and the resume preflight failed:\nSTOP  "
                       + "\nSTOP  ".join(stops + not_ready))
    count, first, last = transfer()
    if not check():
        raise Stop("Check failed after transfer; nothing committed. Buffer kept in .capture/.")
    try:
        ch = current_chapter()[17:20]
    except Stop:
        ch = None
    if count:
        msg = f"Chapter {ch} {label}: exchanges {first:04d}-{last:04d}"
    else:
        msg = f"Chapter {ch} {label}" if ch else f"Campaign {label}"
    commit_and_push(msg)
    archive_buffer()
    if resumed:
        write_capture_state()
        print("RESUMED  The machine restarted since play started; the resume preflight passed. Before narrating, "
              "re-read campaign/state.md, the end of the current chapter and the records of NPCs present (CLAUDE.md §9).")
    print(f"Saved through exchange {last_saved():04d}.")


def stop_capture():
    for f in ("mode", "pending.json", "state.json"):
        p = os.path.join(CAPTURE, f)
        if os.path.exists(p):
            os.remove(p)


def cmd_pause():
    cmd_save()
    stop_capture()
    set_session("paused", None, "paused")
    if not check():
        raise Stop("Check failed; fix before preparing a PR.")
    commit_and_push(f"Session marker: paused at exchange {last_saved():04d}")
    print(f"Capture OFF. Ready for a pull request {branch()} -> main. Do not merge without the player's approval.")


def cmd_end_chapter():
    rel = current_chapter()
    cmd_save()
    t = read(rel)
    gaps = any(e.get("kind") == "gap" for e in parse_entries(rel))
    write(rel, set_field(t, "Status", "complete with gaps" if gaps else "complete"))
    stop_capture()
    # Pause the marker too: leaving it active with capture off is what `status` reads as a lost container.
    set_session("paused", "none", "paused at end of chapter")
    if not check():
        raise Stop("Check failed after closing the chapter; nothing committed.")
    commit_and_push(f"Chapter {rel[17:20]}: end of chapter")
    print("Chapter closed, capture OFF and session paused. Next: PAUSE (pull request), or PLAY with a new chapter.")


def cmd_scene(label):
    rel = current_chapter()
    t = read(rel)
    n = len(re.findall(r"^### Scene \d+", t, re.M)) + 1
    t = t.replace(END_NOTES, f"\n### Scene {n} — {label}\n" + END_NOTES, 1)
    write(rel, t)
    print(f"Added Scene {n} heading.")
    commit_paths([rel], f"Scene heading: {label}")


# ---------- Return by Death (world/rules.md -> Return by Death) ----------

LOOP_LOG = "loops/log.md"
LOOP_DIVERGENCES = "loops/divergences.md"
ANCHORS = "loops/anchors"
CURRENT_ANCHOR = "loops/anchors/current.md"
ERASED = "loops/erased"
# What an anchor snapshots. A death restores all of it except the dossier, whose body sections are reset by a
# proposal (her mind, Knowledge and history never reset).
SNAPSHOT_SCOPE = ("campaign/state.md", "chronicle/timeline.md", "characters", "factions", "locations", "secrets",
                  DOSSIER)
BODY_SECTIONS = ("Condition", "Possessions")
# campaign/state.md fields that track the transcript, not the world: never restored.
STATE_KEEP = ("Campaign status", "Last updated", "Last chapter played", "Last checkpoint", "Last saved exchange")
PERSIST_FILE = "<!-- loop: persists -->"  # a file holding this line is never restored or removed
PERSIST_TAG = "[persists]"                # a section whose heading holds this tag keeps its current text
LOG_HEAD = ("# Loop Log\n\n> Player-visible. One row per death (world/rules.md -> Return by Death). Written by "
            "`campaign.py loop`; the GM fills in what she learned. Her mind keeps everything; the world does not.\n\n"
            "**Current loop:** 1\n\n| Loop | Died (campaign day / date) | After exchange | How she died | Woke at | "
            "What she learned |\n|------|----------------------------|----------------|--------------|---------|"
            "------------------|\n")
DIVERGENCE_HEAD = ("# Loop Divergences\n\n> GM reference. What she changed in each loop, so the world's baseline and "
                   "her changes stay distinct. The baseline is the anchor's snapshot (`loops/anchors/`).\n\n"
                   "## Loop 1 — from the start of play\n\n-\n")


def scope_files():
    """Every file in the snapshot scope that exists now, as repository-relative paths."""
    out = []
    for rel in SNAPSHOT_SCOPE:
        full = path(rel)
        if os.path.isfile(full):
            out.append(rel)
        elif os.path.isdir(full):
            for d, _, files in os.walk(full):
                out += [os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/") for f in files]
    return sorted(out)


def copy_rel(rel, dest_root):
    dst = os.path.join(dest_root, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(path(rel), dst)


def sections(text):
    """Split markdown into (heading line or None, block) pairs at ## and ### headings."""
    parts, cur_head, cur = [], None, []
    for line in text.splitlines(True):
        if re.match(r"#{2,3} ", line):
            parts.append((cur_head, "".join(cur)))
            cur_head, cur = line.rstrip("\n"), [line]
        else:
            cur.append(line)
    parts.append((cur_head, "".join(cur)))
    return parts


def section_key(head):
    return re.sub(r"\s+", " ", head.replace(PERSIST_TAG, "")).strip().lower() if head else None


def replace_sections(base, donor, wanted):
    """base with every section `wanted(heading)` selects replaced by donor's same-named section (appended if new)."""
    donor_map = {section_key(h): b for h, b in sections(donor) if h and wanted(h)}
    out, used = [], set()
    for h, b in sections(base):
        k = section_key(h)
        if h and k in donor_map:
            out.append(donor_map[k] if donor_map[k].endswith("\n") else donor_map[k] + "\n")
            used.add(k)
        else:
            out.append(b)
    text = "".join(out)
    for h, b in sections(donor):
        k = section_key(h)
        if h and wanted(h) and k not in used:
            text = text.rstrip("\n") + "\n\n" + b
    return text


def anchor_dirs():
    d = path(ANCHORS)
    return sorted(x for x in os.listdir(d) if re.fullmatch(r"anchor-\d{2}", x)) if os.path.isdir(d) else []


def current_anchor():
    if not os.path.exists(path(CURRENT_ANCHOR)):
        return None
    v = field(read(CURRENT_ANCHOR), "Current anchor")
    return v if re.fullmatch(r"anchor-\d{2}", v) and v in anchor_dirs() else None


def current_loop():
    if not os.path.exists(path(LOOP_LOG)):
        return 1
    v = field(read(LOOP_LOG), "Current loop")
    return int(v) if v.isdigit() else 1


def require_play(cmd):
    if not play_scope():
        raise Stop(f"`{cmd}` runs only while play is active on this branch with capture on.")


def cmd_anchor(label):
    require_play("anchor")
    label = " ".join(label.split())
    if not label or "|" in label:
        raise Stop("Give the anchor a one-line label without '|'.")
    n = len(anchor_dirs()) + 1
    name = f"anchor-{n:02d}"
    dest = path(ANCHORS, name)
    files = scope_files()
    for rel in files:
        copy_rel(rel, dest)
    st = read("campaign/state.md")
    when = ", ".join(x for x in (field(st, "Year (AC)"), field(st, "Moon / day"),
                                 ("campaign day " + field(st, "Campaign day")) if field(st, "Campaign day") else "",
                                 field(st, "Time of day")) if x)
    with open(os.path.join(dest, "ANCHOR.md"), "w", encoding="utf-8") as f:
        f.write(f"# {name} — GM ONLY\n\n**Label:** {label}\n**Created:** {now()}\n**After exchange:** "
                f"{last_saved():04d}\n**Loop:** {current_loop()}\n**In-world:** {when or '—'}\n**Files:** {len(files)}\n")
    head = ("# Current Anchor — GM ONLY\n\n> Written by `campaign.py anchor`. She learns where she wakes only by dying "
            "(world/rules.md -> Return by Death).\n\n**Current anchor:** —\n\n| Anchor | Label | Created | After exchange |"
            "\n|--------|-------|---------|----------------|\n")
    t = read(CURRENT_ANCHOR) if os.path.exists(path(CURRENT_ANCHOR)) else head
    t = set_field(t, "Current anchor", name).rstrip("\n") + f"\n| {name} | {label} | {now()} | {last_saved():04d} |\n"
    write(CURRENT_ANCHOR, t)
    if not os.path.exists(path(LOOP_LOG)):
        write(LOOP_LOG, LOG_HEAD)
    if not os.path.exists(path(LOOP_DIVERGENCES)):
        write(LOOP_DIVERGENCES, DIVERGENCE_HEAD)
    commit_and_push(f"Anchor {n:02d} set")  # the label stays out of the commit message: anchors are GM-only
    print(f"ANCHOR {name}: {len(files)} file(s) snapshotted after exchange {last_saved():04d}. Deaths now return here.")


def cmd_loop(how):
    require_play("loop")
    how = " ".join(how.split())
    if not how or "|" in how:
        raise Stop("Say how she died, in one line without '|'.")
    name = current_anchor()
    if not name:
        raise Stop("No anchor is set: run `campaign.py anchor <label>` when she first wakes.")
    cmd_save("death")
    snap = path(ANCHORS, name)
    loop = current_loop()
    meta = read(f"{ANCHORS}/{name}/ANCHOR.md")
    st_before = read("campaign/state.md")
    died = ", ".join(x for x in (field(st_before, "Year (AC)"), field(st_before, "Moon / day"),
                                 ("campaign day " + field(st_before, "Campaign day"))
                                 if field(st_before, "Campaign day") else "") if x) or "—"
    # 1. Archive the erased loop's records: nothing is ever lost.
    erased = path(ERASED, f"loop-{loop:02d}")
    if os.path.exists(erased):
        raise Stop(f"{ERASED}/loop-{loop:02d} already exists; the loop log and the archive disagree.")
    current = scope_files()
    for rel in current:
        copy_rel(rel, erased)
    # 2. Restore the world to the anchor.
    snap_files = []
    for d, _, files in os.walk(snap):
        snap_files += [os.path.relpath(os.path.join(d, f), snap).replace(os.sep, "/") for f in files]
    snap_files = sorted(f for f in snap_files if f != "ANCHOR.md")
    restored, kept, removed = 0, [], []
    for rel in snap_files:
        if rel == DOSSIER:
            continue
        with open(os.path.join(snap, rel), encoding="utf-8") as f:
            old = f.read()
        now_text = read(rel) if os.path.exists(path(rel)) else None
        if now_text is not None and PERSIST_FILE in now_text:
            kept.append(rel)
            continue
        if now_text is not None:
            old = replace_sections(old, now_text, lambda h: PERSIST_TAG in h)
        if rel == "campaign/state.md" and now_text is not None:
            for k in STATE_KEEP:
                if field(now_text, k) or re.search(r"\*\*" + re.escape(k) + r":\*\*", now_text):
                    try:
                        old = set_field(old, k, field(now_text, k))
                    except Stop:
                        pass
        os.makedirs(os.path.dirname(path(rel)), exist_ok=True)
        write(rel, old)
        restored += 1
    for rel in current:
        if rel not in snap_files:
            if PERSIST_FILE in read(rel):
                kept.append(rel)
            else:
                os.remove(path(rel))
                removed.append(rel)
    # 3. Log the death (player-visible) and open the new loop's divergence list.
    label = field(meta, "Label")
    log = read(LOOP_LOG) if os.path.exists(path(LOOP_LOG)) else LOG_HEAD
    log = set_field(log, "Current loop", str(loop + 1)).rstrip("\n")
    log += f"\n| {loop} | {died} | {last_saved():04d} | {how} | {label} | |\n"
    write(LOOP_LOG, log)
    dv = read(LOOP_DIVERGENCES) if os.path.exists(path(LOOP_DIVERGENCES)) else DIVERGENCE_HEAD
    write(LOOP_DIVERGENCES, dv.rstrip("\n") + f"\n\n## Loop {loop + 1} — from {name}\n\n-\n")
    # 4. Head the transcript: the chapter stays append-only, each loop under its own heading.
    rel_ch = current_chapter()
    insert(rel_ch, f"### Loop {loop + 1} — waking again: {label}\n")
    if not check(verbose=False):
        raise Stop("Check failed after the reset; nothing committed. The erased loop's records are in "
                   f"{ERASED}/loop-{loop:02d}/.")
    commit_and_push(f"Loop {loop + 1}: death after exchange {last_saved():04d}; world restored to {name}")
    print(f"LOOP {loop} ended after exchange {last_saved():04d}. Loop {loop + 1} begins at {name} ({label}).")
    print(f"  restored {restored} file(s); removed {len(removed)} made after the anchor; kept {len(kept)} marked "
          f"to persist. The erased loop's records are in {ERASED}/loop-{loop:02d}/.")
    # 5. Her body resets; her mind does not. Stage the dossier's body sections for the player's approval.
    snap_dossier = os.path.join(snap, DOSSIER)
    if os.path.exists(snap_dossier):
        with open(snap_dossier, encoding="utf-8") as f:
            body = f.read()
        proposed = replace_sections(read(DOSSIER), body, lambda h: section_key(h) in
                                    {b.lower() for b in ("## " + x for x in BODY_SECTIONS)})
        if proposed != read(DOSSIER):
            tmp = os.path.join(CAPTURE, "loop-dossier.md")
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(proposed)
            print("BODY RESET  Her Condition and Possessions return to the anchor's. Show the player this proposal:")
            cmd_propose(DOSSIER, tmp)
    print("NEXT  Fill in 'What she learned' in loops/log.md; check world/canon.md for facts or divergences that "
          "belonged only to the erased loop and raise them OOC; then narrate her waking.")


def cmd_confirm(n):
    for e in all_entries():
        if e["head"] == n:
            if e.get("kind") != "transcribed":
                raise Stop(f"Exchange {n:04d} is {e.get('kind')}; only transcribed exchanges can be confirmed.")
            if e.get("label") in ("needs-review", "player-reviewed"):
                raise Stop(f"Exchange {n:04d} is not fully captured, so it cannot be confirmed as verbatim. "
                           "Record the player's decision with `campaign.py review`.")
            t = read(e["file"])
            old = f"<!-- exchange: {n} | id: {e['id']} | kind: {e['kind']} | label: {e['label']} |"
            new = f"<!-- exchange: {n} | id: {e['id']} | kind: {e['kind']} | label: player-confirmed |"
            write(e["file"], t.replace(old, new, 1))
            commit_and_push(f"Exchange {n:04d} confirmed by the player")
            return
    raise Stop(f"No exchange {n:04d}.")


def cmd_review(n, note):
    """Record the player's own decision on a needs-review exchange. The text is never changed."""
    for e in all_entries():
        if e["head"] == n:
            if e.get("label") != "needs-review":
                raise Stop(f"Exchange {n:04d} is labelled {e.get('label')}, not needs-review.")
            t = read(e["file"])
            old = f"<!-- exchange: {n} | id: {e['id']} | kind: {e['kind']} | label: needs-review |"
            new = f"<!-- exchange: {n} | id: {e['id']} | kind: {e['kind']} | label: player-reviewed |"
            t = t.replace(old, new, 1)
            if "\n### Player Reviews\n" not in t:
                t = t.rstrip("\n") + "\n\n### Player Reviews\n\n> Append-only. The player's decisions on exchanges marked " \
                    "REVIEW REQUIRED. A review is not proof that missing text was recovered.\n\n"
            t = t.rstrip("\n") + f"\n- Exchange {n:04d} ({now()}): {note}\n"
            write(e["file"], t)
            commit_and_push(f"Exchange {n:04d} reviewed by the player")
            return
    raise Stop(f"No exchange {n:04d}.")


def possible_gap(reason, none_lost):
    """Record that exchanges after the last save may be missing. Never reconstructs anything."""
    try:
        rel = current_chapter()
    except Stop:
        return None
    if not os.path.exists(path(rel)):
        return None
    after = f"{last_saved():04d}"
    note = (f"{POSSIBLE_GAP_TAG} Local capture state was missing or inconsistent at {now()} ({reason}). "
            f"Exchanges played after Exchange {after} may not have been captured; their number and content "
            "are unknown. Nothing has been reconstructed.")
    if none_lost:
        note += (f"\n> The player stated that no exchange was played after Exchange {after}. "
                 "This could not be verified.")
    insert(rel, f"<!-- recovery | marker-id: recovery:{now()} | after exchange: {after} | {reason} -->\n\n{note}\n\n")
    update_markers(rel, last_saved())
    return rel


def cmd_recover(none_lost):
    """Player-guided recovery when the session marker and the local capture state disagree."""
    problems = capture_problems()
    if not problems:
        raise Stop("Local capture state is consistent; nothing to recover.")
    if load_buffer():
        print(f"Saving {len(load_buffer())} captured record(s) found in .capture/ first.")
        transfer()
        archive_buffer()
    rel = possible_gap(capture_issue(), none_lost)
    stop_capture()
    s = session()
    if s["status"] == "active" and s["branch"] != branch():
        print(f"The session marker belongs to {s['branch']} and is left unchanged; use FORCE UNLOCK only if "
              "the player confirms that session is over.")
    else:
        set_session("paused", None, "recovered after lost or inconsistent capture state")
    if not check():
        raise Stop("Check failed after recovery; nothing committed.")
    commit_and_push(f"Recovery: possible gap after exchange {last_saved():04d}" if rel else "Recovery: session paused")
    print("Capture OFF and session paused. " + (f"A possible-gap note was added to {rel}. " if rel else "")
          + "Start again with PLAY; any text the player pastes is recorded as player-supplied and unverified.")


def cmd_sync():
    git("fetch", "-q", "origin", "main")
    ff = subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"], cwd=ROOT)
    if ff.returncode == 0:
        git("merge", "--ff-only", "origin/main")
        print("Fast-forwarded to origin/main.")
        return
    # A pull request merged with a merge commit leaves this branch diverged from main even when
    # main already holds all of its work. Bring main's merge commits in with a merge (never a
    # reset or force-push), refusing on uncommitted changes and aborting on any conflict.
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        raise Stop("Uncommitted changes: SAVE or commit them before sync.")
    r = git("merge", "--no-edit", "-q", "origin/main", check=False)
    if r.returncode != 0:
        git("merge", "--abort", check=False)
        raise Stop("Merging origin/main would conflict; nothing was changed. Ask the player how to proceed.")
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    git("push", "-q", "origin", branch)
    print("Merged origin/main into this branch (it had diverged after a merged pull request) and pushed.")


def cmd_force_unlock(none_lost):
    s = session()
    rel = None
    if s["status"] == "active":
        rel = possible_gap(f"force unlock of a session marked active on {s['branch']} since {s['since']}", none_lost)
    stop_capture()
    set_session("inactive", None, "force-unlocked on the player's instruction")
    commit_and_push("Session marker: force-unlocked by the player" + (", possible gap recorded" if rel else ""))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    try:
        if cmd == "status":
            return 0 if cmd_status() else 1
        if cmd == "check":
            return 0 if check() else 1
        if cmd == "save":
            cmd_save()
        elif cmd == "play":
            cmd_play(args)
        elif cmd == "pause":
            cmd_pause()
        elif cmd == "end-chapter":
            cmd_end_chapter()
        elif cmd == "scene" and args:
            cmd_scene(" ".join(args))
        elif cmd == "confirm" and args and args[0].isdigit():
            cmd_confirm(int(args[0]))
        elif cmd == "review" and len(args) >= 2 and args[0].isdigit():
            cmd_review(int(args[0]), " ".join(args[1:]))
        elif cmd == "recover":
            cmd_recover("--none-lost" in args)
        elif cmd == "sync":
            cmd_sync()
        elif cmd == "integrity":
            return 0 if cmd_integrity() else 1
        elif cmd == "propose" and len(args) == 2:
            cmd_propose(args[0], args[1])
        elif cmd == "apply" and len(args) == 1:
            cmd_apply(args[0])
        elif cmd == "authorize" and len(args) >= 3:
            cmd_authorize(args[0], args[1], args[2:])
        elif cmd == "revoke":
            cmd_revoke()
        elif cmd == "force-unlock":
            cmd_force_unlock("--none-lost" in args)
        elif cmd == "anchor" and args:
            cmd_anchor(" ".join(args))
        elif cmd == "loop" and args:
            cmd_loop(" ".join(args))
        else:
            print(__doc__)
            return 2
    except Stop as e:
        print("STOP  " + str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
