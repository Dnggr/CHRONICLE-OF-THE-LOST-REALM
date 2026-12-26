import 'dart:math';
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/items.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/ui/fighter/stage.dart';

/// Plays whole fights through the stage and paints every frame: each
/// origin's art against each enemy, to whatever end it comes to.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Battle fight(Archetype a, Enemy enemy, int seed) {
    final hero = CharacterState(
        name: 'x', gender: seed.isEven ? 'Male' : 'Female', originTags: [a.id]);
    a.startingInventory.forEach(hero.take);
    return Battle(hero: hero, enemy: enemy, random: Random(seed));
  }

  test('every art and every enemy plays to the end', () {
    final clock = Stopwatch();
    final costs = <int>[];
    for (final (n, a) in Archetypes.all.indexed) {
      for (final (i, enemy) in Enemies.all.values.indexed) {
        // A third of the pairs: every art and every enemy, several times.
        if ((i + n) % 3 != 0) continue;
        final battle = fight(a, enemy, i);
        var done = 0;
        final seen = <Beat>[];
        final stage =
            Stage(battle: battle, onBeat: seen.add, onDone: () => done++);
        void run() {
          final before = done;
          for (var f = 0; done == before; f++) {
            expect(f, lessThan(1200), reason: '${a.id} v ${enemy.id} hangs');
            stage.tick(1 / 60);
            final recorder = PictureRecorder();
            clock
              ..reset()
              ..start();
            stage.paint(Canvas(recorder), const Size(366, 366), 4, 346);
            clock.stop();
            costs.add(clock.elapsedMicroseconds);
            recorder.endRecording().dispose();
          }
        }

        run();
        for (var turn = 0; !battle.over && turn < 40; turn++) {
          if (turn == 1) battle.focus = 3;
          if (turn == 3) battle.focus = 2;
          seen.clear();
          final item = Items.supplies[i % Items.supplies.length];
          if (turn == 2) battle.hero.take(item);
          turn == 2
              ? battle.use(item)
              : turn == 4
                  ? battle.crush()
                  : battle.artReady
                      ? battle.useArt()
                      : turn == 3
                          ? battle.useKnack()
                          : turn.isEven
                              ? battle.strike()
                              : battle.guard();
          stage.play(battle.beats);
          run();
          expect(seen, battle.beats, reason: 'every beat is shown once');
        }
        stage.dispose();
      }
    }
    costs.sort();
    // ignore: avoid_print
    print('${costs.length} frames; drawing one takes '
        '${costs[costs.length ~/ 2]} us, 99 in 100 under '
        '${costs[costs.length * 99 ~/ 100]} us');
  }, timeout: const Timeout(Duration(minutes: 5)));
}
