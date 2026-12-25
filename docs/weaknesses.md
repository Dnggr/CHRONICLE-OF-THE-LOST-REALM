# What is weak, and what was done about it

Audit of v1.13.0, written 2026-12-25 from the code, the shipped assets and
the store-facing package. Ordered by how much a player feels it. Each entry
is ticked when the fix is committed.

## Sound

- [x] **S1. Effects can silence the music on Android.** Every `AudioPlayer`
      asks the phone for audio focus, so a tap or a hit takes focus from
      the music player. No `AudioContext` was ever set.
- [x] **S2. Effects start late.** Every sound re-opens its file in the full
      media player on every play. A hit must land on its frame.
- [x] **S3. One sample per action.** Every sword, axe, bow, wand, fist, wolf
      and pikeman makes the same `swing` and `hit`. Repeats are identical.
- [x] **S4. Effects are console bleeps.** 22 kHz square waves next to
      painted scenes and book prose. Steel, wood, flesh and breath have no
      sound of their own; nobody in a fight has a voice.
- [x] **S5. Music is thin.** Five mono chiptune loops, no room around them,
      one instrument carrying each tune. No music for a hard fight, for a
      death, for the court or for a love scene: death is silence.
- [x] **S6. Tracks cut.** Changing track stops one and starts another on
      the same player. Nothing fades.
- [x] **S7. The game keeps playing in your pocket.** Nothing pauses audio
      when the app goes to the background.
- [x] **S8. Places have no air.** Rain, fire and wind are drawn, not heard.
- [x] **S9. The Legion's music never played.** Scoring matched arc ids
      starting `event7`; the arcs are named `arc7_...` and most scenes have
      none. The "new chapter" sound was dead for the same reason.

## Fighters and animation

- [x] **A1. Five frames.** Stand, breathe, wind-up, strike, hurt. Attacks
      snap between poses, and nobody steps, recovers, blocks or falls.
- [x] **A2. A beaten hero is a rotated picture;** a beaten enemy sinks
      through the floor.
- [x] **A3. The hero is not the hero.** Gender, build, armour and shield are
      not drawn. A male hero has long hair; an orc is a green human.
- [x] **A4. Fighters are small and flat** against detailed backdrops: 32
      pixels tall, two shades, no shadow on the ground.
- [x] **A5. 8,000 lines of generated sprite text** in `fighter_art.dart`.
      Every new pose multiplies by forty bodies.

## Fighting

- [x] **F1. Three buttons, forever.** Strike, guard, flee. Guard-then-strike
      is the answer to nearly every fight.
- [x] **F2. Origin means nothing in a fight.** A vampire and a farmer fight
      identically.
- [x] **F3. Weapons are only numbers.** A dagger and an axe differ by +1.
- [x] **F4. Nothing carried can be used.** A pedlar sells salve; it cannot
      be taken into a fight.
- [x] **F5. Hard enemies are easy ones with more health.**
- [x] **F6. Nothing explains the fight.** The first one can kill you.

## Effects

- [x] **E1. One slash and one spark** for every weapon and every outcome. A
      parry, a graze and a killing blow look alike.
- [x] **E2. A fight starts and ends with a cut.** No entrance, no finish.
- [x] **E3. The arena is a still picture.**

## The package

- [x] **P1. The app icon is Flutter's blue logo** and the app is called
      `lost_realm` on the phone. The launch screen is blank white.
- [x] **P2. Surviving is punished.** An ending has no way out: the hero is
      never written into the Chronicle, the next hero inherits nothing from
      them, and "New" throws them away.
- [x] **P3. `com.example.lost_realm`** is a placeholder id that no store
      accepts, and the APK is signed with whichever debug key the building
      machine had, so an update from another machine will not install.
- [x] **P4. The app asks for internet access it does not use.**

# Second pass: the story, the choices and the look

Found on 2026-12-25 by reading the main line, counting every scene
(700 scenes, 354,000 words) and checking each button on the page.

## Story

- [x] **T1. One pair of eyes.** Every event is seen by the hero. The boy on
      the ram, the raiders, the dragon and the hungry child are looked at,
      never looked out of.
