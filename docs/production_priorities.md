# Production Priorities

This is the working source for what is complete and what should be built next.
Update it when a content milestone changes. It is deliberately concrete: do not
mark a route complete because an NPC merely has a registry entry or one scene.

## Done

- [x] Prologue, Event 0–8 major campaign spine, with persistent world flags.
- [x] Nine distinct origin openings of deliberately different lengths. Royal
  Heir includes birth, childhood, family, Ser Aldous, and Lady Marrow; the
  other origins carry their own family, clan, craft, hunger, military, or
  infernal context before the shared road.
- [x] Mira Talbot's Harvest Failure arc, including trust and estrangement.
- [x] Old Hendrik's roadside setup and plague survival/death decision.
- [x] Early Yeva/Petra/Tamsin post-Rebellion reading interlude.
- [x] Ser Aldous's war, succession, Legion, and capstone callbacks.
- [x] Scene-log reveal animation, minimalist choice rows, and quiet event
  approach notices.
- [x] NPC registry, timeline, route matrix, and project-memory documentation.
- [x] The Dragon of Skell Ridge world event (37 scenes, about 13 choice points
  on any one path, four outcomes), between Events 2/3 and Event 4.
- [x] Pixel-art UI kit (`lib/ui/pixel.dart`) applied to every screen; dark
  mode now reaches the reading screen.

- 2026-12-05: Events 2, 4, 5, 6, 7 and 8 rewritten to Dragon-event depth;
  battles, crossroads, two love routes, scripted play-through test. What
  to do next is ranked in `docs/critique_and_recommendations.md`.

- 2026-12-06: Romance layer turned into a harem story
  (`assets/scenes/harem_routes.json`, 26 scenes): new heroines Sister
  Vesper Ashdown and Rhosyn Vale with three-stage routes, a lighter
  Corenna Marrow route, jealousy scenes, five crossroads ensemble scenes,
  and a household ending in Event 8. Love is no longer exclusive. Open:
  add the three new keepsakes to `lib/data/items.dart`; portraits
  `vesper.png` and `rhosyn.png`; only five crossroads stops, so the
  routes compete for visits; nothing after Event 8 reads `lantern_for`.

## Priority 1 — reading-first vertical slice

Build these before adding more world events or combat systems.

- [x] Adopt the two-scale narrative graph: explicit world-event arc openings
  plus common-event beats. See `docs/narrative_graph_model.md`.
- [x] Reworked the origin on-ramp so all nine origins reach the first world
  event through unique prologue routes, rather than seven labels feeding the
  same introduction immediately. Route lengths now range from two to five
  origin-specific scenes before the common Salt Road thread.
- [ ] Migrate all active arc nodes from the legacy default to explicit `arcId`
  metadata as each arc is rewritten to the 10+ common-event target.

0. **Choice continuity migration**
   - [x] Added engine support for choice `preview`, `aftermath`, and failed-roll
     aftermath, displayed in the reading log.
   - [ ] Rewrite every existing choice with a specific immediate response;
     legacy choices use a deliberately temporary neutral bridge line.
   - [ ] Add a scene-authoring check that rejects new consequential choices
     without `preview` and `aftermath`.

1. **Royal Heir / Ser Aldous route, Acts 1–3** — *Act 1 now playable*
   - [x] Add recurring scenes after Event 1, Event 2, Event 4, and Event 5.
   - [ ] Add 2–4 further scenes after Event 7 and a final resolution beat.
   - Make the childhood trust choice affect his tone, rescue option, and final
     presence.
   - Add the Dowager Regent Elowen and Cousin Tobias as living family pressure,
     not only lore references.
   - End states: principled ally, dutiful distance, sacrifice, survival.

2. **Mira Talbot route, Acts 2–3** — *Act 2 now playable*
   - [x] Add a post-Rebellion farm return, family meal, farmers' meeting, and
     an estranged-route encounter where Mira can disagree without vanishing.
   - [x] Add farm letters and a later adult-choice scene after Event 4 —
     a courier check-in gated on trust/estrangement, a full letter with a
     real cost/relationship decision (cover a farmer's debt, write back
     without coin, or leave it unanswered), and a shorter note for the
     estranged branch. See `event4_hollow_plague.json`'s
     `event4_mira_check` / `event4_mira_letter_*` scenes.
   - Branch from redemption/cover-up/report into friendship, estrangement,
     institutional revenge, and only then a slow-burn romance possibility.
   - Do not label romance before several event-spanning acts and mutual trust.

