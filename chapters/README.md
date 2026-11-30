# Chapters

Full, verbatim transcripts of each chapter of play (`CLAUDE.md` §8).

- One file per chapter: `chapter-001.md`, `chapter-002.md`, … (three-digit numbering).
- Create each from `_template.md`.
- Exchanges are appended by `python3 scripts/campaign.py save`, numbered campaign-wide, and labelled (`captured`, `jsonl-match`, `player-confirmed`, `needs-review`, `player-reviewed`, `gap`, `unverified`); `campaign.py check` validates them (`CLAUDE.md` §8).
- Transcript text is append-only. Missing passages are marked as gaps and never reconstructed as verbatim.
- Agreed retcons are logged in `world/canon.md` and noted in the affected chapter's End-of-Chapter Notes; the transcript text itself is not changed.
- A short summary of each chapter goes in `chronicle/chapter-summaries.md`.
