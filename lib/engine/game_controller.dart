import 'dart:math';

import 'package:flutter/foundation.dart';

import '../data/archetypes.dart';
import '../data/backgrounds.dart';
import '../data/echoes.dart';
import '../data/equipment_kits.dart';
import '../data/scene_repository.dart';
import '../data/traits.dart';
import '../models/character_state.dart';
import '../models/scene_log_entry.dart';
import '../models/scene_node.dart';
import '../models/world_history.dart';
import '../data/edges.dart';
import '../data/enemies.dart';
import '../data/items.dart';
import '../data/lessons.dart';
import 'audio.dart';
import 'battle.dart';
import 'condition_evaluator.dart';
import 'dice_roller.dart';
import 'choice_effects.dart';
import 'legacy_engine.dart';
import 'npc_mind.dart';
import '../data/npcs.dart';
import 'save_manager.dart';

/// The top-level screen the app is showing. Added alongside
/// MainMenuScreen/SettingsScreen/HistoryScreen (see DEVLOG.md Session 3).
enum AppScreen { mainMenu, characterCreation, playing }

/// The single source of truth the UI listens to. Owns the active
/// CharacterState, the permanent WorldHistory, the scene graph, AND (as
/// of Session 4) the scrolling reading log - see SceneLogEntry's doc
/// comment in models/scene_log_entry.dart for why the log exists and
/// what it deliberately does NOT persist across app restarts.
class GameController extends ChangeNotifier {
  final SceneRepository sceneRepository;
  final DiceRoller diceRoller;

  CharacterState? character;
  late WorldHistory world;
  SceneNode? currentScene;

  /// The scrolling transcript for the CURRENT play session. The last
  /// entry (chosenLabel == null) is always the one whose sceneId matches
  /// [currentScene] and whose choices are shown as live buttons - see
  /// `availableChoices` below. Every earlier entry is a frozen,
  /// already-answered part of the scroll.
  List<SceneLogEntry> sceneLog = [];

  AppScreen screen = AppScreen.mainMenu;

  /// True once init() has finished loading scenes + save data.
  bool isLoaded = false;

  /// Set right after a stat check so the UI can show "Roll: 14 + 2 = 16
  /// vs DC 12 - Success!" attached to the newest log entry.
  StatCheckResult? lastCheckResult;

  bool isDead = false;
  String? deathCause;

  /// True from the first tap until the choice has been saved and the next
  /// scene is ready. It prevents two fast taps from applying the same
  /// effects twice or navigating two branches at once.
  ///
  /// PROBLEM (UI pass, this session): SceneScreen now also uses this
  /// flag to decide when to show a brief "you picked this one" confirm
  /// state on the tapped button before the block collapses into the
  /// recap line - see ChoiceButton and SceneScreen for the UI half of
  /// this. That only works if [SceneLogEntry.chosenLabel] is already
  /// set the FIRST time the UI rebuilds after a tap, and if that
  /// confirm state stays on screen long enough to actually read as a
  /// beat rather than a flicker. Both of those are handled in
  /// [selectChoice] below.
  bool isSelectingChoice = false;

  /// Non-null while a fight is on screen; [_battleChoice] is the choice
  /// that started it and says where winning or fleeing leads.
  Battle? battle;

  /// How hard fights are, kept by the settings and read as each begins.
  Trial trial = Trial.fair;
  SceneChoice? _battleChoice;

  GameController({
    required this.sceneRepository,
    DiceRoller? diceRoller,
  }) : diceRoller = diceRoller ?? DiceRoller();

  /// True if there's a run to resume - drives whether MainMenuScreen
  /// shows a "Continue" button at all.
  bool get hasActiveRun => character != null;

  Future<void> init() async {
    await sceneRepository.loadAll();
    world = SaveManager.loadWorld();
    final savedRun = SaveManager.loadRun();
    if (savedRun != null) {
      character = savedRun;
      _loadCurrentScene();
      // NOTE: sceneLog is intentionally left empty here, not populated -
      // it gets its first (and only, until a choice is made) entry
      // lazily in resumeGame(), the moment the player actually enters
      // SceneScreen. Populating it here would mean rebuilding it again
      // in resumeGame() anyway once `screen` flips to playing.
    }
    // Even with a saved run present, we deliberately start at
    // AppScreen.mainMenu rather than jumping straight into SceneScreen -
    // the player should always land on the main menu first.
    isLoaded = true;
    notifyListeners();
  }

  void _loadCurrentScene() {
    final activeCharacter = character;
    if (activeCharacter == null) return;
    // A save from an older version can stand in a scene since taken out.
    if (!sceneRepository.hasScene(activeCharacter.currentSceneId)) {
      activeCharacter.currentSceneId = 'road_crossroads';
    }
    currentScene = sceneRepository.getScene(activeCharacter.currentSceneId);
    // A scene may hand the hero on before it is shown: a great event an
    // earlier hero settled opens on its aftermath instead. Bounded, so a
    // badly authored loop cannot hang the game.
    for (var hops = 0; hops < 4; hops++) {
      final scene = currentScene;
      if (scene == null || scene.redirects.isEmpty) return;
      final to = scene.redirects.entries
          .where((r) => _evaluator.evaluate(r.key))
          .map((r) => r.value)
          .firstOrNull;
      if (to == null) return;
      activeCharacter.currentSceneId = to;
      currentScene = sceneRepository.getScene(to);
    }
  }

