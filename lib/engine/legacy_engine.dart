import '../data/archetypes.dart';
import '../data/lessons.dart';
import '../models/character_state.dart';
import '../models/world_history.dart';
import 'save_manager.dart';

/// Handles the death -> canon -> new run pipeline described in the plan.
class LegacyEngine {
  /// Call this the moment a character dies (health hits 0, age hits
  /// maxAge, or a fatal choice is taken). Builds a DeceasedHero record
  /// from the run, appends it to WorldHistory, applies any pending
  /// world-flag changes, and persists both.
  static Future<WorldHistory> recordDeath({
    required CharacterState character,
    required WorldHistory world,
    required String causeOfDeath,
    String? title,
    String? alignment,
    String graveLocation = 'An unmarked grave',
    int yearsAfter = 0,
    bool outlived = false,
  }) async {
    // PROBLEM: this used to hardcode title: 'The Wanderer' for every
    // deceased hero, which was wrong the moment Archetypes shipped - a
    // dead Royal Heir or Vampire shouldn't be remembered as "The
    // Wanderer" in the Chronicle. SOLUTION: if no explicit title is
    // passed, derive one from the archetype the player actually picked.
    // originTags[0] is always the archetype's own id by convention (see
    // CharacterState.fromCreationData), so we look it up in the
    // Archetypes registry for its display name.
    final resolvedTitle = title ?? _titleFromOrigin(character.originTags);

    // PROBLEM (Story & Systems Bible, section 4.3): "extreme reputation
    // states at time of death should feed into the DeceasedHero record
    // itself... giving FUTURE playthroughs' NPCs something specific to
    // react to." Previously `alignment` was always the hardcoded default
    // 'Neutral', regardless of how the character actually played.
    // SOLUTION: derive it from the four reputation tracks if the caller
    // doesn't explicitly override it, and append an extra canon phrase
    // for genuinely extreme cases (bible's own example: "Ruled through
    // fear, not law" for high-infamy/low-honor).
    final resolvedAlignment =
        alignment ?? _alignmentFromReputation(character.reputation);
    final canonEvents = List<String>.from(character.runHistory);
    final extremePhrase = _extremeReputationPhrase(character.reputation);
    if (extremePhrase != null) canonEvents.add(extremePhrase);

    final hero = DeceasedHero(
      heroId: 'hero_${DateTime.now().millisecondsSinceEpoch}',
      name: character.name,
      title: resolvedTitle,
      causeOfDeath: causeOfDeath,
      yearOfDeath: world.currentYear + yearsAfter,
      ageAtDeath: character.age + yearsAfter,
      alignment: resolvedAlignment,
      graveLocation: graveLocation == 'An unmarked grave'
          ? graveFor(character.currentSceneId)
          : graveLocation,
      relicsLeft: List<String>.from(character.inventory),
      majorCanonEvents: canonEvents,
      outlived: outlived,
      lessons: List<String>.from(character.lessons),
      // What they chose to tell somebody else, or else the last thing
      // they learned.
      stone: world.worldFlags['taught_lesson'] as String? ??
          character.lessons.lastOrNull,
    );

    world.deceasedHeroes.add(hero);
    carryForward(character, world);
    world.currentYear += yearsAfter + 1;

    await SaveManager.saveWorld(world);
    await SaveManager.clearRun();

    return world;
  }

  /// How long a hero who reached an ending lives on: long enough to have
  /// had a life, short enough that the realm still knows their friends.
  static const quietYears = 7;

  /// Closes the book on a hero who lived to an ending. They go into the
  /// Chronicle like everyone else, but from their own bed.
  static Future<WorldHistory> recordLife({
    required CharacterState character,
    required WorldHistory world,
  }) {
    character.runHistory.add('Lived to see the end of it');
    return recordDeath(
      character: character,
      world: world,
      causeOfDeath: 'In bed, at home, years after it was over',
      graveLocation: 'in the churchyard at home, under a stone with a name',
      yearsAfter: quietYears,
      outlived: true,
    );
  }

  /// Story flags that are a hero's mark on the realm rather than on
  /// their own road: every great event's outcome, plus a few single
  /// acts the realm would talk about for a generation.
  static bool isCanon(String flag) =>
      flag.endsWith('_outcome') ||
      const {
        'event5_kings_word',
        'event1_farrant_fate',
        'event1_last_bell',
        'dragon_egg_fate',
        'love_partner',
        'invasion_village_saved',
        'plague_dose',
      }.contains(flag);

  /// The realm's memory in plain sentences, for the Chronicle. Facts
  /// with no sentence here are still kept and readable by scenes.
  static List<String> remembered(WorldHistory world) => [
        for (final MapEntry(:key, :value) in world.legacy.entries)
          if (_facts[key]?[value] case final line?) line,
      ];