- [x] **T2. One feeling.** The writing is dry and brave from the first page
      to the last. There is little plain joy, plain fear or plain grief, so
      nothing rises and nothing falls.
- [x] **T3. No thread of meaning.** A life teaches the hero a great deal and
      the game never says so, never asks, and never uses it.
- [x] **T4. Easy to get lost.** Nine great events, sixty names, and nothing
      that says in plain words what is happening or why it matters. A
      reader who comes back after a week has no way in.
- [x] **T5. Hard to digest.** 470 paragraphs run past 60 words and 103
      sentences run past 40.
- [x] **T6. The first chapter has no lift.** A whole village starves in one
      paragraph ("Seasons turn slowly out here").

## Choices

- [x] **C1. A stray tap can choose for you.** The reader taps to read on;
      the buttons then appear under the same thumb.
- [x] **C2. Buttons say things twice.** "(Strength check)" beside "ROLL STR",
      "(-15 Silver)" in the label.
- [x] **C3. Every button looks alike.** A fight, a gift, a word and a bare
      "continue" are the same box with the same arrow.
- [x] **C4. What you cannot afford vanishes.** The choice is hidden, so the
      player never learns that silver would have helped.
- [x] **C5. Hubs are walls.** The crossroads can show a page of buttons.

## Look

- [x] **L1. Two page themes,** one light and one dark.

## Fixed, and how

- T1, T2, T3: `tool/story/eyes.py` writes `through_their_eyes.json`: eight
  interludes in plain first-person words, each with a laugh, a fright and a
  relief, each changed by how the event ended. 27 lessons
  (`lib/data/lessons.dart`), three to an event, none of them "right".
- T4: `lib/data/arcs.dart` says what is happening and what is at stake on
  every chapter card, in the Journal, and when a saved game is opened. The
  first chapter and the northern war had no chapter card at all; they do now.
- T5: `beatsOf` breaks any paragraph over 48 words between sentences, and all
  103 sentences over 40 words were rewritten by hand.
- T6: the failed harvest is now seen: the lock, the counting, the back wall
  of the granary, then the Thin Feast.
- C1: choices do not answer for 450 ms after they appear.
- C2, C3: `choice_button.dart`: an icon for each kind of choice, the price and
  the odds as tags, and a slim button when there is only one way on.
- C4: a choice out of reach only for want of silver is shown locked, with its
  price.
- C5: past six choices the rest fold behind "Look around".
- L1: eight page themes, each tested for contrast.

# Third pass: play-testing v1.15.0

Found by simulating 5,400 lives, by a robot that taps through the real app on
three phone sizes (`test/life_test.dart`), and by asking the scene files what
nothing leads to and what nothing remembers. Written 2026-12-25.

- [x] **T1. A fight can throw on a small phone.** The damage numbers were
      kept inside the arena with a clamp that is illegal when the arena is
      lower than the number is tall.
- [x] **T2. The arena disappears.** At 320x568 with 140% print the fight had
      under 27 pixels left to be seen in. The bars, the lines of text and the
      buttons now give way first; it has 120.
- [x] **T3. 93 written scenes nobody can reach** (6,355 words). The whole
      morning a Civilian leaves home and the fight for Aldenmoor's fields;
      Saoirse's past and the Tollkeeper's return for the Wanderer. An earlier
      rewrite of the prologue cut the links, and no test looks for this.
- [x] **T4. The first choice of every life is forgotten.** 187 of 467 facts
      the choices record are never read again, among them what every origin
      did on its first page.
- [x] **T5. 168 speakers have no face,** some with 10 to 28 lines. Fifty new
      portraits: everybody with a name who says more than a few lines. The
      rest are a guard, a clerk, a voice in a crowd. Fen, aged thirteen, had
      an old man's face.
- [x] **T6. No pictures where the feeling is.** None for the eight visits to
      other people's lives, the last pages, Saoirse, the pedlar, Halla, the
      Aldenmoor fields or the love scenes' nights. 22 new ones.
- [x] **T7. One art per origin.** The third focus point always bought the same
      move, so the end of a fight played the same way every time. Each origin
      has a second, smaller art for two points (`Knack` in
      `lib/data/arts.dart`), balanced so that saving and spending both work.