  ConditionEvaluator get _evaluator {
    final activeCharacter = character;
    if (activeCharacter == null) {
      throw StateError(
        'ConditionEvaluator requested with no active character - a '
        'screen tried to read scene content while screen != playing.',
      );
    }
    return ConditionEvaluator(character: activeCharacter, world: world);
  }

  /// Resolves narrativeVariants against the CURRENT character/world
  /// state and returns the text to show. Only called at the moment a
  /// scene is entered (see _appendCurrentSceneToLog) - the result is
  /// then baked into a SceneLogEntry and never re-evaluated, so a scene
  /// you already read doesn't silently reword itself if a later choice
  /// changes a flag it depended on.
  String get _resolvedCurrentNarrative {
    final scene = currentScene;
    if (scene == null) return '';
    var told = scene.narrative;
    for (final entry in scene.narrativeVariants.entries) {
      if (_evaluator.evaluate(entry.key)) {
        told = entry.value;
        break;
      }
    }
    for (final m in scene.remembers) {
      if (_evaluator.evaluate(m.when)) told = m.into(told);
    }
    return LegacyEngine.fill(told, world);
  }

  /// Choices filtered down to only the ones whose condition currently
  /// evaluates true (this is where origin-gated choices, like a Royal
  /// Heir being recognized by guards, get hidden from everyone else).
  /// Always describes [currentScene] - i.e. the LATEST sceneLog entry.
  ///
  /// NOTE: the UI no longer reads this directly to render buttons (see
  /// SceneLogEntry.choices for why) - it's kept as the engine-side
  /// source of truth for validating a tap in [selectChoice] below, and
  /// as what gets snapshotted into each new log entry the moment it's
  /// created.
  List<SceneChoice> get availableChoices {
    final scene = currentScene;
    if (scene == null) return const [];
    return scene.choices
        .where((c) => _evaluator.evaluate(c.conditionExpression))
        .toList();
  }

  /// The pages that the open choices lead to.
  List<SceneNode> get comingUp => [
        for (final id in {
          for (final c in availableChoices) ...[
            c.outcomeSuccessNode,
            if (c.outcomeFailNode != null) c.outcomeFailNode!,
          ],
        })
          if (sceneRepository.hasScene(id)) sceneRepository.getScene(id),
      ];

  /// Choices kept back only by the hero's purse, with their price. One
  /// that another open choice already offers in the same words is left out.
  List<(SceneChoice, int)> get _outOfReach {
    final scene = currentScene;
    if (scene == null) return const [];
    final open = availableChoices.map((c) => _bareLabel(c.label)).toSet();
    final price = RegExp(r'^gold\s*>=\s*(\d+)$');
    final out = <(SceneChoice, int)>[];
    for (final c in scene.choices) {
      final parts = (c.conditionExpression ?? '').split('&&');
      final need = parts
          .map((p) => price.firstMatch(p.trim())?.group(1))
          .whereType<String>()
          .firstOrNull;
      if (need == null || character!.gold >= int.parse(need)) continue;
      final rest = parts.where((p) => !price.hasMatch(p.trim()));
      if (rest.every(_evaluator.evaluate) && open.add(_bareLabel(c.label))) {
        out.add((c, int.parse(need)));
      }
    }
    return out;
  }

  /// Somebody at the crossroads who remembers something this hero did: one
  /// on arriving there, and one more after a night's sleep.
  String? _echo(SceneNode scene) {
    final hero = character;
    if (hero == null || scene.sceneId != 'road_crossroads') return null;
    final last = sceneLog.isEmpty ? null : sceneLog.last;
    final slept = last != null &&
        last.choices
            .any((c) => c.id == 'road_rest' && c.label == last.chosenLabel);
    if (last?.sceneId == scene.sceneId && !slept) return null;
    // One finds the hero on arriving, one after a night's sleep, and one
    // on coming back from a side visit: the first of them only. With
    // arrivals alone, half of what was owed was never told.
    final back = world.worldFlags['road_stopped'] == true && !slept;
    if (back && world.worldFlags['road_told'] == true) return null;
    if (!slept) world.worldFlags['road_told'] = back;
    for (final id in [...hero.owed]) {
      final echo = Echo.byId(id);
      final when = echo?.when;
      if (when != null && !_evaluator.evaluate(when)) continue;
      hero.owed.remove(id);
      if (echo == null) continue;
      applyChoiceEffects(hero, world, echo.gives);
      return LegacyEngine.fill(echo.text, world);
    }
    return null;
  }

