---
name: session-zero
description: Use when the player types SESSION ZERO, or asks to work through campaign setup, the character dossier, or table rules out of character.
---

# SESSION ZERO

Out of character throughout. Capture stays off: do **not** run `campaign.py play`.

1. Run `python3 scripts/campaign.py status` and report the Session Zero line (the open required items).
2. Read `world/rules.md` → Session Zero. Take **one undecided item at a time**: say what it governs, offer options if the player wants them (`CLAUDE.md` §1), and wait for the answer.
3. Record only the player's answer, in the section the table names, and mark the item **Decided** with the date. These files are protected: write the whole new file outside the repository, run `python3 scripts/campaign.py propose <path> <file>`, show the player the diff, and run `campaign.py apply <id>` only after they approve it (`CLAUDE.md` §8, Protected files). For `player/character.md`, the player must approve the proposed content itself in chat before `apply`. Never fill an item, the PC's details, or campaign history on your own (§1). `player/character.md` is recorded only from the player's own dossier text.
4. `apply` commits and pushes each approved change; nothing else is needed.
5. Never change **Campaign infrastructure deployed**; only the player does.
6. **Format, canon base and ages.** Offer the three campaign formats (`CLAUDE.md` §2, Campaign formats) and record the player's choice with any turn length. For the age rule, build the roster one family at a time from the chosen canon base with the agreed method (`CLAUDE.md` §6, Ages and the age-up roster): show each family's table, marked approximate where the sources give no age, and record it only after the player approves it.
