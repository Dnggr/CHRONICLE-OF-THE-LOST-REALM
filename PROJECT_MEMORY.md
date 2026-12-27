# Project Memory

This is the durable record of design decisions made in collaboration. It is
updated after project-relevant user conversations; it intentionally stores
summaries, not private or verbatim chat transcripts.

## 2026-08-02 — Novel pacing and long-form direction

- The user wants the game to read like a slow-paced fantasy novel, with context
  and NPC introduction before urgent choices.
- Desired tonal palette: fantasy adventure, love, revenge, redemption,
  suspense/thriller, drama, fiction, and consequential gore.
- Long-term ambition is 1,000+ hours of replayable play and approximately
  10,000 pages of authored/variant narrative. Build this through event arcs,
  relationship routes, legacy variation, and reusable scene systems—not one
  linear mandatory script.
- Added `npc_dialogue_and_routes.txt` as the authoring reference for voice,
  feelings, slow-burn routes, and novel-pacing rules.
- Added Old Hendrik roadside scenes between every origin opening and the
  caravan/ruin path, so the Harvest Failure has human context before Mira
  Talbot asks for help.
- Future content must update this file when it changes a design decision or
  implementation sequence.

## 2026-08-02 — Legacy and first event implementation

- The Story & Systems Bible contains a formal Living Legend / Retired Hero
  design. It is documented but not yet implemented in Dart.
- Events 0 (Harvest Failure) and 1 (Salt Road Rebellion) are playable.
- Event 2 is currently only foreshadowed at the Event 1 coda and needs authoring
  before the campaign can continue.

## 2026-08-02 — Events 2–5 playable campaign spine

- Events 0–1 were reviewed; the missing work was Event 1's coda handoff, which
  now leads to Event 2 instead of ending the active run.
- Added playable scene graphs for Event 2 (Northern War), the conditional Event
  3 (Sun Temple Schism), Event 4 (Hollow Reaches Plague), and Event 5
  (Succession Crisis). They use dialogue, NPC trust/status, reputation, and
  persistent world flags to carry consequences between arcs.
- Added `docs/story_timeline.md` as the human-facing campaign handoff map. JSON
  scene files remain the runtime source of truth; the timeline prevents missing
  transitions while later events are authored.
- Event 5 is intentionally the current authored endpoint and foreshadows Event
  6; when Event 6 is implemented, replace its terminal coda with a handoff.

## 2026-08-02 — Narrative reveal motion

- New scene-log entries now reveal their complete lines in a short staggered
  fade/slide/size animation after a player chooses an option. The scroll view
  follows the expanding passage so it reads as new text arriving, rather than
  jumping to a fully rendered block at the bottom.

## 2026-08-02 — Reading-first NPC route direction

- The user wants a vast, reading-first fantasy game where the player develops
  emotional attachment to NPCs and their own character, rather than rapidly
  clicking through decisions.
- Treat the existing NPC registry as a foundation, not completed content.
  Future work should author recurring 6–12 beat routes, long quiet interludes,
  and delayed consequences; avoid choice prompts for mere page turns.
- Added the first post-rebellion reading interlude and `docs/npc_route_matrix.md`
  to distinguish currently playable NPC beats from the NPC-route backlog.

## 2026-08-02 — Literary depth and minimal interaction direction

- The user wants original, literary dark-fantasy prose with richer lore,
  distinct origin voices, and emotional character interiority; do not imitate
  living or copyrighted authors directly.
- The interface should be minimalist and responsive: prose-led choice rows with
  motion feedback, not oversized ornamental buttons, plus quiet non-blocking
  notice text when a major world event is close.

## 2026-08-02 — Royal Heir first deep-route pass

- Chose Royal Heir as the next origin to deepen because it naturally connects
  Ser Aldous Fenn, Lady Ysolde Marrow, family history, court lore, and the
  Succession Crisis.
- Added a birth/childhood/family route before the shared road, with remembered
  choices that affect Aldous and Marrow trust.
- Added `docs/production_priorities.md` as the detailed, prioritized record of
  completed work and next production tasks, per the user's request.

## 2026-08-02 — Ser Aldous reading-heavy route, Act 1

- Added Royal Heir-exclusive Aldous scenes after Events 1, 2, 4, and 5. They
  cover shared time with townsfolk, a close tavern attack, aftermath, war
  watch, Elowen's counsel, and a final Capital vigil.
- The tavern scene makes the player's physical actions, spoken dialogue, and
  the surrounding townsfolk's responses explicit; mercy and intimidation carry
  separate trust/reputation consequences.

## 2026-08-02 — Complete major-event spine

- Interpreted the request to implement all events as completing the remaining
  numbered major campaign events (6–8), following Events 0–5 already authored.
- Added Event 6 (Salt Sea Invasion), Event 7 (Dark Legion), and Event 8 (Demon
  Lord) scene graphs. Event 5 now hands off to Event 6; Event 7 can end a
  surviving run or route a fallen realm to the capstone.
- Updated the author timeline and README to show Events 0–8 as the complete
  major spine. Minor catalog events remain future optional content.

## 2026-08-03 — Mira Talbot route, Act 2

- Audited the campaign from the prologue through the endings: scene JSON,
  targets, NPC ids, and route gates are valid; only deliberate final-ending
  scenes have no choices.
- Added an Event 1 follow-up route for high-trust and estranged Mira states:
  returning to Talbot farm, family context with Tovin, a farmers' cooperative
  conflict, and an unresolved estrangement path. The route records friendship,
  defiance, or estrangement for later prose.

## 2026-08-03 — Salt Road culture and dialogue route

- Added a reading-heavy Salt Road route for Yeva Solt, Petra Voss, and Tamsin
  after the Rebellion: market road-bread, a guild-supported orphan house,
  carrier-family history, bell codes, and recurring local idioms.
- The route uses longer player/NPC dialogue and records relationship decisions
  about Yeva's secret support, Petra's view of loyalty, and Tamsin's truth.

## 2026-08-03 — Priority 1 backlog: Hendrik aftermath, Mira letters, Salt Road check-in

- The user asked to broaden existing content specifically (more dialogue and
  routes on what already exists) rather than add new breadth, and asked for
  ready-to-paste output. Worked directly from `docs/production_priorities.md`'s
  unchecked Priority 1 items rather than picking new scope.
- Added Old Hendrik's aftermath: a saved branch (a real teaching scene or a
  rest-first alternative, either way inheriting his toolkit) and a dead
  branch (two grief options, inheriting his whetstone). Both set
  `world_flags.hendrik_legacy_tool` as a hook for later scenes to react to —
  nothing downstream reads it yet; flagged as follow-up work in
  `production_priorities.md`.
- Added Mira Talbot's post-Event-4 farm letters: a courier check-in gated on
  trust/estrangement, and — for the trusted branch — a real adult choice
  (cover a farmer's debt for gold, write back with only encouragement, or
  leave the letter unanswered), each with distinct trust/reputation
  consequences.
