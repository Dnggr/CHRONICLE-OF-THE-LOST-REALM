import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/ui/widgets/grave_scene.dart';
import 'package:lost_realm/ui/widgets/hero_stand.dart';

void main() {
  Widget app(Widget child, {bool still = false}) => MaterialApp(
        home: MediaQuery(
          data: MediaQueryData(disableAnimations: still),
          child: Scaffold(body: child),
        ),
      );

  CharacterState hero(String origin) =>
      CharacterState(name: 'Test Hero', originTags: [origin]);

  testWidgets('every hero stands, answers a tap and changes clothes',
      (tester) async {
    for (final origin in [
      'wanderer',
      'civilian',
      'royal_heir',
      'elf',
      'dwarf',
      'vampire',
      'mercenary',
      'orc',
      'demon',
    ]) {
      final who = hero(origin);
      await tester.pumpWidget(app(HeroStand(hero: who)));
      for (var i = 0; i < 6; i++) {
        await tester.tap(find.byType(HeroStand));
        for (var k = 0; k < 24; k++) {
          await tester.pump(const Duration(milliseconds: 50));
        }
      }
      who.equipped['weapon'] = 'Iron Sword';
      who.equipped['artifact'] = 'Wooden Shield';
      await tester.pumpWidget(app(HeroStand(hero: who)));
      for (var k = 0; k < 24; k++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
      expect(tester.takeException(), isNull, reason: origin);
    }
  });

  testWidgets('nothing keeps moving when motion is turned off', (tester) async {
    await tester.pumpWidget(app(
        Column(children: [
          HeroStand(hero: hero('elf')),
          const GraveScene(lived: false),
          const GraveScene(lived: true),
        ]),
        still: true));
    await tester.pump();
    expect(tester.binding.hasScheduledFrame, isFalse);
  });

  testWidgets('the grave plays through', (tester) async {
    for (final lived in [true, false]) {
      await tester
          .pumpWidget(app(GraveScene(key: ValueKey(lived), lived: lived)));
      for (var i = 0; i < 100; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
      expect(tester.takeException(), isNull);
    }
  });
}
