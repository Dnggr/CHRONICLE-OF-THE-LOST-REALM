import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/scene_repository.dart';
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
