import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:lost_realm/engine/condition_evaluator.dart';
import 'package:lost_realm/engine/legacy_engine.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

void main() {
  DeceasedHero fallen(String name, List<String> relics) => DeceasedHero(
        heroId: 'h_$name',
        name: name,
        title: 'the Wanderer',
        causeOfDeath: 'Pulled down by a starved wolf',
        yearOfDeath: 1203,
        ageAtDeath: 30,
        alignment: 'Honourable',
        graveLocation: 'beside the Salt Road, under a mile-stone',
        relicsLeft: relics,
        majorCanonEvents: const [],
      );

  test('great outcomes outlive the hero; a road\'s small flags do not', () {
    final world = WorldHistory()
      ..worldFlags.addAll({
        'dragon_of_skell_outcome': 'slain',
        'succession_crisis_outcome': 'marrow_ascends',
        'event5_kings_word': 'kept',
        'bread_in_pot': true,
      });
    final hero = CharacterState(name: 'Kestrel')
      ..npcTrust.addAll({'mira_talbot': 5, 'the_tollkeeper': -4, 'denn': 1});
    LegacyEngine.carryForward(hero, world);

    expect(world.legacy['dragon_of_skell_outcome'], 'slain');
    expect(world.legacy['event5_kings_word'], 'kept');
    expect(world.legacy.containsKey('bread_in_pot'), isFalse);
    expect(world.monarchInPower, 'Queen Marrow');
    expect(
        world.regard.keys, unorderedEquals(['mira_talbot', 'the_tollkeeper']));
    expect(
        LegacyEngine.remembered(world), contains('The Skell dragon is dead.'));

    final next = CharacterState(name: 'Bram');
    final ask = ConditionEvaluator(
        character: next,
        world: world..deceasedHeroes.add(fallen('Kestrel', [])));
    expect(ask.evaluate("legacy.dragon_of_skell_outcome == 'slain'"), isTrue);
    expect(ask.evaluate("legacy.dragon_of_skell_outcome != 'slain'"), isFalse);
    expect(
        ask.evaluate('legacy.plague_hollow_reaches_outcome == false'), isTrue);
    expect(ask.evaluate('legacy.heroes >= 1'), isTrue);
    expect(ask.evaluate('regard.mira_talbot >= 3'), isTrue);
    expect(ask.evaluate('regard.the_tollkeeper <= -3'), isTrue);
  });

  test('scene text names the last hero, and a grave gives each relic once', () {
    final world = WorldHistory()
      ..deceasedHeroes
          .add(fallen('Kestrel', ['Dwarven War-Axe', 'Worn Waterskin']));
    expect(
      LegacyEngine.fill('{last_hero} lies {last_grave}; {last_fate}.', world),
      'Kestrel lies beside the Salt Road, under a mile-stone; pulled down by a starved wolf.',
    );
    final dead = world.mostRecentHero!;
    world.relicsTaken['${dead.heroId}|Dwarven War-Axe'] = 'Bram';
    expect(world.relicsAt(dead), ['Worn Waterskin']);

    final again = WorldHistory.fromJson(world.toJson());
    expect(again.relicsAt(again.mostRecentHero!), ['Worn Waterskin']);
  });

  test('a grave is named for where the hero fell', () {
    expect(LegacyEngine.graveFor('dragon_lair'), 'in a cairn on Skell Ridge');
    expect(LegacyEngine.graveFor(null), contains('outskirt village'));
  });

  test('the hero who settles an event keeps the credit for it', () {
    final world = WorldHistory(currentYear: 1204)
      ..worldFlags['dragon_of_skell_outcome'] = 'slain';
    LegacyEngine.carryForward(CharacterState(name: 'Kestrel'), world);
    expect(
      LegacyEngine.fill(
          '{hero_of:dragon_of_skell_outcome} killed her in '
          '{year_of:dragon_of_skell_outcome}.',
          world),
      'Kestrel killed her in 1204.',
    );

    // A later hero who only walked through the aftermath changes nothing.
    world
      ..currentYear = 1206
      ..worldFlags.clear();
    LegacyEngine.carryForward(CharacterState(name: 'Bram'), world);
    expect(world.legacyBy['dragon_of_skell_outcome']?['hero'], 'Kestrel');

    // Nobody settled the plague yet: the text still reads.
    expect(LegacyEngine.fill('{hero_of:plague_hollow_reaches_outcome}', world),
        'someone before you');
  });

  test('a hero who lives to an ending goes into the Chronicle', () async {
    final dir = await Directory.systemTemp.createTemp('realm');
    Hive.init(dir.path);
    await Hive.openBox<String>('world_box');
    await Hive.openBox<String>('run_box');
    addTearDown(() async {
      await Hive.close();
      await dir.delete(recursive: true);
    });
    final world = WorldHistory()..worldFlags['dragon_outcome'] = 'slain';
    final year = world.currentYear;
    final hero = CharacterState(name: 'Kestrel', age: 30)..take('Iron Sword');
    await LegacyEngine.recordLife(character: hero, world: world);
    final last = WorldHistory.fromJson(world.toJson()).mostRecentHero!;
    expect(last.outlived, isTrue);
    expect(last.ageAtDeath, 30 + LegacyEngine.quietYears);
    expect(last.yearOfDeath, lessThan(world.currentYear));
    expect(world.currentYear, year + LegacyEngine.quietYears + 1);
    expect(world.relicsAt(last), contains('Iron Sword'));
    expect(world.legacy, contains('dragon_outcome'));
  });
}