  static const _facts = <String, Map<String, String>>{
    'harvest_failure_outcome': {
      'resolved': 'The year the harvest failed was lived through.',
    },
    'rebellion_salt_road_outcome': {
      'concessions_won': 'The Salt Road won its charter from the Crown.',
      'crushed': 'The Salt Road rising was crushed.',
      'regime_change': 'The Salt Road threw out its masters.',
    },
    'event1_farrant_fate': {
      'hanged': 'Odo Farrant was hanged at the Salt Road gate.',
      'spared': 'Odo Farrant was spared the rope.',
    },
    'war_with_northern_reach_outcome': {
      'aldric_victory': 'The Crown won the war with the Northern Reach.',
      'northern_victory': 'The Northern Reach won its war against the Crown.',
      'stalemate_treaty': 'The northern war ended in a treaty nobody liked.',
    },
    'sun_temple_schism_outcome': {
      'faith_abandoned': 'The Sun Temple stands empty; its faith was given up.',
      'new_orthodoxy': 'The Sun Temple found a new orthodoxy.',
      'zealot_uprising': 'Zealots hold the Sun Temple ground.',
    },
    'plague_hollow_reaches_outcome': {
      'contained': 'The Hollow plague was contained.',
      'mysteriously_ends': 'The Hollow plague ended, and nobody knows why.',
      'spreads_to_capital': 'The Hollow plague reached the capital.',
    },
    'succession_crisis_outcome': {
      'aldric_continues': 'Tobias Aldric was acclaimed King.',
      'marrow_ascends': 'Lady Marrow took the throne.',
      'regency_council': "A Regency Council rules in the dead King's name.",
      'civil_war': 'The succession ended in civil war.',
    },
    'event5_kings_word': {
      'burned': "King Aldric III's last words were burned.",
      'kept':
          "King Aldric III's last words are still out there, in a coat pocket.",
      'sealed': "King Aldric III's last words lie sealed for his successor.",
    },
    'foreign_invasion_outcome': {
      'full_invasion': 'Salt Sea raiders took the coast.',
      'partial_occupation': 'Salt Sea raiders still hold part of the coast.',
      'repelled': 'The Salt Sea raiders were driven back into the sea.',
    },
    'invasion_village_saved': {
      'both': 'Cairnwake and Northwatch both still stand.',
      'cairnwake': 'Cairnwake was saved; Northwatch was not.',
      'northwatch': 'Northwatch was saved; Cairnwake was not.',
      'neither': 'Neither Cairnwake nor Northwatch was saved.',
    },
    'dark_legion_outcome': {
      'bargained_with': 'A bargain was struck with the Dark Legion.',
      'realm_falls': 'The Dark Legion broke the realm.',
      'repelled': 'The Dark Legion was driven back across the bridge.',
    },
    'dragon_of_skell_outcome': {
      'appeased': 'The Skell dragon was appeased.',
      'bound': 'The Skell dragon was bound.',
      'fled': 'The Skell dragon left the ridge.',
      'slain': 'The Skell dragon is dead.',
    },
    'demon_lord_outcome': {
      'closed_from_within': 'The demon\'s door was closed from within.',
      'door_closed': 'The demon\'s door was shut.',
      'hero_taken':
          'A hero went through the demon\'s door and did not come back.',
    },
  };

  /// Who sits the throne after each way the succession ended.
  static const _monarchs = {
    'aldric_continues': 'King Tobias Aldric',
    'marrow_ascends': 'Queen Marrow',
    'regency_council': 'The Regency Council',
    'civil_war': 'No one',
  };

  /// What outlives the hero: canon outcomes, the throne, and how each
  /// person who knew them well felt about them.
  static void carryForward(CharacterState hero, WorldHistory world) {
    world.worldFlags.forEach((flag, value) {
      if (isCanon(flag) && value != null && value != false) {
        // The first hero to settle a fact keeps the credit for it.
        if (world.legacy[flag] != value || !world.legacyBy.containsKey(flag)) {
          world.legacyBy[flag] = {
            'hero': hero.name,
            'year': world.currentYear,
          };
        }
        world.legacy[flag] = value;
      }
    });
    final succession = world.worldFlags['succession_crisis_outcome'];
    if (_monarchs[succession] case final monarch?) {
      world.monarchInPower = monarch;
    }
    // Only strong feeling outlasts a hero; mild acquaintance does not.
    world.regard.clear();
    hero.npcTrust.forEach((id, trust) {
      if (trust.abs() >= 3 && hero.npcStatus[id] != 'dead') {
        world.regard[id] = {'hero': hero.name, 'trust': trust};
      }
    });
  }

  /// Where a hero who died at [sceneId] is buried: the stretch of the
  /// realm that scene belongs to.
  static String graveFor(String? sceneId) {
    final id = sceneId ?? '';
    const places = [
      ('event1', 'beside the Salt Road, under a mile-stone'),
      ('salt_road', 'beside the Salt Road, under a mile-stone'),
      ('event2', 'among the war graves of the Northern Reach'),
      ('war', 'among the war graves of the Northern Reach'),
      ('event3', 'in the Sun Temple ground, by the oil-press wall'),
      ('event4', 'in the lime pits of the Hollow Reaches'),
      ('event5', 'in the paupers\' yard below the palace hill'),
      ('event6', 'on the shingle above Cairnwake'),
      ('event7', 'at the bridge where the Legion was met'),
      ('event8', 'at Lowfold, under the tithe barn\'s white band'),
      ('dragon', 'in a cairn on Skell Ridge'),
      ('civilian', 'in the churchyard at Aldenmoor'),
      ('royal', 'in the crypt of House Aldric'),
    ];
    for (final (prefix, place) in places) {
      if (id.startsWith(prefix)) return place;
    }
    return 'in the churchyard of the outskirt village';
  }

