# Authored Story Timeline

This is the authoring map for the playable campaign. Scene JSON remains the
runtime source of truth; this file explains the intended handoffs and gates so
new content does not leave a coda with nowhere to go.

| Event | Arc | Entry | Resolution / next handoff |
| --- | --- | --- | --- |
| 0 | Harvest Failure | Prologue routes | `event1_toll_trouble` |
| 1 | Rebellion of the Salt Road | Harvest coda | `event2_envoy` |
| 2 | War with the Northern Reach | Salt Road coda | Sun Temple Schism if `sun_temple_destroyed`; otherwise the Dragon |
| 3 | Sun Temple Schism | Only when `sun_temple_destroyed == true` | `dragon_smoke` |
| — | Dragon of Skell Ridge | War or Schism coda (`dragon_smoke`) | `dragon_coda` → `event4_cough` |
| 4 | Plague out of the Hollow Reaches | Dragon coda | `event5_kings_health` |
| 5 | Succession Crisis | Plague coda | `event6_strange_sails` |
| 6 | Foreign Invasion from Across the Salt Sea | Succession coda | `event7_omens` |
| 7 | Dark Legion | Invasion coda | Demon Lord only after `realm_falls`; otherwise a survival ending |
| 8 | Demon Lord | Only after Dark Legion `realm_falls` | Capstone ending: the hero falls or survives |

## Authoring rules

- Every non-terminal coda must have a visible, state-valid choice into the
  next event.
- Conditional events route around their scene file at the preceding coda;
  never use a placeholder "nothing happens" scene.
- Keep branch consequences in `world_flags`, `reputation`, and `npc` effects,
  then reference them with scene conditions or narrative variants.
- Terminal codas are intentional only for a completed playthrough. Event 7's
  survival coda and Event 8's final outcomes are the current terminal states.

## Dragon of Skell Ridge: flags later content can read

- `dragon_of_skell_outcome`: `appeased`, `bound`, `fled`, or `slain`.
- `dragon_egg_in_hand`: true if the player recovered the stolen egg. With
  `fled` or `slain` it means Brother Quill is now keeping an orphaned egg
  alive; with `fled` and false, Captain Karr escaped with it to sell at court
  (her buyer is hinted to be Lady Marrow).
