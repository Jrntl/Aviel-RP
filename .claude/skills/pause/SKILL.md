---
name: pause
description: Use when the player types PAUSE, or wants to stop playing for now and close the app.
---

# PAUSE

1. Do SAVE (the `save` skill), making sure `campaign/state.md` → Pending Player Decision states exactly where play stopped.
2. Run `python3 scripts/campaign.py pause`. It saves, marks the session paused, turns capture off, checks and pushes.
3. Prepare a pull request from this branch into `main` (title: `Chapter NNN: paused at exchange NNNN`; body: exchanges saved this session, any gaps, the check result). If one is already open for this branch, report it instead.
4. Reply OOC with the PR link and: "Saved. Merge the PR when you are ready; the next session will stop until it is merged."

**Never merge the PR yourself** unless the player explicitly tells you to merge it.
