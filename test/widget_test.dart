import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/choice_effects.dart';
import 'package:lost_realm/engine/condition_evaluator.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

void main() {
  test('scene conditions gate paid choices by the hero gold balance', () {
    // PROBLEM: the old generated counter test referenced MyApp, which does
    // not exist in this app, so `flutter test` could never pass. SOLUTION:
    // test a real, pure game rule instead: paid narrative choices only show
    // when the CharacterState can afford them.
    final character = CharacterState(name: 'Test Hero', gold: 14);
    final evaluator = ConditionEvaluator(
      character: character,
      world: WorldHistory(),
    );

    expect(evaluator.evaluate('gold >= 15'), isFalse);
    character.gold = 15;
    expect(evaluator.evaluate('gold >= 15'), isTrue);
  });

  test('npc status conditions support != as well as ==', () {
    final character = CharacterState(name: 'Test Hero');
    final evaluator = ConditionEvaluator(
      character: character,
      world: WorldHistory(),
    );

    expect(evaluator.evaluate("npc.the_tollkeeper.status != 'dead'"), isTrue);
    character.npcStatus['the_tollkeeper'] = 'dead';
    expect(evaluator.evaluate("npc.the_tollkeeper.status != 'dead'"), isFalse);
    expect(evaluator.evaluate("npc.the_tollkeeper.status == 'dead'"), isTrue);
  });

  test('conditions combine with && and item names may hold apostrophes', () {
    final character = CharacterState(name: 'Test Hero', gold: 20)
      ..inventory.add("Hendrik's Worn Toolkit");
    final evaluator = ConditionEvaluator(
      character: character,
      world: WorldHistory()..worldFlags['seen'] = true,
    );

    expect(evaluator.evaluate("inventory.contains('Hendrik's Worn Toolkit')"),
        isTrue);
    expect(evaluator.evaluate('flags.seen == true && gold >= 15'), isTrue);
    expect(evaluator.evaluate('flags.seen == true && gold >= 25'), isFalse);
  });

  test('a health effect wounds, heals up to the maximum, and can kill', () {
    final character = CharacterState(name: 'Test Hero');
    final world = WorldHistory();

    applyChoiceEffects(character, world, {'health': -30});
    expect(character.healthCurrent, 70);
    applyChoiceEffects(character, world, {'health': 500});
    expect(character.healthCurrent, character.healthMax);
    applyChoiceEffects(character, world, {'health': -500});
    expect(character.healthCurrent, 0);
    expect(character.isDead, isTrue);
  });

  test('a battle always ends, wounds the real hero, and can kill', () {
    var deaths = 0;
    var wins = 0;
    for (var seed = 0; seed < 200; seed++) {
      final hero = CharacterState(name: 'Test Hero', healthCurrent: 60);
      final fight = Battle(
        hero: hero,
        enemy: Enemies.all['legion_soldier']!,
        random: Random(seed),
      );
      for (var turn = 0; turn < 500 && !fight.over; turn++) {
        turn.isEven ? fight.guard() : fight.strike();
      }
      expect(fight.over, isTrue);
      if (fight.lost) {
        deaths++;
        expect(hero.isDead, isTrue);
      }
      if (fight.won) wins++;
    }
    expect(deaths, greaterThan(0));
    expect(wins, greaterThan(0));
  });

  test('gear is worn when picked up, better gear replaces it', () {
    final hero = CharacterState(name: 'Test Hero');
    expect(hero.take('Iron Sword'), '');
    expect(hero.gear((i) => i.damage), 1);
    expect(hero.take('Steel Longsword'), 'Iron Sword');
    expect(hero.take('Notched Longsword'), isNull, reason: 'no better');
    expect(hero.take("Wren's Twist of Wool"), isNull);
    expect(hero.equipped, {'weapon': 'Steel Longsword'});
    expect(hero.gear((i) => i.hit) + hero.gear((i) => i.damage), 2);
    expect(hero.inventory, hasLength(4));
  });

  test('journal chapters survive a save', () {
    final hero = CharacterState(name: 'Test Hero')
      ..runHistory.add('a')
      ..chapters.add((1, 'Arc II'))
      ..runHistory.add('b');
    final again = CharacterState.fromJson(hero.toJson());
    expect(again.chapters, [(1, 'Arc II')]);
  });

  test('a flag holding a word is neither true nor false', () {
    final world = WorldHistory();
    final evaluator =
        ConditionEvaluator(character: CharacterState(name: 'x'), world: world);
    expect(evaluator.evaluate('flags.love_mira == false'), isTrue);
    world.worldFlags['love_mira'] = 'begun';
    expect(evaluator.evaluate('flags.love_mira == false'), isFalse,
        reason: 'the first meeting must not be offered again');
    expect(evaluator.evaluate('flags.love_mira == true'), isFalse);
    expect(evaluator.evaluate("flags.love_mira == 'begun'"), isTrue);
  });
}
