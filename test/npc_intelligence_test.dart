import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/npc_mind.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/scene_node.dart';
import 'package:lost_realm/models/world_history.dart';

/// The two ways people in this game think: enemies learn how the hero
/// fights, and speakers notice and remember the state the hero is in.
void main() {
  group('battle', () {
    /// Average health lost over many fights for one way of playing.
    double cost(String enemy, void Function(Battle, int) play) {
      var lost = 0;
      const fights = 600;
      for (var seed = 0; seed < fights; seed++) {
        // Health to spare, or every bad fight costs the same: all of it.
        final hero =
            CharacterState(name: 'x', healthMax: 1000, healthCurrent: 1000);
        final fight = Battle(
            hero: hero, enemy: Enemies.all[enemy]!, random: Random(seed));
        for (var turn = 0; !fight.over && turn < 200; turn++) {
          play(fight, turn);
        }
        lost += 1000 - hero.healthCurrent;
      }
      return lost / fights;
    }

    void byRote(Battle f, int turn) => turn.isEven ? f.guard() : f.strike();

    /// Plays what the screen shows: the tell, "off balance", "opening seen".
    void reading(Battle f, int turn) {
      final read = f.intentRead ? f.intent : null;
      if (f.offBalance || read == Intent.feint) {
        f.strike();
      } else if (read == Intent.heavy || read == Intent.brace) {
        f.guard();
      } else {
        f.opening ? f.strike() : f.guard();
      }
    }

    /// The same, and spends focus when it is full.
    void withArts(Battle f, int turn) =>
        f.artReady ? f.useArt() : reading(f, turn);

    test('a cunning enemy punishes a fixed rhythm; reading it pays', () {
      for (final enemy in ['sea_raider', 'reckoner', 'deserter']) {
        expect(cost(enemy, reading), lessThan(cost(enemy, byRote) * 0.8),
            reason: '$enemy should cost a rote fighter far more blood');
        expect(cost(enemy, withArts), lessThan(cost(enemy, reading)),
            reason: 'spending focus on $enemy should be worth it');
      }
    });

    test('a beast does not learn', () {
      final fight = Battle(
          hero: CharacterState(name: 'x', healthMax: 9999, healthCurrent: 9999),
          enemy: Enemies.all['wolf']!,
          random: Random(1));
      for (var turn = 0; !fight.over; turn++) {
        byRote(fight, turn);
      }
      expect(fight.outguessed, 0);
    });

    test('the reckoner learns guard-then-strike within a few turns', () {
      var learned = 0;
      for (var seed = 0; seed < 100; seed++) {
        final fight = Battle(
            hero:
                CharacterState(name: 'x', healthMax: 9999, healthCurrent: 9999),
            enemy: Enemies.all['reckoner']!,
            random: Random(seed));
        for (var turn = 0; !fight.over && turn < 12; turn++) {
          byRote(fight, turn);
        }
        if (fight.outguessed >= 2) learned++;
      }
      expect(learned, greaterThan(70));
    });

    test('every fight ends, and every enemy has a line for every move', () {
      for (final enemy in Enemies.all.values) {
        for (var seed = 0; seed < 50; seed++) {
          final fight = Battle(
              hero: CharacterState(name: 'x'),
              enemy: enemy,
              random: Random(seed));
          var turns = 0;
          while (!fight.over) {
            expect(fight.tell, isNotEmpty);
            reading(fight, turns);
            expect(++turns, lessThan(300), reason: '${enemy.id} never ends');
          }
        }
      }
    });

    test('a cutpurse runs before he dies for a purse', () {
      var ran = 0;
      for (var seed = 0; seed < 300; seed++) {
        final fight = Battle(
            hero: CharacterState(name: 'x'),
            enemy: Enemies.all['cutpurse']!,
            random: Random(seed));
        while (!fight.over) {
          fight.strike();
        }
        if (fight.routed) {
          ran++;
          expect(fight.won, isTrue);
        }
      }
      expect(ran, greaterThan(20));
    });
  });

  group('npc mind', () {
    SceneNode scene(String id) => SceneNode(
          sceneId: id,
          narrative: '',
          choices: const [
            SceneChoice(id: 'a', label: 'a', outcomeSuccessNode: 'x'),
          ],
        );
    const talk = 'A room.\n@Mira: One.\n@Mira: Two.\n@Mira: Three.';

    test('a speaker remarks on a wound once, in her own voice', () {
      final hero = CharacterState(name: 'Hero', healthCurrent: 30);
      final world = WorldHistory();
      final first = NpcMind.observe(hero, world, scene('farm_a'), talk);
      expect(first, contains('@Mira:'));
      expect(first, contains('chair'));
      // Not again while still hurt, however long the hero stays.
      for (var i = 0; i < 20; i++) {
        final again = NpcMind.observe(hero, world, scene('farm_b$i'), talk);
        expect(again ?? '', isNot(contains('chair')));
      }
    });

    test('she remembers how the hero looked last time', () {
      final hero = CharacterState(name: 'Hero');
      final world = WorldHistory();
      expect(NpcMind.observe(hero, world, scene('farm_a'), talk), isNull);
      hero.healthCurrent = 55; // hurt elsewhere, not yet "wounded"
      for (var i = 0; i < 8; i++) {
        NpcMind.observe(hero, world, scene('road_$i'), 'Nobody speaks.');
      }
      final back = NpcMind.observe(hero, world, scene('farm_c'), talk);
      expect(back, contains('whole when I saw you last'));
    });

    test('nobody makes small talk at a graveside or over the dead', () {
      final hero = CharacterState(name: 'Hero', healthCurrent: 10);
      final world = WorldHistory();
      expect(NpcMind.observe(hero, world, scene('event2_mara_grave'), talk),
          isNull);
      hero.npcStatus['mira_talbot'] = 'dead';
      expect(NpcMind.observe(hero, world, scene('farm_z'), talk), isNull);
    });

    test('an old hand sees the last hero in this one', () {
      final world = WorldHistory(deceasedHeroes: [
        const DeceasedHero(
          heroId: 'h',
          name: 'Aveline',
          title: 'The Wanderer',
          causeOfDeath: 'x',
          yearOfDeath: 1200,
          ageAtDeath: 30,
          alignment: 'Neutral',
          graveLocation: 'x',
          relicsLeft: [],
          majorCanonEvents: [],
        ),
      ]);
      final hero = CharacterState(name: 'Hero');
      const hendrik = '@Hendrik: One.\n@Hendrik: Two.';
      expect(NpcMind.observe(hero, world, scene('smithy_a'), hendrik), isNull,
          reason: 'not on first meeting');
      for (var i = 0; i < 8; i++) {
        NpcMind.observe(hero, world, scene('road_$i'), 'Nobody speaks.');
      }
      final remark = NpcMind.observe(hero, world, scene('smithy_b'), hendrik);
      expect(remark, contains('Aveline'));
    });

    test('mood follows trust', () {
      final hero = CharacterState(name: 'Hero');
      expect(NpcMind.mood(hero, 'Mira'), isNull);
      hero.npcTrust['mira_talbot'] = 6;
      // Not before she has been met in an earlier scene.
      hero.npcMemory['Mira'] = {'met': 1};
      expect(NpcMind.mood(hero, 'Mira'), isNull);
      hero.npcMemory['Mira'] = {'met': 2};
      expect(NpcMind.mood(hero, 'Mira'), 'devoted');
      hero.npcTrust['mira_talbot'] = -3;
      expect(NpcMind.mood(hero, 'Mira'), 'wary');
      expect(NpcMind.mood(hero, 'A Stranger'), isNull);
    });

    test('memory survives a save and load', () {
      final hero = CharacterState(name: 'Hero', healthCurrent: 30);
      NpcMind.observe(hero, WorldHistory(), scene('farm_a'), talk);
      final loaded =
          CharacterState.fromJson(Map<String, dynamic>.from(hero.toJson()));
      expect(loaded.npcMemory['Mira']!['said'], contains('wounded'));
      expect(loaded.steps, hero.steps);
    });
  });
}
