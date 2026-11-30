# Session Marker

> Cooperative marker for the one active play session (`CLAUDE.md` §8, Git workflow). Written only by `scripts/campaign.py`. It is **not an atomic lock**: it is pushed before capture starts so other sessions can see it, but two sessions started at the same moment could both pass the preflight. Run only one play session at a time.

**Status:** inactive
**Branch:** —
**Current chapter:** none
**Since:** —

## History

| Time (UTC) | Status | Branch | Note |
|------------|--------|--------|------|