  /// Appends [currentScene] to the scroll as a fresh, not-yet-answered
  /// entry. Must be called AFTER `character` and `currentScene` are both
  /// set to their new values (relies on `_resolvedCurrentNarrative` and
  /// `availableChoices`).
  void _appendCurrentSceneToLog({bool arriving = true}) {
    final scene = currentScene;
    if (scene == null) return;
    // A new arc opens a chapter in the Journal.
    final hero = character;
    final title = scene.arcTitle;
    if (hero != null &&
        title != null &&
        (hero.chapters.isEmpty || hero.chapters.last.$2 != title)) {
      hero.chapters.add((hero.runHistory.length, title));
    }
    final echo = arriving ? _echo(scene) : null;
    final narrative = echo == null
        ? _resolvedCurrentNarrative
        : '$_resolvedCurrentNarrative\n\n$echo';
    sceneLog.add(SceneLogEntry(
      sceneId: scene.sceneId,
      narrative: narrative,
      // Only a scene just walked into: a resumed game re-shows the
      // current scene and nobody should remark on the hero twice.
      viewpoint: scene.viewpoint,
      outOfReach: _outOfReach,
      resumed: !arriving,
      // Nobody remarks on the hero in a scene the hero is not in.
      observation: arriving && scene.viewpoint == null
          ? NpcMind.observe(character!, world, scene, narrative)
          : null,
      illustrationId: scene.illustrationId,
      // Frozen the instant this entry is created - see the PROBLEM/
      // SOLUTION note on SceneLogEntry.choices for why this can't just
      // be read live off `availableChoices` later.
      choices: availableChoices,
    ));
  }

  // ---- Top-level navigation ----
  //
  // These are the ONLY methods that should change `screen`. Keeping
  // every transition here means every entry/exit point for gameplay is
  // in one place.

  void goToMainMenu() {
    screen = AppScreen.mainMenu;
    notifyListeners();
  }

  void goToCharacterCreation() {
    screen = AppScreen.characterCreation;
    notifyListeners();
  }

  /// Called from MainMenuScreen's "Continue" button, or from
  /// SceneScreen's Home->back round trip.
  ///
  /// PROBLEM: after switching to the scrolling log (Session 4), simply
  /// flipping `screen` back to playing wasn't enough - if sceneLog was
  /// still empty (fresh app launch, saved run just loaded in init()),
  /// SceneScreen would have nothing to render. SOLUTION: lazily seed the
  /// log with the current scene ONLY if it's empty - this also means
  /// going Home mid-run and hitting Continue again keeps your scroll
  /// history intact (sceneLog is untouched, just not empty).
  void resumeGame() {
    if (character == null) return;
    if (sceneLog.isEmpty) {
      _appendCurrentSceneToLog(arriving: false);
    }
    screen = AppScreen.playing;
    notifyListeners();
  }

  /// Starts a brand-new run for a freshly created character. Used both
  /// for the very first character in a fresh install AND after a death,
  /// once the player has gone through every step of CharacterCreationScreen
  /// (name, gender, portrait, archetype, background, trait, stat
  /// distribution, starting equipment).
  Future<void> beginRun({
    required String name,
    required String gender,
    required String portraitId,
    required Archetype archetype,
    required Background background,
    required Trait trait,
    required EquipmentKit equipmentKit,
    required Map<String, int> baseAttributes,
  }) async {
    isDead = false;
    deathCause = null;
    lastCheckResult = null;
    character = CharacterState.fromCreationData(
      name: name,
      gender: gender,
      portraitId: portraitId,
      archetype: archetype,
      background: background,
      trait: trait,
      equipmentKit: equipmentKit,
      baseAttributes: baseAttributes,
    );
    // Scene flags describe one hero's road (who hanged, who is loved,
    // which stops were made). Left in place they made a second hero
    // begin in the first one's finished world. What the dead leave
    // behind lives in world.deceasedHeroes, not here.
    world.worldFlags.clear();
    _inherit(character!);
    await SaveManager.saveWorld(world);
    _loadCurrentScene();
    sceneLog = []; // fresh scroll for a fresh life
    _appendCurrentSceneToLog();
    await _collect(character!);
    await SaveManager.saveRun(character!);
    screen = AppScreen.playing;
    notifyListeners();
  }

  /// The last fallen hero's grave, offered once at the start of a new
  /// life: the relics nobody has taken up yet. Null when there is none,
  /// or once the hero has chosen.
  DeceasedHero? grave;

  /// What the hero who just died left the realm, set at death.
  List<String> deathLegacy = const [];
  List<String> graveRelics = const [];

