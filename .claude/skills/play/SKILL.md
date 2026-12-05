---
name: play
description: Use when the player types PLAY to begin or continue in-character play, and on every in-character turn while capture is on.
---

# PLAY

## Starting

1. Do RESUME (the `resume` skill). If it stops, stop.
2. Run `python3 scripts/campaign.py play` (add `--new-chapter` if no chapter is open; the new file keeps its `<Title>` placeholder until the player names it). If it prints STOP, report it and stop: capture stays off.
3. Reply OOC: "Ready — capture is on." Do not narrate. The player's next message is the first captured exchange.

## Every play turn

1. Make any record updates that are due (`CLAUDE.md` §8 Checkpoints, §4, §6). Edit `campaign/state.md`, `chronicle/`, `secrets/`, `characters/`, `factions/` and `locations/` directly; anything else protected waits for a proposal at the next pause (§8, Protected files).
   - **If this turn will be story narration:** add its exchange to `campaign/state.md` → **Narrative turns** (the number this turn will get is the last saved exchange + 1), and keep `campaign/state.md` → **Continuity Sheet** current (new key days, milestones, distances, ages) (`world/rules.md` → Pace and accuracy).
2. Run `python3 scripts/campaign.py save`. It commits those updates and the previous exchange. If it prints STOP or check errors, report them OOC and do not narrate; for an inconsistent capture state, follow RECOVER in the `resume` skill.
   - If it prints RESUMED, or the hook reminded you of a restart or compaction, re-read `campaign/state.md`, the end of the current chapter and the records of NPCs present before narrating (`CLAUDE.md` §9).
   - If it reports an exchange needing review, raise it OOC at the next natural pause (for example at SAVE or PAUSE), never inside the narration block.
   - **Return by Death** (`CLAUDE.md` §3, Return by Death): when she first wakes after being found, and at each later anchor turning point set in `secrets/secrets.md`, run `python3 scripts/campaign.py anchor <label>` after `save` (the label is GM-only). After her death, first write the **aftermath** (`world/rules.md` → Return by Death → Aftermath of a death): run `save` as usual, start the aftermath with `python3 scripts/campaign.py scene "Aftermath of loop N"` if that command fits, keep `campaign/state.md`'s date and place at her death, and record the erased timeline's events in `loops/aftermaths.md`. When the player ends the aftermath ("wake her"), run `python3 scripts/campaign.py loop <how she died>` **instead of** `save`: it saves, restores the world to the anchor and heads the transcript. Raise its body-reset proposal OOC before narrating, fill in what she learned in `loops/log.md`, then re-read the restored records before writing her waking.
3. Before writing, read `campaign/state.md` → **Continuity Sheet** and check every span (count the days), age, earlier quote, distance, milestone and body fact against it or its source file; never from memory.
4. Write no text before or between these tool calls. Write the narration as **one final block, with no tool call after it** (§8 Capture). Follow §2, §4, §5 and the §11 checklist. End every narration with the turn footer, inside the block: `((Chapter NNN · turn N of about 8–12 · day D, Mth moon, Dth day))`, N from **Narrative turns**; when N nears 8–12, suggest a closing beat in the footer (`world/rules.md` → Pace and accuracy).

Never retype, reconstruct or "tidy" a past exchange. A missing response stays a gap (§8).
