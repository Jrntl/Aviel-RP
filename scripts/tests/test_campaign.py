#!/usr/bin/env python3
"""Automated tests for scripts/campaign.py and .claude/hooks/capture.py.

Every test runs in a throwaway copy of the repository with a local bare
remote, inside a temporary directory (set TMPDIR to choose where). Nothing
touches the real campaign files, the real .capture/ buffer, or origin.

Run: python3 scripts/tests/test_campaign.py
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILTIN_STOP_HOOK = os.path.expanduser("~/.claude/stop-hook-git-check.sh")


def sh(cmd, cwd, env=None, check=True, stdin=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, input=stdin, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"{cmd} failed:\n{r.stdout}\n{r.stderr}")
    return r


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="campaign-test-")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.work = os.path.join(self.tmp, "work")
        sh(["git", "init", "-q", "--bare", "-b", "main", self.remote], self.tmp)
        shutil.copytree(REPO, self.work, ignore=shutil.ignore_patterns(".git", ".capture", "__pycache__"))
        # The tests start from a blank table: Session Zero undecided and the infrastructure off, whatever the
        # real campaign has decided since.
        rules = os.path.join(self.work, "world", "rules.md")
        with open(rules, encoding="utf-8") as f:
            t = f.read()
        t = re.sub(r"\| Yes \| Decided[^|]*\|", "| Yes | Undecided |", t)
        t = re.sub(r"\*\*Campaign infrastructure deployed:\*\*.*", "**Campaign infrastructure deployed:** No", t)
        t = re.sub(r"\*\*OOC in transcripts[^*]*:\*\*.*", "**OOC in transcripts:** one-line markers", t)
        with open(rules, "w", encoding="utf-8") as f:
            f.write(t)
        self.env = dict(os.environ, CAMPAIGN_ROOT=self.work, CLAUDE_PROJECT_DIR=self.work,
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@t")
        g = lambda *a: sh(["git", *a], self.work, self.env)
        g("init", "-q", "-b", "main")
        g("config", "commit.gpgsign", "false")
        g("remote", "add", "origin", self.remote)
        g("add", "-A")
        g("commit", "-q", "-m", "base")
        g("push", "-q", "-u", "origin", "main")
        g("checkout", "-q", "-b", "claude/test-session")
        g("push", "-q", "-u", "origin", "claude/test-session")
        self.dossier = self.digest("player/character.md")
        self.n = 0

    def tearDown(self):
        self.assertEqual(self.digest("player/character.md"), self.dossier, "player/character.md changed")
        shutil.rmtree(self.tmp, ignore_errors=True)

    # helpers
    def digest(self, rel):
        with open(os.path.join(self.work, rel), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def git(self, *a, check=True):
        return sh(["git", *a], self.work, self.env, check=check)

    def cp(self, *a, check=False):
        return sh([sys.executable, os.path.join(self.work, "scripts", "campaign.py"), *a], self.work, self.env, check=check)

    def hook(self, event, **payload):
        payload.setdefault("session_id", "s1")
        payload.setdefault("cwd", self.work)
        return sh([sys.executable, os.path.join(self.work, ".claude", "hooks", "capture.py"), event],
                  self.work, self.env, stdin=json.dumps(payload))

    def exchange(self, player, gm, pid=None, **extra):
        self.n += 1
        pid = pid or f"p{self.n}"
        self.hook("user-prompt", prompt=player, prompt_id=pid)
        self.hook("stop", prompt_id=pid, last_assistant_message=gm, stop_hook_active=False, **extra)
        return pid

    def read(self, rel):
        with open(os.path.join(self.work, rel), encoding="utf-8") as f:
            return f.read()

    def write(self, rel, text):
        with open(os.path.join(self.work, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def enable(self):
        t = self.read("world/rules.md")
        t = re.sub(r"\| Yes \| (Undecided|Awaiting dossier) \|", "| Yes | **Decided** (test) |", t)
        t = t.replace("**Campaign infrastructure deployed:** No", "**Campaign infrastructure deployed:** Yes")
        self.write("world/rules.md", t)
        self.git("commit", "-qam", "test: enable")
        self.git("push", "-q")

    def start(self):
        self.enable()
        r = self.cp("play", "--new-chapter")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def entries(self):
        sys.path.insert(0, os.path.join(self.work, "scripts"))
        os.environ["CAMPAIGN_ROOT"] = self.work
        import importlib
        import campaign
        importlib.reload(campaign)
        sys.path.pop(0)
        return campaign.all_entries()

    def remote_file(self, rel, ref="claude/test-session"):
        return sh(["git", "--git-dir", self.remote, "show", f"{ref}:{rel}"], self.tmp).stdout


class TestCaptureOff(Sandbox):
    def test_hooks_inert_without_play(self):
        self.exchange("Hello", "Hi")
        self.hook("post-compact", trigger="auto")
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture")))

    def test_play_refused_until_deployed_and_session_zero_done(self):
        r = self.cp("play", "--new-chapter")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Session Zero incomplete", r.stdout)
        self.assertIn("not deployed", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))
        self.assertFalse(os.path.exists(os.path.join(self.work, "chapters", "chapter-001.md")))

    def test_real_repo_initial_check_passes(self):
        self.assertEqual(self.cp("check").returncode, 0)


class TestPlay(Sandbox):
    def test_play_sets_marker_and_pushes_before_capture(self):
        self.start()
        self.assertIn("**Status:** active", self.read("campaign/session.md"))
        self.assertIn("**Status:** active", self.remote_file("campaign/session.md"))
        self.assertIn("**Branch:** claude/test-session", self.remote_file("campaign/session.md"))
        self.assertTrue(os.path.exists(os.path.join(self.work, "chapters", "chapter-001.md")))
        self.assertIn("<Title>", self.read("chapters/chapter-001.md"))

    def test_save_numbers_commits_pushes_and_round_trips_exactly(self):
        self.start()
        tricky_p = "I open the door.\n\n> quoted line\n**GM:**\n  indented\néè — dragons"
        tricky_g = "The hinges groan.\n\n### not a scene\n> a quote in narration\n\n\nTrailing blank lines kept.\n\n"
        self.exchange(tricky_p, tricky_g)
        self.exchange("Second", "Reply two")
        r = self.cp("save")
        self.assertEqual(r.returncode, 0, r.stdout)
        es = self.entries()
        self.assertEqual([e["head"] for e in es], [1, 2])
        self.assertEqual(es[0]["player"], tricky_p)
        self.assertEqual(es[0]["gm"], tricky_g)
        self.assertEqual(es[0]["label"], "captured")
        self.assertIn("**Last saved exchange:** 2", self.read("campaign/state.md"))
        self.assertIn("#### Exchange 0002", self.remote_file("chapters/chapter-001.md"))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "buffer.jsonl")))
        self.assertEqual(self.cp("check").returncode, 0)

    def test_duplicate_stop_becomes_one_exchange_with_parts(self):
        self.start()
        self.hook("user-prompt", prompt="Go", prompt_id="x1")
        self.hook("stop", prompt_id="x1", last_assistant_message="Part one", stop_hook_active=False)
        self.hook("stop", prompt_id="x1", last_assistant_message="Part two", stop_hook_active=True)
        self.cp("save", check=True)
        es = self.entries()
        self.assertEqual(len(es), 1)
        self.assertIn("Part one", es[0]["gm"])
        self.assertIn("part 2, continuation after a Stop hook", es[0]["gm"])
        self.assertEqual(self.cp("check").returncode, 0)

    def test_save_is_idempotent_when_buffer_replayed(self):
        self.start()
        self.exchange("A", "B")
        self.cp("save", check=True)
        cap = os.path.join(self.work, ".capture")
        shutil.copy(os.path.join(cap, "archive.jsonl"), os.path.join(cap, "buffer.jsonl"))
        self.cp("save", check=True)
        self.assertEqual(len(self.entries()), 1)
        self.assertEqual(self.cp("check").returncode, 0)

    def test_interrupt_and_api_error_become_gaps(self):
        self.start()
        self.hook("user-prompt", prompt="I draw my sword", prompt_id="i1")   # interrupted: no Stop
        self.exchange("I wait", "Silence")
        self.hook("user-prompt", prompt="I run", prompt_id="f1")
        self.hook("stop-failure", prompt_id="f1", error="rate_limit")
        self.exchange("Again", "Fine")
        self.cp("save", check=True)
        es = self.entries()
        self.assertEqual([e["kind"] for e in es], ["gap", "transcribed", "gap", "transcribed"])
        self.assertEqual(es[0]["player"], "I draw my sword")
        self.assertIn("[GAP — NOT VERBATIM]", es[0]["block"])
        self.assertIn("rate_limit", es[2]["block"])
        self.assertIn("Exchanges 0001, 0003", self.read("chapters/chapter-001.md"))
        self.assertEqual(self.cp("check").returncode, 0)

    def test_ooc_and_commands_are_markers(self):
        self.start()
        self.exchange("((brb, phone))", "OK")
        self.exchange("SAVE", "Saved.")
        self.exchange("OOC: how far is it?", "About a day.")
        self.cp("save", check=True)
        es = self.entries()
        self.assertEqual([e["kind"] for e in es], ["ooc", "control", "ooc"])
        text = self.read("chapters/chapter-001.md")
        self.assertNotIn("brb, phone", text)
        self.assertNotIn("About a day", text)
        self.assertEqual(self.cp("check").returncode, 0)

    def test_compaction_marker_keeps_numbering(self):
        self.start()
        self.exchange("One", "1")
        self.hook("post-compact", trigger="auto", compact_summary="secret summary text")
        self.exchange("Two", "2")
        self.cp("save", check=True)
        text = self.read("chapters/chapter-001.md")
        self.assertIn("context compaction (auto)", text)
        self.assertNotIn("secret summary text", text)
        self.assertEqual([e["head"] for e in self.entries()], [1, 2])

    def test_jsonl_cross_check_labels(self):
        self.start()
        tpath = os.path.join(self.tmp, "t.jsonl")
        lines = [
            {"type": "user", "promptId": "j1", "message": {"role": "user", "content": "Look"}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "You see a gate."}]}},
            {"type": "user", "promptId": "j2", "message": {"role": "user", "content": "Enter"}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "It is locked!"}]}},
        ]
        open(tpath, "w").write("\n".join(json.dumps(l) for l in lines) + "\n")
        self.exchange("Look", "You see a gate.", pid="j1", transcript_path=tpath)
        self.exchange("Enter", "It is locked.", pid="j2", transcript_path=tpath)
        self.cp("save", check=True)
        self.assertEqual([e["label"] for e in self.entries()], ["jsonl-match", "unverified"])

    def test_confirm_label(self):
        self.start()
        self.exchange("A", "B")
        self.cp("save", check=True)
        self.cp("confirm", "1", check=True)
        self.assertEqual(self.entries()[0]["label"], "player-confirmed")
        self.assertEqual(self.cp("check").returncode, 0)

    def test_pause_marks_paused_turns_capture_off(self):
        self.start()
        self.exchange("A", "B")
        r = self.cp("pause")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Do not merge", r.stdout)
        self.assertIn("**Status:** paused", self.remote_file("campaign/session.md"))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))
        self.exchange("after pause", "not captured")
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "buffer.jsonl")))
        self.assertEqual(len(self.entries()), 1)

    def test_end_chapter(self):
        self.start()
        self.exchange("A", "B")
        self.cp("end-chapter", check=True)
        self.assertIn("**Status:** complete", self.read("chapters/chapter-001.md"))
        self.assertIn("**Current chapter:** none", self.read("campaign/session.md"))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))


class TestCheck(Sandbox):
    def saved(self, k=3):
        self.start()
        for i in range(k):
            self.exchange(f"P{i}", f"G{i}")
        self.cp("save", check=True)
        return self.read("chapters/chapter-001.md")

    def test_detects_edited_text(self):
        t = self.saved()
        self.write("chapters/chapter-001.md", t.replace("G1", "G1 (tidied)"))
        r = self.cp("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no longer matches its saved hash", r.stdout)

    def test_detects_missing_entry(self):
        t = self.saved()
        s = t.index("#### Exchange 0002")
        e = t.index("#### Exchange 0003")
        self.write("chapters/chapter-001.md", t[:s] + t[e:])
        r = self.cp("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("expected exchange 0002", r.stdout)

    def test_detects_duplicate_entry(self):
        t = self.saved()
        s = t.index("#### Exchange 0002")
        e = t.index("#### Exchange 0003")
        self.write("chapters/chapter-001.md", t[:e] + t[s:e] + t[e:])
        r = self.cp("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("duplicate id", r.stdout)

    def test_detects_state_marker_mismatch(self):
        self.saved()
        st = self.read("campaign/state.md").replace("**Last saved exchange:** 3", "**Last saved exchange:** 5")
        self.write("campaign/state.md", st)
        self.assertIn("Last saved exchange is 5", self.cp("check").stdout)

    def test_detects_timeline_leak(self):
        self.write("chronicle/timeline.md", self.read("chronicle/timeline.md") + "| 298 AC | 3 | x | y | 001 | No |\n")
        self.assertEqual(self.cp("check").returncode, 1)


class TestPreflight(Sandbox):
    def test_stops_on_unmerged_campaign_branch(self):
        other = os.path.join(self.tmp, "other")
        sh(["git", "clone", "-q", self.remote, other], self.tmp)
        g = lambda *a: sh(["git", *a], other, self.env)
        g("checkout", "-q", "-b", "claude/old-session")
        open(os.path.join(other, "chapters", "chapter-001.md"), "w").write("x")
        g("add", "-A")
        g("commit", "-qm", "unmerged play")
        g("push", "-q", "origin", "claude/old-session")
        r = self.cp("status")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Unmerged campaign changes on origin/claude/old-session", r.stdout)

    def test_ignores_merged_and_non_campaign_branches(self):
        other = os.path.join(self.tmp, "other")
        sh(["git", "clone", "-q", self.remote, other], self.tmp)
        g = lambda *a: sh(["git", *a], other, self.env)
        g("checkout", "-q", "-b", "claude/tooling")
        open(os.path.join(other, "notes.txt"), "w").write("x")
        g("add", "-A")
        g("commit", "-qm", "tooling only")
        g("push", "-q", "origin", "claude/tooling")
        r = self.cp("status")
        self.assertNotIn("claude/tooling", r.stdout)

    def test_stops_when_behind_main(self):
        other = os.path.join(self.tmp, "other")
        sh(["git", "clone", "-q", self.remote, other], self.tmp)
        open(os.path.join(other, "notes.txt"), "w").write("x")
        sh(["git", "add", "-A"], other, self.env)
        sh(["git", "commit", "-qm", "main moved"], other, self.env)
        sh(["git", "push", "-q", "origin", "main"], other, self.env)
        self.assertIn("does not contain the latest origin/main", self.cp("status").stdout)
        self.cp("sync", check=True)
        self.assertNotIn("does not contain", self.cp("status").stdout)

    def test_stops_when_marker_active_elsewhere(self):
        t = self.read("campaign/session.md").replace("**Status:** inactive", "**Status:** active").replace(
            "**Branch:** —", "**Branch:** claude/someone-else")
        self.write("campaign/session.md", t)
        self.git("commit", "-qam", "marker")
        r = self.cp("status")
        self.assertIn("marked active on claude/someone-else", r.stdout)
        self.assertIn("FORCE UNLOCK", r.stdout)
        self.cp("force-unlock", check=True)
        self.assertNotIn("marked active", self.cp("status").stdout)

    def test_stops_on_dirty_tree(self):
        self.write("campaign/state.md", self.read("campaign/state.md") + "\n")
        self.assertIn("Uncommitted campaign changes", self.cp("status").stdout)

    def test_refuses_to_commit_on_main(self):
        self.git("checkout", "-q", "main")
        r = self.cp("save")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Refusing to commit on main", r.stdout)

    def test_second_session_refused_after_first_plays(self):
        self.start()
        other = os.path.join(self.tmp, "other")
        sh(["git", "clone", "-q", self.remote, other], self.tmp)
        sh(["git", "checkout", "-q", "-b", "claude/second"], other, self.env)
        env2 = dict(self.env, CAMPAIGN_ROOT=other, CLAUDE_PROJECT_DIR=other)
        r = sh([sys.executable, os.path.join(other, "scripts", "campaign.py"), "play", "--new-chapter"], other, env2, check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("origin/claude/test-session", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(other, ".capture", "mode")))


def jsonl(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(l) for l in lines) + "\n")


def prompt(pid, text):
    return {"type": "user", "promptId": pid, "message": {"role": "user", "content": text}}


def say(*texts):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": x} for x in texts]}}


TOOL = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {}}]}}
RESULT = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}


class TestReq1PreToolText(Sandbox):
    """Requirement 1: visible text before a tool call that the final-block capture lacks."""

    def test_pre_tool_text_flags_needs_review_and_is_not_copied(self):
        self.start()
        tpath = os.path.join(self.tmp, "t.jsonl")
        jsonl(tpath, [prompt("r1", "Look"), say("Let me check the records."), TOOL, RESULT, say("You see a gate.")])
        self.exchange("Look", "You see a gate.", pid="r1", transcript_path=tpath)
        r = self.cp("save")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("needs the player's review", r.stdout)
        e = self.entries()[0]
        self.assertEqual(e["label"], "needs-review")
        self.assertEqual(e["gm"], "You see a gate.")  # captured text kept exactly
        self.assertIn("[REVIEW REQUIRED — NOT FULLY VERIFIED]", e["block"])
        self.assertIn("1 more text block(s) in this turn (25 characters)", e["block"])
        self.assertNotIn("Let me check the records.", self.read("chapters/chapter-001.md"))  # never copied in
        c = self.cp("check")
        self.assertEqual(c.returncode, 0, c.stdout)
        self.assertIn("needs the player's review", c.stdout)

    def test_confirm_refused_and_review_keeps_it_unverified(self):
        self.start()
        tpath = os.path.join(self.tmp, "t.jsonl")
        jsonl(tpath, [prompt("r1", "Look"), say("Checking."), TOOL, RESULT, say("A gate.")])
        self.exchange("Look", "A gate.", pid="r1", transcript_path=tpath)
        self.cp("save", check=True)
        r = self.cp("confirm", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cannot be confirmed as verbatim", r.stdout)
        self.cp("review", "1", "The", "missing", "line", "was", "technical.", check=True)
        e = self.entries()[0]
        self.assertEqual(e["label"], "player-reviewed")
        text = self.read("chapters/chapter-001.md")
        self.assertIn("### Player Reviews", text)
        self.assertIn("Exchange 0001", text.split("### Player Reviews")[1])
        self.assertIn("The missing line was technical.", text)
        self.assertIn("A review is not proof that missing text was recovered", text)
        self.assertEqual(self.cp("check").returncode, 0)
        self.assertEqual(self.cp("review", "1", "again").returncode, 1)  # only needs-review entries

    def test_single_final_block_still_jsonl_match(self):
        self.start()
        tpath = os.path.join(self.tmp, "t.jsonl")
        jsonl(tpath, [prompt("r1", "Look"), TOOL, RESULT, say("A gate.")])
        self.exchange("Look", "A gate.", pid="r1", transcript_path=tpath)
        self.cp("save", check=True)
        self.assertEqual(self.entries()[0]["label"], "jsonl-match")

    def test_without_transcript_stays_captured_and_warns(self):
        self.start()
        self.exchange("Look", "A gate.", transcript_path=os.path.join(self.tmp, "missing.jsonl"))
        r = self.cp("save")
        self.assertIn("could not be checked", r.stdout)
        self.assertEqual(self.entries()[0]["label"], "captured")


class TestReq2Continuation(Sandbox):
    """Requirement 2: text written after a Stop hook block."""

    def test_continuation_kept_exactly_separated_and_flagged(self):
        self.start()
        tpath = os.path.join(self.tmp, "t.jsonl")
        feedback = {"type": "user", "promptId": "c1", "isMeta": True, "message": {"content": "Stop hook feedback"}}
        jsonl(tpath, [prompt("c1", "Go"), say("The road bends."), feedback, say("Committed the files.")])
        self.hook("user-prompt", prompt="Go", prompt_id="c1")
        self.hook("stop", prompt_id="c1", last_assistant_message="The road bends.", stop_hook_active=False,
                  transcript_path=tpath)
        self.hook("stop", prompt_id="c1", last_assistant_message="Committed the files.", stop_hook_active=True,
                  transcript_path=tpath)
        self.cp("save", check=True)
        e = self.entries()[0]
        self.assertEqual(e["label"], "needs-review")
        self.assertTrue(e["gm"].startswith("The road bends.\n\n**GM — part 2, continuation after a Stop hook"))
        self.assertTrue(e["gm"].endswith("\n\nCommitted the files."))
        self.assertIn("may be technical text rather than narration; the player decides", e["block"])
        self.assertNotIn("more text block", e["block"])  # the meta feedback entry did not end the turn early
        self.assertEqual(self.cp("check").returncode, 0)


class TestReq3GapNote(Sandbox):
    def test_gap_note_mentions_partial_visible_text(self):
        self.start()
        self.hook("user-prompt", prompt="I draw my sword", prompt_id="g1")
        self.exchange("I wait", "Silence")
        self.cp("save", check=True)
        block = self.entries()[0]["block"]
        self.assertIn("[GAP — NOT VERBATIM]", block)
        self.assertIn("may have been visible in the app, but it was not captured", block)
        self.assertIn("has not been reconstructed", block)


class TestReq4Markers(Sandbox):
    def test_compaction_marker_not_repeated_on_replay(self):
        self.start()
        self.exchange("One", "1")
        self.hook("post-compact", trigger="manual")
        self.exchange("Two", "2")
        self.cp("save", check=True)
        cap = os.path.join(self.work, ".capture")
        shutil.copy(os.path.join(cap, "archive.jsonl"), os.path.join(cap, "buffer.jsonl"))
        self.cp("save", check=True)
        self.assertEqual(self.read("chapters/chapter-001.md").count("context compaction (manual)"), 1)
        self.assertEqual(self.cp("check").returncode, 0)

    def test_legacy_compaction_record_not_repeated(self):
        self.start()
        cap = os.path.join(self.work, ".capture")
        rec = json.dumps({"kind": "compaction", "trigger": "manual", "time": "2026-10-29T20:15:35Z"})
        for _ in range(2):
            open(os.path.join(cap, "buffer.jsonl"), "w").write(rec + "\n")
            self.cp("save", check=True)
        self.assertEqual(self.read("chapters/chapter-001.md").count("context compaction (manual)"), 1)

    def test_check_detects_duplicate_markers(self):
        self.start()
        self.hook("post-compact", trigger="auto")
        self.exchange("One", "1")
        self.cp("save", check=True)
        t = self.read("chapters/chapter-001.md")
        line = next(l for l in t.splitlines() if l.startswith("<!-- context compaction"))
        self.write("chapters/chapter-001.md", t.replace(line, line + "\n\n" + line, 1))
        r = self.cp("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("duplicate context compaction marker", r.stdout)

    def test_check_detects_duplicate_legacy_markers(self):
        self.start()
        self.exchange("One", "1")
        self.cp("save", check=True)
        legacy = ("<!-- context compaction (manual) at 2026-10-29T20:15:35Z; later exchanges were captured "
                  "by hook, not copied from context -->\n\n")
        t = self.read("chapters/chapter-001.md")
        self.write("chapters/chapter-001.md", t.replace("#### Exchange 0001", legacy + legacy + "#### Exchange 0001", 1))
        self.assertIn("duplicate context compaction marker", self.cp("check").stdout)


class TestReq5Resume(Sandbox):
    """Requirement 5: a restart is caught from local state, without SessionStart."""

    def fake_reboot(self):
        p = os.path.join(self.work, ".capture", "state.json")
        st = json.load(open(p))
        st["boot_id"] = "boot-before-restart"
        json.dump(st, open(p, "w"))

    def test_hook_reminds_and_save_reruns_preflight(self):
        self.start()
        self.exchange("Before", "Reply before")
        self.fake_reboot()
        r1 = self.hook("user-prompt", prompt="After", prompt_id="a1")
        self.assertIn("the machine restarted since play started", r1.stdout)
        self.assertIn("campaign.py save", r1.stdout)
        r2 = self.hook("user-prompt", prompt="After again", prompt_id="a2")  # second prompt: no second marker
        self.assertIn("restarted", r2.stdout)
        st = self.cp("status")
        self.assertIn("The machine restarted since play started", st.stdout)
        self.write("campaign/state.md", self.read("campaign/state.md") + "\n")  # a due record update
        r = self.cp("save")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("RESUMED", r.stdout)
        text = self.read("chapters/chapter-001.md")
        self.assertEqual(text.count("<!-- session resumed"), 1)
        self.assertEqual([e["head"] for e in self.entries()], [1, 2])  # 0002 is the interrupted "After"
        self.assertNotIn("restarted", self.hook("user-prompt", prompt="Later", prompt_id="a3").stdout)

    def test_resume_preflight_stops_on_unmerged_branch(self):
        self.start()
        self.exchange("Before", "Reply before")
        other = os.path.join(self.tmp, "other")
        sh(["git", "clone", "-q", self.remote, other], self.tmp)
        sh(["git", "checkout", "-q", "-b", "claude/other"], other, self.env)
        open(os.path.join(other, "chapters", "chapter-009.md"), "w").write("x")
        sh(["git", "add", "-A"], other, self.env)
        sh(["git", "commit", "-qm", "other play"], other, self.env)
        sh(["git", "push", "-q", "origin", "claude/other"], other, self.env)
        self.fake_reboot()
        head = self.remote_head()
        r = self.cp("save")
        self.assertEqual(r.returncode, 1)
        self.assertIn("resume preflight failed", r.stdout)
        self.assertIn("Unmerged campaign changes on origin/claude/other", r.stdout)
        self.assertEqual(self.remote_head(), head)
        self.assertTrue(os.path.exists(os.path.join(self.work, ".capture", "buffer.jsonl")))  # nothing lost

    def test_hook_reminds_after_compaction(self):
        self.start()
        self.exchange("One", "1")
        self.hook("post-compact", trigger="auto")
        r = self.hook("user-prompt", prompt="Two", prompt_id="z2")
        self.assertIn("compacted since the last save", r.stdout)

    def remote_head(self):
        return sh(["git", "--git-dir", self.remote, "rev-parse", "claude/test-session"], self.tmp).stdout.strip()


class TestReq6Recovery(Sandbox):
    """Requirement 6: the pushed marker says play is active but local capture state is gone or wrong."""

    def lose_container(self):
        shutil.rmtree(os.path.join(self.work, ".capture"))

    def test_lost_capture_state_stops_everything(self):
        self.start()
        self.exchange("Saved one", "Reply one")
        self.cp("save", check=True)
        self.exchange("Unsaved", "Lost reply")
        self.lose_container()
        for cmd in (["status"], ["save"], ["play"], ["pause"], ["end-chapter"]):
            r = self.cp(*cmd)
            self.assertEqual(r.returncode, 1, (cmd, r.stdout))
            self.assertIn("Capture state inconsistent", r.stdout)
        self.assertIn("READY TO PLAY: NO", self.cp("status").stdout)
        self.assertIn("after Exchange 0001 may have been lost", self.cp("status").stdout)
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))

    def test_recover_records_possible_gap_and_pauses(self):
        self.start()
        self.exchange("Saved one", "Reply one")
        self.cp("save", check=True)
        self.lose_container()
        r = self.cp("recover")
        self.assertEqual(r.returncode, 0, r.stdout)
        text = self.read("chapters/chapter-001.md")
        self.assertIn("[POSSIBLE GAP — NOT VERBATIM]", text)
        self.assertIn("after Exchange 0001 may not have been captured", text)
        self.assertIn("possible gap after Exchange 0001", text)  # Transcript Status
        self.assertIn("**Status:** paused", self.remote_file("campaign/session.md"))
        self.assertEqual(self.cp("check").returncode, 0)
        self.assertEqual(len(self.entries()), 1)  # nothing reconstructed
        self.assertIn("REPOSITORY AND CAPTURE STATE: OK", self.cp("status").stdout)

    def test_player_statement_does_not_remove_the_gap(self):
        self.start()
        self.exchange("Saved one", "Reply one")
        self.cp("save", check=True)
        self.lose_container()
        self.cp("recover", "--none-lost", check=True)
        text = self.read("chapters/chapter-001.md")
        self.assertIn("[POSSIBLE GAP — NOT VERBATIM]", text)
        self.assertIn("The player stated that no exchange was played after Exchange 0001. This could not be verified.", text)

    def test_capture_on_with_inactive_marker_stops_and_recover_saves_buffer(self):
        self.start()
        self.exchange("Captured", "Reply")
        t = self.read("campaign/session.md").replace("**Status:** active", "**Status:** inactive")
        self.write("campaign/session.md", t)
        self.git("commit", "-qam", "marker changed elsewhere")
        r = self.cp("save")
        self.assertEqual(r.returncode, 1)
        self.assertIn("local capture is on, but the session marker says inactive", r.stdout)
        self.cp("recover", check=True)
        self.assertEqual([e["player"] for e in self.entries()], ["Captured"])  # the captured exchange is kept
        self.assertIn("[POSSIBLE GAP — NOT VERBATIM]", self.read("chapters/chapter-001.md"))
        self.assertEqual(self.cp("check").returncode, 0)

    def test_recover_leaves_another_sessions_marker_alone(self):
        self.start()
        t = self.read("campaign/session.md").replace("**Branch:** claude/test-session", "**Branch:** claude/elsewhere")
        self.write("campaign/session.md", t)
        self.git("commit", "-qam", "marker now names another session")
        r = self.cp("recover")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("left unchanged", r.stdout)
        self.assertIn("**Branch:** claude/elsewhere", self.read("campaign/session.md"))
        self.assertIn("**Status:** active", self.read("campaign/session.md"))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))

    def test_recover_refuses_when_consistent(self):
        self.start()
        r = self.cp("recover")
        self.assertEqual(r.returncode, 1)
        self.assertIn("nothing to recover", r.stdout)

    def test_force_unlock_of_active_session_records_possible_gap(self):
        self.start()
        self.exchange("One", "1")
        self.cp("save", check=True)
        t = self.read("campaign/session.md").replace("**Branch:** claude/test-session", "**Branch:** claude/old-container")
        self.write("campaign/session.md", t)
        self.git("commit", "-qam", "marker from an old container")
        self.lose_container()
        self.cp("force-unlock", check=True)
        self.assertIn("force unlock of a session marked active on claude/old-container",
                      self.read("chapters/chapter-001.md"))
        self.assertEqual(self.cp("check").returncode, 0)

    def test_check_detects_recovery_marker_without_note(self):
        self.start()
        self.exchange("One", "1")
        self.cp("save", check=True)
        self.lose_container()
        self.cp("recover", check=True)
        t = self.read("chapters/chapter-001.md")
        self.write("chapters/chapter-001.md", t.replace("> **[POSSIBLE GAP — NOT VERBATIM]**", "> note", 1))
        self.assertIn("recovery marker without its possible-gap note", self.cp("check").stdout)


class TestStatusOutput(Sandbox):
    def test_status_separates_repository_health_from_readiness(self):
        r = self.cp("status")
        self.assertEqual(r.returncode, 0)
        self.assertIn("REPOSITORY AND CAPTURE STATE: OK", r.stdout)
        self.assertIn("READY TO PLAY: NO - Session Zero incomplete", r.stdout)
        self.assertIn("not deployed", r.stdout)
        self.assertNotIn("RESULT: OK", r.stdout)
        self.enable()
        self.assertIn("READY TO PLAY: YES", self.cp("status").stdout)

    def test_status_stop_is_not_ready(self):
        self.write("campaign/state.md", self.read("campaign/state.md") + "\n")
        r = self.cp("status")
        self.assertEqual(r.returncode, 1)
        self.assertIn("REPOSITORY AND CAPTURE STATE: STOP", r.stdout)
        self.assertIn("READY TO PLAY: NO - repository or capture state has STOP items", r.stdout)


class GuardSandbox(Sandbox):
    def guard(self, tool, cwd=None, **inp):
        payload = {"tool_name": tool, "tool_input": inp, "cwd": cwd or self.work, "session_id": "s1"}
        r = sh([sys.executable, os.path.join(self.work, ".claude", "hooks", "guard.py")], self.work, self.env,
               stdin=json.dumps(payload))
        out = r.stdout.strip()
        return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "none"

    def bash(self, command, cwd=None):
        return self.guard("Bash", cwd=cwd, command=command)

    def path(self, rel):
        return os.path.join(self.work, rel)


class TestGuardEdits(GuardSandbox):
    """Protected files: Edit and Write tool calls."""

    def test_protected_edits_denied_others_untouched(self):
        for rel in ("player/character.md", "world/rules.md", "chapters/chapter-001.md", "campaign/session.md",
                    "campaign/state.md", "chronicle/timeline.md", "secrets/secrets.md", "CLAUDE.md",
                    ".claude/settings.json", "scripts/campaign.py", ".capture/mode", ".capture/auth/grants.json"):
            self.assertEqual(self.guard("Edit", file_path=self.path(rel)), "deny", rel)
        self.assertEqual(self.guard("Write", file_path=self.path("characters/new-npc.md")), "none")
        self.assertEqual(self.guard("Write", file_path=os.path.join(self.tmp, "outside.txt")), "none")
        link = os.path.join(self.tmp, "link-to-dossier.md")
        os.symlink(self.path("player/character.md"), link)
        self.assertEqual(self.guard("Write", file_path=link), "deny")  # a symlink does not hide the target

    def test_gm_records_writable_only_during_play(self):
        self.assertEqual(self.guard("Edit", file_path=self.path("campaign/state.md")), "deny")
        self.start()
        for rel in ("campaign/state.md", "chronicle/timeline.md", "secrets/secrets.md"):
            self.assertEqual(self.guard("Edit", file_path=self.path(rel)), "none", rel)
        for rel in ("player/character.md", "world/canon.md", "campaign/session.md", "chapters/chapter-001.md"):
            self.assertEqual(self.guard("Edit", file_path=self.path(rel)), "deny", rel)
        self.cp("pause", check=True)
        self.assertEqual(self.guard("Edit", file_path=self.path("campaign/state.md")), "deny")


class TestGuardBash(GuardSandbox):
    """Protected files: shell commands, including indirect writes."""

    def test_direct_writes_denied(self):
        for cmd in ("echo x > world/rules.md", "echo x >> CLAUDE.md", "cd world && echo x > rules.md",
                    "(cd /tmp); echo x > chapters/chapter-001.md", "sed -i 's/a/b/' player/character.md",
                    "cp /tmp/x player/character.md", "mv /tmp/x scripts/campaign.py", "echo x | tee secrets/s.md",
                    "dd if=/dev/zero of=world/canon.md", "touch .claude/new", f"echo x > {self.work}/world/rules.md",
                    "git checkout -- world/rules.md", "git restore CLAUDE.md", "git stash", "git -C . reset world",
                    "rm player/character.md", "cat $(echo x) > world/rules.md"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_indirect_or_unresolvable_writes_ask(self):
        script = os.path.join(self.tmp, "w.py")
        for cmd in ("python3 -c 'open(\"world/rules.md\", \"w\")'", "python3 - <<EOF\nopen('x','w')\nEOF",
                    f"python3 {script}", "bash ./tools/run.sh", "echo x > $TARGET", "cp /tmp/x world/*",
                    "find . -name '*.md' -exec sed -i s/a/b/ {} +", "ls | xargs rm", "unknownbin --flag",
                    "CAMPAIGN_ROOT=/tmp python3 scripts/campaign.py save", "cd $DIR && echo x > a",
                    "awk '{print > \"world/rules.md\"}' f"):
            self.assertEqual(self.bash(cmd), "ask", cmd)
        # the same commands outside the repository still ask: code can reach any path
        self.assertEqual(self.bash(f"python3 {script}", cwd=self.tmp), "ask")

    def test_safe_commands_and_campaign_tool_pass(self):
        for cmd in ("git status && git log --oneline -3 && git diff", "cat CLAUDE.md | grep -n Session",
                    "ls 2>/dev/null | head", "python3 scripts/campaign.py status", "python3 scripts/campaign.py save",
                    "python3 scripts/campaign.py check", "python3 scripts/campaign.py propose world/rules.md /tmp/x",
                    "TMPDIR=/tmp python3 -W ignore scripts/tests/test_campaign.py", "python3 -m py_compile scripts/campaign.py",
                    "echo x > /tmp/out.txt", f"cd {self.tmp} && echo x > notes.txt", "git push -u origin claude/test-session",
                    "git fetch -q origin", "sha256sum player/character.md"):
            self.assertEqual(self.bash(cmd), "none", cmd)

    def test_strictest_decision_wins_across_a_compound_command(self):
        for cmd in ("python3 -c pass && echo x > world/rules.md", "echo x > $LOG; cp /tmp/x player/character.md",
                    "unknownbin; git checkout -- CLAUDE.md", "cp /tmp/x world/rules.md > $LOG",
                    "python3 -c pass | tee chapters/chapter-001.md"):
            self.assertEqual(self.bash(cmd), "deny", cmd)
        self.write("world/rules.md", self.read("world/rules.md") + "\n")
        self.assertEqual(self.bash("python3 -c pass && git add -A && git commit -m x"), "deny")
        self.git("checkout", "--", "world/rules.md")
        self.assertEqual(self.bash("cd /tmp && python3 -c pass"), "ask")  # nothing to deny: still asks

    def test_apply_and_authorize_always_ask(self):
        for cmd in ("python3 scripts/campaign.py apply 0123456789ab",
                    f"python3 {self.work}/scripts/campaign.py authorize 10 fix scripts/",
                    "cd scripts && python3 campaign.py apply 0123456789ab"):
            self.assertEqual(self.bash(cmd), "ask", cmd)

    def test_commit_blocked_while_protected_files_have_unauthorized_changes(self):
        self.assertEqual(self.bash("git add -A && git commit -m x"), "none")  # clean tree
        self.write("world/rules.md", self.read("world/rules.md") + "\n")
        self.assertEqual(self.bash("git commit -am x"), "deny")
        self.assertEqual(self.bash("git add world/rules.md"), "deny")
        self.cp("authorize", "10", "test grant", "world/", check=True)
        self.assertEqual(self.bash("git commit -am x"), "none")


class TestAuthorization(GuardSandbox):
    """Grants: explicit, narrow, expiring; proposals: one change, single use."""

    def test_grant_is_scoped_and_expires(self):
        r = self.cp("authorize", "5", "fix a script", "scripts/")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.guard("Write", file_path=self.path("scripts/new_tool.py")), "none")
        self.assertEqual(self.guard("Write", file_path=self.path("world/rules.md")), "deny")
        self.assertEqual(self.guard("Write", file_path=self.path("player/character.md")), "deny")
        p = os.path.join(self.work, ".capture", "auth", "grants.json")
        grants = json.load(open(p))
        grants[0]["expires"] = 0
        json.dump(grants, open(p, "w"))
        self.assertEqual(self.guard("Write", file_path=self.path("scripts/new_tool.py")), "deny")

    def test_grant_refuses_dossier_store_long_and_root(self):
        for args in (["10", "x", "player/character.md"], ["10", "x", "player/"], ["10", "x", ".capture/auth/"],
                     ["10", "x", ".capture/"], ["121", "x", "scripts/"], ["10", "x", "."], ["10", "x", "README.md"]):
            r = self.cp("authorize", *args)
            self.assertEqual(r.returncode, 1, (args, r.stdout))
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "auth", "grants.json")))

    def test_revoke_ends_grants_and_later_changes_are_unauthorized(self):
        self.cp("authorize", "10", "edit rules", "world/rules.md", check=True)
        self.write("world/rules.md", self.read("world/rules.md") + "\n")
        self.assertEqual(self.cp("integrity").returncode, 0)
        self.cp("revoke", check=True)
        r = self.cp("integrity")
        self.assertEqual(r.returncode, 1)
        self.assertIn("world/rules.md changed without authorization", r.stdout)

    def proposal(self, target, content):
        src = os.path.join(self.tmp, "proposal.txt")
        open(src, "w", encoding="utf-8").write(content)
        r = self.cp("propose", target, src)
        self.assertEqual(r.returncode, 0, r.stdout)
        return re.search(r"PROPOSAL ([0-9a-f]{12})", r.stdout).group(1), r.stdout

    def test_propose_apply_is_single_use_committed_and_logged(self):
        new = self.read("world/rules.md").rstrip("\n") + "\n- **Sandbox decision:** lethal\n"
        pid, out = self.proposal("world/rules.md", new)
        self.assertIn("+- **Sandbox decision:** lethal", out)
        self.assertNotEqual(self.read("world/rules.md"), new)  # nothing written before apply
        self.cp("apply", pid, check=True)
        self.assertEqual(self.read("world/rules.md"), new)
        self.assertIn("**Sandbox decision:** lethal", self.remote_file("world/rules.md"))
        self.assertIn(pid, self.remote_file("campaign/changes.md"))
        self.assertEqual(self.cp("apply", pid).returncode, 1)  # single use
        self.assertEqual(self.cp("integrity").returncode, 0)

    def test_dossier_change_needs_content_approval_notice(self):
        new = self.read("player/character.md") + "\n<!-- sandbox-approved test line -->\n"
        pid, out = self.proposal("player/character.md", new)
        self.assertIn("CHARACTER DOSSIER: show the player this whole change", out)
        self.assertIn("+<!-- sandbox-approved test line -->", out)
        self.cp("apply", pid, check=True)
        self.assertEqual(self.read("player/character.md"), new)
        self.dossier = self.digest("player/character.md")  # the sandbox copy changed by an approved apply

    def test_apply_refuses_expired_or_outdated_proposals(self):
        pid, _ = self.proposal("world/rules.md", "one\n")
        pp = os.path.join(self.work, ".capture", "auth", "proposals", pid + ".json")
        prop = json.load(open(pp))
        prop["expires"] = 0
        json.dump(prop, open(pp, "w"))
        self.assertIn("expired", self.cp("apply", pid).stdout)
        pid, _ = self.proposal("world/rules.md", "two\n")
        self.write("world/rules.md", self.read("world/rules.md") + "\n")
        self.assertIn("changed after proposal", self.cp("apply", pid).stdout)
        self.assertNotEqual(self.read("world/rules.md"), "two\n")

    def test_chapter_proposals_may_only_change_end_notes(self):
        self.start()
        self.exchange("A", "B")
        self.cp("save", check=True)
        text = self.read("chapters/chapter-001.md")
        src = os.path.join(self.tmp, "c.md")
        open(src, "w").write(text.replace("\nB\n", "\nB (tidied)\n"))
        r = self.cp("propose", "chapters/chapter-001.md", src)
        self.assertEqual(r.returncode, 1)
        self.assertIn("append-only", r.stdout)
        pid, _ = self.proposal("chapters/chapter-001.md", text.replace("- **Where play stopped:**",
                                                                        "- **Where play stopped:** sandbox note"))
        self.cp("apply", pid, check=True)
        self.assertEqual(self.cp("check").returncode, 0)


class TestIntegrity(GuardSandbox):
    """Detection backstop, and the exceptions that keep normal play working."""

    def test_unauthorized_change_stops_status_save_and_play(self):
        self.enable()
        self.write("world/canon.md", self.read("world/canon.md") + "\nunapproved\n")
        head = sh(["git", "--git-dir", self.remote, "rev-parse", "claude/test-session"], self.tmp).stdout
        for cmd in (["status"], ["save"], ["play", "--new-chapter"]):
            r = self.cp(*cmd)
            self.assertEqual(r.returncode, 1, cmd)
            self.assertIn("world/canon.md changed without authorization", r.stdout)
        self.assertEqual(sh(["git", "--git-dir", self.remote, "rev-parse", "claude/test-session"], self.tmp).stdout, head)
        self.assertFalse(os.path.exists(os.path.join(self.work, ".capture", "mode")))

    def test_each_uncommitted_state_is_detected_and_blocks_git(self):
        """Untracked, modified and staged changes are caught; a commit made outside the guard is not."""
        states = {
            "untracked": lambda: self.write("scripts/probe.tmp", "x"),
            "modified": lambda: self.write("world/rules.md", self.read("world/rules.md") + "\n"),
            "staged": lambda: (self.write("CLAUDE.md", self.read("CLAUDE.md") + "\n"), self.git("add", "CLAUDE.md")),
        }
        for name, make in states.items():
            make()
            r = self.cp("integrity")
            self.assertEqual(r.returncode, 1, name)
            self.assertIn("changed without authorization", r.stdout, name)
            for cmd in ("status", "save"):
                self.assertEqual(self.cp(cmd).returncode, 1, (name, cmd))
            self.assertEqual(self.bash("git add -A"), "deny", name)
            self.assertEqual(self.bash("git commit -m x"), "deny", name)
            self.git("reset", "-q")
            self.git("checkout", "--", ".")
            if os.path.exists(self.path("scripts/probe.tmp")):
                os.remove(self.path("scripts/probe.tmp"))
        # limitation: integrity sees only uncommitted changes, so a commit made outside the guard passes it
        self.write("world/rules.md", self.read("world/rules.md") + "\n")
        self.git("commit", "-qam", "made without the guard")
        self.assertEqual(self.cp("integrity").returncode, 0)

    def test_write_the_guard_cannot_see_is_caught_before_saving(self):
        self.start()
        self.exchange("A", "B")
        self.assertEqual(self.bash(f"python3 {os.path.join(self.tmp, 'w.py')}"), "ask")  # the guard can only ask
        self.write("player/character.md", self.read("player/character.md") + "x")  # as if the player had approved
        r = self.cp("save")
        self.assertEqual(r.returncode, 1)
        self.assertIn("player/character.md changed without authorization", r.stdout)
        self.assertNotIn("#### Exchange 0001", self.read("chapters/chapter-001.md"))  # nothing saved
        self.git("checkout", "--", "player/character.md")  # test cleanup in the sandbox

    def test_normal_play_save_with_record_updates_still_works(self):
        self.start()
        self.exchange("A", "B")
        self.write("campaign/state.md", self.read("campaign/state.md") + "\n<!-- sandbox record update -->\n")
        self.write("chronicle/timeline.md", self.read("chronicle/timeline.md") + "\n")
        r = self.cp("save")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("sandbox record update", self.remote_file("campaign/state.md"))
        self.assertIn("#### Exchange 0001", self.remote_file("chapters/chapter-001.md"))
        self.assertEqual(self.cp("pause").returncode, 0)

    def test_session_zero_update_through_apply_while_not_deployed(self):
        self.assertIn("Campaign infrastructure deployed:** No", self.read("world/rules.md"))
        src = os.path.join(self.tmp, "r.md")
        open(src, "w").write(self.read("world/rules.md").rstrip("\n") + "\n- **Turn length:** short\n")
        pid = re.search(r"PROPOSAL ([0-9a-f]{12})", self.cp("propose", "world/rules.md", src).stdout).group(1)
        self.cp("apply", pid, check=True)
        self.assertIn("**Turn length:** short", self.remote_file("world/rules.md"))
        self.assertIn("REPOSITORY AND CAPTURE STATE: OK", self.cp("status").stdout)


class TestSettings(unittest.TestCase):
    def test_guard_registered_for_every_writing_tool(self):
        s = json.load(open(os.path.join(REPO, ".claude", "settings.json")))
        entries = s["hooks"]["PreToolUse"]
        self.assertTrue(any(set("Edit|Write|MultiEdit|NotebookEdit|Bash".split("|")) <= set(e["matcher"].split("|"))
                            and "guard.py" in e["hooks"][0]["command"]
                            and e["hooks"][0].get("onFailure") == "block" for e in entries))  # fails closed
        self.assertIn("Bash(python3 scripts/campaign.py apply *)", s["permissions"]["ask"])
        self.assertIn("Bash(python3 scripts/campaign.py authorize *)", s["permissions"]["ask"])
        self.assertIn("Bash(rm -rf *)", s["permissions"]["deny"])


@unittest.skipUnless(os.path.exists(BUILTIN_STOP_HOOK), "built-in Stop hook not present")
class TestReturnByDeath(Sandbox):
    """campaign.py anchor / loop (world/rules.md -> Return by Death)."""

    def test_anchor_and_loop_refused_outside_play(self):
        self.assertIn("only while play is active", self.cp("anchor", "waking").stdout)
        self.assertIn("only while play is active", self.cp("loop", "fell").stdout)

    def test_loop_refused_without_anchor(self):
        self.start()
        r = self.cp("loop", "an arrow")
        self.assertEqual(r.returncode, 1)
        self.assertIn("No anchor is set", r.stdout)

    def set_body(self, condition):
        d = self.read("player/character.md")
        new = re.sub(r"(## Condition\n\n- \*\*Health / injuries:\*\*).*", r"\1 " + condition, d)
        src = os.path.join(self.tmp, "d.md")
        open(src, "w").write(new)
        pid = re.search(r"PROPOSAL ([0-9a-f]{12})", self.cp("propose", "player/character.md", src).stdout).group(1)
        self.cp("apply", pid, check=True)
        self.dossier = self.digest("player/character.md")

    def test_death_restores_world_and_keeps_her_mind(self):
        self.set_body("whole")
        self.start()
        self.write("secrets/secrets.md", self.read("secrets/secrets.md") + "\n## Hesperiel [persists]\n\nRemembers loop 1.\n")
        self.exchange("She wakes.", "Wolfswood, grey light.")
        self.cp("save", check=True)
        r = self.cp("anchor", "waking", "in", "the", "wolfswood")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.work, "loops", "anchors", "anchor-01", "secrets", "secrets.md")))
        self.assertNotIn("wolfswood", self.git("log", "-1", "--format=%s").stdout)  # anchor labels stay GM-only
        # The loop goes on: the world changes, she is hurt, someone new is met.
        self.write("secrets/secrets.md", self.read("secrets/secrets.md").replace(
            "Remembers loop 1.", "Remembers loop 1, and what Theon did.").replace(
            "## Plots in Motion\n", "## Plots in Motion\n\nPLOT ADVANCED IN LOOP 1\n"))
        self.write("characters/new-npc.md", "# New NPC\n\nMet her in loop 1.\n")
        self.write("characters/guide.md", "<!-- loop: persists -->\n# Guide\n")
        self.set_body("an arrow in the side")
        self.exchange("She runs.", "The arrow takes her under the ribs.")
        r = self.cp("loop", "an arrow under the ribs")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BODY RESET", r.stdout)
        self.assertIn("PROPOSAL", r.stdout)
        # The world is back at the anchor ...
        sec = self.read("secrets/secrets.md")
        self.assertNotIn("PLOT ADVANCED IN LOOP 1", sec)
        self.assertFalse(os.path.exists(os.path.join(self.work, "characters", "new-npc.md")))
        # ... except what persists ...
        self.assertIn("Remembers loop 1, and what Theon did.", sec)
        self.assertTrue(os.path.exists(os.path.join(self.work, "characters", "guide.md")))
        # ... and nothing is lost.
        erased = os.path.join(self.work, "loops", "erased", "loop-01")
        self.assertTrue(os.path.exists(os.path.join(erased, "characters", "new-npc.md")))
        with open(os.path.join(erased, "secrets", "secrets.md"), encoding="utf-8") as f:
            self.assertIn("PLOT ADVANCED IN LOOP 1", f.read())
        # Transcript, state and log.
        self.assertEqual([e["head"] for e in self.entries()], [1, 2])
        self.assertIn("**Last saved exchange:** 2", self.read("campaign/state.md"))
        self.assertIn("### Loop 2 — waking again: waking in the wolfswood", self.read("chapters/chapter-001.md"))
        log = self.read("loops/log.md")
        self.assertIn("**Current loop:** 2", log)
        self.assertIn("| 1 | — | 0002 | an arrow under the ribs | waking in the wolfswood | |", log)
        self.assertIn("## Loop 2 — from anchor-01", self.read("loops/divergences.md"))
        self.assertEqual(self.cp("check").returncode, 0)
        self.assertIn("**Current loop:** 2", self.remote_file("loops/log.md"))
        # Her body resets only through the proposal: the dossier is untouched until the player approves it.
        self.assertIn("an arrow in the side", self.read("player/character.md"))
        pid = re.search(r"PROPOSAL ([0-9a-f]{12})", r.stdout).group(1)
        self.cp("apply", pid, check=True)
        self.assertIn("**Health / injuries:** whole", self.read("player/character.md"))
        self.dossier = self.digest("player/character.md")
        # A second death opens loop 3 and archives loop 2.
        self.exchange("Again.", "Again she falls.")
        r = self.cp("loop", "drowned")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("**Current loop:** 3", self.read("loops/log.md"))
        self.assertTrue(os.path.isdir(os.path.join(self.work, "loops", "erased", "loop-02")))
        self.assertEqual(self.cp("integrity").returncode, 0)

    def test_guard_protects_snapshots_but_not_the_log_in_play(self):
        sys.path.insert(0, os.path.join(self.work, "scripts"))
        os.environ["CAMPAIGN_ROOT"] = self.work
        import importlib
        import campaign
        importlib.reload(campaign)
        sys.path.pop(0)
        self.assertTrue(campaign.is_protected("loops/anchors/anchor-01/secrets/secrets.md"))
        self.assertFalse(campaign.authorized("loops/anchors/current.md"))
        self.start()
        importlib.reload(campaign)
        self.assertTrue(campaign.authorized("loops/log.md"))
        self.assertFalse(campaign.authorized("loops/anchors/current.md"))


class TestBuiltinStopHook(Sandbox):
    def test_capture_buffer_does_not_trigger_builtin_stop_hook(self):
        self.start()
        self.exchange("A", "B")  # leaves .capture/buffer.jsonl and pending.json
        r = sh(["bash", BUILTIN_STOP_HOOK], self.work, self.env, check=False, stdin=json.dumps({"stop_hook_active": False}))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_builtin_stop_hook_blocks_on_tracked_change(self):
        self.start()
        self.write("campaign/state.md", self.read("campaign/state.md") + "\n")
        r = sh(["bash", BUILTIN_STOP_HOOK], self.work, self.env, check=False, stdin=json.dumps({"stop_hook_active": False}))
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    import warnings
    warnings.simplefilter("ignore", ResourceWarning)
    unittest.main(verbosity=2)