  /// What a new hero is born into: the people who loved or hated the
  /// last hero lean the same way, a little, and the grave is offered.
  void _inherit(CharacterState hero) {
    world.regard.forEach((id, memory) {
      final trust = (memory['trust'] as int?) ?? 0;
      hero.npcTrust[id] = (hero.npcTrust[id] ?? 0) + trust.sign;
    });
    final last = world.mostRecentHero;
    final left = last == null ? const <String>[] : world.relicsAt(last);
    // The four most precious, so a long life does not offer a pantry.
    int value(String item) =>
        Items.byName(item).rarity.index * 10 + Items.byName(item).worth;
    final ranked = [...left]..sort((a, b) => value(b).compareTo(value(a)));
    // The words on the stone are read by whoever stands there.
    final words = last?.stone;
    if (words != null) hero.learn(words);
    grave = ranked.isEmpty && Lessons.byId(words) == null ? null : last;
    graveRelics = ranked.take(4).toList();
  }

  /// Takes up one relic from [grave]. It goes in the pack (and is worn,
  /// if better), and no later hero can take it again.
  Future<void> claimRelic(String item) async {
    final hero = character;
    final dead = grave;
    if (hero == null || dead == null || !graveRelics.contains(item)) return;
    hero.take(item);
    world.relicsTaken['${dead.heroId}|$item'] = hero.name;
    hero.runHistory.add("Took up ${dead.name}'s $item from the grave");
    grave = null;
    graveRelics = const [];
    Audio.play(Sfx.item);
    await Future.wait([
      SaveManager.saveWorld(world),
      SaveManager.saveRun(hero),
      _collect(hero),
    ]);
    notifyListeners();
  }

  /// Leaves the grave as it is, for whoever comes after.
  Future<void> leaveGrave() async {
    final hero = character;
    final dead = grave;
    if (hero == null || dead == null) return;
    hero.runHistory.add("Left ${dead.name}'s grave as it was");
    grave = null;
    graveRelics = const [];
    await SaveManager.saveRun(hero);
    notifyListeners();
  }

  /// Minimum time the "you picked this one" confirm state (see
  /// ChoiceButton.isChosen/isDimmed) stays on screen before the block
  /// collapses into the recap line - regardless of how fast the actual
  /// save/scene-load work below finishes. Without this, a fast device
  /// (or an already-warm Hive box) could resolve the whole thing in a
  /// handful of milliseconds, which reads as a flicker instead of a
  /// deliberate beat. Race it against the real work (see `Future.wait`
  /// below) so a SLOW device never waits any longer than it already
  /// would have.
  static const _minConfirmFeedback = Duration(milliseconds: 260);