- `dragon_pip`: `saved` or `burned` (Wren's brother).
- `dragon_promised_tally`: the player promised Wren to return at shearing.
- `bound` is already paid off once: `invasion_call_dragon` in
  `event6_beachhead`. A `bound` run without the egg also carries an unpaid
  promise to find the dragon's child; nothing reads that yet.
- `dragon_egg_fate` (set by the endings, then by the court scenes):
  `home`, `karr`, `quill` going in; `freed`, `marrow`, `lowfold`, `ridge`,
  `quill_keeps` coming out of Event 5. Only `lowfold` is read so far (the
  Tally return shows the hatchling in the Calloway barn).
- `dragon_pip_rescue`: `carried_clear` or `carried_burned` when the player
  went into the house; unset otherwise. `dragon_cairn`, `dragon_joss`,
  `dragon_ilse_vow`, `dragon_ilse_wall` record the smaller emotional choices
  and are read by the Tally return.

## Between events: the crossroads

Every exit into `dragon_smoke`, `event4_cough`, `event5_kings_health`,
`event6_strange_sails` and `event7_omens` sets `road_to` to that scene id
and goes to `road_crossroads` (`assets/scenes/crossroads.json`). New
events must do the same. The stop offers rest, salve, wages, a bounty
battle, a robbery battle, love scenes and ensemble scenes; its flags
(`road_rested`, `road_salved`, `road_worked`, `road_fought`, the
`road_loves` counter and `road_saw_<name>`, `road_gathered`, `road_stopped`) reset when the player leaves.

## The romance layer (harem routes, 2026-12-06)

`assets/scenes/harem_routes.json`, entered from `road_crossroads`,
`event3_coda` and `event8_gathering`. One hero, five heroines, all adults:
Mira Talbot (26), Captain Isolde Karr (about forty), Sister Vesper Ashdown
(27), Rhosyn Vale (24), Corenna Marrow (22). Love is no longer exclusive.
Wren Calloway (16) is never written into a romantic scene.

- Pacing: two love visits per crossroads stop (`road_loves < 2`, counted
  with `world_add.road_loves`), never the same person twice in one stop
  (`road_saw_<name>`), and one ensemble scene per stop (`road_gathered`);
  all reset on leaving. Five stops give ten visits, enough for three or
  four routes in one run, still not all five.
- Meetings do not use the love visit: `rhosyn_met` (crossroads, any
  stop), `vesper_met` (`event3_coda`, sets `vesper_at_gate`, or the
  crossroads), `corenna_met` (crossroads once `corenna_marrow` trust is 4+,
  i.e. after Event 5).
- `love_<name>` for `mira`, `karr`, `vesper`, `rhosyn`, `corenna`:
  `begun` (met warmly), `spoken` (stage 2), `together` (stage 3, yes),
  `friends` (said no, or lost a jealousy scene).
- `heart_<name>`: true while she is `spoken` or `together`; false once
  `friends`. Read by the ensemble scenes to see who is present.
- Numeric counters (engine: `world_add.<key>` adds, `flags.<key> >= N`
  reads, unset counts as 0):
  - `hearts`: how many `heart_<name>` are true. Ensembles need 2+.
  - `household`: how many heroines are `together`. Stage-3 "yes" goes
    straight to `together` only when it is 0; otherwise it opens
    `harem_jealous_<name>` (honest: both stay; choose her: the first
    partner becomes `friends`; neither: both become `friends`; with 2+
    already, "step back" instead of choose). The finale's roll call
    counts it back down to 0.
- `love_partner`: the first heroine `together` (now also `vesper`,
  `rhosyn`, `corenna`); reset to false by "neither"; changed by "choose
  her". `harem`: `household` once a second heroine stays.
- Ensembles, once each (`ens_kitchen`, `ens_dice`, `ens_bath`,
  `ens_watch`, `ens_lanterns`): kitchen needs Mira and Rhosyn, dice needs
  Karr and Vesper, the others any two. `watch_heard_<name>`,
  `lantern_for` (`<name>`, `all`, `the_dead`) record what happened.
- Finale: Mira's and Karr's love choices now read `love_<name> ==
  'together'`. New allies `demon_with_vesper`, `demon_with_rhosyn`,
  `demon_with_corenna`. With `household >= 2` the five exits that went to
  `event8_survived` go to `harem_end_square` (a roll call, one greeting per
  heroine, `end_greeted_<name>`) and then `harem_end_home`; otherwise
  `event8_survived` has single-partner endings for all five.
- Item rewards: `Ember of the Vale Barn`, `The Corsair's Captive Heart,
  Part the Sixth`, `Articles of Household, Signed` (not yet in
  `lib/data/items.dart`, so they are common keepsakes).

## Flags added on 2026-12-05 that later content can read

- Love: `love_mira`, `love_karr` (`begun`, `spoken`, `together`,
  `friends`); `love_partner` (`mira`, `karr`). Superseded by the harem
  layer below; the values still mean the same.
- Road: `road_outlaw` (robbed a wagon at least once).
- Prologue: `prologue_left_offering`, `prologue_asked_stray`,
  `prologue_cutpurse` (`kept`, `shared`).
- Event 2: `northern_war_outcome` (also mirrored to
  `war_with_northern_reach_outcome`), `war_jory_fate`, `war_hob_letter`,
  `war_high_forests_burned`, `war_dragon_marked`, `war_fenn_letter`.
- Event 4: `plague_dose`, `plague_fen`, `plague_corvin`, `plague_line`,
  `plague_ansa_told` (`owed` is a hook for a visit to Millbeck).
- Event 5: `event5_kings_word`, `event5_rolls`, `event5_corenna_spoke`,
  `event5_marrow_withdrew`, `event5_dagna_pension` (hook for Lowfold).
- Event 6: `invasion_village_saved` (now also `neither`),
  `invasion_promised_fleet`, `invasion_saw_chained_dragon`.
- Event 7: `legion_hendrik_doors`, `legion_door_warden`,
  `legion_door_closed_by`.
- Event 8: `demon_lord_outcome` (`door_closed`, `closed_from_within`,
  `hero_taken`), `demon_with_<ally>`, `demon_counted_in_lowfold`,
  `demon_paid_toll`, `demon_dragon_warmed`.

## Through their eyes (2026-12-25)

After each great event, one short interlude is told by somebody who was
there: a child in the bread line, a mother and a farrier's wife, a boy in the
burned temple, an old shepherd's dog, a woman behind a quarantine rope, a
clerk, a lamp-keeper, a dead soldier. They are written by
`tool/story/eyes.py` into `through_their_eyes.json`, never by hand in the JSON.

- Plain words, short sentences, first person. Each has something funny,
  something frightening and something kind in it.
- The telling changes with how the event ended.
- It ends back with the hero, who is asked what they will take from it. Each
  of the three answers is a lesson. None of them is marked as the right one.
- The way in is a redirect on the event's closing scene
  (`flags.eyes_<event> == false`), which sends the hero back to it afterwards.

### Lessons

`lib/data/lessons.dart` lists 27. The choice effect `"lesson": "<id>"` teaches
one and raises an attribute by 1, once. Conditions: `lesson.<id> == true`,
`lessons >= n`. The last one learned is cut on the hero's gravestone, and the
next hero who reads it learns it too. `{lesson}` in a text stands for it.

### One scene, one meaning

- No sentence over 40 words, no paragraph over 48 before the reader taps.
- Every chapter has a plain "what is happening" and "what is at stake" in
  `lib/data/arcs.dart`, under the same title as its `arcTitle`.

### Somebody from home

Once the dragon is settled, `road_crossroads` offers each origin one visitor
from its own first page (`somebody_from_home.json`, written by
`tool/story/home.py`). What they say depends on what the hero did there, so
the first choice of a life is answered near the end of it. `home_called`
marks that it has happened. The Wanderer's visitor needs Saoirse's or the
Tollkeeper's story to have been met.

`test/scene_graph_test.dart` fails on a scene nothing leads to and on an
effect key the engine does not know.
