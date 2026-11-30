---
name: save
description: Use when the player types SAVE, or a checkpoint is due under CLAUDE.md §8.
---

# SAVE

1. Update the records a checkpoint requires (`CLAUDE.md` §8): `campaign/state.md` (situation, present characters, pending player decision) and any new concrete inventions (§6).
2. Run `python3 scripts/campaign.py save`. It moves captured exchanges into the chapter, runs `check`, commits campaign files and pushes.
3. Reply OOC with the last saved exchange number, or report any STOP or check error.
4. If it lists exchanges needing review (`needs-review`), show the player each review note. Never retype or "complete" the exchange. When the player decides (for example, "part 2 was technical, not story"), record their own words with `python3 scripts/campaign.py review <n> <their decision>`. A review does not make an exchange verified.