  Future<void> selectChoice(SceneChoice choice) async {
    final activeCharacter = character;
    if (activeCharacter == null || isSelectingChoice) return;
    // SceneScreen only passes visible choices, but this is the engine
    // boundary: callers must not be able to invoke a hidden/stale choice
    // directly after state has changed.
    if (!availableChoices.contains(choice)) return;

    // PROBLEM (UI pass, this session): this used to be set AFTER the
    // first notifyListeners() below, so the very first frame SceneScreen
    // drew after a tap had no idea which of possibly several buttons
    // had just been pressed - every button simply went disabled at
    // once. SOLUTION: write chosenLabel to the log entry FIRST, so the
    // first rebuild already knows the answer and can highlight that
    // exact button instead of graying out the whole list uniformly.
    if (sceneLog.isNotEmpty) {
      sceneLog.last.chosenLabel = choice.label;
    }

    // PROBLEM: ChoiceButton remained tappable while async save/scene work
    // was underway. A rapid double tap could apply gold/reputation effects
    // twice or race two scene transitions. SOLUTION: one controller-owned
    // interaction lock protects every choice, independent of UI timing.
    isSelectingChoice = true;
    // Walking on from the first scene walks past the grave.
    grave = null;
    graveRelics = const [];
    notifyListeners();
    Audio.play(Sfx.choice);
    final arcBefore = currentScene?.arcId;
    final heartsBefore = world.worldFlags['hearts'];

    final minFeedback = Future<void>.delayed(_minConfirmFeedback);

    try {
      lastCheckResult = null;

      // Apply immediate effects (world flags, run history entries) first.
      // PROBLEM: SceneChoice.effects previously only understood
      // "world_flags.<key>" and "run_history" - the Story & Systems
      // Bible's Honor System needed a way for a single choice to also
      // move a reputation track or a specific NPC's trust. SOLUTION:
      // three more key prefixes, all still going through this one
      // effects-application block so there's still exactly one place
      // choice consequences get applied, not several.
      final before = _Snapshot(activeCharacter);
      // A stat check's journal line is written once the dice have spoken:
      // the journal used to say "Helped Corwin cross the ford" after the
      // river had taken you both.
      final deferHistory =
          choice.hasStatCheck && choice.effects.containsKey('run_history');
      applyChoiceEffects(
        activeCharacter,
        world,
        deferHistory
            ? (Map.of(choice.effects)
              ..remove('run_history')
              ..remove('run_history_fail'))
            : choice.effects,
      );
      if (sceneLog.isNotEmpty) {
        sceneLog.last.lesson =
            activeCharacter.lessons.skip(before.lessons).firstOrNull;
        sceneLog.last.consequences = before.changesTo(activeCharacter,
            heard: '${sceneLog.last.narrative}\n${choice.aftermath ?? ''}');
      }

      if (choice.isFatal) {
        await minFeedback;
        await _handleDeath(choice.fatalCause ?? 'Unknown cause');
        return;
      }

      if (choice.battle != null) {
        await minFeedback;
        _battleChoice = choice;
        battle = Battle(
          hero: activeCharacter,
          enemy: Enemies.all[choice.battle]!,
          trial: trial,
          edges: [
            for (final edge in Edges.all[choice.battle] ?? const <Edge>[])
              if (_evaluator.evaluate(edge.condition)) edge,
          ],
        );
        return;
      }

      String nextSceneId;
      if (choice.hasStatCheck) {
        final modifier = attributeModifier(
            activeCharacter.attributes[choice.requiredAttribute!] ?? 10);
        final result = diceRoller.check(
          modifier: modifier,
          difficultyClass: choice.difficultyClass!,
        );
        lastCheckResult = result;
        Audio.play(Sfx.dice);
        Audio.later(const Duration(milliseconds: 520),
            result.success ? Sfx.success : Sfx.fail);
        nextSceneId = result.success
            ? choice.outcomeSuccessNode
            : (choice.outcomeFailNode ?? choice.outcomeSuccessNode);
        if (deferHistory) {
          activeCharacter.runHistory.add(result.success
              ? choice.effects['run_history'] as String
              : (choice.effects['run_history_fail'] as String?) ??
                  'Tried, and failed: ${_bareLabel(choice.label)}');
        }
      } else {
        nextSceneId = choice.outcomeSuccessNode;
      }

      // No authored aftermath means no line at all. The old generic
      // filler ("The choice settles into the room...") appeared under
      // most choices and read as the story skipping; silence is honest.
      if (sceneLog.isNotEmpty) {
        sceneLog.last.check = lastCheckResult;
        final aftermath = lastCheckResult?.success == false
            ? (choice.aftermathFailure ?? choice.aftermath)
            : choice.aftermath;
        sceneLog.last.chosenAftermath =
            aftermath == null ? null : LegacyEngine.fill(aftermath, world);
      }

      activeCharacter.currentSceneId = nextSceneId;
      _loadCurrentScene();

      // Real work + the minimum confirm-feedback beat run concurrently -
      // whichever takes longer decides when we move on. A slow device
      // never waits extra; a fast one still shows the confirm state
      // long enough to register.
      await Future.wait([
        _save(activeCharacter),
        minFeedback,
      ]);

      if (activeCharacter.isDead) {
        await _handleDeath(
          activeCharacter.age >= activeCharacter.maxAge
              ? 'Old age'
              : (choice.fatalCause ?? 'Wounds sustained'),
        );
        return;
      }

      // Only append the next block to the scroll once we know the
      // character survived the transition - a fatal outcome hands off to
      // DeathScreen instead (see _handleDeath), which replaces the whole
      // screen rather than appending to it. This is also the moment the
      // just-answered entry stops being "latest", which is what tells
      // SceneScreen to collapse its confirm state into the recap line -
      // see `_LogEntryView`'s `showingRecap` in scene_screen.dart.
      _appendCurrentSceneToLog();
      _soundOutcome(before, activeCharacter, heartsBefore, arcBefore);
      notifyListeners();
    } finally {
      isSelectingChoice = false;
      notifyListeners();
    }
  }

  /// One sound for what a choice changed, the most important first: a
  /// new arc, a heart won, an item, then gold, then reputation.
  void _soundOutcome(_Snapshot before, CharacterState hero,
      Object? heartsBefore, String? arcBefore) {
    const beat = Duration(milliseconds: 420);
    final hearts = world.worldFlags['hearts'];
    final rep = hero.reputation.entries
        .fold<int>(0, (a, e) => a + e.value * (e.key == 'infamy' ? -1 : 1));
    final repBefore = before.reputation.entries
        .fold<int>(0, (a, e) => a + e.value * (e.key == 'infamy' ? -1 : 1));
    final arc = currentScene?.arcId;
    if (hero.lessons.length > before.lessons) {
      Audio.later(beat, Sfx.heart);
    } else if (currentScene?.nodeType == StoryNodeType.worldEvent &&
        arc != arcBefore) {
      Audio.later(beat, Sfx.arc);
    } else if (hearts is num &&
        hearts > (heartsBefore is num ? heartsBefore : 0)) {
      Audio.later(beat, Sfx.heart);
    } else if (hero.inventory.length > before.inventory.length) {
      Audio.later(beat, Sfx.item);
    } else if (hero.gold > before.gold) {
      Audio.later(beat, Sfx.coin);
    } else if (hero.gold < before.gold) {
      Audio.later(beat, Sfx.coinLoss);
    } else if (rep > repBefore) {
      Audio.later(beat, Sfx.repUp, volume: 0.7);
    } else if (rep < repBefore) {
      Audio.later(beat, Sfx.repDown, volume: 0.7);
    }
  }