- Added one Yeva/Petra quiet interlude + decision after Event 2 (matching the
  existing Salt Road culture route's tone), gated on Yeva trust. The same
  treatment for Events 4 and 5 remains unchecked in production_priorities.md
  — deliberately scoped down to one solid addition rather than three thin
  ones in a single pass.
- Engine gap found and fixed while wiring this in: `inventory_add` was used
  in the new Hendrik scenes (handing over a toolkit/whetstone) but
  `GameController`'s effects handler didn't support that key yet — only
  `gold` had been added previously. Added `inventory_add` alongside it.
- Ran a full referential-integrity check across all 15 scene files after
  editing (130 scenes, no dangling references, no duplicate scene ids) since
  this session edited existing files rather than only adding new ones.
## 2026-08-03 — Choice-reaction rule + fixing the "skipping" bug in the opening arc

- The user reported that reading the game felt like "skipping" and left them
  lost, and asked specifically for reactions to choices (what happens next,
  in-world, immediately after picking one) rather than a vague pacing pass.
- Root cause found in the actual scene JSON, not the prose style: several
  branch points had many different choices — sometimes 8 or 9, representing
  different origins or entirely different actions — all landing on the exact
  same next scene with one generic line that reacted to nothing specific.
  Separately, three stat checks had their success and failure outcomes
  pointed at the identical next scene, so failing read exactly like
  succeeding. Both are the same underlying bug: a choice with no felt
  consequence before the story moves on.
- Added a new non-negotiable rule (rule 9) to `npc_dialogue_and_routes.txt`,
  plus a checklist item, specifically naming this failure mode and requiring
  every stat check to split success/failure and every multi-choice
  convergence point to react to a `world_flags.<key>` value set per choice —
  with a concrete self-test ("cover the choice list, read only the next
  paragraph — can you tell which choice was picked?").
- Fixed it in the part of the game every player reads first:
  - `prologue.json`: split the Hendrik wheel-repair check into
    `prologue_hendrik_wheel_fixed` / `_failed`, each with its own reaction
    before rejoining the same conversation.
  - `chapter1_harvest.json`: split the Mira fence-repair check the same way
    (`chapter1_harvest_fence_fixed` / `_failed`); split all three stat-checked
    origin routes at the granary scene (elf ward, dwarf mill, vampire
    compulsion) into distinct success/fail scenes; and rewrote
    `chapter1_harvest_mira_check` from one generic line into 12
    `narrativeVariants`, one per `world_flags.harvest_response` value, so
    every one of the granary scene's nine choices gets its own reacting text
    before the story converges.
  - `event1_rebellion.json`: same treatment for `event1_toll_trouble`'s eight
    choices — added `world_flags.toll_response` per choice and rewrote
    `event1_closed_doors` with 8 matching variants.
- Did NOT audit Events 2–8 or the Royal/Aldous/Salt-Road-culture route files
  for the same pattern this session — the rule now exists to catch it going
  forward, but the existing files there haven't been re-read against it yet.
  That audit is the natural next step if the "skipping" feeling persists past
  the opening arc.

## 2026-08-03 — Content density rule + full Wanderer intro overhaul

- The user pointed at a specific screenshot of a generic auto-inserted
  reaction line and named it as what "skipping" means, then set an
  explicit content-density floor: 15-20 choice points before an origin's
  first common event, 20-30 between common events, 50+ connected pieces
  leading into a world event. Asked to start with the Wanderer origin.
- Searched this session's copy of the codebase for the exact placeholder
  string shown in the screenshot and did not find it - flagged as
  possibly from a further-diverged live copy rather than guessed at.
- Added rule 10 (MINIMUM CONTENT DENSITY) to `npc_dialogue_and_routes.txt`
  with the user's exact numbers, a precise definition of "choice point,"
  and what the density is for (so it can't be satisfied by padding).
- Rebuilt the Wanderer origin's intro from one scene into `wanderer_intro.json`
  - 36 scenes, 15 real choice points, right at rule 10's floor. Introduces
  all 6 existing Wanderer Signature NPCs (Denn Halloway, Old Ferrick, The
  Tollkeeper, Saoirse Bellwether, Corwin Ashe, the Piebald Fool) plus a new
  backstory-only figure, Osric. Documented all of them as full NPC dossiers
  matching the existing format.
- Started `wanderer_event_corwins_sister.json` (the Wanderer's first common
  event, Corwin's search for his sister Elsa) - 6 scenes, a real opening,
  explicitly short of the 20-30 choice-point floor and labeled as such
  rather than left as a silent gap.
- Wired both into `SceneRepository`, repointed the Wanderer's entry point
  in `prologue.json`, removed the superseded single-scene intro. Verified
  referential integrity across all 17 scene files afterward: 181 scenes,
  zero dangling references.
- Explicitly NOT done: the other six origins' intros, and the rest of
  Corwin's search. Both noted as the clear next steps, not silently
  skipped.

## 2026-08-03 — Corwin's search, completed end to end

- User said the Wanderer overhaul was "much better" and asked to continue.
  Chose to finish Corwin's search fully rather than leave it at its Session
  19 placeholder and start a second origin - completing one thing felt more
  aligned with rule 10's spirit than starting a second half-finished thing.
- Built out a river crossing, a fishing-village lead, and a reveal that
  Elsa deliberately hid her trail (changed her name) rather than simply
  getting lost - then Millhaven, where the real reason emerges: an arranged
  marriage Corwin knew about and didn't stop.
- Three genuinely different approach paths at the moment they find her
  (confirm with Elsa first / bring Corwin immediately / watch before
  deciding), leading to 5 distinct named endings with real trust
  consequences, not one ending dressed up multiple ways.
- Corrected the Corwin dossier, written before this content existed, which
  had speculated Elsa might be found dead - rewrote it to match what was
  actually built (she's alive, hiding on purpose) rather than leave stale
  speculative notes next to the real, finished story. Added an Elsa dossier.
- Final count: 27 scenes, 11 real choice points for this one common event -
  under rule 10's 20-30 floor, logged honestly as such rather than padded.
- Verified referential integrity across all 17 scene files: 202 total
  scenes, zero dangling references, zero duplicates.
- Left undone: a Redemption branch for players who initially decline
  Corwin's search, and the other six origins' intros - both noted as next
  steps, not silently skipped.

## 2026-08-03 — Corwin's event pushed to the rule-10 floor; Civilian overhaul started

- Pushed `wanderer_event_corwins_sister.json` from 27 to 40 scenes / 11 to
  21 real choice points by splicing texture into the existing structure
  rather than padding: a callback to Saoirse's road-sense lesson from the
  intro actually paying off, fishing-village culture and the net-mender
  Bessa getting her own small story, Corwin's own childhood (not just
  Elsa's), a weather obstacle, Millhaven's guild culture, a doubt beat
  before the truth, and expanded beats in two of the three ending paths.
  Verified full reachability from the entry point after all the surgical
  retargeting - all 40 scenes confirmed reachable.
- Started Civilian's overhaul. Recognized this origin is architecturally
  different from Wanderer: its Signature NPCs (Mira, Hendrik, Yeva, Petra,
  Bailiff Reyes, Tamsin) are already the shared spine's cast that every
  origin meets, so the new intro doesn't re-introduce them - it builds a
  hometown (Aldenmoor), a mother, a sister, a village elder, and a
  childhood friend instead, none of whom are expected to recur.
  `civilian_intro.json`: 7 of a planned 15 choice points, explicitly
  logged as a start, not a finish - same pattern as how Corwin's event
  began before being completed.
- The existing single-scene Civilian intro (a messenger scene) was good
  content and got preserved as the new intro's climactic final beat rather
  than thrown away.
- Project total after this session: 224 scenes across 18 scene files,
  verified zero dangling references, zero duplicates.

## 2026-08-03 — Wanderer's second common event: Saoirse's past

- User asked to fully finish the Wanderer origin across as many turns as
  needed. Built the second common event: Saoirse Bellwether's past as a
  Royal Heir's bodyguard catches up with her, via an agent of Lady Ysolde
  Marrow (the already-established Royal Heir antagonist) - genuine
  cross-origin plot connection, not just a shared name.
- `wanderer_event_saoirse_past.json`: 15 scenes, 8 real choice points,
  trust-gated (npc.saoirse_bellwether.trust >= 3, else bypassed), three
  distinct endings. The "confronts Marrow" ending sets a world flag a
  future Royal Heir author can pick up directly.
- Rewired Corwin's 6 endings to route through this event's gate before
  reaching the shared spine.
- Caught my own mistake before it shipped: a stray leftover placeholder
  variant key from drafting, removed. Also corrected Saoirse's dossier,
  which had claimed a Royal-origin reaction variant existed - checked the
  actual JSON, it didn't, fixed the record rather than leave it wrong.
- Verified project-wide (239 scenes, 19 files, zero issues) AND ran a
  full reachability trace from the Wanderer's very first scene through
  both common events to the shared spine.
- Current state: intro done (15 CP), Corwin's event done and at floor (21
  CP), Saoirse's event is a real complete arc but under the floor (8 CP) -
  same state Corwin's was in before its texture pass. That's the next
  step toward "Wanderer finished."

## 2026-08-03 — Third common event (Tollkeeper), Wanderer origin-specific track complete

- Continued from Saoirse's event at 8/20 choice points: pushed it to 20
  via the same texture-splice pattern used for Corwin (approach beat,
  trust test, court lore, tactical prep, expanded thin branches,
  interrogation lore tied to the succession plot, camp-night beat,
  expanded endings).
- Built a full third common event: `wanderer_event_tollkeeper.json`. The
  Tollkeeper's own dossier called for exactly this ("escalates from toll
  to hostage if ignored too many times") - he's taken hostages including
  Old Ferrick, a deliberate callback to the intro. Three tactical
  approaches with real stat checks, an optional Bailiff Reyes cross-
  reference, four distinct endings for his fate. 20 choice points, 31
  scenes.
- Caught and fixed a real structural bug twice this session: retargeting
  ALL choices in a scene that already had stat-check success/fail
  branching only updates the success path, leaving failure pointing at
  stale content and risking double-applied effects. Fixed both instances
  by replacing the scene's choices outright instead of retargeting them,
  then ran a programmatic scan of the whole file for the same pattern -
  confirmed clean. This is now a known trap to watch for in any future
  splice work using this file's retarget helpers.
- Wanderer's origin-specific track (intro + 3 common events) is now
  COMPLETE: 76 real choice points, ~112 scenes, all at or above rule 10's
  floor. Verified full reachability from the very first scene through all
  three events to the shared spine.
- Flagged, rather than silently decided, an open scoping question: rule
  10 also wants 50+ pieces leading into a world event, but the world
  events are shared across all 7 origins - stuffing 50+ Wanderer-only
  content into each would unbalance them badly against other origins.
  Recommended treating the origin-specific track as satisfying rule 10 for
  Wanderer and building the world-event tier once, shared - logged in
  npc_dialogue_and_routes.txt for the user to confirm or override.
- Project total: 281 scenes, 20 files, zero issues.

## 2026-12-05 — Pixel-art UI direction, Dragon of Skell Ridge, two soft-lock fixes

- The user asked for the UI to become pixel art and for the story (world
  events) and dialogue to continue. Illustrations and portrait art are
  explicitly NOT a priority; placeholders stay.
- This replaces the 2026-08-02 "parchment serif" look. The reading-first,
  low-ornament intent of that entry still holds; only the visual language
  changed.
- `lib/ui/pixel.dart` is now the single source for the look: palette (ink,
  vellum, oxblood, verdigris, gold), fonts (Silkscreen for headings,
  Pixelify Sans for prose), `PxBox` (notched hard-edged panel with a solid
  offset shadow) and `PxButton` (sinks when pressed), plus `Px.theme` for the
  Material screens. New UI should compose these rather than hardcode colours.
- Reading screen changes: square framed portrait, ten-segment health bar,
  attributes in one row, boxed choices with previews, labelled Menu / Journal
  / Settings buttons (the dead inventory icon is gone; the Journal now lists
  what the hero carries), coloured name plates per speaker for `@Name:`
  dialogue, and dark mode now applies to the reading screen.
- Scroll behaviour changed: after a choice the view follows the new text only
  until the chosen line reaches the top, so the choice's aftermath and the
  opening of the next passage stay on screen.
- Removed the engine's generic fallback aftermath ("The choice settles into
  the room..."). A choice with no authored `aftermath` now shows nothing.
  Aftermath text renders through `NarrativeText`, so it can use `@Name:` and
  `_emphasis_`.
- New world event: `assets/scenes/event_dragon_skell_ridge.json`, placed
  between the War/Schism codas and the Plague. New NPCs in `npcs.dart`: Wren
  Calloway, Ridge-Warden Dagna Holt, Brother Ansel Quill, Captain Isolde
  Karr. Outcomes `appeased` / `bound` / `fled` / `slain` in
  `world_flags.dragon_of_skell_outcome`. Elf and Dwarf origins each get their
  own route; the Wanderer's `lore_dragon_rumor_known` is paid off in the
  opening. `bound` unlocks a new choice in `event6_beachhead`. Flag reference
  and open hooks are in `docs/story_timeline.md`.
- Bugs found by the scene-graph check and fixed:
  - `civilian_event_aldenmoor.json` was never listed in `SceneRepository`, so
    the Civilian intro's only exit threw at runtime.
  - `wanderer_tollkeeper_disposition` used `!=`, which the condition
    evaluator did not support, hiding every choice when the Tollkeeper was
    alive. The evaluator now supports `!=` for npc status (covered by a test).
- Verified: `flutter analyze` has no errors, `flutter test` passes, all 338
  scenes resolve with no dangling targets, and the menu, character creation
  and reading screens were checked in a browser build in light and dark mode.
  Not yet tested on a physical Android device.
- Open follow-up: see the Dragon follow-ups and unauthored minor events in
  `docs/production_priorities.md`. History, Journal and Settings inherit the
  pixel theme but have not had a layout pass of their own.

## 2026-12-05 — Dragon event deepened, two return routes, scene-graph test

- The user asked to continue the story, "fortify it and add more emotions".
  Interpreted as: deepen the Dragon event's emotional beats, pay off its
  open hooks, and make the story data harder to break.
- Added four scenes inside the event: Aldith Penn's burial and Joss
  Harrow's question, Ilse Calloway's request the night before the climb,
  the place on Long Intake where Tam Calloway died, and the cellar in the
  last hour (Pip's question, Dagna's mattock).
- Added `assets/scenes/dragon_aftermath_routes.json`: the egg at court
  (Captain Karr's guilt, Corenna Marrow turning the egg, or Brother Quill
  and the hatchling he will not admit he named Footnote), and a return to
  Lowfold for the Tally. Both are optional choices in Event 5.
- Wren Calloway is sixteen. Her route is friendship and found family only;
  do not develop it as a romance.
- `SceneRepository.sceneFiles` is now public so `test/scene_graph_test.dart`
  can read the real story files. The test found two more bugs on its first
  run: `origin_prologues.json` is orphaned (left unloaded, see priorities)
  and one Civilian condition used `world_flags.` instead of `flags.`.
- Added the INTERNET permission to the main Android manifest; without it a
  release build cannot download the pixel fonts. Bundling the font files is
  the better long-term fix and is not done.
- Known engine limits that shaped the writing: conditions cannot be
  combined with AND, `inventory.contains` cannot match item names that
  contain an apostrophe, and no effect can change health.

## 2026-12-05 — Event rewrites, battles, crossroads, love routes

- The user asked for: Events 5-8 rewritten to Dragon-event depth (finale
  first), a health effect with real fatal outcomes, AND in conditions, a
  phone play-through, a written critique, and freedom to change the intro
  and weaker events. Mid-session they added: enemies with a turn-based
  battle the hero can die in, love routes, and more freedom in how to play.
- Engine: conditions accept `A && B`; `health` is an effect (0 ends the
  run); item names may hold apostrophes; effects live in
  `lib/engine/choice_effects.dart`. Stat checks now add
  `floor((attribute - 10) / 2)`, not the raw attribute: before this no
  check could fail. Use difficulties 8-14. Gold floors at 0 and the engine
  no longer silently refuses unaffordable choices (it caused soft locks);
  purchases need a `gold >= N` condition.
- Battles: a choice may carry `"battle": "<enemy id>"` (see
  `lib/data/enemies.dart`). Win goes to outcomeSuccessNode, fleeing to
  outcomeFailNode, losing is death. `lib/engine/battle.dart`,
  `lib/ui/screens/battle_screen.dart`.
- `assets/scenes/crossroads.json`: a stop between world events where the
  player may rest, buy salve, work, take a bounty (battle), rob a wagon
  (battle, infamy) or visit a lover. Exits into the next event are routed
  through it with the flag `road_to`.
- Love routes: Mira Talbot and Captain Isolde Karr, three stages each
  (`love_mira`, `love_karr`: begun, spoken, together or friends;
  `love_partner`). Both pay off in the finale. Wren stays a friend.
- Rewritten: Event 8 (finale: the door, the Chronicle, the reading of the
  names at Sallow Ford), Events 2, 4 and 6, the shared prologue scenes.
  Orc and Demon-Bound origins were unplayable (dead end on scene one);
  `origin_prologues.json` is now loaded and wired in.
- `test/playthrough_test.dart` plays every origin 300 times with real
  conditions, effects, dice and battles and fails on any soft lock. No
  phone or emulator was available; this replaced the phone play-through
  and does not test feel.
- `docs/critique_and_recommendations.md` holds the critique.
- Events 5 and 7 were also rewritten later the same day (36 and 42
  scenes). All of Events 2, 4, 5, 6, 7 and 8 are now at Dragon-event depth:
  534 scenes and about 146,000 words in the whole game.
- Invented canon in Event 5, not in the bible, awaiting the user's yes or
  no: Maud Aldric, the King's elder half-sister, was the true heir, set
  aside at 14 by Regent Elowen; Lady Ysolde Marrow is her daughter. The
  King is the Royal Heir's father.
- New tracked characters: `mara_dain`, `ioan_brek` (Event 2).
- Battle balance, measured by the play-through test with a fighter who
  guards, strikes and runs when badly hurt: 1-3% of runs die in battle,
  about 3% of wounds. A reckless fighter dies far more often. Fatal
  choices are always labelled on the button.
- Open follow-up: phone play-through; Event 3 (346 words) and Event 1
  (552 words) are now the thin ones; a love variant for the survival
  ending; a third love route every run can reach; outlaw consequences at
  the crossroads; weapons and origin moves in battle; many new flags set
  by the rewrites are not read yet (listed in the writers' reports, not
  yet in `docs/story_timeline.md` in full).

## 2026-12-05 — Pixel sprites, battle animation, story pictures

- The user asked for 2D sprites, animation, effects and pixel-art story
  pictures, reversing the earlier "leave the art" decision.
- Decision: art is drawn in code, not image files. `lib/ui/sprites.dart`
  holds sprites as rows of characters (one drawing, recoloured per enemy)
  and `lib/ui/pictures.dart` composes a 96x54 picture from sky bands,
  hills, ground, scenery sprites and animated weather. No asset pipeline,
  sharp at any size. Hand-drawn PNG art can replace any of it later.
- Battle screen now shows both fighters with an idle bob, a lunge and
  strike frame, hit flash and shake, floating damage numbers, a screen
  jolt when the hero is hit, and draining health bars. All motion is
  skipped when the device asks for reduced motion.
- Pictures open each world event, the crossroads and both endings
  (`Pictures.all`, keyed by scene id; add an entry to add a picture).
- Checked in a browser build at phone size: crossroads picture and a
  battle exchange. Not checked on a phone.
- Open follow-up: portraits and per-scene pictures beyond arc openings;
  the battle log shows the enemy's answer before its animation plays.

## 2026-12-05 — Rendered pixel art: portraits, pictures, arena backdrops

- The user found the first code-drawn pictures too plain and asked for
  character portraits, backgrounds, more detail and emotion, and
  animation, "beautiful even though pixel", in the spirit of illustrated
  text-adventure games. Use that as a quality bar, not something to copy.
- Decision (replaces the "drawn in code" note above for pictures):
  art is rendered to PNG on the user's PC by `python3 tool/make_art.py`
  (Pillow and numpy; no GPU or image model is installed). Outputs:
  `assets/images/portraits/<name>.png` (32x32, two frames: open, blink)
  and `assets/images/illustrations/<scene id>.png` (160x90, two frames).
  A new face or place is one line at the bottom of that script; a
  hand-drawn PNG of the same name and size can replace any output.
- Style rules that made it look right: shadows shift toward violet and
  lights toward yellow; gradients are eight solid bands dithered only at
  the joins; light is blended in a few steps, never a dot pattern;
  foregrounds are dark silhouettes against a luminous sky with warm lit
  windows; one small cloaked traveller appears in most pictures.
- 44 speaking characters and 10 hero faces have portraits, shown beside
  their dialogue lines, in the stat bar, character creation and battle.
  `Portrait.forSpeaker` maps a speaker name to a file.
- Fighters in battle are still the simpler code-drawn sprites
  (`lib/ui/sprites.dart`); only their backdrops are rendered art.
- Checked in a browser build: dialogue portraits with blink, the
  crossroads picture, a battle on its backdrop. Not checked on a phone.
- Open follow-up: redraw the battle fighters to the same standard;
  speaking portraits (mouth frame); pictures for scenes inside events,
  not only their openings.

## 2026-12-05 — Events 1 and 3 rewritten

- Event 1 (`event1_rebellion.json`, 40 scenes, committed 8869d1c): both
  the carriers' table and the toll-clerk's table before any side is
  chosen; the bell codes; optional grain-thief fight; three labelled
  fatal choices. New NPCs `marit_kirren`, `odo_farrant` in
  `lib/data/npcs.dart`. Outcome flag values unchanged.
- Event 3 (`event3_sun_temple_schism.json`, 35 scenes, not yet
  committed): the Capital precinct after the fire, Sorne and the boxed
  disk, Inquisitor Rane, one optional fight, three labelled fatal
  choices. Exit unchanged (crossroads, then the Dragon). No new NPC ids.
- Changed: selling the relic is now Sorne trust -5 (was -3) and +30
  gold, so a seller cannot still pass the finale's trust gate.
- Both rewrites were written by sub-agents and checked by the scene
  graph and play-through tests, not read end to end.
- Open, for the user to decide or a later pass to fix:
  - The prologue calls the hill ruin above the village "the Sun
    Temple"; Events 2 and 3 put the Temple in the Capital.
  - Event 4 and 5 call-backs to the Temple only show when
    `sun_temple_destroyed` is true, so most players who lived Event 3
    never see them; gate on `sun_temple_schism == 'resolved'` instead.
  - `sun_temple_schism_outcome` and most new `event1_*` / `schism_*`
    flags are set but not read by later events yet.
  - Dessa and Marit Kirren can die in Event 1 and nothing later reacts.
  - Two unrelated characters are named Dessa (Kirren; "of the low acre").

## 2026-12-05 — Inventory, rarity and the collection; art direction

- User request: an inventory with armour, artifacts and swords, a
  legendary system, and collectibles. Built:
  - `lib/data/items.dart`: 50 items by name, each a weapon, armour,
    artifact or keepsake, with a rarity (common, fine, rare, legendary)
    and bonuses to hit, damage and defence. Scene JSON still hands
    items out by name with `inventory_add`; an unlisted name is a
    common keepsake.
  - One item per slot is worn (`CharacterState.equipped`); the first
    item found for an empty slot is worn automatically. Worn bonuses
    apply in `lib/engine/battle.dart`.
  - Each enemy drops one item the first time it is beaten
    (`Enemy.loot`).
  - `road_pedlar` scene at the crossroads sells three pieces of gear.
  - Legendaries are story rewards, never bought plain: Scale-Edge of
    Skell Ridge (crossroads smith, after the Dragon event), The
    Carriers' Coat (commonfolk standing 4+), The Temple Hinge and The
    King's Last Page (existing story items).
  - Collection: `WorldHistory.collected` remembers every item any hero
    has held, across deaths. Shown on the new Pack screen
    (`lib/ui/screens/pack_screen.dart`, fourth tab on the bottom bar).
- Art direction, from the user's reference screenshots: richly painted
  pixel illustrations of settings, characters and landscapes, shown at
  chosen moments, not after every choice. Pictures already show once
  per scene visit. The generator cannot paint at that level; reaching
  it needs hand-drawn or model-generated PNGs dropped into
  `assets/images/illustrations/` (decision on the source is the
  user's, still open).
- Open follow-up: battle balance was tuned without gear and is now
  easier with it; no selling or dropping items; gear does not affect
  stat checks; more story moments should hand out rare items.

## 2026-12-05 — Story pictures are now Blender renders

- The user approved the direction ("that kind of art, add more
  details"): pictures are small 3D sets built by script in Blender,
  rendered with real light and haze, then cut down to 160x90 pixel art
  with a 32-colour palette.
- `tool/blender_art.py` holds one function per place (19: every story
  picture, the four battle backdrops, and a new ruined temple for
  `prologue_ruin_visit`). `tool/pixelate.py` turns the renders into the
  two-frame sheets the app reads; the second frame has fires and
  windows dimmed, so lights flicker.
  Run: `blender -b -P tool/blender_art.py -- RAW_DIR [scene ids]` then
  `python3 tool/pixelate.py RAW_DIR`. About 15 to 40 seconds a picture.
- `tool/make_art.py` now only matters for the portraits; its picture
  half is superseded.
- Lessons: clouds must not cast shadows or the land goes dark; haze
  above about 0.01 swallows anything far away; keep the traveller a
  few metres from the camera or he fills the frame.
- Weak spots to redo: the dragon reads as a dark wedge, trees are
  chunky, people are cones. Places work; creatures and faces do not
  yet. Not yet viewed inside the app after the swap.


## 2026-12-06 — Pictures for moments inside the events

- User asked to continue generating the pictures. Added 22 pictures
  for scenes inside the events, not only their openings (41 in all,
  plus the four battle backdrops): the waystone, Hendrik's fire, the
  granary line, the barricade, the march, the burning pinewoods, Mara
  at the grave, the oil vault, Lowfold by day, the night raid, the
  climb, the nest, the reckoning on the Tally tower, the pit, Hendrik's
  last night, the city in mourning, the beachhead, the tide turning,
  the first knock, the Tithe Bridge, the tithe barn, the last walk.
  Scene ids and weather are in `Pictures.all` (`lib/ui/pictures.dart`).
- `tool/blender_art.py`: the dragon is rebuilt (spine, ridge, horns,
  legs, scalloped wings, lit eye) and now reads as a dragon; the
  traveller has legs, shoulders, a hood and a pack; new pieces for
  people facing the camera, sheep, horses, torches, crags, jars and
  wheels. The older story pictures were re-rendered with the new
  traveller and dragon.
- Lessons: a lamp within about two metres of a pale figure or wall
  burns out to white after the palette cut, so keep close lamps under
  ~300 W; interiors need a near-black sky and their own lamps; look at
  the contact sheet (`pixelate.py RAW_DIR SHEET.png`) before keeping.
- Checked by contact sheet, `flutter analyze` and tests; not viewed
  inside the running app.
- Weak spots left: Hendrik's last night and the tide turning are murky;
  the night-raid dragon is low in contrast against the fire sky; people
  are still simple shapes at this size. No pictures yet for the
  wanderer, civilian, royal and origin routes, or for Events 3 and 5
  beyond one each.

## 2026-12-06 — Pictures for the other routes; people rebuilt

- User asked to fix the four weak spots listed above. Done:
  - 22 more pictures (59 story pictures in all): two more each for
    Events 1, 3 and 5, and first pictures for the wanderer, civilian,
    royal, origin, Mira and Salt Road routes. Ids in `Pictures.all`.
  - People in `tool/blender_art.py` are rebuilt (`body`): legs, belted
    tunic, arms with hands, a head with hair or a hood, optional skirt.
    `figure` is someone seen from behind, `person` someone facing us.
  - Hendrik's last night and the tide turning are relit; the night-raid
    dragon now glows against a darker sky.
- Unfinished, because the user stopped the session before the full
  re-render ended: only the first few older pictures were re-rendered
  with the new people; the rest still show the earlier figures. Small
  last tweaks to the forge, tavern, family table, royal storm and
  rooftop pictures are in the script but not yet rendered. To finish:
  `blender -b -P tool/blender_art.py -- RAW_DIR` then
  `python3 tool/pixelate.py RAW_DIR SHEET.png`, and look at the sheet.
- Not viewed inside the running app.


## 2026-12-05 — Thinking enemies, noticing NPCs, effects pass

- User request: fortify the story and NPCs, more UI effects and
  animation, "more dynamic and high IQ" NPCs. The user then went to
  sleep and asked for the work to be pushed to `main`.
- Battles: the enemy now chooses its move before each turn
  (`Intent`: strike, heavy, brace, feint) and the hero is shown a
  "tell". Guard answers a heavy blow or a set guard; a strike cuts
  through a feint. Each enemy has a `cunning` (0-3) and a `Nature`
  (beast, coward, soldier, zealot, hunter) in `lib/data/enemies.dart`.
  A cunning enemy predicts the hero's next move from what the hero has
  done so far and counters it; the old "guard, strike, guard, strike"
  now costs about twice the blood against the smart ones. Wisdom or
  intelligence decides how often a clever enemy can be read. Beasts
  frenzy when badly hurt; cowards run (counts as a win).
- NPCs notice and remember (`lib/engine/npc_mind.dart`): someone the
  hero is talking to may remark, once, on the hero being wounded,
  worse or better than when they last met, feared, honoured, rich,
  broke, carrying a legendary item, or looking like the last hero who
  died. Lines are written per voice (nine tempers) with special lines
  for Mira, Hendrik, Aldous, Wren, Karr, Sorne and Halla. Remarks are
  added under the scene in a "NOTICED" panel; they never change
  authored text. They are skipped in solemn scenes (matched by scene
  id) and at most one every six scenes. To give a new speaker a mind,
  add one line to `NpcMind.people`.
- Name plates show how the speaker feels about the hero (from trust).
  After a choice, small tags show what it changed ("Mira will remember
  that.", "Honour +1", "-8 health"), worked out by the engine.
- Effects (`lib/ui/effects.dart`): drifting motes on every screen that
  follow the last picture's weather, a red wash and shake when health
  drops, a slow pulse at a quarter health, a tumbling die for stat
  checks, pictures that develop in blocks, choices that arrive one by
  one, a beating marker on dangerous choices, slashes, sparks and
  health-bar trails in battle, an animated menu and death screen. All
  of it stands still when the device asks for reduced motion.
- New character: Halla Wend, the Reckoner (enemy id `reckoner`,
  cunning 3).
- Third love route: Field-Medic Orin Vasse, `assets/scenes/love_orin.json`,
  reachable by any hero who lived through the northern war. Flags
  `love_orin` (begun, spoken, together, friends), `orin_reckoned`,
  `orin_inquiry`, `orin_settled`; `love_partner` may now be 'orin'.
  Paid off in the finale (`event8_ally_orin`).
- Invented canon in the Orin route, awaiting the user's yes or no:
  Orin is 41; his "tally of fives" counts the people he treated who
  could not be written down; Tolland Mere was his first campaign; a
  crown inquiry dismisses him from the medical train and he carries on
  unlicensed.
- Checked: all tests pass, including a new
  `test/npc_intelligence_test.dart`. The menu, reading screen and a
  battle were looked at in a browser build at phone size. Not checked
  on a phone.

## 2026-12-05 — The crossroads knows who you are; Halla Wend; two engine fixes

- `assets/scenes/crossroads_reputation.json` (45 scenes): the stop
  between events now reacts to standing. Infamy 6+: a notice with the
  hero's description and a dearer inn; 10+: the fire is carried away
  and the door shut. Common folk 12+ (and not wanted): a kept bench and
  free stew. Honour 10+: asked to judge a carters' dispute. One rumour
  scene per visit plays the hero's own deeds back slightly wrong.
- Halla Wend, the Reckoner: three optional meetings across the
  crossroads visits and a payoff on the last. She reads the hero's real
  record aloud (Salt Road, war, Temple, Dragon, plague flags), predicts
  the reply, lies once (Wisdom check to catch it) and hunts, hires or
  merely studies the hero by reputation. Her state is
  `npc.halla_wend.status` (met, reckoning, reckoning_arle, then ally,
  bought, owed, eluded, parted, hunted, dead), mirrored in
  `world_flags.reckoner`, which nothing reads yet (finale hook).
- Invented canon, awaiting the user's yes or no: Halla is 51, takes a
  tenth, has a mule called Remittance; Tobias Arle, a ferryman hanged
  on her writ and a false witness; the reeve at Harrow seals her
  writs; carters Jessamy Crane and Hobb Tarrant and the road custom
  "who pulls you out takes a third".
- Engine fix: `flags.x == false` now means "never set". It used to be
  true for any flag holding a word, so the first meeting of a love
  route was offered again after it had begun and could reset the route.
- Engine fix: scene flags are cleared when a new hero begins. They were
  kept in the permanent world record, so a second hero started in the
  first hero's finished world (wars resolved, a lover already chosen).
  The dead are still remembered through `deceasedHeroes`. If a flag is
  ever meant to outlive a hero, it needs its own store.
- Open: Halla has no portrait; her arc is optional and a hero who
  starts it late gets no payoff; the shunned hero can still "rest" and
  be left bread by the old scene.

## 2026-12-05 — The world remembers: survival epilogue and call-backs

- The common ending is no longer abrupt. `event7_survival_coda` now
  leads into `assets/scenes/epilogue_survival.json`: Jessa Oddy and
  Tilde, the archive page, bring the year's blank leaf of the Chronicle
  to the Lamb and Latch. `epilogue_tidings` reports what each place
  became (22 outcome-gated topics), `epilogue_names` reads this run's
  dead and puts the living in the margin, `epilogue_year` lets the hero
  name the year. The game's last scene is now `epilogue_last_leaf`,
  with variants for each love partner (mira, karr, orin).
- Seventeen call-backs now read flags from Events 1-3 and the Dragon
  that nothing used: the Salt Road hanging and last bell, the Kirrens,
  Farrant spared or hanged, the seed thief, Sorne's farewell, Rane,
  Ansa Pell, the schism outcome, Hendrik's tools, Mara Dain, Ioan
  Brek, Joss Harrow. Each is a person acting on what they heard, and
  several open a way past a dice check. New scenes: `event5_precinct*`,
  `event7_sorne_steps`, `event7_epilogue_tower`, `event7_epilogue_row`.
- Fixed: Temple call-backs in Events 4 and 5 were gated on
  `sun_temple_destroyed`, which no scene ever sets. They now use
  `sun_temple_schism == 'resolved'` and the outcome.
- Decided: the ruin above the prologue village is "the hill shrine, a
  daughter-house of the Sun Temple in the Capital".
- Invented canon, awaiting the user's yes or no: Hendrik's sister Ansa
  is Ansa Pell of the Capital and Jory Pell is his nephew (merges two
  Ansas); a spared Farrant becomes gallery door-ward; Clerk Pask of
  Brinehithe is the seed thief's brother; yearly leaves and year-names
  of the Chronicle; Sorne's forty Temple lamps.
- Open: name collisions (Jory Pask and Jory Pell, two Josses, the Pask
  family); `event7_epilogue_road` still says nobody knows the hero's
  face; no pictures for any scene added today; `world_flags.reckoner`
  and `orin_inquiry` are set and unread; `docs/story_timeline.md` does
  not list today's flags; nothing was checked on a phone. Today's
  story was written by sub-agents and checked by the scene-graph and
  play-through tests, not read end to end.

## 2026-12-06 — Living main menu

- User asked for effects on the main screen (playing on a phone).
  `lib/ui/screens/main_menu_screen.dart` is now a living scene: six
  night pictures from the story pan slowly across the top of the
  screen and clear into one another block by block, each with its own
  weather and a caption naming the place. Twinkling stars and a
  shooting star, two bands of drifting fog, a title that drops in
  letter by letter and flickers like firelight, sparks wherever a
  finger lands, a breathing glow on the main button, and a light
  haptic tap on every button. All still under reduced motion.
- To change the pictures or captions, edit `_slides` in that file.
- Lesson: a wrapper that is added and removed on a timer (a shader
  mask, a clip) rebuilds everything inside it and replays its entrance
  animations. Keep such wrappers in the tree and make them do nothing
  instead (fixed in `Glint` and the menu's block reveal).
- Fonts are now bundled (`assets/google_fonts/`, Pixelify Sans and
  Silkscreen, OFL licences beside them and registered in the app's
  licence page) and runtime font fetching is off. Closes critique
  point 8. The menu was checked in a browser build with every outside
  request blocked.

## 2026-12-06 — Story tightened for phone reading

- User asked to "optimize the story" (they play on a phone). Read as:
  shorter choice buttons and scene bodies, no lost story.
- Limits now held across `assets/scenes/`: choice labels 14 words or
  fewer (was 241 over, now 0); scene bodies and variants 300 words or
  fewer (was 151 over, now 6, all only slightly over: `event1_crushed`
  307, `event5_winter_garden` 342/315, `event5_elowen` 315,
  `event5_claims` 338, `event5_war_after` 308); aftermaths 220 or fewer.
  About 14,900 words cut from what the player reads (337k to 322k).
  The worst case, `event7_survival_coda`, went from ~590 words a variant
  to 300; `event4_quarantine` from 576 to 299.
- Only text fields changed (`narrative`, `narrativeVariants` values,
  `label`, `preview`, `aftermath`, `aftermathFailure`); ids, conditions,
  effects and targets were checked unchanged against git. Details that
  later scenes call back to were kept (e.g. Orin at the ford before the
  first cart, the cup at Sten's elbow, Rane's folded paper, the broom-head
  in the pail, Ansa's wedding wheel).
- Small details dropped that nothing else referenced: the Old Watch
  pension and pear tree in the survival coda; Orin's "twelfth form"
  letter line in the last leaf; a few clauses on the epilogue's roll of
  the dead (every name kept).
- The toll-gate carrier in Event 1 is now Tull, not Joss: three people
  were called Joss, and he was drawn with the home friend's portrait.
  Joss Harrow (Skell Ridge shepherd) and Joss (civilian home friend)
  remain; the "Jory Pell" collision noted earlier no longer exists in
  the scenes.
- Open: the six slightly long variants above; civilian, wanderer and
  Event 6 files use American spelling while the rest is British;
  `world_flags.reckoner` and `orin_inquiry` are still set and unread.

## 2026-12-06 — Harem-style romance; art restyle attempts

- The user asked to make the story harem style, and for art like their
  references: moody dithered pixel landscapes (moonlit teal castle, violet
  sunset meadow) and anime pixel-art girls' portraits.
- Harem layer (main plot unchanged): five adult heroines, Mira (26), Captain
  Isolde Karr (about forty), and three new ones: Sister Vesper Ashdown (27,
  Sun Temple battle-sister, amber glasses, iron gauntlet), Rhosyn Vale (24,
  red-haired fire-caller) and Corenna Marrow. Love is no longer exclusive.
  Jealousy scenes fire when a second heroine reaches stage 3. There are five
  ensemble scenes at the crossroads, and Event 8 has a household ending.
  Nothing is explicit. Wren (16) is never written romantically.
  - Files: `assets/scenes/harem_routes.json` (26 scenes), crossroads, Event 3
    coda, Event 8, `lib/data/npcs.dart`.
  - Flag reference is in `docs/story_timeline.md`.
  - New engine support: `world_add.<key>: N` adds to a numeric flag, and
    `flags.<key> >= N` reads it (`test/flag_counter_test.dart`).
  - Tests pass.
  - Canon the subagent invented, awaiting the user's yes/no (details in
    `docs/story_timeline.md` / the scenes): Vesper's Temple-fire backstory,
    Rhosyn's burned barn and her coal, Corenna's Articles of Household.
- Open:
  - Only about two routes fit in one run (5 crossroads stops, one love visit
    each). Consider two visits per stop.
  - World flags persist across heroes (an existing bug, now more visible).
  - Three new keepsakes are not in `items.dart`.
- Art: portraits were redone twice, in 2D anime (`tool/anime_portraits.py`)
  and as 3D busts in the user's Blender (`tool/blender_portraits.py` +
  `tool/portrait_pixelate.py`, 64x64, per-character angles). The 3D busts are
  installed.
  - Story pictures got per-scene camera angles, painted skies, mood grading
    and foreground framing (`tool/blender_art.py` SHOTS, `tool/pixelate.py`,
    256x144).
  - The user judged the code-made art poor ("look shit"). Decision pending on
    the source of real art: a local image model (CPU only: no dedicated GPU,
    14 GB RAM), an online generator with prompts written by Claude, bought
    packs, or hand-drawn. The game reads any PNG of the same name and frame
    layout, so the art can be swapped in without code changes.
- Decision (same day): art will come from an online image generator used by
  the user (option 2). Claude writes the prompts and imports the images; it
  no longer makes the art in code.
  - `docs/art_prompts.md` is generated by `tool/art_prompts.py`: shared style
    lines, then one subject line per portrait (56) and per picture (63), with
    the file name to save each under. Heroines first.
  - `tool/import_art.py art_in` turns generated images into the game's sheets:
    portraits 64x64 (`--size` to change), pictures 256x144, palette-cut, with
    optional `_blink` / `_b` second frames.
  - The Blender picture batch was stopped. The story pictures in assets are
    still the older 160x90 renders until replaced.

## 2026-12-06 — Generate prompted story pictures

- The user asked to generate the pictures listed in `docs/art_prompts.md`;
  interpreted this as its 63 wide story-picture prompts, not the separate
  portrait section. Intended import path is `art_in/` followed by
  `python3 tool/import_art.py art_in`.
- The user asked to proceed, then clarified they cannot pay. This environment
  has no built-in image-generation tool, no local image model, and no
  `OPENAI_API_KEY`; its bundled CLI/API fallback is therefore not a usable
  no-cost route. Find a no-cost generation option before proceeding. The user
  can provide generated files for import without an API charge here.
- Affected files: `docs/art_prompts.md`, `tool/import_art.py`, and the
  eventual generated `assets/images/illustrations/*.png`. No images changed.

## 2026-12-07 — Back to code-drawn pixel art for characters; user draws pictures

- Decision: the user stopped the image-generator route. Characters use
  Claude's pixel art again, with fixed proportions and animation. The user
  will draw the story pictures themselves (`tool/import_art.py` still
  imports them; existing pictures stay until replaced).
- Portraits: new `tool/pixel_portraits.py` (reads `tool/cast.json`, all 56).
  48x48 busts drawn to life proportions: eyes halfway down the head, short
  neck about half the head's width, shoulders about two heads across.
  Six-frame sheets (rest, blink, talk, then the same breathing in, 1px
  rise). Supports veil, glasses, gauntlet (a fist), tie, bob, crimson hair.
  - `Portrait` (`lib/ui/pictures.dart`) breathes at a per-character pace,
    blinks, and moves its mouth while a line comes in (`speaking: true`
    from `narrative_text.dart`).
  - `tool/make_art.py` no longer writes portraits. `import_art.py` now
    writes 48x48 six-frame portraits (optional `_blink` / `_talk`).
- Battle fighters: new `tool/pixel_fighters.py` poses a skeleton and writes
  `lib/ui/fighter_art.dart` (generated; part of `sprites.dart`). Person
  32x32 (about 4.3 heads, hands at the top of the thigh, sword in a real
  fist), wolf 32x22. Five frames each: stand, breathe, windup, strike, hurt.
  Lower-case letters are the shadow of upper-case ones, so recolours keep
  shading. Battle uses pixel 3.5; a coming heavy blow shows as the wind-up.
- Open: `docs/art_prompts.md` portrait prompts are now unused. The user may
  want to tune individual faces (hairstyles, moods) in `tool/cast.json`.

## 2026-12-07 — Jersey UI font; a font per kind of speaker

- User asked for a "64-bit" font and left the choice to Claude: the UI is
  now Jersey 10 (titles) and Jersey 15 (body), a console-era pixel face.
  Sizes are scaled 1.2x inside `Px.title/body/titleFace/bodyFace`
  (`lib/ui/pixel.dart`); screens call those, not GoogleFonts directly.
- User idea: each character personality gets its own font. Spoken lines
  use `lib/ui/voices.dart`: noble = Jacquard 12 (pixel blackletter),
  sacred = Jacquarda Bastarda 9, rough = Silkscreen caps, young = Pixelify
  Sans, scholar = VT323, eerie = Sixtyfour, common = Jersey 15. Speaker to
  voice is a map there; unlisted speakers and narration are common.
- All fonts bundled in `assets/google_fonts/` with OFL files; no runtime
  fetching. Licences registered in `lib/main.dart`.

## 2026-12-07 — Improvement pass: bugs, romance pacing, battle feel, polish

- User asked to "improve the game" across known bugs, romance pacing,
  battle feel and UI polish.
- Bugs: "world flags persist across heroes" was already fixed
  (`beginRun` clears `world.worldFlags`, the only hero start); that open
  note is stale. 13 keepsakes from the Reckoner and heroine routes got
  real entries in `lib/data/items.dart`.
- Romance pacing: two love visits per crossroads stop (`road_loves`
  counter) and never the same person twice per stop (`road_saw_<name>`).
  `assets/scenes/crossroads.json`, `docs/story_timeline.md`.
- Battle feel: dagger/axe/spear fighters and helm/hood headgear
  (`tool/pixel_fighters.py`), mapped per enemy in `lib/ui/sprites.dart`;
  arena shake on heavy blows taken and criticals, knockback on hits.
- Polish: `withOpacity` replaced by `withValues`. Left as is: the
  `DropdownButtonFormField.value` deprecation (switching to initialValue
  would stop it following state) and two dangling doc comments.
- Checked in a web build at phone size (main menu, character creation).
  The battle screen was not reached in the browser; sprites were checked
  in rendered tests.

## 2026-12-07 — Music, sound effects and battle sounds

- User asked for music, sound effects and battle sounds. All original
  chiptune, composed and synthesised by `tool/make_audio.py` (two pulse
  voices, triangle bass, noise drums; needs numpy and ffmpeg).
  - Music (`assets/audio/music/*.mp3`, seamless loops): menu "The
    Chronicle" (A minor), road "The Salt Road" (D dorian), hearth "Talbot
    Farm" (G major, crossroads/romance/epilogue), dread "Ash Wind"
    (Events 7-8, the dragon), battle "Steel on the Road" (E minor).
    Chosen per screen/arc by `_trackFor` in `lib/main.dart`.
  - Effects (`assets/audio/sfx/*.wav`): UI tap, choice, check
    success/fail, coin gain/loss, reputation up/down, item, heart, new
    arc, death toll; battle swing, hit, crit, clang (blocked), miss, hurt,
    heavy, guard, flee, victory, defeat.
- `lib/engine/audio.dart` (audioplayers): one looping music player, a
  pool of five effect players; silent unless `Audio.init` ran (only
  `main()`), so tests never touch the plugin. Browsers block sound until
  the first touch; the next effect retries the music.
- Settings > Sound: music and effects volume sliders (0 = off), saved in
  `AppSettings`.
- Claude cannot listen to the audio: it was checked by spectrogram only.
  The user should judge the mix and the melodies by ear.

## 2026-12-07 — Playtest bug fixes

- From Claude's own browser playthrough (Civilian, prologue to Arc II):
  - Missing pictures (5 scenes name undrawn ones: king_honors_hero,
    outskirt_village, ruined_watchtower, old_ferrick_stall,
    tollkeeper_roadblock) now show nothing, not "[ illustration: id ]".
    The user may draw them.
  - NPC reputation remarks (infamous/honoured/peoples/trusts/distrusts)
    now need a prior meeting (`lib/engine/npc_mind.dart`).
  - `Battle.damageScale = 2.0` (`lib/engine/battle.dart`): fights were
    harmless (bandit ~9 of 100 health). Simulated 3000 fights per enemy;
    playthrough battle deaths now 2-18% of runs by origin.
    Observation, not fixed: the "careful" guard-then-strike policy barely
    beats strike-spam in the sims; guarding may need to pay more.
  - Stat-check buttons show the success chance ("ROLL STR · 55%").
  - `chapter1_harvest_mira_intervention` gained a no-gold choice (a week
    of work); a broke hero had a single forced option.
  - Not a bug: battle choices use the red danger marker, not ">".
  - Unconfirmed: the dropped first letter of a typed name looked like a
    browser-automation artefact; the background playtest re-checks it.

## 2026-12-07 — Second round of playtest fixes (background playtester)

- A stat check's journal line (`run_history`) is now written after the
  roll; on failure the optional `run_history_fail` effect is used, or
  "Tried, and failed: <label>" (`lib/engine/game_controller.dart`).
  The ford check has an authored failure line. Other effects (trust,
  reputation) still apply regardless of the roll.
- "X noticed." chips use a first name unless the first word is a title
  ("Denn", not "Halloway").
- The purse is called silver everywhere, matching the prose (116 silver
  mentions vs 15 "Gold"): choice labels, consequence chips, creation
  bonuses. The internal key stays `gold`.
- Corwin now parts from the hero at a milestone (aftermath on all six
  exits of his quest) instead of silently vanishing.
- Removed two duplicate journal lines (Denn banter, tollkeeper pass).
- Still open (design, not done): loot is not auto-equipped and the
  Wooden Shield shares the armour slot with cloaks; long choice
  aftermaths are walls of text on a phone; the Journal has no chapter
  headings; guarding barely beats strike-spam in simulated fights;
  a few NPC remarks still ignore the scene's setting.

## 2026-12-07 — Review follow-ups: combat, loot, paging, Journal

- Combat (`lib/engine/battle.dart`): a guard set against a heavy blow is
  a parry (a quarter of the damage, not half), and the strike after a
  guard is a riposte (+3 damage as well as +4 to hit). Simulated 3000
  fights per enemy: reading tells now takes about half the damage of
  strike-spam (Legion deaths 19% -> 4%, Reckoner 14% -> 2%); guarding
  blindly every other turn is still punished by cunning enemies.
- Loot: `CharacterState.take` wears a new item if its slot is empty or
  it is better (`Item.worth` = hit + damage + defence); the battle loot
  line says what it replaced. The Wooden Shield moved to the third
  slot, renamed "Off-hand" in the Pack (was "Artifact"), defence 2.
- Long scenes come in pages of 7 paragraphs (a short tail merges) with
  a READ ON button; choices wait under the last page
  (`lib/ui/screens/scene_screen.dart`, `_pagesOf`).
- Journal: deeds grouped under arc chapter headings, current chapter on
  top. `CharacterState.chapters` records where each titled arc began
  (saved; older saves show everything under "The Road Begins").
- Not done: the five missing scene pictures; the user draws those.

## 2026-12-07 — Three Wanderer pictures; audio measured and fixed

- Pictures: of the five missing `illustrationId`s, three were on scenes
  that already had a picture (prologue_start, prologue_village,
  prologue_ruin_visit) and were stale. All five ids are cleared. New
  pictures, keyed by scene id in `Pictures.all`:
  `wanderer_intro_03` (the blighted field and its farmer),
  `wanderer_intro_06` (Ferrick's overloaded cart in the square),
  `wanderer_intro_09` (the tollkeeper in red at the treeline).
  Sets `sick_field`, `ferrick_cart`, `tollkeeper_road` in
  `tool/blender_art.py`. To match the existing 63 pictures (160x90, two
  frames) they were rendered with `SKY=1` (sky kept in the render) and
  shrunk with the pre-6869f35 pixelate step (box shrink, contrast 1.3,
  colour 1.25, 32 colours). The current `tool/pixelate.py` paints its
  own sky at 256x144 and no longer matches the shipped pictures.
- Audio, measured (Claude cannot listen): music moved to Ogg Vorbis
  (MP3 padding left up to 63 ms of silence at every loop); tracks
  levelled to about -18 LUFS (battle -17, dread -20; they had spread
  8 LU); DC offset removed; battle effects get a 2 ms fade-in (they
  clicked); interface effects lowered under the combat sounds, the tap
  quietest. Levels live in `LOUDNESS`/`SFX_GAIN` in
  `tool/make_audio.py`. The user still has to judge the music by ear.

## 2026-12-07 — Remarks fit any setting; name-field report closed

- Twelve NPC remarks described props that might not be in the scene
  (Mira "puts a bowl in front of you" while mending a fence; a door,
  table, shelf, lane, street, chair). Their actions now work anywhere
  (`lib/engine/npc_mind.dart`); the spoken lines are unchanged in spirit.
- Closed, not a bug: the "first letter of the name dropped" report came
  from browser automation (first keypress focused the field); the name
  field is a plain TextField and the background playtest typed a full
  name fine.

## 2026-12-07 — Readable fonts, italic speech, longer music, more pictures

- Fonts: the user found the pixel fonts hard to read and asked for a
  non-pixel one, and for dialogue to be "tilted" (taken as italics).
  Narration Alegreya, headings Cinzel (`lib/ui/pixel.dart`). Speech is
  italic in every voice (`lib/ui/voices.dart`): noble Cormorant
  Garamond, sacred IM Fell English, rough Bitter, young Nunito, scholar
  Courier Prime, eerie Cinzel Decorative, common Alegreya. Emphasis
  inside an italic line stands upright. All pixel fonts removed; static
  TTFs plus OFL texts in `assets/google_fonts` (3.1 MB). Bundle every
  weight a style asks for: google_fonts will not fetch at run time.
- Music: each track gained a B section (`B_SECTIONS` in
  `tool/make_audio.py`); loops now A A' B A (dread A B): menu 107 s,
  hearth 89 s, road 74 s, dread 64 s, battle 51 s. Checked by measure
  only (chord fit, loudness, seams); the user should listen.
- Pictures: closer framing on Ferrick and the tollkeeper; five new:
  civilian_intro_01 (farmhouse before dawn), harem_rhosyn_meet (Rhosyn
  on the inn roof, hornets' nest), love_orin_1 (Orin's hospital between
  two carts), salt_road_yeva_market (market gate, road-bread stone),
  rep_notice (the wanted notice on a post).

## 2026-12-07 — Settings, character creation and History redone

The user asked to rework the UI/UX of these three screens. All now use
the game's own palette and pixel boxes, and follow parchment/night.
- Character creation (`character_creation_screen.dart`): a four-step
  flow (Origin, Who, Past, Strengths) with a progress bar, a Next/Begin
  bar and a running summary. Origin comes first, as portrait cards.
  Faces are a tap grid; there is a random-name die, and a blank name
  draws one from a list (it used to become the origin name). Stats start
  on a preset that suits the origin (Balanced, Mighty, Nimble, Clever,
  Silver-tongued) and can be adjusted by hand. Totals include
  origin/upbringing/gift bonuses and show the roll modifier. The kit
  starts on the one that suits the origin (it used to be Wizard for
  everyone).
- Settings: a Parchment/Night swatch, text size with a live sample,
  square-thumb sliders, a pixel toggle, About with licences, and the
  reset now needs FORGET typed out.
- History is now "The Chronicle": the year and monarch, tallies, then
  each fallen hero as a card that opens to show their grave, relics and
  deeds. The newest is open.
- Follow-up: a pixel ★ for the suggested choices would need an icon,
  because the fonts lack the glyph.

## 2026-12-07 — Playtest review 2 (build 5ed0973): open work

Score 6.5/10. Arc II/III writing is strong; the check odds, READ ON,
Journal chapters, off-hand slot, auto-equip and new pictures all work.
Fixes, by impact:
1. Choices often skip their own outcome and jump to the next scene (the
   Wanderer intro, Mira, Corwin, the crossroads), and the roll result
   prints after the success/failure text.
2. A parry sets `_opening`, which makes a predicting enemy brace
   (`lib/engine/battle.dart` ~320), so the riposte meets a set guard.
3. Combat is rare: no fight in Arc I for the Wanderer, and the pikemen
   are an instant death. The one fight cost 6 of 100 HP.
4. Money sweep unfinished: gold/pence/shillings/copper remain in
   crossroads, event3, event4, Mira and the Journal.
5. Continuity: the toll is assumed paid, enlisted heroes are called
   civilians, speaker tags give away unknown names, NPC moods carry
   across lives, Journal lines are duplicated, promised items never
   arrive (Hendrik's nail).
Done since: random hero names no longer match NPC names.

## 2026-12-07 — Playtest review 2: all five fixes done

The user asked for all five fixes.
1. Outcomes: about 205 choices that converged on a shared next scene
   gained their own `aftermath`, written in the house voice; questions
   are answered. Dice now show under the chosen answer, before its
   outcome (`SceneLogEntry.check` lives on the answered entry).
   Failure text blames circumstance, never the hero for trying, and
   about 60 stat checks gained a written `run_history_fail`.
2. Parry: a heavy blow parried or missed staggers the enemy
   (`Battle.staggered`), so its next move is a plain strike with the
   tell "Off balance…"; the riposte lands about 80% of the time.
3. Combat: `Battle.damageScale` raised from 2.0 to 2.5 (simulated: a
   bandit costs a careful fighter about 15, a swinger about 25). New
   enemies in `lib/data/enemies.dart`: `toll_bruiser` (refusing the
   toll is now a fight), `hungry_levyman` (the grain-thief fight, night
   backdrop), `gate_patrol` (the six pikemen, no longer an instant
   death). An optional wolf fight sits in `wanderer_intro_10`.
4. Money: all prose says silver; gold/copper left only as metal or a
   pot. Unpriced purchase labels gained "(-N Silver)".
5. Continuity:
   - Toll flags: `paid_toll` / `passed_toll_free` (plus `toll_fought`,
     `toll_detoured`) drive event1 and the tollkeeper event's variants.
     Going around the toll is now a real detour (DEX 11).
   - Casswell addresses an enlisted hero as a recruit
     (`war_joined_crown`).
   - The chestnut seller Mara Dain is now Wenna Dain (NPC id
     `mara_dain` kept, portrait `wenna.png`); the dead Mara is unchanged.
   - Speaker tags are descriptive until a character is named. Mood tags
     show only for someone met in an earlier scene, once per passage.
     "X noticed." needs the name to have been heard.
   - Duplicate Journal lines were removed.
   - New keepsakes: Hendrik's Iron Nail, Mira's Bark Splinter,
     Corenna's Twelfth Clause, Iron-Shod Cudgel (loot). A carried
     whetstone adds 1 damage.
Still open:
- `barricade_banner` and `between_stand` stay instant deaths by design.
- An HP drop of 10 shown as -5 health in Arc II was not found in the
  data.

## 2026-12-07 — Two more instant deaths become fights

The user asked for it.
- `succession_word_steel` (event5): a fight against `palace_halberdiers`
  (as hard as the gate patrol). A win goes to the new scene
  `event5_word_seized` (keeps the page, flag `kept`, infamy +2). Fleeing
  goes to the new scene `event5_word_lost` (Halvern burns it, flag
  `burned`). Either way: Halvern trust -5, Crown -3.
- `chains_stand` (event3): a fight against `lamp_mob` ("The Night's
  Forty", a crowd that breaks when hurt). Win or flee leads to
  `event3_zealots`. On a win the crowd goes home and the Ash-Speaker
  walks out to them at dawn on their own, so the next scene holds true.
- Losing either fight kills the hero with the old death cause.

## 2026-12-07 — Playtest review 3 (build 938d726): open work

Score 7/10, up from 6.5. Works: questions answered, dice before
outcome, silver everywhere, nail and whetstone, the new screens and
fonts. Top fixes:
1. Raw `@Elder:` / `@Boy:` markup shows mid-paragraph (a speaker line
   not at the start of a paragraph). Yeva Solt's speech is in the
   monospace "scholar" voice.
2. Combat rules: the "Now." riposte can still miss, and the enemy can
   counter-hit. Striking into a heavy blow beats guarding it. "Halve a
   blow" often blocks everything. The optional fights cost 0 HP, and
   the pikemen 13.
3. Mood tags are computed live, so old lines change ("devoted" on
   Mira's early line). Freeze the mood per log entry. "Dessa noticed."
   still appears on the pikemen fight.
4. Origin and past-action tracking: Arc II gives the same toll line for
   fought and detoured; a Dwarf is told about "your own village" and
   Ferrick's cousin; Reyes dines with a hero who cut down his patrol;
   the auditor ignores the exposed weights; "ten silver still in your
   purse" when it is 0; the wolf bread after the bread went in the pot.
5. A few choices still have no outcome text ("Take the hand, and the
   loss…", "Watch him go…", "This isn't your field…", "Head down toward
   the village"). HP never recovers between days.
Also: "Parchment" wraps at 120% text; READ ON does nothing via the
accessibility tree; "Honour" vs "Honor" and "Common folk" vs
"Commonfolk"; the Ranger's sprite holds a sword.

## 2026-12-07 — Playtest 3 bugs fixed; the legacy engine made real

The user asked for all 16 bugs from playtest 3 and for the legacy engine
to "work properly" and be interactive.
- Bugs: all 16 fixed (see commit 0773397). Moods are frozen per log
  entry (`SceneLogEntry.moods` / `aftermathMoods`). Notice chips need
  the name to have been heard. 33 `@Speaker:` lines are now their own
  paragraphs. New flags: `met_ferrick`, `bread_in_pot`,
  `event1_bell_quiet`.
- Legacy, before: every new life cleared all world flags, so nothing a
  hero did reached the next one except the Chronicle list.
- Legacy, now (`lib/engine/legacy_engine.dart`, `WorldHistory.legacy`,
  `.regard`, `.relicsTaken`):
  - Canon flags (every `*_outcome`, plus the King's word, Farrant's
    fate, the last bell, the dragon egg, the love partner, the saved
    villages, the plague dose) are copied into `legacy` at death; later
    heroes overwrite them.
  - The succession sets `monarchInPower`.
  - `regard` holds |trust| >= 3 from the last hero. The next hero starts
    with ±1 trust with those people, and they speak once (the new
    `Notice.missed` / `Notice.blamed` lines, nine temperaments).
  - Graves are named for where the hero fell (`graveFor`). A new life
    opens with a grave card offering up to four of the last hero's
    relics; one can be taken, once ever.
  - The Chronicle lists "What the realm remembers" and what is still
    at each grave or was carried on. The death screen lists what the
    hero leaves the realm.
  - Scenes: `legacy.<key>`, `legacy.heroes >= N`, `regard.<npc_id>`,
    and placeholders {last_hero} {last_hero_title} {last_grave}
    {last_fate} {last_year} in narrative and aftermath text (not
    labels).
  - 71 legacy variants across 13 scene files (every origin start, every
    event opening, first meetings with Mira, Hendrik, Ferrick, the
    tollkeeper, Saoirse and Corwin), plus three choices that only appear
    once a hero has fallen.
- Tests: test/legacy_test.dart; scene_graph_test accepts the new
  conditions.
- Open: the great events still replay in full each life (the dragon can
  be "slain" again); only the framing text changes. Making a resolved
  event skip or change course would be the next, larger step.

## 2026-12-07 — Pixel icons; the fight fills the screen (commit b7162fc)

- Every stock Material icon, and the app bar's back arrow, is now a
  one-colour pixel glyph (`lib/ui/pixel_icons.dart`).
- Combat (`battle_screen.dart`, `fighter_art.dart`, `sprites.dart`,
  `tool/pixel_fighters.py`): the arena takes the spare height. The hero
  is drawn holding what is equipped, in their origin's colours and
  headgear. Bows loose arrows and wands fire bolts. A blow that lands
  holds the frame for a moment (hit-stop) and the phone kicks.
  Criticals punch the camera in and damage numbers land big. A fight
  ends with VICTORY, FALLEN or ESCAPED stamped on screen.

## 2026-12-07 — Settled events: a new hero walks through the aftermath

The user asked to start on making resolved events skip (the open item
above).
- Engine: scenes take `redirects` (condition -> scene id, checked on
  entry in `GameController._loadCurrentScene`, max 4 hops).
  `WorldHistory.legacyBy` records who settled each canon flag and the
  year (the first hero keeps the credit). The new scene placeholders
  are `{hero_of:<flag>}` and `{year_of:<flag>}`.
- Every great event's entry scene redirects when `legacy.<outcome>` is
  set. Each one goes to its own aftermath scene, in
  `assets/scenes/settled_events.json`: `event1_settled` …
  `event7_settled`, `dragon_settled`, `event8_settled`. Each has one
  narrative per canon outcome naming the hero who settled it and the
  year, plus one small playable beat per outcome (a reputation nudge
  and a journal line, looping back once). They exit where the event's
  coda would. The demon's door is settled only by `door_closed` or
  `closed_from_within`. After `hero_taken` the door is still open and
  event 8 replays. The legion falling in an earlier life sends the new
  hero to the still-open door (two new `flags.settled_legion` variants
  on `event8_revealed`). With no great trouble left, the run ends on the
  new terminal scene `chronicle_settled_end` ("The Long Quiet").
- Decision: the settled scenes do NOT copy the old outcomes into the
  new hero's world flags. Halla's ledger, the rumour fires and other
  scenes read `flags.*_outcome` as "you did this", so copying them
  would credit the new hero. They set `flags.settled_<event>` instead.
- Tests: the playthrough now follows redirects and runs a second pass
  per origin in a world where earlier heroes settled most events. The
  scene graph checks redirect targets. The legacy test covers credit
  and the placeholders. All 45 tests pass.
- Open:
  - Royal-only side scenes after events 2, 4 and 5 are skipped when
    those events are settled. Only the event-1 tavern route stays.
  - The epilogue tidings and later variants (event 6/7 openings) read
    `flags.*_outcome`, so they do not mention events that were settled
    in an earlier life. They could read `legacy.*` instead.
  - Event 8's scenes after the opening still assume the day of the
    fall when reached years later.
  - Terminal endings (this one included) do not write the hero into
    the Chronicle. That was already true before this change.
  - Not yet played on a phone.

## 2026-12-07 — README rewritten; APK v1.12.0 added to the repo

The user asked for a README with the latest APK ready to download (old
versions were offered; they chose only the current one) and pictures.
- Version bumped to 1.12.0+12 (`pubspec.yaml`), following the "v1.x"
  commit names.
- The APK goes in `releases/chronicle-of-the-lost-realm-v1.12.0.apk`
  and is linked from the README by its raw GitHub URL. This machine has
  no `gh` CLI or token, so GitHub Releases were not used. Each future
  APK committed adds ~59 MB to the repo history: delete the old file
  when adding a new one, or move to Releases once `gh` is set up.
- Screenshots (menu, story, choices, combat) were taken from a web
  build of a scratch copy at 390x844 and saved to `docs/screenshots/`.
- `README.md` is now player-facing (download, install steps, SHA-256,
  screenshots, features), plus a short, current developer section. The
  old "Dev Build" README was out of date: it said there was no art, no
  audio and no android folder.
- Open: the APK is debug-signed, so installers warn. A release keystore
  would fix that.

## 2026-12-07 — Creation trimmed; scenes read one paragraph per tap

- Gender is Male or Female only (user decision). The face is no longer
  picked: it follows origin + gender (`Portraits.forHero` →
  `hero_<origin>_m|f`, 18 new portraits in `tool/cast.json`, drawn by
  `tool/pixel_portraits.py`). Old `p_*` faces stay on disk for old saves.
- Upbringing, gift and starting kit merged into one "Past" choice
  (`lib/data/callings.dart`, six callings; new `trader` kit for the
  merchant). Background/trait ids still go into origin tags.
- Reading (`scene_screen.dart`, `narrative_text.dart`): one paragraph
  per tap anywhere on the page (long press shows the rest), words and
  dialogue fade in word by word, the page follows to the bottom on its
  own (no scrolling needed), and short narration lines wait and arrive
  slowly for suspense. A tap mid-fade finishes the paragraph. No arrow
  cue (user asked to remove it). The old 7-paragraph pages are gone.
- Open: not yet tried on a phone; reading speed (45 ms/word) may want a
  setting; README screenshots predate these changes.
- Same day, speaker effects (`narrative_text.dart` `_Speaker`, `Portrait.talkFor`):
  the face slides in, its frame glows in the speaker's colour while
  talking, the mouth moves exactly as long as the words take, the head
  dips in pixel steps, and a line with "!" jolts it. Spoken words arrive
  in the speaker's colour and cool to ink.
- Same day, empty picture frames: pictures load late the first time they
  are shown. `Pictures.warmUp` now preloads every scene picture and speaker
  portrait when the reading screen opens, and `PixelPicture` draws a dusk
  panel under the image, so a frame is never empty.
- APK v1.13.0 (build 13) replaces v1.12.0 in `releases/`; README link
  and SHA-256 updated. README screenshots retaken from v1.13.0, plus a
  new one of character creation (`docs/screenshots/creation.png`).
- Open: the combat sprite of the hero does not follow the gender choice
  (a male hero is drawn with long hair).

## 2026-12-25 — Audit of the whole game; the sound rebuilt

The user asked for the weaknesses to be listed and fixed one at a time
(music, sound effects, characters, effects, fighting, animation) until the
game is a complete package, pushing each finished task to `main`, with the
APK in the README at the end.
- The audit is `docs/weaknesses.md`; items are ticked as they are fixed.
- Sound direction changed from chiptune to acoustic: lute, harp, strings,
  horns, choir, drums, all synthesised by `tool/synth.py` and scored in
  `tool/make_audio.py` (numpy + ffmpeg). The old themes are kept and
  re-orchestrated. New tracks: boss, elegy, court, love. New: ambience
  loops. `tool/check_audio.py` measures tuning, attack, clipping and loop
  seams, because nobody could listen during this work.
- `lib/engine/audio.dart` preloads every effect (SoundPool), cross-fades
  music, never takes audio focus from itself, and pauses in the background.
  `lib/engine/score.dart` picks music and ambience by scene id.
- Open: nobody has listened to it on a phone yet.

## 2026-12-25 — Fighters, fighting and the arena rebuilt

- Fighters are drawn at runtime from a skeleton (`lib/ui/fighter/`: rig,
  look, person, beast, clips, body), so gender, origin, armour, shield and
  weapon all show and every weapon moves its own way. The generated
  `fighter_art.dart` and `tool/pixel_fighters.py` are gone. This closes the
  old follow-up about a male hero drawn with long hair.
- `lib/engine/battle.dart` returns each turn as `Beat`s; `stage.dart` plays
  them (hit-stop, trails, blood and sparks, camera, sound per beat). Reduced
  motion shows results without the show.
- New rules: good reads fill focus (3) for one art per origin
  (`lib/data/arts.dart`); weapons have traits (`lib/data/weapons.dart`);
  bleeding; bosses get a second wind; salve can be used in a fight or from
  the pack. Every hero starts with one pot; the crossroads pedlar sells more.
- First fight opens a short lesson; "?" brings it back.
- Balance: `dart run tool/balance.dart`. Careful play costs about 12 health
  against a bandit and 40 against the gate patrol; swinging blindly loses
  20-60% of hard fights. Change numbers only with that tool at hand.
- Open: not yet felt on a phone (speed, vibration, sound together).

## 2026-12-25 — Package: icon, name, id, signing, endings

- Icon and launch picture come from `tool/make_icon.py`; the app is called
  "Chronicle of the Lost Realm" on the phone and opens dark, not white.
- Application id is now `com.dnggr.lostrealm` (was the placeholder
  `com.example.lost_realm`), so it installs beside older builds and their
  saves do not carry over. It must never change again.
- Release builds are signed with the owner's keystore through
  `android/key.properties` (both gitignored; the owner holds the only copy).
  Without them a build falls back to the debug key and cannot update an
  installed release.
- No internet permission in release builds.
- An ending now has "Close the book": the hero lives seven more years and
  goes into the Chronicle (`LegacyEngine.recordLife`, `outlived`).
- `prologue_start.png` was hand-repainted (blank white sign); running
  `tool/make_art.py` over it would undo that.

## 2026-12-25 — Anime-style fight effects

- The user asked for the fighting to be "juicy (like anime style)", by
  adding effects. `lib/ui/fighter/anime.dart` holds them: focus and speed
  lines, impact stars, crescents, cuts, cracked ground, auras. `stage.dart`
  adds impact frames (light then dark, once a blow, so it never strobes)
  and a close-up cut-in before an origin's art or a boss's second wind.
- All of it is filled on the fighters' own pixel grid. With the phone's
  reduced-motion setting on, none of it plays.
- `test/stage_test.dart` plays whole fights frame by frame.

## 2026-12-25 — v1.14.0 released

- `releases/` holds v1.14.0 (build 14), arm, arm64 and x86_64, signed with
  the game's own key; README link, size, SHA-256, features and screenshots
  updated, with a clip of a fight (`docs/screenshots/fight.gif`).
- Build with a plain `flutter build apk --release`. Leaving out x86_64
  still packs one plugin library for it, which would break on emulators.
- The signing key is not in the repository. Every later update must be
  signed with the same key, or phones will refuse it as an update.
- Open follow-up: hear the music and effects on a phone and set levels;
  check the fights' frame rate on a cheap phone.

## 2026-12-25 — v1.15.0: other eyes, lessons, themes, clearer choices

- The user asked for new weaknesses to be found and fixed one by one, a story
  that makes more sense, moves more and is easier to digest, other people's
  perspectives, life lessons through the choices, more themes and better
  choice buttons. The list and how each was fixed: `docs/weaknesses.md`,
  "Second pass".
- Story: eight interludes told by other people (`tool/story/eyes.py`), 27
  lessons (`lib/data/lessons.dart`), plain chapter summaries
  (`lib/data/arcs.dart`), 103 long sentences rewritten, the failed harvest
  shown and not reported. Rules for later writing: `docs/story_timeline.md`.
- Screens: eight page themes (`lib/ui/page_themes.dart`), new choice buttons
  (`lib/ui/widgets/choice_button.dart`), the Journal rewritten, lessons on the
  death screen and the gravestone.
- Decision: a lesson is never marked right or wrong. The hero picks what to
  take from an event, and all three answers are fair.
- `releases/` holds v1.15.0 (build 15), same signing key, so it installs over
  v1.14.0 and keeps the realm.
- Open follow-up: still unheard and unplayed on a real phone.

## 2026-12-25 — v1.16.0: play-tested, more art, lost scenes found

- The user asked for new weaknesses to be found and fixed one by one, more
  arts, and a play test. "Arts" was read both ways: pictures and faces, and
  the fighters' own arts. The list: `docs/weaknesses.md`, "Third pass".
- Play test: simulated lives, and a robot that taps through the real app on
  three phone sizes (`test/life_test.dart`). It found a fight that could
  throw on a small phone and an arena squeezed to nothing by large print.
- Pictures: 22 new illustrations (`tool/blender_art.py`, `tool/shrink.py`)
  and 50 new portraits (`tool/cast.json`, `Portrait._speakers` in
  `lib/ui/pictures.dart`).
- Fighting: a second, smaller art per origin for two points of focus
  (`Knack` in `lib/data/arts.dart`). Decision: neither art may be the
  obvious one; `tool/balance.dart origins` compares spending with saving.
- Story: 93 scenes no link led to are joined up again, and every origin is
  visited late by somebody from its first page (`tool/story/home.py`).
- `releases/` holds v1.16.0 (build 16), same signing key.
- Open follow-up: still unheard and unplayed on a real phone.

## 2026-12-26 — Smoother, and more of it moves (v1.17.0)

- The user asked for more art and animations, and for the app to feel smooth.
  Smoothness came first: more movement on a stuttering app is worse.
- Smoothness: only the newest scenes on the page are awake (`Awake` in
  `lib/ui/pictures.dart`); older ones are built once and kept. The page
  follows new text on the screen's own beat, chapter cards are held a moment
  first, screens fade into each other, buttons spring back, and
  `MainActivity.kt` asks the phone for its fastest screen rate.
  `test/smooth_test.dart` fails if a long read gets dear to draw.
- Rule found the hard way: animate with a painter's `repaint:` or a `Flow`,
  never with a `Transform` rebuilt on every frame inside the page.
- Art: 25 new illustrations (`tool/blender_art.py`): the nine visits from
  home and sixteen story moments. Every picture now lives: fires breathe,
  stars twinkle, birds, fireflies, mist or dust, a slow camera
  (`tool/find_lights.py` writes `life.json` from the pictures; run it after
  adding one).
- Faces: every portrait sheet has five moods (`tool/pixel_portraits.py`).
  Which line gets which is in `assets/images/portraits/moods.json`, chosen by
  reading the lines. A word rule was tried and rejected: it smiled at graves.
- Animation: each origin does its small art with its own gesture, and the
  hero walks the road on every chapter card (`lib/ui/widgets/road_walk.dart`).
- Open: nobody has yet judged it on a real phone, by eye or by ear.

## 2026-12-26 — The hero in person (v1.18.0)

- The user asked to continue and add more art and animation.
- 26 more illustrations (140 in all), put where the story had none: the first
  pages of the demon, orc, royal and wanderer roads, and turning points of
  every arc (the treaty well, the ward, the opened door, the lit sills, the
  morning after the dragon, the fourth bowl). Rule kept while framing them:
  the hero never stands in front of what the picture is about.
- `lib/ui/widgets/hero_stand.dart`: the hero on their feet, in what they wear,
  breathing and answering a tap. Shown on the picked origin, on "Who are
  you?", pinned over "What shaped you?" so each kit is seen on them, and at
  the top of the Pack, where changing gear changes them at once.
- `lib/ui/widgets/grave_scene.dart`: the end of a run is now a scene. The
  stone rises, its words are cut, a candle catches, flowers come up. Night for
  the fallen, morning for those who lived.
- Checks throw a real twenty-sided die that tumbles in; it throws light on a
  pass and cracks on a fail. The sum stays hidden until it lands.
- Fixed: stat lines on character creation were nearly unreadable on Night.
- The origins' gestures moved to `knackMotions` in `lib/ui/fighter/body.dart`,
  shared by battle and the new screens. New tests: `test/hero_stand_test.dart`.
- Follow-up: still never seen on a real phone, and sound never checked by ear.

## 2026-12-26 — v1.19.0: detail in the art, choices that come back

- User asked: flag any new weaknesses and fix them one by one; add more
  details to the arts.
- Weaknesses found and fixed:
  1. The world (flags, regard, legacy) was saved only when an item was found
     or a hero died, so closing the app lost what choices had changed.
     `GameController._save` writes world and hero after every choice and fight.
  2. A damaged save stopped the game from opening. `SaveManager` keeps the
     previous copy (`<key>.before`) and falls back to it; a save in a scene
     that is gone opens at `road_crossroads`.
  3. Android Back closed the app from anywhere. It now goes back a step in
     character creation and from the story to the menu; a fight ignores it.
  4. No limit on width or rotation: phones stay upright, tablets read in a
     600-wide column (`_Column` in `lib/main.dart`).
  5. Red and green text sank into dark pages: `PageTheme.good` / `.bad`.
  6. 175 of 472 facts set by choices were never read again. 52 now return as
     echoes (`lib/data/echoes.dart`), told at the crossroads: one on arriving,
     one more after sleeping there. Owed to the hero who chose, not to the
     world (`CharacterState.owed`).
  7. Several origin openings had pages with one button only. Twelve now have
     another real choice (`assets/scenes/origin_prologues.json`).
  8. All pictures and faces were unpacked into memory at once. Only those a
     choice away are loaded now (`Pictures.warmUp`, `GameController.comingUp`).
  9. On a small phone with large print, status words (bleeding, frenzied)
     pushed the fight down to 95 pixels. They now stand in place of the name
     there; `test/fight_room_test.dart` checks every enemy.
- The menu opens on the night campfire (`wanderer_intro_01`): the open book
  ran into the title.
- Art: small things (`Bits` in `tool/blender_art.py`) on every shared set:
  faces, collars, boots, timber frames, tiles, floorboards, stone courses,
  shelves, leaves, needles, flowers, pebbles, ruts, ripples, rigging, manes,
  scales. They use their own dice, so no scenery moved. All 144 pictures
  redrawn at 240x135 (was 160x90) in 72 colours picked so that small things
  keep their hue (`tool/shrink.py`). `life.json` still counts in 160x90 units.
  The unused table of camera angles (SHOTS) was removed: every shipped
  picture uses the plain framing.
- Horses redrawn: they had stilts for legs and the necks of giraffes.
- Portraits: `tool/pixel_portraits.py` finishes each 48x48 bust on a 96x96
  grid.
- Rule kept: any new detail in a shared set must use `Bits` (own seed), never
  `random`, or every picture built on it changes its layout.
- Follow-up: about 120 facts are still set and never read, most of them
  "you learned X" notes. Not yet tried on a real phone.

## 2026-12-26 — v1.20.0: repainted, with Pinterest as the reference

**Asked for:** flag new weaknesses and fix them one by one; improve the art
more; use Pinterest as reference; improve the combat and the items.

**Weaknesses found and fixed**
- The hero had no face on their own 149 lines, and 110 speakers had none.
  38 people were added to `tool/cast.json`; a line by `You` now shows the
  hero's own portrait; the journal shows faces beside "People who remember
  you" (dimmed if dead).
- 156 pages had a single button. The 40 in the openings got a second, real
  answer; nine of those come back at the crossroads (`lib/data/echoes.dart`).
- 607 of 747 scenes had no picture, with runs of up to 49 pages. 42 new
  pictures cover the openings, the toll road, the crossroads, settled events
  and the quiet pages after the dragon.
- The pictures looked like toy blocks under one flat light.

**How the art is made now**
- `tool/blender_art.py`: people are soft bodies (waist, neck, bent arms,
  pleated cloaks and skirts, long hair); trees carry thousands of leaves,
  cool below and warm above; every render also writes a depth picture.
- `tool/paint.py` (new) paints over the render with that depth: lit clouds,
  sun and moon, fading distance, dark outlines, rim light, glow, shafts,
  blue shadows, tufts of grass in front. `tool/shrink.py` calls it and keeps
  88 colours instead of 72.
- Pinterest pins were looked at for style only (framing, warm light on cool
  shadow, big clouds, shafts). None was copied, traced or kept in the repo.

**Rules to keep**
- New detail in a shared set draws from `Bits` (its own dice), never from
  `random`, or every set after it moves. `body()` and `seated()` still throw
  the old number of dice for the same reason.
- Several scenes may share a picture through `illustrationId`
  (`halla_last`, `interlude_salt_road_letters`).

**Combat: what was weak, and what it is now**
- A set guard had no answer but waiting. `Battle.crush()` (the *Break*
  button) goes through it, costs the enemy its turn and leaves it off
  balance; against anything else it is easier to miss with and to be hit
  during. Each of the four enemy moves now has one right answer.
- Reading well was only ever defence. Right answers in a row (`flow`) add 1
  damage each up to 4; one wrong answer ends it. A strike at somebody off
  balance cannot miss and does 1.4 times as much.
- Every enemy played by the same rules. Each has one of its own now
  (`Quirk` in `lib/data/enemies.dart`), told to the player from turn one.
- Palace guards were fought in a forest. New arenas: hall and street.
- A boss is harder to read in its second half. Health scale 1.45 to 1.65 to
  pay for the new damage. Measured with `tool/balance.dart`, 2000 fights an
  enemy: reading the enemy loses at most 1 in 100 anywhere; only striking
  loses 0 to 22 in 100 to ordinary enemies and 31 to 69 to four of the five
  bosses.

**Items: what was weak, and what it is now**
- Two coats with the same number were the same coat. Every piece of armour,
  every off-hand thing, the better weapons and three keepsakes have a
  `Power`. `hero.has(Power.x)` asks for one.
- One thing could be used up. `ItemSlot.supply` holds five: salve, lamp oil,
  quicklime, a smoke-pot, bitterroot. In a fight they are in the *Satchel*;
  every kit starts with one.
- After the first win over a kind of enemy, a fight gave nothing. `Spoils`
  gives silver and often a supply, shown on the victory screen.
- Silver and spare gear had no use. The pedlar's cart (`TradeScreen`) sells
  supplies, buys gear and improves what is worn (+1, three times;
  `CharacterState.worked`, absent in old saves).
- Every sword had the same picture. `tool/item_icons.py` draws all 75.
- The pack compares a thing with what is worn in its place.

**Pages that share a picture:** a scene's `illustrationId` used to be drawn by
other code, as the raw sheet with both frames side by side. It now goes through
`PixelPicture` like the rest (`SceneNode.picture`), and must be listed in
`Pictures.all`; `test/scene_graph_test.dart` checks that.

**Checked and left alone:** long paragraphs (the reader already splits them).

**Still open**
- About 115 pages elsewhere still have one button; about 550 scenes still
  have no picture of their own, though never for as long a stretch.
- Never tried on a real phone; the sound has never been judged by ear.

## 2026-12-26 — v1.21.0: the climaxes are fought, and earlier choices follow you in

Weaknesses found in this round, in order of weight, and what was done:

1. **The two climaxes had no fight.** The dragon of Skell Ridge
   (`dragon`, in `dragon_reckoning`), the hero's own shadow at the open
   door (`own_shadow`, new scene `event8_shadow`) and what the Legion made
   of Ser Aldous (`echo_fenn`, in `event7_once_aldous`; it had been a
   common soldier) are now bosses. Each has one rule of its own: a Break
   stops the dragon's fire and a guard only halves it; Aldous always
   follows his drill in order; the shadow copies the hero's last move.
   The dragon has her own body (`lib/ui/fighter/dragon.dart`) on a larger
   canvas (`Canvas2` now takes its size), her own sounds, and breath.
   Two new arenas (`arena_lowfold`, `arena_door`). Fleeing the dragon has
   its own scene (`dragon_end_slain_without`). The shadow can also be
   answered or walked past.
2. **Earlier choices did nothing in a fight.** `lib/data/edges.dart` lists
   what a hero can bring in (a wounded dragon starts wounded, and so on).
   Conditions are the same as in scenes. A test checks the story can set
   each of them.
3. **One difficulty for everyone, in a game where death is final.**
   Settings, Play: Gentle, Fair, Grim (`Trial`). Fair is as before.
4. **One-button pages.** 87 of 106 now have a second, real answer.
5. **Pages whose buttons all did the same.** Every one now differs in
   effect, and a test keeps it so. The `eyes_` pages are exempt: they are
   memories, and nothing in them can be changed.

Balance (`tool/balance.dart`): someone who reads the enemy loses to a new
boss about 1 time in 100; someone who only swings, 48 to 75.

Open: never played on a real phone; the audio was checked by measurement,
not by ear; about 550 scenes still have no picture of their own.

## 2026-12-26 — On the branch, not released: the busiest pages painted, forgotten choices answered

**Decision (owner):** work stays on `claude/nifty-hamilton-ms06rc`. Nothing
goes to `main` until the owner says to merge. `main`, the README's APK link
and the version number stay at v1.21.0 until then. At the merge: bump to
v1.22.0+22, build, verify, and replace the APK.

1. **The pages most roads lead to had no picture.** Counted by how many
   choices lead into each: `event6_coda` 33, `event8_gathering` 32,
   `epilogue_tidings` 24. 19 new pictures (210 in all), and four pages now
   share a picture that already fitted, through `illustrationId`.
2. **139 of the story's 491 facts were set and never read.** 22 of them now
   come back at a crossroads (`lib/data/echoes.dart`): the cairn, the thirty
   silver, the woman asking after the campaign the hero argued for. Not all
   of them are kind.
3. **The hero's shadow was faced, then forgotten.** `event8_closing` now
   reads `demon_self`: met, owned or carried, each helps shut the door.
4. **One-button pages.** 13 more have a second, real answer. Only the six
   `eyes_` pages are left, and they are memories.
5. **A slip in the royal route.** Leaving the tavern before the fight led to
   the page about the fight, bruise included. It now leads north.

### Second round, same day, same branch

6. **A tap on the empty page did nothing.** The tap area was only as tall
   as the words, so on a short page (the first of a new game, any page just
   resumed) tapping below them had no effect, with no cue to explain it.
   This is in the released v1.21.0. Fixed, with a test
   (`test/smooth_test.dart`). There is still no arrow cue, by the owner's
   earlier decision.
7. **Half of what a hero was owed was never told.** Echoes were told only on
   arriving at a crossroads: about 4.5 told a run, 5 left at the ending. One
   more is now told on coming back from the first side visit of each stop
   (`road_told`): about 8 told, 2.6 left. New echoes are worth writing only
   while this holds, so measure before adding many more.
8. **15 more echoes** (Lowfold's ewes, Fen and the boots, Corvin, Garrow,
   Saoirse's blue thread). Some say the hero was right and it still hurt.
9. **22 more pictures (232 in all)**, by the same count of incoming roads,
   and 8 pages sharing one that fits.
10. **A picture's two frames must show one place.** A re-render without
   lamps used to keep the second frame of the render before it. The tool
   now deletes it, and `test/living_art_test.dart` compares the frames.

Open: never played on a real phone; audio not judged by ear.

## 2026-12-26: every recorded fact is read, every page gets a picture (branch only)

The owner asked for the two open points of the last entry.

1. **109 of the 113 unread facts now come back.** A scene can carry
   `remembers`: `[{"when": condition, "text": passage, "after": opening}]`.
   The passage is told straight after the paragraph that starts with
   `after`, on a later page where the old choice would come to mind.
   - `after` may be a list, one opening for each variant of the page. A
     variant holding none of them tells of another outcome, so the passage
     stays away. Put the variants through this check when writing one, or
     a dead man speaks.
   - 116 passages in 17 scene files. In random lives about 9 are met a run,
     and each one was reached. `test/remembers_test.dart`,
     `test/scene_graph_test.dart` and `test/reading_test.dart` cover them.
   - The four left unread are bookkeeping, not choices:
     `succession_process`, `dark_legion=omens`, `demon_lord=revealed`,
     `settled_demon`.
2. **Every page now has a picture of its own: 505 more, 737 in all.**
   - `tool/stage.py` builds a set from one line of `tool/stages.txt`
     (`page | place | hour | people | props | shot`). To change a picture,
     change its line and render that id: `SKY=1 SAMPLES=10`, then
     `tool/shrink.py`, `tool/find_lights.py`.
   - A lit doorway, an open barn door and the chapel window were flat bright
     panels at first. Each now has something behind it. Avoid plain
     glowing sheets: they read as a missing texture.
   - Weather for each is in `Pictures.all`, and the air (dust, birds,
     fireflies) comes from the place and hour in the line.
   - All 737 were cut again. Each frame used to decide for itself whether its
     sky was bright, so white clouds turned purple with every flicker, and
     a guttering lamp darkened a whole tent. In 71 pictures the walls or sky
     strobed; now frame one decides for both and wide changes are held back
     (`steady` in `tool/shrink.py`). `test/living_art_test.dart` guards it.
   - Cost: about 11 MB more in the app.

Then the owner said to merge: this and the two rounds before it are on
`main` as **v1.22.0**, with the APK in `releases/`. The last three pictures
that strobed did so in colour, not brightness, so `steady` now holds back
each colour on its own; none are left. The dead tap on a short page is
fixed in this release.

Open: never played on a real phone; audio not judged by ear.

## 2026-12-27 — Who you were matters to the end, and the enemy is foreshadowed (branch only)

The owner asked for new weaknesses, storyline suggestions, and whether the
game is complete. An audit of all 749 pages found three story problems:

1. **Origins vanished after the opening.** Chapters 4 to 7 had almost nothing
   for six of the nine origins.
   - `assets/scenes/unfinished_business.json`: nine short chapters, 36 pages.
     Somebody from each origin's past comes to the crossroads late in the
     story with a problem that has no clean answer. Written in
     `tool/story/own.py`, which generates the file: edit there, then run it.
   - One line per origin in each of chapters 4 to 7, and how the origin chapter
     ended (`own_end`) gives a button at the last door, `event8_threshold`.
   - It asks for `home_called` first, except for the Wanderer, who has no home.
2. **The last enemy came from nowhere.** The door that eats names was barely
   mentioned before chapter 7. Now each chapter has one place where a name has
   gone and nobody knows why. Marking it adds to `gaps_kept`, which pays off
   in `event8_barn`, `event8_names` and the fight with `own_shadow`.
3. **Constitution, intelligence and strength were rarely tested** outside
   fights. The new checks bring them from 6, 11 and 11 to 10, 14 and 13.

Also 13 new faces and 36 new pictures (773). `test/origins_test.dart` guards
all of the above.

A page id must not be another page's id plus `_b` or `_z`: the renderer keeps
a picture's second frame and depth under those names, and they overwrite each
other. This is why the pages end in `_one` and `_two`.

Ideas offered to the owner, not started: a Herald who speaks for the door from
the middle of the story; endings that differ more; a quiet chapter with no
crisis; a companion who can leave for good.

Open: not merged to `main`, waiting for the owner's word. Never played on a
real phone; audio not judged by ear.

## 2026-12-27 — Audio: every chapter its tune, every page its place (branch only)

The owner asked to start on the audio. Measured first:

1. **One 78-second tune played over 51% of the story's words**, and dread over
   26%. Nine new pieces in `tool/make_audio.py`: `unrest`, `war`, `faith`,
   `plague`, `hills`, `sea`, `wander`, `door`, `hunt`. No tune now carries more
   than a fifth. `door` (chapter 8) is the menu theme with notes missing; the
   whole theme returns once the door is shut. `hunt` is a second fight tune,
   for beasts, cowards and hunters.
2. **604 of 785 pages played the same wind.** `tool/find_places.py` writes
   `assets/audio/places.json` from `tool/stages.txt`; run it after adding
   pages. There are 18 places, 28 s each (were 6, 14 s each). No birds or
   crickets where the Legion has been.
3. **A heavy blow was quieter than a scratch.** Effects were set by peak. They
   are now set by how loud the ear finds them (`WEIGH`), and deep ones get
   overtones a phone can play (`small` in `tool/synth.py`).
4. **The page never made the sounds it described.** `assets/audio/cues.json`
   maps 75 lines, chosen by reading, to 12 sounds. `hush` silences everything
   for three seconds where a name has gone missing.
5. **Music never stopped.** Story music now rests for 40 s after 200 s.

Checked: `tool/check_audio.py` all in range, tests in `test/audio_test.dart`,
and in a browser build that tunes, places, cues and the hush really play.
Cost: about 11 MB more in the app.

Open: nobody has listened to it yet. The owner has two samplers to judge.

## 2026-12-27 — The enemy has a voice before the end (branch only)

The Herald Unbound was met once, on a bridge, near the end of chapter 7. Now
it comes three times on the road (`tool/story/herald.py`, 7 pages): a knock
at an inn (before chapter 4 or 5), a voice in a well (before 6), a mask at
the crossroads (before 7). Each visit can be left alone.

- **Who it is:** the first one nobody let in. A child sent out for wood, in
  snow; each of the family thought another had opened. It said its name all
  night until it wore out. It is polite, never lies and never threatens.
- **The lesson:** you can be sorry for somebody and still keep the door shut.
- **What remembers it:** the bridge (`event7_parley`: a new answer and two
  lines), the omens, Iska's plan, and the naming of the dead
  (`event8_names`), where it knocks one last time.
- Its pictures showed an ordinary man. `tool/stage.py` now draws the hood and
  the smooth mask; three chapter 7 pictures and the portrait were redrawn.
- `test/herald_test.dart` walks the thread. Do not start two `flutter test`
  runs at the same moment: they rebuild the same asset folder and one fails.
