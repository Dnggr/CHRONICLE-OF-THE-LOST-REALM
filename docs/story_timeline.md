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
