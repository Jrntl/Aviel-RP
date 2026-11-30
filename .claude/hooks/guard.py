#!/usr/bin/env python3
"""Protected-file guard (CLAUDE.md §8, Protected files). A PreToolUse hook.

The permission rules for file edits do not prompt in cloud sessions, and shell
commands bypass them entirely (TEST 9), so this hook decides instead:

  deny   an Edit/Write to a protected path, or a shell command that clearly
         writes one, without an authorization
  ask    a command whose effect cannot be determined (code run by an
         interpreter, unknown programs, paths built from variables): the
         player decides at the permission prompt
  (none) everything else: the normal permission flow applies

Authorizations, all narrow and expiring:
  - campaign.py propose + apply: one change to one file, approved by the player
    at the permission prompt (this hook always asks for `apply`)
  - campaign.py authorize: player-approved, time-limited write access to named
    paths (never the character dossier or the authorization store)
  - an active play session on this branch: the GM's own records only
    (campaign/state.md, chronicle/, secrets/, loops/log.md, loops/divergences.md)

Complete prevention is impossible: code run by an interpreter can build paths
at run time. Such commands go to the player as `ask`, and `campaign.py
integrity` catches unauthorized changes before saving, playing or committing.
"""

import importlib.util
import json
import os
import re
import shlex
import sys

FORCE_ASK = ("apply", "authorize")

SAFE = {"cat", "head", "tail", "grep", "egrep", "fgrep", "rg", "ls", "wc", "stat", "sha256sum", "md5sum",
        "file", "diff", "cmp", "echo", "printf", "pwd", "date", "true", "false", "which", "type", "uname",
        "id", "whoami", "ps", "pgrep", "df", "du", "uptime", "test", "[", "basename", "dirname", "realpath",
        "readlink", "jq", "cut", "tr", "column", "nl", "comm", "hostname", "printenv", "sed", "find",
        "curl", "wget", "sort", "uniq"}
WRITERS = {"cp", "mv", "rm", "touch", "mkdir", "rmdir", "ln", "install", "chmod", "chown", "truncate",
           "dd", "tee", "rsync", "unzip", "tar", "patch", "shred", "unlink"}
WRAPPERS = {"env", "nohup", "timeout", "nice", "time", "sudo", "command", "builtin", "stdbuf"}
INTERPRETERS = {"python", "python3", "node", "perl", "ruby", "bash", "sh", "zsh", "dash", "php", "deno",
                "bun", "lua", "Rscript", "awk", "gawk", "xargs", "eval", "exec", "source", ".", "make"}
GIT_READ = {"status", "log", "diff", "show", "rev-parse", "ls-files", "ls-remote", "fetch", "remote",
            "cat-file", "merge-base", "for-each-ref", "blame", "describe", "grep", "shortlog", "reflog",
            "branch", "tag", "config", "help", "version", "push"}
GIT_COMMIT = {"add", "commit"}  # gated by the integrity check
FIND_WRITE = {"-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fprint0", "-fprintf", "-fls"}
SEPARATORS = {";", "&&", "||", "|", "&", ";;", "|&"}
DYNAMIC = re.compile(r"[$`]|__SUBST__")
GLOB = re.compile(r"[*?\[{]")

DENY_HINT = ("Write the new content to a file outside the repository, run `python3 scripts/campaign.py propose "
             "<path> <file>`, show the player the change, and run `campaign.py apply <id>` only after they approve "
             "it (CLAUDE.md §8, Protected files).")


class Decision(Exception):
    def __init__(self, kind, reason):
        super().__init__(reason)
        self.kind, self.reason = kind, reason


ASKS = []  # "ask" findings so far; every part of a command is still checked, and any deny wins


def soft(fn, *args):
    """Run a check; record an ask and carry on, so a later part that must be denied is still seen."""
    try:
        return fn(*args)
    except Decision as d:
        if d.kind != "ask":
            raise
        ASKS.append(d.reason)
        return None


# ---------- paths and authorization (shared with scripts/campaign.py) ----------