  void battleAct(void Function(Battle) action) {
    final fight = battle;
    if (fight == null || fight.over) return;
    action(fight);
    if (fight.won && spoils == null) {
      spoils = Spoils.of(fight, character!, _luck);
    }
    notifyListeners();
  }

  final _luck = Random();

  /// What the fight just won leaves on the ground, from the moment it is
  /// won until [finishBattle] picks it up.
  Spoils? spoils;

  /// Wears [item] in its slot. Tapping what is already worn takes it off.
  Future<void> equip(String item) async {
    final hero = character;
    if (hero == null) return;
    final slot = Items.byName(item).slot.name;
    if (hero.equipped[slot] == item) {
      hero.equipped.remove(slot);
    } else {
      hero.equipped[slot] = item;
    }
    await SaveManager.saveRun(hero);
    notifyListeners();
  }

  /// What a supply does outside a fight, or null when it only does
  /// something inside one.
  bool canUse(String item) {
    final hero = character;
    return hero != null &&
        hero.healthCurrent < hero.healthMax &&
        (item == Items.salve || item == Items.root) &&
        hero.carries(item) > 0;
  }

  /// Uses up a supply outside a fight.
  Future<void> useSupply(String item) async {
    final hero = character;
    if (hero == null || !canUse(item)) return;
    if (item == Items.salve) {
      hero.useSalve();
    } else {
      hero.inventory.remove(item);
      hero.mend(8);
    }
    Audio.play(Sfx.heal);
    await SaveManager.saveRun(hero);
    notifyListeners();
  }

  /// Where somebody with a cart, scales and a small anvil is standing.
  static const _traders = {'road_pedlar'};
  bool get canTrade => _traders.contains(currentScene?.sceneId);

  Future<void> buy(String item) async {
    final hero = character, price = Items.prices[item];
    if (hero == null || price == null || hero.gold < price) return;
    hero.gold -= price;
    hero.take(item);
    Audio.play(Sfx.coinLoss);
    await _save(hero);
    notifyListeners();
  }

  /// Gear that is not being worn, one of each, and worth something to a
  /// stranger.
  List<Item> get spares {
    final hero = character;
    if (hero == null) return const [];
    return [
      for (final name in hero.inventory.toSet())
        if (Items.byName(name) case final item
            when item.isGear &&
                Items.resale(item) > 0 &&
                (hero.equipped[item.slot.name] != name ||
                    hero.carries(name) > 1))
          item,
    ];
  }

  /// A smith's work in a thing goes with it, and is paid for by half.
  int resaleOf(Item item) {
    final level = character?.worked[item.name] ?? 0;
    var spent = 0;
    for (var i = 0; i < level; i++) {
      spent += Items.workCost(i);
    }
    return Items.resale(item) + spent ~/ 2;
  }

  Future<void> sell(Item item) async {
    final hero = character;
    if (hero == null || !spares.contains(item)) return;
    // With two of a kind it is the plain one that goes.
    final last = hero.carries(item.name) == 1;
    hero.gold += last ? resaleOf(item) : Items.resale(item);
    hero.inventory.remove(item.name);
    if (last) hero.worked.remove(item.name);
    Audio.play(Sfx.coin);
    await _save(hero);
    notifyListeners();
  }

  /// Another round of a smith's work in something the hero is wearing.
  Future<void> work(String item) async {
    final hero = character;
    if (hero == null || !hero.equipped.containsValue(item)) return;
    final level = hero.worked[item] ?? 0;
    if (level >= Items.workMax || hero.gold < Items.workCost(level)) return;
    hero.gold -= Items.workCost(level);
    hero.worked[item] = level + 1;
    Audio.play(Sfx.clang);
    await _save(hero);
    notifyListeners();
  }

  /// The hero and the world they are changing, together. The world used to
  /// be saved only when something new was found or somebody died: close the
  /// app in between and who was spared, loved or betrayed was forgotten,
  /// while the hero stood where those choices had brought them.
  Future<void> _save(CharacterState hero) async {
    world.collected.addAll(hero.inventory);
    await SaveManager.saveWorld(world);
    await SaveManager.saveRun(hero);
  }

  /// Remembers what this hero holds in the collection that outlives them.
  Future<void> _collect(CharacterState hero) async {
    if (world.collected.containsAll(hero.inventory)) return;
    world.collected.addAll(hero.inventory);
    await SaveManager.saveWorld(world);
  }

