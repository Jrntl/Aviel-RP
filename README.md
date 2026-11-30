# Aviel-RP

A persistent interactive-novel campaign in the world of *A Song of Ice and Fire*. The player character is **Aviel**, a fragile aasimar paladin from Baldur's Gate whose only extraordinary power is Return by Death.

> **Campaign status: NEW — NOT YET STARTED.** Set up on 2026-11-30 from Aeralith-RP (engine, table rules and interactive-novel rules carried over as defaults to confirm; nothing from Aeralith's story carries over). The plan for this campaign is in [`notes/new-campaign-brief.md`](notes/new-campaign-brief.md). Next: build the loop system (brief §4, §8 step 3), then Session Zero (`world/rules.md` → Session Zero).

The Game Master rules live in [`CLAUDE.md`](CLAUDE.md). Campaign records are kept in Markdown:

```
CLAUDE.md                     GM rules and session procedure
notes/new-campaign-brief.md   The player's brief for this campaign (hand-off from Aeralith-RP)
campaign/state.md             Current campaign snapshot
campaign/session.md           Cooperative marker for the one active play session
player/character.md           The player character's profile (player-controlled)
characters/                   NPC records, index, and relationships
world/canon.md                Canon baseline, campaign facts, divergences
world/rules.md                Session Zero, house rules, and table conventions
chronicle/timeline.md         In-world chronology
chronicle/chapter-summaries.md  Short per-chapter summaries
chapters/                     Full chapter transcripts
novel/                        Reading copies of closed chapters (if Session Zero keeps them)
factions/                     Houses, orders, and other powers
locations/                    Places
secrets/secrets.md            GM-only hidden information
secrets/canon-clock.md        GM-only upcoming canon events and their causes
scripts/campaign.py           Save, check, and resume tool
.claude/                      Capture hooks, permissions, table-command skills
```

## Playing (phone-friendly)

Type one of these as a whole message: **SESSION ZERO**, **RESUME**, **PLAY**, **SAVE**, **PAUSE**, **END CHAPTER**. After **PAUSE**, merge the pull request in the GitHub app before the next session; a new session refuses to play while campaign work is unmerged. Run one play session at a time. Details: `CLAUDE.md` §8–§9.
