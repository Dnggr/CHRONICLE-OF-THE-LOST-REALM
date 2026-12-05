# Critique and recommendations

Written 2026-12-05, after the pixel UI pass, the Dragon event, the finale
rewrite, the battle system and the crossroads. No sugar coating, as asked.
Each point says what is wrong, how sure I am, and what I would do.

## What was broken and is now fixed

These were found by playing the game with a script
(`test/playthrough_test.dart`), not by reading it. That is the lesson:
this game is data, and data bugs do not show up in a code review.

1. **Two of nine origins could not be played.** Orc and Demon-Bound were
   on the character screen and dead-ended on the first scene. Their
   opening scenes existed in a file nothing loaded. Wired in.
2. **Dice checks could not fail.** The roll added the raw attribute
   (8 to 18) to a d20 against difficulties of 9 to 16. Roughly every
   failure scene in the game was unreachable. It now adds
   `(attribute - 10) / 2`, so 10 is a coin flip against difficulty 10.
3. **Being robbed with an empty purse froze the game.** The engine
   silently refused any choice the hero could not afford, including
   choices that were the only way out of a scene. Gold now floors at 0,
   and real purchases carry a `gold >= N` condition.
4. **Health did nothing.** 100/100 from the first scene to the last. It
   now goes down (wounds, battles, nursing the sick) and up (rest,
   salve), and reaching 0 ends the run.
5. **One fatal choice in the whole game.** The legacy system (dead heroes
   remembered by the next run) had nothing to remember. There are now
   signposted fatal choices in every rewritten event, and battles.

## What is still wrong

### 1. The story is far better than the game around it
The player reads, taps, reads. Battles and the crossroads are a start,
and health now matters in every rewritten event, but nothing else the player owns (gold, items, health,
reputation) is at stake. Reputation is recorded by hundreds of choices
and read by very few.
**Do:** pick two numbers and make them matter everywhere. I would pick
health and `commonfolk`/`infamy`. Every event should have at least three
choices that only open or close because of them.

### 2. Battles are honest but thin
Strike, guard, flee. One enemy at a time, no items, no origin flavour.
It is enough to die in, which was the brief. It is not yet a reason to
look forward to a fight.
**Do, in this order:** (a) weapons in the inventory add to damage,
(b) one special move per origin (vampire drains, dwarf braces, elf shoots
first), (c) a consumable (salve mid-fight). Stop there. Do not build a
party system.

### 3. Freedom is one crossroads, repeated
Between world events the player can rest, work, take a bounty, rob a
wagon, or visit someone they love. That is five stops with the same
menu. The main road is still one road: every hero meets the same eight
events in the same order.
**Do:** let reputation change the crossroads (a notice with the hero's
own description on it once infamy is high; an inn that will not serve
them; a village that feeds them free). Then let one event be skipped or
entered from the other side. Order of value: outlaw consequences first.

### 4. Love routes exist for two people
Mira Talbot (needs her trust) and Captain Isolde Karr (needs the Dragon
event to have gone a certain way). A player who met neither has no love
route. Both are written for any hero and both pay off in the finale.
Wren Calloway is 16 and stays a friend: that is a standing rule.
**Do:** add one route that every run can reach (Field-Medic Orin Vasse,
met in the northern war, is the natural choice) and one for the Royal
Heir inside the court. Give the non-finale ending a love variant too.

### 5. The ending most players see is not the best one
The Demon Lord finale is only reached if the realm falls. Most runs end
at `event7_survival_coda`. The best writing sits behind the worst
outcome.
**Do:** give survival runs a short version of the reading of the names
(the Chronicle at Sallow Ford) as an epilogue. It is the game's thesis
and should not be a punishment prize.

### 6. The art is uneven
Pictures and portraits are now rendered pixel art (`tool/make_art.py`).
The landscapes carry mood. The portraits share one head shape, and the
battle fighters are a step behind the backdrops they stand on.
**Do:** redraw the fighters first. Then pictures for the key scene
inside each event, not only its opening.

### 7. Text size and reading comfort
Pixel fonts are right for buttons, labels and name plates. Reading
15,000 words of story in one is tiring.
**Do:** a setting for a plain reading face for narrative only. One
afternoon of work, large effect on how long people play.

### 8. Fonts are fetched from the internet
`google_fonts` downloads on first run. First launch with no signal shows
fallback fonts.
**Do:** bundle the two font files as assets. One hour.

### 9. Save and resume are fragile
Quitting mid-battle resumes before the fight at the old health (lenient,
exploitable). The scroll-back log is not saved, so a resumed game shows
only the current scene.
**Do:** save the log. Accept the battle leniency; it is kind to players.

### 10. The rewrites set flags nothing reads
Events 1 and 3 are now full length (40 and 35 scenes). Between them
they set some forty new flags for later events, and almost none are
read yet. Choices that feel weighty have no echo.
**Do:** pick five (who hanged on the Salt Road, what the hero rang at
the end, Sorne's farewell, Rane's backing, Ansa Pell) and give each one
line of call-back in a later event.

### 10b. Not tested on a phone
No device or emulator was available in this session. The scripted
play-through proves every origin reaches an ending 300 times out of 300
with no soft lock. It proves nothing about thumbs, font sizes, scroll
feel or battery.
**Do:** play one origin start to finish on a real phone before anything
else in this list. You will find more in one hour than I can in ten.

### 11. Code comments are a diary
`lib/` has dozens of long `PROBLEM:` / `SOLUTION:` comments recording
past sessions. They make files hard to read and are already out of date.
**Do:** delete them. Git history and `PROJECT_MEMORY.md` hold the story.

## What I would not do

- More origins. Nine is too many to give each a real story. Deepen three.
- Voice, music, achievements, cloud saves. Not before a phone test.
- A bigger map or free travel. The crossroads is the right size for a
  game that is mostly reading.

## If there is one week

1. Phone play-through, fix what it finds.
2. Reading-font setting and bundled fonts.
3. Outlaw consequences at the crossroads.
4. Survival-ending epilogue with the reading of the names.
5. A third love route that every run can reach.