  Future<void> finishBattle() async {
    final fight = battle;
    final choice = _battleChoice;
    final activeCharacter = character;
    if (fight == null || choice == null || activeCharacter == null) return;
    if (!fight.over) return;
    battle = null;
    _battleChoice = null;
    if (fight.lost) {
      await _handleDeath(fight.enemy.deathCause);
      return;
    }
    final won = spoils;
    spoils = null;
    final loot = won?.gear;
    final looted = loot != null;
    final replaced = looted ? activeCharacter.take(loot) : null;
    if (won != null) {
      won.supplies.forEach(activeCharacter.take);
      activeCharacter.gold += won.silver;
      fight.reclaim();
    }
    if (sceneLog.isNotEmpty) {
      final authored = fight.won
          ? choice.aftermath
          : (choice.aftermathFailure ?? choice.aftermath);
      final aftermath =
          authored == null ? null : LegacyEngine.fill(authored, world);
      sceneLog.last.chosenAftermath = [
        if (aftermath != null) aftermath,
        if (won != null && !won.isEmpty)
          [
            if (looted)
              switch (replaced) {
                null => 'You take the $loot. It is in your pack.',
                '' => 'You take the $loot and put it to use.',
                _ => 'You take the $loot. It is better than your $replaced, '
                    'so the $replaced goes in the pack.',
              },
            if (won.rest.isNotEmpty)
              looted
                  ? 'There is ${won.rest} besides.'
                  : 'There is ${won.rest} to be had, and you have it.',
          ].join(' '),
      ].join('\n\n');
      if (sceneLog.last.chosenAftermath!.isEmpty) {
        sceneLog.last.chosenAftermath = null;
      }
    }
    activeCharacter.currentSceneId = fight.won
        ? choice.outcomeSuccessNode
        : (choice.outcomeFailNode ?? choice.outcomeSuccessNode);
    _loadCurrentScene();
    await _save(activeCharacter);
    _appendCurrentSceneToLog();
    notifyListeners();
  }

  /// True on the last page of a story: nothing left to choose.
  bool get atEnding =>
      character != null &&
      currentScene != null &&
      currentScene!.choices.isEmpty;

  /// Closes the book on a hero who lived to an ending, so the Chronicle
  /// and the next hero get everything a dead one would have left them.
  Future<void> closeTheBook() async {
    if (!atEnding || isDead) return;
    await _handleDeath(null);
  }

  /// Ends the run. No [cause] means the hero lived to an ending.
  Future<void> _handleDeath(String? cause) async {
    final activeCharacter = character;
    if (activeCharacter == null) return;
    isDead = true;
    Audio.play(cause == null ? Sfx.arc : Sfx.toll);
    final knownBefore = LegacyEngine.remembered(world).toSet();
    world = cause == null
        ? await LegacyEngine.recordLife(
            character: activeCharacter, world: world)
        : await LegacyEngine.recordDeath(
            character: activeCharacter,
            world: world,
            causeOfDeath: cause,
          );
    deathCause = world.mostRecentHero?.causeOfDeath;
    // What this life changed for every life after it, for the death
    // screen: the realm's new facts and the people who will remember.
    deathLegacy = [
      ...LegacyEngine.remembered(world).where((f) => !knownBefore.contains(f)),
      for (final MapEntry(:key, :value) in world.regard.entries)
        '${(Npcs.byId(key)?.displayName ?? key).split(' ').first} will '
            '${(value['trust'] as int) > 0 ? 'speak well of' : 'not forgive'} '
            '${activeCharacter.name}.',
    ];
    character = null;
    currentScene = null;
    sceneLog = [];
    notifyListeners();
  }

  /// Called from DeathScreen once the player has read the death recap.
  /// Routes to the main menu rather than straight into character
  /// creation, so History/Settings are reachable before starting again.
  void acknowledgeDeath() {
    isDead = false;
    deathCause = null;
    screen = AppScreen.mainMenu;
    notifyListeners();
  }

  /// Settings > Reset World. Wipes BOTH the active run and the permanent
  /// Chronicle - this is the only place in the app allowed to touch
  /// world_box's contents. Always gate the call site behind a
  /// confirmation dialog (see SettingsScreen) - there is no undo.
  Future<void> resetWorld() async {
    await SaveManager.clearRun();
    await SaveManager.clearWorld();
    character = null;
    currentScene = null;
    sceneLog = [];
    world = WorldHistory();
    isDead = false;
    deathCause = null;
    screen = AppScreen.mainMenu;
    notifyListeners();
  }
}

/// What a won fight leaves behind. The first win over a kind of enemy
/// gives their gear; after that there used to be nothing at all.
class Spoils {
  final String? gear;
  final List<String> supplies;
  final int silver;

  /// Of the hero's own, taken by a thief and taken back.
  final int returned;
  const Spoils(this.gear, this.supplies, this.silver, [this.returned = 0]);

  factory Spoils.of(Battle fight, CharacterState hero, Random luck) {
    final enemy = fight.enemy, loot = enemy.loot;
    final fresh = loot != null && !hero.inventory.contains(loot);
    return Spoils(
      fresh ? loot : null,
      [
        if (enemy.drops.isNotEmpty && luck.nextInt(fresh ? 3 : 4) != 0)
          enemy.drops[luck.nextInt(enemy.drops.length)],
      ],
      // Somebody who ran took his purse with him.
      fight.routed || enemy.silver == 0
          ? 0
          : max(1, enemy.silver - 1 + luck.nextInt(3)) +
              (loot != null && !fresh
                  ? Items.resale(Items.byName(loot)) ~/ 2
                  : 0),
      fight.routed ? 0 : fight.stolen,
    );
  }