  /// Fills the last fallen hero into scene text: {last_hero} (name),
  /// {last_hero_title}, {last_grave} ("beside the Salt Road..."),
  /// {last_fate} (how they died), {last_year} (year of death). Scenes
  /// using these should sit behind `legacy.heroes >= 1`; with no hero
  /// fallen yet they read as a stranger.
  /// {lesson} is the lesson the hero last passed on, or last learned.
  /// Also {hero_of:<flag>} and {year_of:<flag>}: who settled that
  /// legacy fact (an event's outcome), and the year they did.
  static String fill(String text, WorldHistory world) {
    if (!text.contains('{')) return text;
    text = text.replaceAllMapped(
      RegExp(r'\{(hero|year)_of:(\w+)\}'),
      (m) {
        final by = world.legacyBy[m[2]];
        return m[1] == 'hero'
            ? (by?['hero'] as String?) ?? 'someone before you'
            : '${by?['year'] ?? world.mostRecentHero?.yearOfDeath ?? world.currentYear}';
      },
    );
    final last = world.mostRecentHero;
    String fate(String cause) =>
        cause.isEmpty ? cause : cause[0].toLowerCase() + cause.substring(1);
    final lesson = Lessons.byId(
        world.worldFlags['taught_lesson'] ?? world.worldFlags['last_lesson']);
    return text
        .replaceAll('{lesson}', lesson?.line ?? 'Keep going.')
        .replaceAll('{last_hero}', last?.name ?? 'a stranger')
        .replaceAll('{last_hero_title}', last?.title ?? 'nobody in particular')
        .replaceAll('{last_grave}', last?.graveLocation ?? 'somewhere')
        .replaceAll('{last_fate}', fate(last?.causeOfDeath ?? 'died'))
        .replaceAll('{last_year}', '${last?.yearOfDeath ?? world.currentYear}');
  }

  /// Coarse honor/infamy -> alignment label. Deliberately simple (four
  /// buckets) rather than trying to capture the full nuance the
  /// reputation system allows - DeceasedHero.alignment is a short
  /// display label, not the reputation system itself; the full nuance
  /// still lives in the majorCanonEvents phrase below and in whatever
  /// the Journal/History screens choose to surface later.
  static String _alignmentFromReputation(Map<String, int> reputation) {
    final honor = reputation['honor'] ?? 0;
    final infamy = reputation['infamy'] ?? 0;
    if (honor >= 5 && infamy < 5) return 'Honorable';
    if (infamy >= 5 && honor < 0) return 'Feared';
    if (honor < -3) return 'Ruthless';
    return 'Neutral';
  }

  /// Returns an extra canon-event phrase for genuinely extreme
  /// reputation states, or null for ordinary ones - most characters
  /// should NOT get one of these; it's meant to read as notable.
  static String? _extremeReputationPhrase(Map<String, int> reputation) {
    final honor = reputation['honor'] ?? 0;
    final infamy = reputation['infamy'] ?? 0;
    final crown = reputation['crown'] ?? 0;
    final commonfolk = reputation['commonfolk'] ?? 0;

    if (infamy >= 10 && honor <= -5) return 'Ruled through fear, not law';
    if (honor >= 10 && commonfolk >= 8) {
      return 'Died beloved by the common folk';
    }
    if (commonfolk >= 8 && crown <= -8) {
      return 'Championed the people against the crown';
    }
    if (crown >= 8 && commonfolk <= -8) {
      return "Served the crown at the people's expense";
    }
    if (honor >= 8 && infamy >= 8) {
      return 'Became a legend both loved and feared';
    }
    return null;
  }

  /// Applies a single world-flag change. Call this from wherever a
  /// SceneChoice.effects map is processed, e.g.
  /// effects: { "world_flags.sun_temple_destroyed": true }
  static void applyFlagEffect(
    WorldHistory world,
    String key,
    dynamic value,
  ) {
    world.worldFlags[key] = value;
  }

  static String _titleFromOrigin(List<String> originTags) {
    if (originTags.isEmpty) return 'The Adventurer';
    final archetypeId = originTags.first;
    for (final archetype in Archetypes.all) {
      if (archetype.id == archetypeId) return archetype.displayName;
    }
    return 'The Adventurer';
  }

  // NOTE: the old generic startNewRun({name}) factory was removed here -
  // character creation now always goes through
  // CharacterState.fromCreationData(...) so that archetype/background/
  // perks (stats/gear/gold/origin tags) can never accidentally be
  // skipped. See CharacterCreationScreen + GameController.beginRun().
}
