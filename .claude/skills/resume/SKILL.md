---
name: resume
description: Use when the player types RESUME, starts a new session to continue the campaign, or asks where the campaign stands. Also handles FORCE UNLOCK.
---

# RESUME

No narration in this procedure.

1. Run `python3 scripts/campaign.py status`.
2. Read the two summary lines. `REPOSITORY AND CAPTURE STATE` must be OK, and `READY TO PLAY` says whether play may start; an OK repository is not permission to play. If anything is **STOP**, report each STOP line to the player in plain words, with what they need to do (usually: merge or close the named pull request in the GitHub app; or `sync` when this branch is behind main). Then **stop**. Never continue from stale `main`, and never work around a STOP.
3. If the repository and capture state are OK, read the files in `CLAUDE.md` §9 (At the start of every session) and give an OOC recap: date, place, who is present, and the exact pending decision from `campaign/state.md`. Then wait.

**Protected files changed without authorization** (a STOP from `status` or `save`): show the player the change (`git diff`). Never commit or keep it on your own; the player decides whether it is re-made through `campaign.py propose`/`apply` or undone.

**FORCE UNLOCK** — only when the player types it, after the player has confirmed the other session is over: run `python3 scripts/campaign.py force-unlock`, then `status` again. It records a possible gap if that session was still marked active, because its last exchange may never have been saved.

**RECOVER** — when `status` or `save` reports "Capture state inconsistent":
1. Explain OOC, in plain words, what was found and that any exchange after the last saved one may be lost and cannot be checked. Do not guess what it said.
2. Ask the player whether they played any exchange after the last saved one. Only if they say no, add `--none-lost`.
3. Run `python3 scripts/campaign.py recover` (or `recover --none-lost`). It saves anything still captured, adds a possible-gap note, pauses the session and turns capture off. The player's answer is recorded as unverified and never removes the note.
4. If the player pastes text they still have, record it under the possible-gap note as player-supplied and `unverified` (`CLAUDE.md` §8). Then PLAY again when the player is ready.