  bool get isEmpty => gear == null && rest.isEmpty;

  /// Everything but the gear, as people say it.
  String get rest => [
        for (final s in supplies) 'a $s',
        if (silver > 0) '$silver silver',
        if (returned > 0) 'the $returned silver he had off you',
      ].join(' and ');
}

/// The hero's visible numbers at one moment, to tell the player what a
/// choice changed.
class _Snapshot {
  final int health;
  final int gold;
  final Map<String, int> trust;
  final Map<String, int> reputation;
  final List<String> inventory;
  final int lessons;

  _Snapshot(CharacterState hero)
      : health = hero.healthCurrent,
        gold = hero.gold,
        lessons = hero.lessons.length,
        trust = Map.of(hero.npcTrust),
        reputation = Map.of(hero.reputation),
        inventory = List.of(hero.inventory);

  static const _tracks = {
    'honor': 'Honour',
    'infamy': 'Infamy',
    'crown': 'Crown',
    'commonfolk': 'Common folk',
  };

  /// [heard] is the text the player has just read: someone is only
  /// named in a chip once the hero has heard them speak or seen them
  /// named, so "Dessa noticed." waits until she gives her name.
  List<Consequence> changesTo(CharacterState hero, {String heard = ''}) {
    final out = <Consequence>[];
    hero.npcTrust.forEach((id, now) {
      final delta = now - (trust[id] ?? 0);
      if (delta == 0) return;
      final full = Npcs.byId(id)?.displayName ?? id.replaceAll('_', ' ');
      // "Captain Isolde Karr" is "Karr" to the reader; "Old Hendrik" is
      // "Hendrik"; "Mira Talbot" is "Mira".
      final words = full.split(' ');
      final speaker = NpcMind.people.entries
          .where((e) => e.value.id == id)
          .map((e) => e.key)
          .firstOrNull;
      // Otherwise a first name ("Denn Halloway" is "Denn" in the scene),
      // unless the first word is a title.
      const titles = {
        'Captain',
        'Old',
        'Lady',
        'Lord',
        'Ser',
        'Sir',
        'Inquisitor',
        'Cousin',
        'Dowager',
        'Brother',
        'Sister',
        'Mother',
        'Father',
        'Master',
        'King',
        'Queen',
        'Prince',
        'Princess'
      };
      final name = speaker ??
          (words.length > 1 && !titles.contains(words.first)
              ? words.first
              : words.last);
      // Someone the hero has not yet heard named stays unnamed.
      if (!hero.npcMemory.containsKey(name) &&
          !RegExp('\\b${RegExp.escape(name)}\\b').hasMatch(heard)) {
        return;
      }
      out.add(Consequence(
        delta >= 3
            ? '$name will remember that.'
            : delta > 0
                ? '$name noticed.'
                : delta <= -3
                    ? '$name will not forget that.'
                    : '$name did not like that.',
        delta > 0 ? 'good' : 'bad',
      ));
    });
    hero.reputation.forEach((track, now) {
      final delta = now - (reputation[track] ?? 0);
      if (delta == 0) return;
      final good = track == 'infamy' ? delta < 0 : delta > 0;
      out.add(Consequence(
        '${_tracks[track] ?? track} ${delta > 0 ? '+' : ''}$delta',
        good ? 'good' : 'bad',
      ));
    });
    final goldDelta = hero.gold - gold;
    if (goldDelta != 0) {
      out.add(Consequence('${goldDelta > 0 ? '+' : ''}$goldDelta silver',
          goldDelta > 0 ? 'good' : 'plain'));
    }
    final healthDelta = hero.healthCurrent - health;
    if (healthDelta != 0) {
      out.add(Consequence('${healthDelta > 0 ? '+' : ''}$healthDelta health',
          healthDelta > 0 ? 'good' : 'bad'));
    }
    final had = List.of(inventory);
    for (final item in hero.inventory) {
      if (!had.remove(item)) out.add(Consequence('Taken: $item', 'plain'));
    }
    return out;
  }
}

/// A choice label as a journal line: no "(Strength check)" tail, no
/// wrapping quotes.
String _bareLabel(String label) {
  var text = label
      .replaceAll(
          RegExp(r'\s*\([^()]*(check|silver|gold)\)(?="?\s*$)',
              caseSensitive: false),
          '')
      .trim();
  if (text.startsWith('"') && text.endsWith('"') && text.length > 1) {
    text = text.substring(1, text.length - 1);
  }
  if (text.isEmpty) return label;
  return text[0].toLowerCase() + text.substring(1);
}