def root():
    return os.path.realpath(os.environ.get("CAMPAIGN_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


_campaign = None


def campaign():
    """scripts/campaign.py, which holds the protected paths and the authorization rules."""
    global _campaign
    if _campaign is None:
        spec = importlib.util.spec_from_file_location("campaign", os.path.join(root(), "scripts", "campaign.py"))
        _campaign = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_campaign)
    return _campaign


def rel(p, cwd):
    return campaign().repo_rel(p, cwd)


def protected(r):
    return campaign().is_protected(r)


def authorized(r):
    return campaign().authorized(r)


def grants():
    return campaign().active_grants()


def check_target(p, cwd, how):
    """Decide about a path a command may write."""
    if cwd is None or DYNAMIC.search(p):
        raise Decision("ask", f"{how} writes to a path that cannot be resolved here ({p!r}); "
                              "it may be a protected campaign file.")
    if GLOB.search(p):
        prefix = os.path.dirname(GLOB.split(p, 1)[0]) or "."
        if rel(prefix, cwd) is not None:
            raise Decision("ask", f"{how} writes to a pattern inside the repository ({p!r}).")
        return
    r = rel(p, cwd)
    if protected(r) and not authorized(r):
        raise Decision("deny", f"{how} would write the protected path {r or '.'}. " + DENY_HINT)


# ---------- shell commands ----------

def strip_heredocs(command):
    lines, out, found, i = command.split("\n"), [], False, 0
    while i < len(lines):
        out.append(lines[i])
        tags = re.findall(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?", lines[i])
        i += 1
        for tag in tags:
            found = True
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1
    return "\n".join(out), found


def classify_bash(command, cwd, depth=0):
    if depth > 3:
        raise Decision("ask", "Deeply nested command substitution.")
    command, heredoc = strip_heredocs(command)
    for sub in re.findall(r"\$\(([^()]*)\)", command) + re.findall(r"`([^`]*)`", command):
        soft(classify_bash, sub, cwd, depth + 1)
    command = re.sub(r"\$\([^()]*\)|`[^`]*`", "__SUBST__", command)
    try:
        lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|<>()")
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        raise Decision("ask", "The command could not be parsed safely.")
    stack, cur = [], []
    for t in tokens + [";"]:
        if t in SEPARATORS or t in ("(", ")"):
            if cur:
                asked = len(ASKS)
                result = soft(classify_segment, cur, cwd, heredoc)
                if len(ASKS) == asked:
                    cwd = result  # only a finished segment (such as cd) changes the directory
            cur = []
            if t == "(":
                stack.append(cwd)
            elif t == ")" and stack:
                cwd = stack.pop()  # a subshell's cd does not outlive it
        else:
            cur.append(t)


def classify_segment(seg, cwd, heredoc):
    words, i = [], 0
    while i < len(seg):
        t = seg[i]
        if t in (">", ">>", ">|", "&>", "&>>", "<>"):
            if i + 1 < len(seg) and seg[i + 1] != "/dev/null" and not seg[i + 1].isdigit():
                soft(check_target, seg[i + 1], cwd, "Output redirection")
            i += 2
        elif t in (">&", "<&", "<", "<<", "<<<", "<<-"):
            i += 2
        else:
            words.append(t)
            i += 1
    while words and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0]):
        if re.match(r"(CAMPAIGN_ROOT|CLAUDE_PROJECT_DIR)=", words[0]):
            raise Decision("ask", "The command overrides the campaign root.")
        words.pop(0)
    while words and os.path.basename(words[0]) in WRAPPERS:
        words.pop(0)
        while words and (words[0].startswith("-") or re.fullmatch(r"[0-9.]+[smhd]?", words[0])
                         or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", words[0])):
            words.pop(0)
    if not words:
        return cwd
    prog, args = os.path.basename(words[0]), words[1:]
    if prog == "cd":
        target = args[0] if args else "~"
        if cwd is None or target == "-" or DYNAMIC.search(target):
            return None  # unknown directory: later writes are treated as unresolvable
        return os.path.realpath(os.path.join(cwd, os.path.expanduser(target)))
    if prog == "git":
        return classify_git(args, cwd)
    if prog in INTERPRETERS:
        classify_interpreter(prog, args, cwd)
        return cwd
    plain = [a for a in args if not a.startswith("-")]
    if prog in WRITERS:
        targets = plain[-1:] if prog in ("cp", "mv", "install", "rsync", "ln") and len(plain) > 1 else plain
        if prog == "dd":
            targets = [a[3:] for a in args if a.startswith("of=")]
        if prog == "tar" and not any(a.startswith("-x") or a.startswith("x") or a == "--extract" for a in args):
            targets = [a for k, a in enumerate(args) if k > 0 and args[k - 1] in ("-f", "--file")]
        for t in targets:
            check_target(t, cwd, prog)
        return cwd
    if prog == "sed" and any(a.startswith("-i") or a.startswith("--in-place") for a in args):
        for t in plain[1:]:
            check_target(t, cwd, "sed -i")
        return cwd
    if prog == "find" and FIND_WRITE & set(args):
        raise Decision("ask", "find with -exec or -delete can modify files.")
    if prog in ("curl", "wget", "sort"):
        for k, a in enumerate(args):
            if a in ("-o", "--output", "-O", "--output-document") and k + 1 < len(args):
                check_target(args[k + 1], cwd, prog)
            elif a.startswith("--output="):
                check_target(a.split("=", 1)[1], cwd, prog)
        return cwd
    if prog == "uniq" and len(plain) > 1:
        check_target(plain[1], cwd, "uniq")
        return cwd
    if prog in SAFE:
        return cwd
    raise Decision("ask", f"Unknown program '{prog}': the guard cannot tell whether it writes protected files.")


def classify_git(args, cwd):
    k, gcwd = 0, cwd
    while k < len(args) and args[k].startswith("-"):
        if args[k] == "-C" and k + 1 < len(args):
            gcwd = os.path.realpath(os.path.join(cwd, args[k + 1])) if cwd else None
            k += 2
        else:
            k += 1
    sub, rest = (args[k] if k < len(args) else ""), args[k + 1:]
    in_repo = gcwd is None or rel(".", gcwd) is not None
    if sub in GIT_READ:
        if sub == "branch" and {"-d", "-D", "-m", "-M", "-c", "-C", "--delete", "--move"} & set(rest):
            raise Decision("ask", "git branch with a write option.")
        return cwd
    if sub in GIT_COMMIT:
        if in_repo:
            integrity_gate()
        return cwd
    if in_repo:
        if grants():
            raise Decision("ask", f"git {sub} can change files in the working tree, including protected files.")
        raise Decision("deny", f"git {sub} can change protected files in the working tree. " + DENY_HINT)
    return cwd


def classify_interpreter(prog, args, cwd):
    if prog.startswith("python") and args and cwd is not None:
        k = 0
        while k < len(args) and args[k] in ("-W", "-X") and k + 1 < len(args):
            k += 2
        while k < len(args) and args[k] in ("-u", "-B", "-I", "-s", "-E"):
            k += 1
        if k + 1 < len(args) and args[k] == "-m" and args[k + 1] == "py_compile":
            return  # writes only __pycache__ (gitignored)
        if k < len(args) and not args[k].startswith("-"):
            full = os.path.realpath(os.path.join(cwd, args[k]))
            if full == os.path.join(root(), "scripts", "tests", "test_campaign.py"):
                return  # every test runs in a disposable copy
            if full == os.path.join(root(), "scripts", "campaign.py"):
                sub = args[k + 1] if k + 1 < len(args) else ""
                if sub in FORCE_ASK:
                    raise Decision("ask", f"`campaign.py {sub}` changes a protected file or grants write access. "
                                          "Approve only if you have seen and agreed to this exact change.")
                return
    raise Decision("ask", f"{prog} runs code the guard cannot inspect; it could write protected campaign files.")


def integrity_gate():
    problems = campaign().integrity_problems()
    if problems:
        raise Decision("deny", "Commit blocked: protected files have unauthorized changes:\n  " + "\n  ".join(problems))


# ---------- entry point ----------

def decide(payload):
    tool = payload.get("tool_name", "")
    inp = payload.get("tool_input") or {}
    cwd = os.path.realpath(payload.get("cwd") or root())
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        r = rel(inp.get("file_path") or inp.get("notebook_path") or "", cwd)
        if protected(r) and not authorized(r):
            raise Decision("deny", f"{tool} of the protected path {r}. " + DENY_HINT)
    elif tool == "Bash":
        classify_bash(inp.get("command", ""), cwd)
        if ASKS:
            more = f" (and {len(ASKS) - 1} more part(s) of the command)" if len(ASKS) > 1 else ""
            raise Decision("ask", ASKS[0] + more)


def main():
    try:
        decide(json.loads(sys.stdin.read() or "{}"))
    except Decision as d:
        out = {"permissionDecision": d.kind, "permissionDecisionReason": "Campaign guard: " + d.reason}
    except Exception as e:  # noqa: BLE001 - an unexpected error asks the player instead of allowing silently
        out = {"permissionDecision": "ask",
               "permissionDecisionReason": f"Campaign guard error ({e}); approve only if you expected this."}
    else:
        return
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **out}}))


if __name__ == "__main__":
    main()
