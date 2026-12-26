import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/main.dart';
import 'package:lost_realm/ui/screens/character_creation_screen.dart';
import 'package:lost_realm/ui/screens/main_menu_screen.dart';
import 'package:provider/provider.dart';

/// Android's Back button, and screens wider than a phone.
void main() {
  Future<GameController> boot(WidgetTester tester, Size size) async {
    GoogleFonts.config.allowRuntimeFetching = false;
    tester.view
      ..physicalSize = size
      ..devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.runAsync(() async {
      await Hive.close();
      for (final box in ['run_box', 'world_box', 'settings_box']) {
        await Hive.openBox<String>(box, bytes: Uint8List(0));
      }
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
    return tester.element(find.byType(Navigator).first).read<GameController>();
  }

  Future<void> tap(WidgetTester tester, Finder f) async {
    await tester.ensureVisible(f.first);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(f.first);
    await tester.pump(const Duration(milliseconds: 600));
    await tester.pump(const Duration(milliseconds: 600));
  }

  Future<void> back(WidgetTester tester) async {
    await tester.binding.handlePopRoute();
    await tester.pump(const Duration(milliseconds: 600));
    await tester.pump(const Duration(milliseconds: 600));
  }

  testWidgets('Back steps back, and only leaves from the menu', (tester) async {
    var left = 0;
    tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'SystemNavigator.pop') left++;
      return null;
    });
    addTearDown(() => tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, null));

    final c = await boot(tester, const Size(390, 844));
    await tap(tester, find.text('New Game'));
    await tap(tester, find.text('Wanderer'));
    await tap(tester, find.text('NEXT'));
    expect(find.text('Who are you?'), findsOneWidget);
    await back(tester);
    expect(find.text('Where do you come from?'), findsOneWidget);
    await back(tester);
    expect(find.byType(CharacterCreationScreen), findsNothing);
    expect(c.screen, AppScreen.mainMenu);
    expect(left, 0);

    await tap(tester, find.text('New Game'));
    await tap(tester, find.text('Wanderer'));
    for (final b in ['NEXT', 'NEXT', 'NEXT', 'BEGIN']) {
      await tap(tester, find.text(b));
    }
    expect(c.screen, AppScreen.playing);
    // A page opened over the story closes first.
    await tap(tester, find.text('Journal'));
    await back(tester);
    expect(c.screen, AppScreen.playing);
    await back(tester);
    expect(c.screen, AppScreen.mainMenu);
    expect(c.character, isNotNull);
    expect(left, 0);
    await back(tester);
    expect(left, 1);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 30));
  });

  testWidgets('a tablet reads in a column', (tester) async {
    final c = await boot(tester, const Size(1280, 800));
    expect(tester.getSize(find.byType(MainMenuScreen)).width, 600);
    await tap(tester, find.text('New Game'));
    await tap(tester, find.text('Wanderer'));
    for (final b in ['NEXT', 'NEXT', 'NEXT', 'BEGIN']) {
      await tap(tester, find.text(b));
    }
    expect(c.screen, AppScreen.playing);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 30));
  });
}
