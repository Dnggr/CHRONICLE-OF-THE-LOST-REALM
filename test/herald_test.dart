import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/engine/save_manager.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

/// The Herald is met three times on the road (tool/story/herald.py), and
/// the last two chapters remember what was said to it.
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

  Future<GameController> at(String scene, Map<String, dynamic> flags) async {
    await SaveManager.saveWorld(WorldHistory()..worldFlags.addAll(flags));
    await SaveManager.saveRun(CharacterState(
        name: 'Test Hero', currentSceneId: scene, healthCurrent: 90));
    final c = GameController(sceneRepository: SceneRepository());
    await c.init();
    c.resumeGame();
    return c;
  }

  Set<String> open(GameController c) =>
      {for (final x in c.availableChoices) x.id};

  Future<void> take(GameController c, String id) =>
      c.selectChoice(c.availableChoices.firstWhere((x) => x.id == id));

  test('it comes three times, in order, and each time once', () async {
    var c = await at('road_crossroads', {'road_to': 'event4_cough'});
    await take(c, 'road_herald_1');
    await take(c, 'herald_one_2');
    await take(c, 'herald_one_open_1');
    expect(c.currentScene!.sceneId, 'road_crossroads');
    expect(open(c).where((id) => id.startsWith('road_herald')), isEmpty);
    final flags = {...c.world.worldFlags, 'road_to': 'event6_strange_sails'};

    c = await at('road_crossroads', flags);
    await take(c, 'road_herald_2');
    await take(c, 'herald_two_3');
    await take(c, 'herald_two_price_1');
    flags
      ..addAll(c.world.worldFlags)
      ..['road_to'] = 'event7_omens';

    c = await at('road_crossroads', flags);
    await take(c, 'road_herald_3');
    await take(c, 'herald_three_1');
    await take(c, 'herald_three_step_1');
    expect(open(c).where((id) => id.startsWith('road_herald')), isEmpty);

    // And on the bridge it has not forgotten any of that.
    c = await at('event7_parley', c.world.worldFlags);
    expect(c.sceneLog.last.narrative, contains('opened to me once before'));
    expect(c.sceneLog.last.narrative, contains('at the well'));
    await take(c, 'legion_parley_step');
    expect(c.currentScene!.sceneId, 'event7_evacuation');
    c = await at('event7_last_road', c.world.worldFlags);
    expect(c.sceneLog.last.narrative, contains('I asked it once'));
  });

  test('its name can be asked for at the end, but only by who was sorry',
      () async {
    var c = await at('event8_names', {});
    expect(open(c), isNot(contains('demon_name_herald')));
    c = await at('event8_names', {'herald_pitied': true});
    await take(c, 'demon_name_herald');
    expect(c.world.worldFlags['demon_names_spoken'], isTrue);
    expect(open(c), isNot(contains('demon_name_herald')));
  });

  test('a hero who never took the room meets it on the bridge, as before',
      () async {
    final c = await at('road_crossroads', {'road_to': 'event7_omens'});
    expect(open(c).where((id) => id.startsWith('road_herald')), isEmpty);
    final bridge = await at('event7_parley', {});
    expect(open(bridge), isNot(contains('legion_parley_step')));
    expect(
        bridge.sceneLog.last.narrative, isNot(contains('opened to me once')));
  });
}
