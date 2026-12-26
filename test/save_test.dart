import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/echoes.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/choice_effects.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/engine/save_manager.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

/// What survives the app being closed, whenever that happens.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    await Hive.close();
    for (final box in ['run_box', 'world_box', 'settings_box']) {
      await Hive.openBox<String>(box, bytes: Uint8List(0));
    }
    for (final f in SceneRepository.sceneFiles) {
      await rootBundle.loadString(f);
    }
  });

  Future<GameController> open() async {
    final c = GameController(sceneRepository: SceneRepository());
    await c.init();
    return c;
  }

  test('what a choice changes in the world is there after a restart', () async {
    await SaveManager.saveRun(CharacterState(
        name: 'Test Hero', currentSceneId: 'event1_toll_trouble'));
    final c = await open();
    c.resumeGame();
    var changed = 0;
    for (var i = 0; i < 40 && changed < 6 && !c.isDead; i++) {
      final before = Map.of(c.world.worldFlags);
      final open = c.availableChoices.where((x) => x.battle == null).toList();
      if (open.isEmpty) break;
      c.character!.healthCurrent = c.character!.healthMax;
      // Those that change the world, when there are any.
      open.sort((a, b) =>
          (b.effects.keys.any((k) => k.startsWith('world_')) ? 1 : 0).compareTo(
              a.effects.keys.any((k) => k.startsWith('world_')) ? 1 : 0));
      await c.selectChoice(open.first);
      if (before.toString() != c.world.worldFlags.toString()) changed++;
      expect(SaveManager.loadWorld().worldFlags, c.world.worldFlags,
          reason: 'after ${open.first.label}');
    }
    expect(changed, greaterThan(2), reason: 'nothing was tested');
  });

  test('a damaged save falls back to the one before it', () async {
    await SaveManager.saveRun(CharacterState(name: 'First'));
    await SaveManager.saveRun(CharacterState(name: 'Second'));
    await Hive.box<String>('run_box').put('current_run', '{"name": "Sec');
    expect(SaveManager.loadRun()?.name, 'First');

    await SaveManager.saveWorld(WorldHistory()..worldFlags['a'] = true);
    await SaveManager.saveWorld(WorldHistory()..worldFlags['b'] = true);
    await Hive.box<String>('world_box').put('world_history', '[]');
    expect(SaveManager.loadWorld().worldFlags, {'a': true});
  });

  test('with nothing readable left the game still opens', () async {
    for (final (box, key) in [
      ('run_box', 'current_run'),
      ('world_box', 'world_history'),
      ('settings_box', 'app_settings'),
    ]) {
      await Hive.box<String>(box).put(key, 'not a save');
    }
    final c = await open();
    expect(c.isLoaded, isTrue);
    expect(c.character, isNull);
    expect(SaveManager.loadSettings().textScale, 1);
  });

  test('somebody at the crossroads remembers, once', () async {
    // The road's own flags, as a real arrival leaves them.
    Future<GameController> arrive(CharacterState hero) async {
      await SaveManager.saveRun(hero);
      final c = await open();
      c.resumeGame();
      return c;
    }

    final hero =
        CharacterState(name: 'Test Hero', currentSceneId: 'event6_settled');
    applyChoiceEffects(hero, WorldHistory(), {
      'world_flags.elf_warning_song': true,
      'world_flags.prologue_cutpurse': 'shared',
    });
    expect(hero.owed, ['elf_warning_song', 'prologue_cutpurse=shared']);
    hero.owed.insert(0, 'an_echo_since_taken_out');

    var c = await arrive(hero);
    final silver = c.character!.gold;
    await c.selectChoice(c.availableChoices
        .firstWhere((x) => x.outcomeSuccessNode == 'road_crossroads'));
    expect(c.currentScene!.sceneId, 'road_crossroads');
    expect(c.sceneLog.last.narrative, contains('added a duck'));
    expect(c.character!.owed, ['prologue_cutpurse=shared']);

    await c.selectChoice(
        c.availableChoices.firstWhere((x) => x.id == 'road_rest'));
    expect(c.sceneLog.last.narrative, contains('half of the pins'));
    expect(c.character!.gold, silver + 4);
    expect(c.character!.owed, isEmpty);
    expect(CharacterState.fromJson(c.character!.toJson()).owed, isEmpty);
  });

  test('one more echo waits for a hero back from a side visit', () async {
    final hero = CharacterState(
        name: 'Test Hero', currentSceneId: 'road_crossroads', gold: 50);
    hero.owed.addAll(['elf_warning_song', 'denn_tie', 'toll_receipt']);
    await SaveManager.saveRun(hero);
    final c = await open();
    c.resumeGame();
    Future<void> visitPedlar() async {
      await c.selectChoice(
          c.availableChoices.firstWhere((x) => x.id == 'road_pedlar'));
      for (var i = 0; i < 9; i++) {
        if (c.currentScene!.sceneId == 'road_crossroads') return;
        await c.selectChoice(c.availableChoices.last);
      }
    }

    final owed = c.character!.owed.length;
    await visitPedlar();
    expect(c.currentScene!.sceneId, 'road_crossroads');
    expect(c.character!.owed.length, owed - 1);
    await visitPedlar();
    expect(c.character!.owed.length, owed - 1, reason: 'one a stop');
  });

  test('every echo answers a choice that is in the story', () async {
    final repo = SceneRepository();
    await repo.loadAll();
    final paid = <String>{};
    for (final f in SceneRepository.sceneFiles) {
      for (final s in jsonDecode(await rootBundle.loadString(f)) as List) {
        for (final c in s['choices'] as List) {
          paid.addAll(
              Echo.of(((c['effects'] as Map?) ?? {}).cast<String, dynamic>())
                  .map((e) => e.id));
        }
      }
    }
    expect(Echo.all.map((e) => e.id).toSet().difference(paid), isEmpty);
    expect(Echo.all.map((e) => e.id).toSet().length, Echo.all.length);
  });

  test('a cleared run does not come back', () async {
    await SaveManager.saveRun(CharacterState(name: 'First'));
    await SaveManager.saveRun(CharacterState(name: 'Second'));
    await SaveManager.clearRun();
    expect(SaveManager.loadRun(), isNull);
  });

  test('a save in a scene that is gone opens on the road', () async {
    await SaveManager.saveRun(
        CharacterState(name: 'Test Hero', currentSceneId: 'no_such_scene'));
    final c = await open();
    c.resumeGame();
    expect(c.currentScene, isNotNull);
    expect(c.availableChoices, isNotEmpty);
  });
}
