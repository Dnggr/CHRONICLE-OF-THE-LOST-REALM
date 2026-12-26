import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/engine/settings_controller.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/ui/screens/battle_screen.dart';
import 'package:provider/provider.dart';

/// The smallest phone with the largest print, and everything that can be
/// said of both fighters said at once: the fight must still be seen.
void main() {
  testWidgets('status words never take the room of the fight', (tester) async {
    GoogleFonts.config.allowRuntimeFetching = false;
    tester.view
      ..physicalSize = const Size(640, 1136)
      ..devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    final settings = SettingsController()..settings.knowsFighting = true;

    Future<double> arena(Archetype a, Enemy enemy, {required bool busy}) async {
      final battle = Battle(
          hero: CharacterState(
              name: 'Aldren', gender: 'Male', originTags: [a.id]),
          enemy: enemy,
          random: Random(1));
      if (busy) {
        battle
          ..foeBleeding = 3
          ..heroBleeding = 3
          ..rage = 4
          ..stone = 3
          ..frenzied = true
          ..second = true
          ..outguessed = 2;
      }
      await tester.pumpWidget(MultiProvider(
        providers: [
          ChangeNotifierProvider(
              create: (_) =>
                  GameController(sceneRepository: SceneRepository())),
          ChangeNotifierProvider.value(value: settings),
        ],
        child: MaterialApp(
          home: MediaQuery(
            data: const MediaQueryData(
                size: Size(320, 568),
                textScaler: TextScaler.linear(1.4),
                disableAnimations: true),
            child: BattleScreen(key: UniqueKey(), battle: battle),
          ),
        ),
      ));
      await tester.pump(const Duration(milliseconds: 400));
      expect(tester.takeException(), isNull, reason: '${a.id} v ${enemy.id}');
      return tester.getSize(find.byKey(const Key('arena'))).height;
    }

    // Once for nothing: the lettering loads while the first one is drawn.
    await arena(Archetypes.all.first, Enemies.all.values.first, busy: true);
    await tester.runAsync(GoogleFonts.pendingFonts);

    var least = double.infinity;
    for (final (i, enemy) in Enemies.all.values.indexed) {
      final a = Archetypes.all[i % Archetypes.all.length];
      final calm = await arena(a, enemy, busy: false);
      least = min(least, calm);
      expect(await arena(a, enemy, busy: true), calm, reason: enemy.id);
      expect(calm, greaterThan(100), reason: '${a.id} v ${enemy.id}');
    }
    // ignore: avoid_print
    print('the least room a fight has: $least');
  });
}
