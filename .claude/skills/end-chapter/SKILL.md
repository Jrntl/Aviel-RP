---
name: end-chapter
description: Use when the player types END CHAPTER, or asks to close the current chapter.
---

# END CHAPTER

1. Run `python3 scripts/campaign.py save`.
2. **Knowledge backfill** (`CLAUDE.md` §9, step 1): read the whole chapter, by a delegated agent where available, and build each NPC's Knowledge rows with how and when, applying every correction agreed in the chapter (the list of pending corrections in `campaign/state.md`). Show the player any slips it finds (knowledge bleed, contradictions, canon or geography errors) with a suggested ruling for each; merge the rows into `characters/` only after the player rules. Quote briefly only the exact words that matter (oaths, promises, threats, admissions, names, revelations).
3. Do the end-of-chapter updates in `CLAUDE.md` §9, in order. State, chronicle and secrets are edited directly (play is still on); End-of-Chapter Notes, `player/character.md` and `world/canon.md` go through `campaign.py propose`/`apply`, with the player approving each (dossier content in chat first) (§8, Protected files) (End-of-Chapter Notes with every correction and retcon of the chapter, summaries, timeline, off-screen advancement for **active** NPCs and factions (§4), canon clock, state, character, entity records, secrets, canon).
4. Run `python3 scripts/campaign.py end-chapter`. It saves, marks the chapter's Transcript Status complete, turns capture off, marks the session paused, commits and pushes.
5. **Reading copy** (`CLAUDE.md` §8, Reading copies), only when `world/rules.md` → Other House Rules → Reading copies calls for one at chapter end: write `novel/chapter-NNN.md` from the transcript's narrative prose with every logged correction and retcon applied and nothing else changed, by a delegated agent where available; check it (struck text gone, retconned scenes placed); add its section references to the chapter's backfill rows; commit and push. Report any further slips found while writing it to the player rather than fixing them silently.
6. Reply OOC with the result. Suggest PAUSE if the player is stopping.
