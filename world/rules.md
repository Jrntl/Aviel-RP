# World and Table Rules

> House rules for how the game is run, decided with the player. See `CLAUDE.md` §1. The GM never fills these in on the player's behalf; blank means undecided.

## Campaign Status

**NEW — SESSION ZERO COMPLETE (2026-11-30); play not yet started.** A fresh campaign set up on 2026-11-30 from the Aeralith-RP repository, following the hand-off brief in `notes/new-campaign-brief.md`. Nothing from Aeralith-RP's story carries over (`world/canon.md` → Campaign Baseline). The table rules below marked **Default** are carried over from Aeralith-RP as it stood at exchange 0761, or were proposed by the player in the brief; each is binding only once the player confirms it in Session Zero.

## Session Zero

> Play does not begin while any **required** item is undecided. A **Default** item is a proposal carried over from Aeralith-RP or from the brief: it counts as undecided until the player confirms or changes it. Record decisions in the section named, then mark the item **Decided** with the date.

| Item | Required | Status | Decided in section |
|------|----------|--------|--------------------|
| The PC's character dossier received and recorded: identity, appearance, personality, skills, any magical abilities, documented limitations | Yes | Decided 2026-11-30 | `player/character.md` |
| The PC's background and origins | Yes | Decided 2026-11-30 (orphan, cook and singer; details left to the GM; parts GM-only by design) | `player/character.md` → Background |
| The PC's starting possessions, condition, and Knowledge at campaign start | Yes | Decided 2026-11-30 | `player/character.md` |
| Campaign start point (year AC, relation to book events) | Yes | Decided 2026-11-30 (298 AC, 8th moon, 1st day; about a month before the court reaches Winterfell) | `world/canon.md` → Campaign Start Point |
| Premise, starting location, and political situation at start | Yes | Decided 2026-11-30 (found by a hunting party in the wolfswood) | `campaign/state.md` → Campaign Setup; `world/canon.md` → Campaign Start Point |
| Resolution system — general method | Yes | Decided 2026-11-30 (defaults confirmed) | Resolution System |
| How the PC fits the resolution system | Yes | Decided 2026-11-30 (defaults confirmed) | Resolution System |
| Player-character death | Yes | Decided 2026-11-30 (defaults confirmed) | Combat and Danger; Return by Death |
| Return by Death — anchors, secrecy, memory, reset | Yes | Decided 2026-11-30 (defaults confirmed) | Return by Death |
| Other permanent outcomes (maiming, capture, loss of abilities) | Yes | Decided 2026-11-30 (defaults confirmed) | Combat and Danger |
| Lethality wording | Yes | Decided 2026-11-30 (defaults confirmed) | Combat and Danger |
| Combat reflexes — whether the GM may narrate the PC's reflexive defence (parry, dodge, flinch) or stops before every reaction | Yes | Decided 2026-11-30 (defaults confirmed) | Combat and Danger |
| PC magic precedence — how the PC's abilities (if any) relate to the setting's magic baseline | Yes | Decided 2026-11-30 (defaults confirmed) | Magic and the Supernatural |
| Magic baseline in the world | No | Decided 2026-11-30 (defaults confirmed) | Magic and the Supernatural |
| Content lines and veils; tone | Yes | Decided 2026-11-30 (defaults confirmed) | Content Boundaries |
| Spoiler tolerance | Yes | Decided 2026-11-30 (defaults confirmed) | Canon and Spoilers |
| Canon additions (show elements, *Winds of Winter* sample chapters, author statements) | Yes | Decided 2026-11-30 (defaults confirmed) | `world/canon.md` → Additional canon decisions |
| Canon mysteries policy — how unresolved book mysteries are treated | Yes | Decided 2026-11-30 (defaults confirmed) | `world/canon.md` → Unresolved Canon Questions |
| Age rule for adult content | Yes | Decided 2026-11-30 (defaults confirmed) | `world/canon.md` → Age-Adjusted Continuity |
| Secrets visibility — the player agrees not to read `secrets/` (and GM-only sections, commits and PR diffs touching them), or accepts seeing them | Yes | Decided 2026-11-30 (defaults confirmed) | Other House Rules |
| Campaign format — roleplay or interactive novel | No | Decided 2026-11-30 (defaults confirmed) | Narrative Preferences → Interactive Novel Mode; Delegation |
| Turn length, style and pacing (including the record check and pacing rules from Aeralith's lessons) | No | Decided 2026-11-30 (defaults confirmed) | Narrative Preferences |
| Romance | No | Decided 2026-11-30 (defaults confirmed) | Narrative Preferences → Romance |
| Standing delegations | No | Decided 2026-11-30 (defaults confirmed) | Delegation |
| Time-skip event roll, chapter titles, drinking contests | No | Decided 2026-11-30 (defaults confirmed) | Travel and Time; Other House Rules |
| OOC in transcripts — one-line markers or full text | No | Decided 2026-11-30 (defaults confirmed) | Out-of-Character Conventions |
| Campaign infrastructure (transcript capture) | No | Decided 2026-11-30: Yes | Campaign Infrastructure |
| End-of-chapter backfill — NPC Knowledge tables and character records | No | Decided 2026-11-30: at every END CHAPTER | Other House Rules |
| Reading copies — at every chapter end, or only on request | No | Decided 2026-11-30: on request | Other House Rules |
| PC level advancement | No | Decided 2026-11-30: milestones, mainly up to the GM | Other House Rules |

## Resolution System

> How uncertain outcomes are decided (`CLAUDE.md` §2, Intent and outcome).

- **Method (decided 2026-11-30):** Narration first, over rolls. Narrative adjudication is primary, grounded in the setting, the PC's documented abilities and D&D build (used as a guideline), the available evidence, the circumstances and credible opposition. Because the PC is built on D&D 5e, rolls are needed somewhat more often than in a purely narrative game, but only when something is genuinely uncertain.
- **When chance is used (decided 2026-11-30):** Only when genuine uncertainty remains, for the PC and for NPCs alike. NPCs acting as they do in book canon follow the canon clock (`CLAUDE.md` §6) without rolls; NPCs attempting uncertain things **outside canon** are rolled for. No roll is made when the outcome follows from established fiction or documented capabilities. Before rolling, the GM identifies what is uncertain, the stakes, and what the roll can change. Rolls are for uncertainty in the **world**: a failed roll cannot rewrite an NPC's motives or decide the PC's emotions, relationships or choices.
- **Dice (decided 2026-11-30):** Rolls use **D&D 5e d20 mechanics**: d20 + the PC's modifiers against a DC, an Armor Class, or her spell save DC (ability checks, saving throws, attack rolls, spell attacks). NPCs are given matching 5e numbers consistent with their book characterisation. An open **d100 roll-under** is used only for pure-chance questions no statistic covers (weather, a patrol passing) and for the time-skip event roll (Travel and Time).
- **How rolls are shown (decided 2026-11-30):** The GM states the DC or target (for d100, the percentage chance) before rolling, and rolls openly. Results are reported transparently and never secretly altered to enforce a plot outcome. Hidden NPC rolls are allowed when disclosing them would reveal facts the PC cannot know. No automatic miracle or catastrophe on a natural 1/20 outside 5e's own attack-roll rules, nor on 1/100 with d100.
- **NPC spellcasters (decided 2026-11-30):** NPCs with class-based magic use strict **2014 D&D 5e** class, level, spell-slot, spell-level and advancement rules, described in ASOIAF terms; D&D cosmology is not imported. Wizard and Sorcerer are distinct; multiclassing carries its real costs.
- **Official material only (decided 2026-11-30):** the PC's build uses official 5e material only, plus the few house rules recorded here. No homebrew power systems.
- **The PC's spells, 2024 list (decided 2026-12-03, player):** besides the 2014 paladin list, she may prepare paladin spells from the 2024 *Player's Handbook* list (D&D Beyond's paladin list as reference), using each spell's 2024 text when she takes its 2024 version (e.g. *prayer of healing*, *warding bond*, *shining smite*; *branding smite* stays the 2014 version). Her class features stay 2014 unless agreed otherwise; any clash between editions is raised OOC. *Consecration* (2nd-level evocation, from the official *D&D: World of Warcraft Gameplay Expansion* on D&D Beyond) is also allowed, using the text the player gave: action, V, self, concentration up to 1 minute; a 15-ft emanation; creatures she chooses that start their turn in it take 1d8 radiant damage; it is difficult terrain for fiends and undead (player, 2026-12-03).
- **Her *find steed* is a true ki-rin (decided 2026-12-03, player):** she manifests a full CR 12 ki-rin (*Volo's*), fully grown, with its full body, senses, speech, telepathy and flight from the start; its supernatural abilities unlock with her paladin level by the schedule in `player/ki-rin.md`, which governs it. An exception to official-material-only, agreed by the player.
- **How the PC fits the resolution system (decided 2026-11-30):** Her class and build (`player/character.md`) are a guideline for what she can do and how well; narration leads, and her 5e statistics are used when a roll is made. Her documented abilities always work as written (`CLAUDE.md` §3). **Hit points are a guideline**, not a strict buffer (Combat and Danger).

## Combat and Danger

> Danger is genuine and the PC is not artificially weakened (`CLAUDE.md` §3).

- **Lethality (decided 2026-11-30):** Maximum, and described in detail. Violence is fast, realistic and often final, as in the books. Dice decide and bind; no softening, no protection.
- **Injury and recovery (decided 2026-11-30):** Hit points are a guideline. Wounds are described realistically and can leave lasting injury; some blows can kill regardless of remaining hit points (a bolt to the throat, a knife while she is helpless or asleep). Her documented abilities still apply as written and are never quietly weakened.
- **Player-character death (decided 2026-11-30):** The PC dies whenever the dice and the fiction say so, and every death triggers **Return by Death** (below). Her deaths are written in full.
- **Other permanent outcomes (decided 2026-11-30):** Maiming and capture are possible; non-lethal injuries last until she dies (Return by Death). Loss of abilities is possible only with a very well-reasoned in-world cause, never a convenient or generic one (`CLAUDE.md` §3), or through her oath (Other House Rules → Oath).
- **Combat reflexes (decided 2026-11-30):** The GM may narrate the PC's involuntary reflexes: dodging, flinching, parrying, raising her shield, catching her balance. Abilities she *chooses* to use as a reaction are decisions: outside interactive novel mode the GM stops and asks.

## Return by Death

> The PC's one extraordinary power (brief §4). **Decided 2026-11-30.** Engine support built on 2026-11-30: `campaign.py anchor` and `campaign.py loop`, with the `loops/` records (`CLAUDE.md` §3, Return by Death).

- **Trigger:** every death of the PC returns her to the current **return point (anchor)**. There is no other way back.
- **Anchors:** fixed, GM-only, and held in `secrets/`. Her first anchor is the moment she wakes after being found. An anchor moves forward only at turning points the GM sets; she learns where she wakes only by dying.
- **Secrecy:** she cannot tell anyone. Trying brings something terrible; its exact form is GM-only.
- **Memory and cost:** she feels and remembers everything. Pain, fear and trauma accumulate in her mind and are written honestly. No other magical toll.
- **Body:** injuries that do not kill her stay until she dies; her body resets on death. Only her mind keeps everything.
- **World reset:** the world returns to the anchor exactly. Every NPC forgets, lovers included. Only she remembers; relationships are rebuilt each loop.
- **The source** of the power, and a **late-game power** unlocked only when enough truths about the loop have been uncovered, are GM-only and revealed only through play.
- **Aftermath of a death (decided by the player, 2026-11-30, chapter 002):** after each death, and before her new cycle begins, the erased timeline is explored. The GM writes one or more **aftermath** turns: non-playable segments in true omniscient, with NPC points of view and thoughts (Narrative Preferences → Omniscient non-playable segments, depth option a), showing how people react to her death and what happens afterward in that timeline. The GM proposes how far the aftermath runs (hours, days, moons, or longer) and whose eyes it follows; the player may extend it, shorten it or steer it. Dice still decide uncertain outcomes in it. The aftermath ends when the player says so (for example "wake her"); her new cycle then begins with `campaign.py loop`.
  - **Player knowledge only.** Nothing in an aftermath enters her Knowledge; she never sees it. Secrets shown in it are logged in `secrets/secrets.md` → Revealed Secrets as revealed to the player, not the PC.
  - **Records.** Aftermath turns are saved with `save`, under a transcript scene heading. `campaign/state.md` keeps the date and place of her death until `loop` runs (the loop log takes the death's date from it). What happens in the erased timeline after her death is recorded in `loops/aftermaths.md` (player-visible), not in the world records, which `loop` restores to the anchor.
- **Records:** transcripts stay append-only; each loop gets a heading in the chapter ("Loop 3 — waking on day 1 again"). Anchor snapshots, the loop log and per-loop divergence lists live in `loops/` (brief §4, Records). NPC Knowledge rows carry the loop they belong to.

## Magic and the Supernatural

> Setting baseline for magic in the world at large.

- **Baseline (decided 2026-11-30):** Magic is rare, ambiguous, and frightening to most people, as in the books.
- **PC magic precedence (decided 2026-11-30):** **Otherworldly.** The PC's abilities come from outside this world and work exactly as documented in `player/character.md`, whatever Westeros's own magic baseline (`CLAUDE.md` §3). To Westerosi eyes they resemble nothing they know; NPCs react on their own terms and knowledge (§4).
- **Visibility of magic in the world at the campaign start:**
- **Notes:**
  - **Radiant energy and the dead (decided by the player, 2026-11-30, during chapter 001):** Westeros has no radiant power of its own, which is why its lore holds fire as the way to hurt the dead. Radiant energy is **especially effective against the undead**, more than fire. In this campaign **wights are undead** under the PC's 5e rules: her radiant damage harms them, Divine Smite deals its extra 1d8 against them, and Divine Sense detects them. **The Others are not undead:** radiant damage affects them only as ordinary damage, Divine Smite gets no extra die against them, and Divine Sense does not detect them as undead. What kills the Others stays as in book canon.

## Travel and Time

- **Travel speed reference:** <!-- e.g. a source or agreed rule of thumb; otherwise reasonable extrapolation, recorded when used -->
- **Time skips:** See Delegation (`CLAUDE.md` §2).
- **Event roll on every time skip (decided 2026-11-30):** Every time skip, whoever starts it, unless the player asks for that skip to have none, includes a d100 roll to see whether something **of consequence** happens during it. The roll is open, per the Resolution System: the GM states the chance first, set by the length of the skip and the circumstances (place, season, danger, who is looking for the PC), then rolls. On a success, the GM interrupts the skip at that event and hands control back where the PC would react or decide (`CLAUDE.md` §2). Hidden NPC rolls remain allowed only where disclosing them would reveal what the PC cannot know.
  - **Chance scale (decided 2026-11-30):** "Of consequence" includes not only danger but visitors, messages, quarrels, NPCs acting on their own plans, beasts and news.

    | Skip length | Safe, quiet place | Busy place (castle, town) | Wilderness / travel | Danger or someone searching for her |
    |---|---|---|---|---|
    | Up to a few hours | 15% | 25% | 30% | 40% |
    | Overnight / half a day | 20% | 30% | 40% | 50% |
    | A full day | 30% | 40% | 50% | 60% |
    | Several days | 50% | 60% | 70% | 80% |
    | A week or more | 70% | 80% | 90% | 95% |

    Modifiers: **+10%** if several NPCs have active plans involving her that could come due during the skip; **−10%** if she deliberately secludes herself (a guarded door and the like).

## Economy

- **Currency:** gold dragons, silver stags, copper pennies (and Essosi coin where relevant).
- **Notes:**

## Content Boundaries

> Binding on the GM (`CLAUDE.md` §10) once confirmed. The player may pause or veil any scene OOC at any time.

- **Lines (never included) (decided 2026-11-30):** No additional lines. The GM's own limit on sexual content is recorded under Sexual content; age requirements are in `world/canon.md` → Age-Adjusted Continuity.
- **Veils (happens off-screen / fade to black) (decided 2026-11-30):** None. Nothing is veiled and no punches are pulled: the player chose a fragile PC to feel the dangers and ugly consequences of the world, and softening the narrative would defeat the purpose. Her deaths are written in full.
- **Tone preferences (decided 2026-11-30):** Mature, taking its inspiration from the books: a dark and grim world full of peril and lust, and the narration should reflect that. The full range of ASOIAF's mature and darker subject matter, unsanitised where narratively relevant: brutal violence, warfare, injuries, torture, executions, political coercion, slavery, manipulation, exploitation, abuse, trauma, sexuality, nudity, seduction, romance, jealousy, luxury, sensuality, pleasure, humour and affection. Adult, unsoftened and character-driven, not unrelenting misery or shock for its own sake.
- **Sexual content (decided 2026-11-30):** Depicted on-page in literary rather than graphic language. Anatomical description of the sex act, explicit language for genitals, and step-by-step mechanics are left out. This limit is the GM's own, not a table preference.
- **Player-supplied explicit text (decided 2026-11-30):** The player may supply explicit text written elsewhere; it is saved verbatim as player input and, if the player adopts it, becomes campaign continuity by retcon. The GM does not continue, expand, rewrite or summarise such text explicitly; records refer to it in plain terms.
- **Sexual encounters: narrate, then stop (decided 2026-12-04, OOC exch. 0195):** When a sexual encounter happens in play, the GM narrates as much of it as the Sexual content limit above allows, in literary language and in full sensual detail, and ends the turn at the point where going further would cross that limit. The GM does not fade to black, skip past the encounter, summarise the rest or jump to afterward. The player then either steers from that point (the GM continues within the same limit) or brings back text written elsewhere, which is handled under Player-supplied explicit text, above. The stop is a natural turn ending (Interactive Novel Mode); the turn counts as a narrative turn and carries the turn footer.

## Canon and Spoilers

- **Books the player has read:**
- **Spoiler tolerance (decided 2026-11-30):** Unrestricted. The GM may use its full knowledge of the published books to keep the world continuous. The PC does not possess this knowledge: player knowledge, GM knowledge and character knowledge stay distinct (`CLAUDE.md` §5). Spoiler tolerance does not make GM-only campaign secrets visible (Other House Rules).

## Narrative Preferences

### Interactive Novel Mode (decided 2026-11-30: from the start of play)

> Carried over from Aeralith-RP, where it was adopted on 2026-11-26 (chapter 009). In force here from the first exchange of chapter 001. Switching to roleplay later is possible by agreement; record the switch and the exchange where it takes effect here and in the Change Log. While the mode is in force, `CLAUDE.md` §2 → Interactive novel mode governs.

- **Authorship (option A):** the GM writes the PC as a novelist writes a protagonist — her dialogue, thoughts, feelings, interpretations, decisions and actions — under the standing delegation **Full authorship of the PC** (Delegation). The player steers when they wish.
- **Steering:** any plain message from the player is direction (what happens next, where the story goes, a skip, a tone, a focus). Words the player gives the PC in quotation marks, and actions they declare for her, are used as given and override anything the GM would have written. The player may ask for any passage to be rewritten; a rewrite of saved text is a retcon (`CLAUDE.md` §7).
- **Turn length — chapter sections:** each turn is a chapter section of about **2,000–3,000 words** (player, 2026-12-05; was 4,000–6,000): one or a few connected scenes that move the story on. When something major lands (an arrival, a revelation, an attack, a death, a turning point), the turn may be a single scene and stop there so the player can steer. About 3,000 words is the ceiling. A turn ends at a natural chapter beat, not mid-moment.
- **Perspective:** third person, past tense. The narration may move between the PC and other characters within a turn, each section in the deep third-person limited style below (Narrative perspective and psychological interiority), **including the PC's own sections**. NPC sections keep the depth rule (option a) and its handling of revealed secrets.
- **Multiple POVs, ASOIAF style:** the PC is the main character, but the novel is told through several point-of-view characters in the manner of the books. Each POV character is the protagonist of their own sections: their own goals, fears, private stakes and storylines, followed for their own sake and not only where they touch the PC. Sections are headed with the POV character's name, as in the books (e.g. **JON**), and each is written in that character's deep third-person limited voice. POV characters are chosen from those with real stakes in the story at that point; a section may follow events the PC is nowhere near. The PC's own sections appear regularly and carry the main line. (Brief §2: the first chapter opens with the POVs of those who find her.)
- **Dark, complex characters:** the morally dark and complex characters are developed in play as full POVs with their own aims. NPCs still owe the PC no default interest (`CLAUDE.md` §4).
- **Book characterisation:** characters are written to their **book** characterisation, never the show's (e.g. Jon complex, ambitious, observant, political and sharp-tongued; Jaime and Tyrion as the books' complex figures, Tyrion ugly and capable of cruelty).
- **Sensual detail:** everything short of an explicit sex scene is described in full sensual detail — kisses, touch, breath, taste, scent, tongues — naming sounds and touch precisely (a gasp, a moan, a whispered name; nails, teeth) rather than "a sound" or "a touch". The literary limit on sex scenes stands (Content Boundaries).
- **Interiority in the moment, never flash-forward:** interiority stays in the present of the scene. Flash-forward constructions ("would remember until the day he died", "she would later learn" and the like) are not used.
- **Dice kept:** uncertain outcomes are still rolled under the Resolution System, for the PC and NPCs alike, and the result binds the story; the GM writes what she does, the dice say whether it works. Rolls are reported as before.
- **Secrets kept hidden:** Other House Rules → GM-only secrets is unchanged. Plots, NPC agendas, anchors and the canon clock stay hidden from the player and surface through the story.
- **Unchanged:** NPC independence and knowledge limits, canon and continuity, the content boundaries, capture, checkpoints, chapters and pull requests (`CLAUDE.md` §4–§8). The roleplay preferences below still govern prose, NPC segments and the weaving of any lines the player gives her.

### New rules from the lessons of Aeralith (decided 2026-11-30)

- **Record check before every turn:** before writing, re-read the records of every character on-page and check every physical detail (eyes, hair, height, injuries), every date and every "who knows what" against them. Never write such details from memory. (Aeralith's chapter 013 opened with six slips, all from writing from memory.)
- **Pacing:** every turn moves **at least one relationship and at least one plot thread** forward. The world acts on its own; no stretches where nothing happens.
- **The PC's appearance is a focal point** in every turn in which she is seen, as recorded in `player/character.md`, never muted or toned down.

### Pace and accuracy (decided 2026-12-04, player, chapter 009, OOC after exch. 0185 and exch. 0189)

- **Continuity sheet before every turn:** before writing any narration, read `campaign/state.md` → **Continuity Sheet** and check every time span, date, age, quote of an earlier line, distance, relationship milestone and fact about her body in the turn against it, or against the file it cites. Never write these from memory. Count days for every "ago"; never round to "a fortnight" or "a moon". The sheet was built from a survey of every correction made in chapters 001–009; the GM keeps it current at every checkpoint (new key days, milestones, distances, ages) and adds each chapter's recurring slips to it when the chapter closes.
- **Turn footer on every narration:** every narration ends with a one-line OOC footer, inside the final block: `((Chapter NNN · turn N of about 8–12 · day D, Mth moon, Dth day))`. *N* counts only narrative turns in the current chapter: exchanges whose GM response is story narration. OOC exchanges, table commands and agent hand-backs are not counted. The running count and its exchange numbers are kept in `campaign/state.md` → **Narrative turns**, updated before each narration.
- **Chapter length:** about 8–12 narrative turns. When the count nears that range, the GM suggests a closing beat OOC in the footer.
- **Unchanged by choice:** per-turn bookkeeping stays as it is, since lighter bookkeeping risks stale records; turn length was shortened to 2,000–3,000 words on 2026-12-05 (Interactive Novel Mode).
- **Not session memory:** these rules live here, in `CLAUDE.md` §11 and in the play skill, so that any new session applies them without relying on an earlier conversation.

### Romance (decided 2026-11-30)

- Romance is the heart of the campaign, otome-style, with ASOIAF characters; dark, obsessive and possessive characters are especially wanted. The plot keeps moving too (Pacing).
- Everyone is fair game within the age rule (`world/canon.md` → Age-Adjusted Continuity). The player prefers man–woman romance with the PC as the woman, without closing other pairings.
- Every route is earned against the character's **book** characterisation and real dangers; a love interest is as likely to harm her as to love her. NPCs owe her no default interest (`CLAUDE.md` §4). Under Return by Death, every route is forgotten by the NPC at a reset and must be earned again.

### Roleplay preferences (used in roleplay mode, and for NPC segments and player-given lines in novel mode)

- **Perspective / tense:** third person, past tense (default)
- **Omniscient non-playable segments (decided 2026-11-30):** In **non-playable segments**, the GM narrates in **true omniscient**, including NPCs' thoughts, feelings, doubts and reasons. These segments are: (1) stretches where the PC is not acting or perceiving (for example, while she is unconscious); (2) off-screen interludes the player asks for; (3) any "non-playable long segment" the player asks for, **even when the PC is involved**; and (4) NPC POV segments at the end of chapters, in which the PC may appear. Limits:
  - Outside interactive novel mode, **the PC's own thoughts, feelings and interpretations are never narrated** (`CLAUDE.md` §2). In these segments she appears as the NPCs perceive her. She makes no new meaningful choice in a segment unless the player has declared or delegated it; if one becomes necessary, the GM stops and hands back control.
  - **Depth (option a):** NPCs think fully and truthfully, including hidden agendas and private knowledge. If GM-only secrets or book mysteries come up naturally in their thoughts, they are shown. A secret revealed this way becomes **player knowledge only**: it is logged in `secrets/secrets.md` → Revealed Secrets as "revealed to the player, not the PC", and the PC learns it only through play (`CLAUDE.md` §5, Player knowledge versus the PC's knowledge).
  - Once the PC can act and perceive in playable narration, the GM returns to her limited perspective (`CLAUDE.md` §5), outside interactive novel mode.
  - **Narrative perspective and psychological interiority (player's guideline, carried over):**
    - Write each POV segment in **deep third-person limited**, with extensive **free indirect discourse** and psychologically rich interiority, filtered through the POV character's personality, education, culture, memories, prejudices, values, intelligence, desires and experience. The reader should inhabit the character's consciousness, not merely observe their behaviour.
    - Characters **actively interpret** what they witness: opinions, judgements, speculation, associations, memories, doubts, rationalizations, comparisons, contradictions and evolving conclusions.
    - Emotional repression is not an absence of thought: a character may be outwardly composed, guarded or inarticulate while having a complex, active inner world.
    - Use **sparingly**, never as a substitute for interiority: "He did not know why", "She could not name the feeling", "He did not remember doing it", "Something stirred within him", "She did not allow herself to think about it", "He found himself…", "He did not know when it had happened".
    - Avoid repetitive observational narration (runs of "he watched / he saw / he felt / he thought"); fold observation and thought into the prose through free indirect discourse.
    - Vary sentence length, paragraph structure, rhythm and psychic distance. Do not manufacture significance through excessive fragments, repetition, italics or deliberate vagueness.
    - Every POV character is an **independent psychological entity** with concerns, ambitions, relationships, biases and motives of their own; segments must not reduce them to spectators of the PC or instruments for showing her beauty, power or exceptional nature. They may admire, distrust, misunderstand, resent, desire, fear, criticize or disagree with her as their character and circumstances dictate.
    - Let significant events generate sustained reflection: what they feel, what they believe happened and why, what it means to them, and how it challenges or confirms their worldview.
    - Preserve ambiguity where the character truly lacks knowledge, but distinguish genuine uncertainty from an unwillingness to explore their psychology.
    - Aim: mature, immersive, character-driven literary fantasy with distinctive voices, psychological depth, natural prose and meaningful subtext. (The player's example, Jon on "I told them you are mine": *Hers. Gods, did the woman ever consider the things she said before saying them? … But Father would have said* my son. *Robb would have said* my brother. *She had simply said* mine*, as though no further explanation were necessary. … He hoped, at least, that Robb had not heard her.*)
- **Turn length (decided 2026-11-30):** Cinematic and literary-immersive: rich, novel-like description of architecture, clothes, scents, sounds, food, atmosphere, gestures and subtext. In roleplay mode, long prose never means long stretches of taking control from the player: write expansively until the PC has a meaningful opportunity to act, then stop.
- **Pacing (decided 2026-11-30):** NPCs speak naturally, interrupt one another, act simultaneously and pursue their own business. Routine moments are summarised or skipped (Delegation). No menu-like choices at the end of turns.
- **Weaving the PC's declared words and actions (decided 2026-11-30):** Every narration puts on the page what the player declared the PC says and does. It need not come first: it is woven naturally through the passage where it fits, and the declared actions are elaborated in outward, physical detail to fit the prose (how she smiles, moves, holds herself, how the light falls on her), never adding thoughts, feelings, motives, further words or choices (in novel mode, the GM's own authorship around them is unaffected). The PC's words are used as given, or as close to them as possible (per Delegation → Rendering the PC's dialogue), adding nothing. When the player gives speech indirectly and a direct rendering would need invented content, it is reported indirectly instead. Declared actions are narrated as stated. The PC's lines are never skipped, summarised away or left implied by the NPCs' answers.

## Delegation

> Standing permissions for the GM to voice or decide limited things for the PC (`CLAUDE.md` §2, Delegation). Only the player adds or removes entries. All rows below were carried over from Aeralith-RP and confirmed in Session Zero on 2026-11-30.

| Permission | Scope and limits | Granted (date) |
|------------|------------------|----------------|
| GM-initiated time skips | The GM may start narratively appropriate skips of any length without asking first. Never skips over important encounters, threats, discoveries or decisions needing the player's input, or meaningful chances for the PC to interact or intervene. Never invents the PC's voluntary choices, thoughts, dialogue, actions, relationships, agreements or travel decisions during the skip (except under Full authorship below). NPCs and factions keep pursuing their own plans during skipped time (`CLAUDE.md` §4). | Decided 2026-11-30 |
| Rendering the PC's dialogue in their own words | When the player states what the PC says, in the third person or the first person, the GM renders it as direct speech in the PC's own voice, in the register of ASOIAF (period diction, no modern idiom), consistent with their established personality. **Wording only:** the GM keeps the player's meaning and adds nothing to it: no extra claims, promises, oaths, lies, revelations, concessions, threats, emotions or intentions. Actions stated with the speech are narrated as trivial implied actions. If the meaning is unclear, the GM asks OOC first. Words the player writes in quotation marks are used as written, apart from minor punctuation. | Decided 2026-11-30 |
| The PC's thoughts on cue | When the player writes that she "asks herself", "pictures herself", "wonders to herself" or the like, the GM has full creative freedom to write her inner thoughts and her answer to that question, in her established personality. Covers only that thought or question; it does not extend to her outward words, oaths or actions unless the player also hands those over, one instruction at a time. | Decided 2026-11-30 |
| Full authorship of the PC (interactive novel) | While Interactive Novel Mode is in force (from the first exchange of chapter 001), the GM writes **everything** the PC says, thinks, feels, interprets, decides and does, as the protagonist of a novel. Included, by name: dialogue; inner thoughts, emotions and emotional interpretation; decisions and choices of every weight; oaths, promises and vows; lies; revealing or keeping secrets (her origin, her powers, her guide; Return by Death itself stays bound by its secrecy rule); major commitments; violence, including killing; romance and intimacy within the Content Boundaries; and uses of her abilities. **Limits:** she stays consistent with her established personality, dossier, precedents and campaign history, and changes only as the story earns it; dice still decide uncertain outcomes; lines and actions the player gives her override the GM's; the player may steer or ask for a rewrite at any time. Supersedes the narrower rows above where they overlap; those rows stay as the rules for anything the player writes for her. | Decided 2026-11-30 |

## Out-of-Character Conventions

- OOC messages use `((double parentheses))` or start with `OOC:`.
- **OOC in transcripts (decided 2026-11-30):** full. Out-of-character exchanges (player messages beginning `((` or `OOC:`, and the GM's replies) are transcribed verbatim and marked as OOC. **Limits, disclosed:** capture runs only while play is on, so Session Zero and other conversations outside play are not captured; table commands (PLAY, SAVE, PAUSE …) stay one-line markers; an OOC remark inside an in-character message is saved as part of that exchange; and OOC exchanges carry the same verification labels and gap rules as any other (`CLAUDE.md` §8).
- Table commands: the player types **SESSION ZERO**, **PLAY**, **SAVE**, **PAUSE**, **RESUME**, **END CHAPTER**, or **FORCE UNLOCK** as a whole message (`CLAUDE.md` §9, Table commands).
- **Wait for the GM's reply to finish before sending another message.** Messages sent during a reply are queued and may arrive combined into one; if a combined message is ambiguous, the GM asks OOC before acting on it (`CLAUDE.md` §2).

## Campaign Infrastructure

> Transcript capture and the save/resume scripts (`CLAUDE.md` §8). Only the player changes this setting. While it is **No**, `scripts/campaign.py play` refuses to start and nothing is captured. Play also stays blocked while any required Session Zero item is undecided.

- **Campaign infrastructure deployed:** Yes (set by the player in Session Zero, 2026-11-30)

## Other House Rules

- **GM-only secrets (decided 2026-11-30):** The player will not normally read `secrets/`. The GM independently maintains hidden continuity — NPC motivations, conspiracies, off-screen events, private plans, anchors and settled answers to mysteries — consults the existing records before advancing related events, and never silently rewrites an established secret to suit a new scene. Because commits and pull requests can show secret files, player-facing summaries, proposals and pull-request descriptions do not display their contents unnecessarily.
- **Reading copies (decided 2026-11-30):** **only on the player's request**, not at every chapter end. When one is asked for, it is made per `CLAUDE.md` §8 → Reading copies. Backfill rows then cite the transcript's exchange numbers only, until a copy exists.
- **End-of-chapter backfill (decided 2026-11-30):** at every END CHAPTER, the knowledge backfill builds every NPC's Knowledge table for the chapter (`CLAUDE.md` §9, step 1), and the character records are brought up to date: each NPC's record (`characters/`) and the PC's dossier (`player/character.md`, by proposal for the player's approval).
- **Level advancement (decided 2026-11-30):** milestones, mainly up to the GM: slow, tied to what she survives, judged by the GM and recorded with the milestone in `player/character.md`.
- **Feats by training (decided 2026-12-01):** a feat may be learned from a qualified teacher by sustained training (after *Xanathar's Guide* downtime training): ten workweeks of regular lessons, not lengthened by a low Intelligence; time away from the teacher pauses it. First use: the Healer feat with Maester Aemon, from day 54. Milestones are logged in `player/character.md` → Milestones; GM-only triggers in `secrets/`.
- **Oath (decided 2026-11-30):** small lapses keep her powers; a deliberate, unrepented betrayal of her oath's tenets puts her on the road to Oathbreaker, decided in play. Details in `player/character.md` once recorded.
- **Chapter titles (decided 2026-11-30):** the GM titles each chapter at its end; the player may change a title.
- **Drinking contests (decided 2026-11-30):** from the third cup each drinker rolls d20 + modifier against a target starting at 8 and rising 1 per cup; a failure is a drunk mark; at 3 marks slurring and −2; at 5, under the table. The PC's modifier is her Constitution modifier; any special tolerance is set by precedent. Rolls in the open; the player may stop or act between cups.

## Change Log

| Date | Change | Agreed by |
|------|--------|-----------|
| 2026-11-30 | Repository set up as a new campaign from Aeralith-RP (paused at exchange 0761), following `notes/new-campaign-brief.md`: engine copied (CLAUDE.md made character-neutral: novel mode and reading copies follow this file; a record check added to the pre-turn checklist); empty records; Aeralith's table rules, interactive-novel rules and roleplay rules carried over as defaults to confirm; Aeralith-specific rules (her romance, spell list, lessons, druid levels) not carried over; the brief's proposals (format, Return by Death, romance, no veils, record check, pacing) added as defaults. Nothing from Aeralith-RP's story carries over. | Player (setup request) |
| 2026-11-30 | Session Zero: reading copies on request only; knowledge backfill and character-record updates at every END CHAPTER; milestone levelling, mainly up to the GM; time-skip event roll on every skip unless the player asks otherwise. | Player |
| 2026-11-30 | Session Zero: Aviel's dossier, background (details left to the GM) and starting possessions, condition and Knowledge recorded in `player/character.md` (prepared spells *bless*, *cure wounds*, *shield of faith*, *detect magic*; Sentinel Shield bearing her eye); items marked Decided. | Player |
| 2026-11-30 | Session Zero: campaign start point confirmed (brief §2): 298 AC, about a month before the royal court reaches Winterfell; the GM set the date as 8th moon, 1st day (`world/canon.md` → Campaign Start Point). | Player |
| 2026-11-30 | Session Zero: premise and starting location: she is found unconscious, with her gear, by a Winterfell hunting party (Jon, Robb, Theon, Jory and company) in the wolfswood, about a day's ride from the castle (`campaign/state.md` → Campaign Setup). | Player |
| 2026-11-30 | Session Zero: all remaining defaults confirmed by the player (resolution system; combat and danger; Return by Death; magic; content and tone; spoilers; canon additions, mysteries policy and age rule; secrets visibility; interactive novel from chapter 001; narrative preferences; romance; delegations; chapter titles; drinking contests; OOC in full). Campaign title: Aviel-RP. Age roster kept unchanged for the 298 AC start. | Player |
| 2026-11-30 | Session Zero: campaign infrastructure deployed set to Yes by the player. Session Zero complete. | Player |
| 2026-11-30 | Return by Death engine built (`campaign.py anchor` and `loop`, `loops/` records, tests) under a maintenance grant the player approved. | Player |
| 2026-12-03 | The PC may prepare paladin spells from the 2024 *Player's Handbook* list as well as the 2014 list (Resolution System). | Player |
| 2026-12-03 | Her *find steed* is a true ki-rin, its abilities unlocking with her level (`player/ki-rin.md`). | Player |
| 2026-11-30 | Magic: radiant energy is especially effective against the undead (wights), not against the Others; wights count as undead for her Divine Smite and Divine Sense (Magic and the Supernatural → Notes). | Player (OOC, chapter 001, exchanges 0006–0007) |
| 2026-11-30 | Return by Death: aftermath turns after each death, exploring the erased timeline before her new cycle (Return by Death → Aftermath of a death). | Player (OOC, chapter 002, exchange 0031) |
| 2026-12-01 | Other House Rules: feats by training (Healer with Aemon); milestone log. | Player (ch. 003) |
| 2026-12-04 | Narrative Preferences → Pace and accuracy: the continuity sheet is read before every turn; every narration ends with the turn footer (narrative turn count); chapters run about 8–12 narrative turns; bookkeeping and turn length unchanged. | Player (ch. 009, OOC after exch. 0185; exch. 0189) |
| 2026-12-04 | Content Boundaries → Sexual encounters: narrate as much as the sexual-content limit allows, then stop the turn there; the player steers from that point or brings back text written elsewhere (Player-supplied explicit text). | Player (ch. 009, OOC exch. 0195) |
| 2026-12-05 | Interactive Novel Mode: turn length shortened from 4,000–6,000 to about 2,000–3,000 words, from the next narration. | Player (outside play, from the Ishara-RP session) |