3. **Yeva / Petra dual route**
   - [x] Add a Salt Road culture route with market, orphanage, rooftop, and
     bell-tower conversations plus meaningful relationship decisions.
   - [x] Add one quiet interlude and one meaningful decision after Event 2 —
     see `event2_salt_road_checkin` in `event2_northern_war.json`.
   - [ ] Add the matching interlude + decision after Events 4 and 5.
   - Make both women sometimes correct; trust with one must not automatically
     erase the other.
   - End states: guild partnership, bitter respect, betrayal, reconciliation,
     or political rivalry.

4. **Old Hendrik aftermath** — *Playable*
   - [x] If saved: a real teaching scene (or a rest-first alternative) that
     hands over his toolkit and raises trust — `event4_hendrik_lesson` /
     `event4_hendrik_rest_easy`.
   - [x] If dead: two grief options (stay with his things / take only what
     he meant for you and go), both inheriting a whetstone and setting
     `world_flags.hendrik_legacy_tool` — a hook future scenes can react to,
     not yet consumed anywhere downstream. `event4_hendrik_grief_stay` /
     `event4_hendrik_grief_go`.
   - Not yet done: no later scene actually reads `hendrik_legacy_tool` or
     `inventory.contains("Hendrik's Worn Toolkit"/"Hendrik's Old Whetstone")`
     — the flag/item exist and are correct, but nothing downstream pays
     them off yet. Whoever authors Event 6+ content next should look for a
     natural moment to use them (a craft check made easier, a line of
     recognition from another NPC who knew him) rather than let them sit
     unused.

## Priority 2 — interludes and lore density

- [x] Dragon event texture pass: burial, Ilse's request, the cairn on Long
  Intake, the cellar before the last night (41 scenes, 21-23 on any path).
- [x] Egg at court (entered from `event5_kings_health`) and the Lowfold Tally
  return (entered from `event5_coda`): `dragon_aftermath_routes.json`.
- [ ] Nothing yet reads `dragon_egg_fate` values `freed`, `ridge`,
  `quill_keeps` or `marrow` after Event 5. `marrow` (a dragon hatched in
  Lady Marrow's house) wants a consequence in Events 6-7.
- [ ] `origin_prologues.json` (18 scenes) is not loaded and nothing links to
  it. Wire it or delete it.
- [ ] The remaining catalogued minor events are still unauthored: Counterfeit
  Coin Crisis, Undead Stirring, Royal Wedding/Funeral, Comet Year, Mercenary
  Company War.

- [ ] Add 2–4 reading interludes between every major-event pair. Use travel,
  meals, work, letters, rumors, arguments, and aftermath.
- [ ] Give every region a small recurring culture: food, work, prayer, slang,
  funeral practice, weather belief, and a local contradiction.
- [ ] Add optional lore routes that never block urgent story progress.
- [ ] Add origin-specific observations to every major-event coda.
- [ ] Add letters and journal fragments that reflect the player’s prior choices.
- [ ] Give Orc and Demon-Bound characters dedicated recurring NPC route acts
  after Arc I; their prologue flags currently create personal history but need
  later dialogue payoffs and relationship arcs.

## Priority 3 — systems needed for long-form routes

- [ ] Persist the scene log or a compact chapter recap across app restarts.
- [ ] Add explicit route milestones (for example `mira_route_act`) only when
  trust and flags alone become too ambiguous.
- [ ] Add a relationship journal page with last meaningful interaction, route
  state, and remembered promises.
- [ ] Add an accessibility/reduced-motion setting for text and button motion.
- [x] `test/scene_graph_test.dart` checks every scene file is loaded, every
  target exists and every condition is readable. Not yet covered:
  reachability and NPC ids.

## Priority 4 — playtesting and polish

- [ ] Test on a physical device after each route act.
- [ ] Track where a player reaches a choice before feeling a scene’s stakes;
  insert a reading interlude there.
- [ ] Track lore that never changes a later line, relationship, or opportunity;
  either connect it or cut it.
- [ ] Test every origin through Event 2 and every major resolution through its
  coda.
- [ ] Add final illustration, sound, and accessibility passes only after the
  reading rhythm is stable.

## Not a current priority

- Hundreds of disconnected NPCs with one-off quests.
- More major world events before the existing characters have deeper routes.
- A large combat system that displaces reading and relationship consequences.
