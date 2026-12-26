import 'dart:math';

import 'package:flutter/material.dart' hide Intent;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/engine/save_manager.dart';
import 'package:lost_realm/main.dart';
import 'package:lost_realm/models/app_settings.dart';
import 'package:provider/provider.dart';

/// What one frame costs after a long read. The page keeps every scene of
/// the sitting, so whatever each one costs is paid again and again.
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

  Future<void> begin(WidgetTester tester) async {
    await tapText(tester, 'New Game');
    await tester.tap(find.textContaining('Wanderer').hitTestable().first);
    await tester.pump(const Duration(milliseconds: 300));
    for (final b in ['NEXT', 'NEXT', 'NEXT', 'BEGIN']) {
      await tapText(tester, b);
    }
  }

  testWidgets('a tap on the empty page below the words reads on',
      (tester) async {
    // Taller than any first paragraph, like a page just resumed.
    await boot(tester, const Size(390, 1600), 1);
    await begin(tester);
    await tester.pump(const Duration(seconds: 4));
    final page = game(tester).sceneLog.last;
    final before = page.beatsShown;
    // The first tap may only finish the words still fading in.
    for (var i = 0; i < 2; i++) {
      await tester.tapAt(const Offset(195, 1500));
      await tester.pump(const Duration(seconds: 1));
    }
    expect(page.beatsShown, greaterThan(before));
    await tester.pump(const Duration(seconds: 6));
  });

  testWidgets('a long read costs no more to draw than a short one',
      (tester) async {
    await boot(tester, const Size(390, 844), 1);
    await begin(tester);
    final c = game(tester);
    final random = Random(4);

    Future<void> read(int scenes) async {
      for (var i = 0; i < 900 && c.sceneLog.length < scenes; i++) {
        await tester.pump(const Duration(milliseconds: 300));
        final open = [
          for (final choice in c.availableChoices)
            if (choice.battle == null) choice
        ];
        if (c.isDead || open.isEmpty) break;
        c.character!.healthCurrent = c.character!.healthMax;
        c.selectChoice(open[random.nextInt(open.length)]);
        await tester.pump(const Duration(milliseconds: 700));
      }
      for (var i = 0; i < 40; i++) {
        await tester.pump(const Duration(milliseconds: 500));
      }
    }

    /// The middle frame of many, in microseconds of building, laying out
    /// and painting.
    Future<int> cost() async {
      final times = <int>[];
      for (var i = 0; i < 240; i++) {
        final watch = Stopwatch()..start();
        await tester.pump(const Duration(milliseconds: 16));
        times.add(watch.elapsedMicroseconds);
      }
      times.sort();
      return times[times.length ~/ 2];
    }

    await read(4);
    final short = await cost();
    await read(40);
    final long = await cost();
    // ignore: avoid_print
    print('${c.sceneLog.length} scenes: $long us a frame, 4 scenes: $short us');
    expect(c.sceneLog.length, greaterThan(25));
    expect(long, lessThan(short * 2.5));
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 30));
  });
}
