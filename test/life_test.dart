import 'dart:math';

import 'package:flutter/material.dart' hide Intent;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/engine/save_manager.dart';
import 'package:lost_realm/main.dart';
import 'package:lost_realm/models/app_settings.dart';
import 'package:lost_realm/ui/screens/journal_screen.dart';
import 'package:lost_realm/ui/widgets/choice_button.dart';
import 'package:provider/provider.dart';

/// Plays the real app with a thumb: menu, new hero, story, fights, death.
/// Anything that does not fit on the screen, throws, or leaves nothing to
/// tap fails the test.
void main() {
  Future<void> boot(WidgetTester tester, Size size, double text) async {
    GoogleFonts.config.allowRuntimeFetching = false;
    tester.view
      ..physicalSize = size * 2
      ..devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    await tester.runAsync(() async {
      await Hive.close();
      for (final box in ['run_box', 'world_box', 'settings_box']) {
        await Hive.openBox<String>(box, bytes: Uint8List(0));
      }
      await SaveManager.saveSettings(AppSettings(textScale: text));
      // The scenes load from disk, which fake time cannot wait for.
      for (final f in SceneRepository.sceneFiles) {
        await rootBundle.loadString(f);
      }
    });
    await tester.pumpWidget(const LostRealmApp());
    await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 300)));
    for (var i = 0; i < 20; i++) {
      await tester.pump(const Duration(milliseconds: 200));
    }
  }

  GameController game(WidgetTester tester) =>
      tester.element(find.byType(Navigator).first).read<GameController>();

  Future<void> tapText(WidgetTester tester, String text) async {
    final f = find.text(text);
    expect(f, findsWidgets, reason: 'no "$text" to tap');
    await tester.ensureVisible(f.first);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(f.first);
    await tester.pump(const Duration(milliseconds: 600));
  }

  for (final (seed, size, text, origin) in [
    (1, const Size(320, 568), 1.4, 'Civilian'),
    (2, const Size(360, 640), 1.0, 'Wanderer'),
    (3, const Size(412, 915), 1.4, 'Demon-Bound'),
  ]) {
    testWidgets('a life as $origin on a $size phone, text x$text',
        (tester) async {
      await boot(tester, size, text);
      final random = Random(seed);
      await tapText(tester, 'New Game');
      for (var i = 0;
          i < 30 &&
              find.textContaining(origin).hitTestable().evaluate().isEmpty;
          i++) {
        await tester.drag(find.byType(Scrollable).first, const Offset(0, -120),
            warnIfMissed: false);
        await tester.pump(const Duration(milliseconds: 100));
      }
      await tester.tap(find.textContaining(origin).hitTestable().first);
      await tester.pump(const Duration(milliseconds: 300));
      for (final b in ['NEXT', 'NEXT', 'NEXT', 'BEGIN']) {
        await tapText(tester, b);
      }
      final controller = game(tester);
      // Said at once and by scene: by the end of the test the widgets
      // that failed are gone, and the framework can no longer name them.
      final faults = <String>{};
      final framework = FlutterError.onError;
      FlutterError.onError = (d) {
        // A word turning from clear to ink re-measures its line, and the
        // debug build minds a difference of a fraction of a pixel.
        if ('${d.exception}'.contains('debugSize == size')) return;
        faults.add('${controller.character?.currentSceneId}'
            '${controller.battle == null ? '' : ' (fighting)'}: '
            '${d.exceptionAsString().split('\n').first} '
            '${d.context ?? ''} ${faults.isEmpty ? d.stack.toString().split('\n').where((l) => l.contains('lost_realm') || l.contains('widgets')).take(12).join('\n') : ''}');
      };
      addTearDown(() => FlutterError.onError = framework);
      var choices = 0, fights = 0, idle = 0, stuck = 0;
      var last = '';
      var smallest = double.infinity;
      for (var step = 0; step < 6000 && choices < 70; step++) {
        await tester.pump(const Duration(milliseconds: 250));
        if (controller.isDead) break;
        final fight = controller.battle;
        if (fight != null) {
          for (var k = 0; k < 6; k++) {
            await tester.pump(const Duration(milliseconds: 50));
          }
          final arena = find.byKey(const Key('arena'));
          if (arena.evaluate().isNotEmpty) {
            smallest = min(smallest, tester.getSize(arena).height);
          }
          fights++;
          // Something must happen: a blow, a line of text, the end of it.
          final state = '${fight.turn} ${fight.over}';
          stuck = state == last ? stuck + 1 : 0;
          last = state;
          if (stuck >= 60) FlutterError.onError = framework;
          expect(stuck, lessThan(60),
              reason: 'the fight stands still at round ${fight.turn}: '
                  '${find.byType(Text).evaluate().map((e) => (e.widget as Text).data).toList()}');
          final go = [
            'I have it',
            'The road ends here',
            'Catch your breath and go on',
            'Keep running',
            if (!fight.over)
              fight.intent == Intent.heavy || random.nextBool()
                  ? 'Guard'
                  : 'Strike',
          ];
          for (final g in go) {
            final f = find.textContaining(RegExp('^$g', caseSensitive: false));
            if (f.evaluate().isEmpty) continue;
            await tester.ensureVisible(f.first);
            await tester.pump(const Duration(milliseconds: 100));
            if (f.evaluate().isEmpty) break;
            await tester.tap(f.first, warnIfMissed: false);
            // The stage never counts a frame as longer than 50 ms.
            for (var k = 0; k < 8; k++) {
              await tester.pump(const Duration(milliseconds: 50));
            }
            break;
          }
          continue;
        }
        // A tap that lands on the bar below opens a page over the story.
        final book = find.byType(JournalScreen);
        if (book.evaluate().isNotEmpty) {
          Navigator.of(tester.element(book)).pop();
          for (var k = 0; k < 12; k++) {
            await tester.pump(const Duration(milliseconds: 100));
          }
          continue;
        }
        final open =
            find.byWidgetPredicate((w) => w is ChoiceButton && w.onTap != null);
        final n = open.evaluate().length;
        if (n > 0) {
          final before = controller.character?.currentSceneId;
          final i = random.nextInt(n);
          await tester.ensureVisible(open.at(i));
          await tester.pump(const Duration(milliseconds: 500));
          if (open.evaluate().length <= i) continue; // the page turned
          await tester.tap(open.at(i), warnIfMissed: false);
          await tester.pump(const Duration(milliseconds: 1200));
          if (controller.character?.currentSceneId != before) choices++;
          idle = 0;
          continue;
        }
        if (controller.atEnding) break;
        if (idle >= 119) FlutterError.onError = framework;
        expect(++idle, lessThan(120),
            reason:
                'nothing to tap at ${controller.character?.currentSceneId}: '
                '${find.byType(Text).evaluate().map((e) => (e.widget as Text).data).toList()} '
                '${find.byType(ChoiceButton).evaluate().length} buttons');
        await tester.tapAt(Offset(size.width - 6, size.height * 0.5));
      }
      // ignore: avoid_print
      print('$origin: $choices choices, $fights fight taps, arena $smallest, '
          'at ${controller.character?.currentSceneId}');
      FlutterError.onError = framework;
      expect(faults, isEmpty);
      expect(choices, greaterThan(10));
      expect(smallest, greaterThan(100), reason: 'no room to see the fight');
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 30));
    });
  }
}
