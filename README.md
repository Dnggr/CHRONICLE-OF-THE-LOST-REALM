# Chronicle of the Lost Realm

A pixel-art, text-driven RPG for Android about lives that end, and a
realm that remembers them.

You play one hero at a time through a century of trouble: a failed
harvest, a rebellion on the Salt Road, a border war, a dragon on Skell
Ridge, a plague, an empty throne, raiders from the Salt Sea, the Dark
Legion and the door behind it. Every hero dies sooner or later. What
they did does not. The next hero is born into the world the last one
left, finds their grave, hears their name at the fireside, and walks
through the aftermath of the events they settled.

## Download

**[⬇ Download the APK (v1.13.0, 59 MB)](https://github.com/Dnggr/CHRONICLE-OF-THE-LOST-REALM/raw/main/releases/chronicle-of-the-lost-realm-v1.13.0.apk)**

1. Open the link on your Android phone and download the file.
2. Open it. If Android asks, allow installing apps from your browser or
   file manager ("Install unknown apps").
3. Tap **Install**.

The APK is signed with a debug key, so Android or Play Protect may warn
that the app is from an unknown developer. That is expected for a
build that is not on the Play Store.

SHA-256: `ef20ffc2c198b921a1bebbc6f6eecb8675ad9d52a472c42e394083e0e8b854a7`

Only the latest version is published. Older builds are not kept.

## Screenshots

| Main menu | A new hero | The story | Choices | Combat |
|---|---|---|---|---|
| ![Main menu](docs/screenshots/menu.png) | ![Choosing an origin, with male and female faces](docs/screenshots/creation.png) | ![Story text with a speaker](docs/screenshots/story.png) | ![Choices with a dice check](docs/screenshots/choices.png) | ![Turn-based combat](docs/screenshots/combat.png) |

## What is in it

- **Nine origins:** Wanderer, Civilian, Heir of House Aldric, Elf,
  Dwarf, Vampire, Exiled Mercenary, Orc of the Ashbound Clans and
  Demon-Bound, each with its own male and female face. Pick one of six
  pasts (upbringing, gift and starting gear in one) and spend a
  12-point stat buy.
- **Read at your own pace:** a scene comes one paragraph per tap, its
  words fading in one by one, and the page moves up on its own.
- **A long, branching story:** about 700 scenes across nine great
  events and the roads between them. Choices can call for a d20 roll
  against your stats, and the button shows the odds before you commit.
- **Reputation, not alignment:** four separate tracks (Honour, Infamy,
  Crown, Common folk). Each person you meet also keeps their own trust
  in you, and they notice what you do.
- **Turn-based fights:** read the enemy's intent, then strike, guard
  or flee. Your hero is drawn holding whatever is equipped, and hits
  land with weight.
- **Love routes, a crossroads between events,** a pedlar, bounties and
  a reckoner who keeps a ledger of your deeds.
- **The Chronicle:** every fallen hero is written into the realm's
  history. Their outcomes carry forward, people who loved or hated them
  remember, their grave holds a relic the next hero can take, and a
  great event they settled is not fought again.

## Building it yourself

Requires the [Flutter SDK](https://docs.flutter.dev/get-started/install)
(Dart 3.3 or newer).

```sh
flutter pub get
flutter run                 # on a connected phone or emulator
flutter build apk --release # writes build/app/outputs/flutter-apk/app-release.apk
flutter test                # scene graph, full playthroughs, legacy rules
```

The tests read every scene file and fail on a broken link, an
unreadable condition or a missing picture. The playthrough test plays
the whole game 300 times per origin, in a fresh world and in one that
earlier heroes have already shaped, and fails on any soft lock.

## How the project is laid out

| Path | What lives there |
|---|---|
| `assets/scenes/*.json` | The story. Each file is a list of scenes: narrative, per-condition variants, choices, effects. |
| `lib/engine/` | Game rules: `GameController`, conditions, choice effects, dice, battles, NPC reactions, the legacy pipeline, saving. |
| `lib/models/`, `lib/data/` | Character and world state; origins, items, enemies, NPCs, the world-event catalogue. |
| `lib/ui/` | Screens, pixel sprites and icons, combat art. |
| `assets/images/`, `assets/audio/` | Illustrations, portraits, music and sound effects. |
| `tool/` | Scripts that generate the pixel art. |
| `docs/` | Story timeline, NPC route matrix, design notes, screenshots. |
| `PROJECT_MEMORY.md` | Dated record of design decisions and open work. |
| `DEVLOG.md` | The longer session-by-session history. |

### Writing scenes

- `@Name: a line` on its own paragraph is a spoken line, with the
  speaker's name shown above it. `_word_` is italic.
- Conditions on variants and choices use a small language, for example
  `flags.x == true`, `reputation.honor >= 3`, `npc.mira_talbot.trust
  >= 2`, `origin.royal == true`, `legacy.dragon_of_skell_outcome ==
  'slain'` or `legacy.heroes >= 1`. Parts can be joined with `&&`. The
  full list is in `lib/engine/condition_evaluator.dart`.
- Effects are deltas or flag sets: `"reputation.crown": -1`,
  `"world_flags.road_to": "event4_cough"`, `"gold": -5`,
  `"inventory_add": "..."`.
- A scene's `redirects` send the hero elsewhere on entry. This is how a
  great event an earlier hero settled opens on its aftermath instead.
- Text can name the dead: `{last_hero}`, `{last_grave}`, and
  `{hero_of:<flag>}` / `{year_of:<flag>}` for whoever settled an event.
- A new scene file must be added to `SceneRepository.sceneFiles`.
  The scene-graph test fails if it is not.
