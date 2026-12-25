import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/callings.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/lessons.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/choice_effects.dart';
import 'package:lost_realm/engine/condition_evaluator.dart';
import 'package:lost_realm/engine/dice_roller.dart';
import 'package:lost_realm/engine/npc_mind.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/scene_node.dart';
import 'package:lost_realm/models/world_history.dart';

/// Plays the whole game the way a player's thumb would, many times per
/// origin, with the real conditions, effects and dice. A run must end in
/// a death or an authored ending. It fails on a soft lock (a scene whose
/// every choice is hidden or unaffordable) and on a loop with no way out.
void main() {
  final scenes = <String, SceneNode>{};
  for (final path in SceneRepository.sceneFiles) {
    for (final e in jsonDecode(File(path).readAsStringSync()) as List) {
      final node = SceneNode.fromJson(e as Map<String, dynamic>);
      scenes[node.sceneId] = node;
    }
  }

  // Every way each great event can end, for worlds where earlier heroes
  // settled them.
  const outcomes = {
    'rebellion_salt_road_outcome': [
      'concessions_won',
      'crushed',
      'regime_change'
    ],
    'war_with_northern_reach_outcome': [
      'aldric_victory',
      'northern_victory',
      'stalemate_treaty'
    ],
    'sun_temple_schism_outcome': [
      'faith_abandoned',
      'new_orthodoxy',
      'zealot_uprising'
    ],
    'dragon_of_skell_outcome': ['appeased', 'bound', 'fled', 'slain'],
    'plague_hollow_reaches_outcome': [
      'contained',
      'mysteriously_ends',
      'spreads_to_capital'
    ],
    'succession_crisis_outcome': [
      'aldric_continues',
      'marrow_ascends',
      'regency_council',
      'civil_war'
    ],
    'foreign_invasion_outcome': [
      'full_invasion',
      'partial_occupation',
      'repelled'
    ],
    'dark_legion_outcome': ['bargained_with', 'realm_falls', 'repelled'],
    'demon_lord_outcome': ['closed_from_within', 'door_closed', 'hero_taken'],
  };

  /// Where the hero really goes: a scene may redirect on entry.
  String land(String id, ConditionEvaluator evaluator) {
    for (var hops = 0; hops < 4; hops++) {
      final to = scenes[id]!
          .redirects
          .entries
          .where((r) => evaluator.evaluate(r.key))
          .map((r) => r.value)
          .firstOrNull;
      if (to == null) break;
      id = to;
    }
    return id;
  }

  // Every doorway into somebody else's eyes, found by at least one of the
  // lives below, and what the heroes who walked them came away with.
  final everSeen = <String>{};
  final everLearned = <String>{};
  tearDownAll(() {
    final missed = scenes.keys
        .where((id) =>
            id.startsWith('eyes_') ||
            id.startsWith('rafe_') ||
            id == 'fire_rafe')
        .where((id) => !everSeen.contains(id));
    expect(missed, isEmpty, reason: 'interludes no life ever reached');
    expect(
        Lessons.all.map((l) => l.id).toSet().difference(everLearned), isEmpty,
        reason: 'lessons no life ever learned');
  });

  for (final settledWorld in [false, true]) {
    for (final archetype in Archetypes.all) {
      test(
          '${archetype.id} always reaches an ending'
          '${settledWorld ? ' in a world earlier heroes settled' : ''}', () {
        final endings = <String, int>{};
        final visited = <String>{};
        var remarks = 0;
        for (var seed = 0; seed < 300; seed++) {
          final random = Random(seed);
          final past = Callings.all[seed % Callings.all.length];
          final hero = CharacterState.fromCreationData(
            name: 'Walker',
            gender: seed.isEven ? 'Male' : 'Female',
            portraitId: 'p',
            archetype: archetype,
            background: past.background,
            trait: past.trait,
            equipmentKit: past.kit,
            baseAttributes: {
              for (final a in [
                'strength',
                'dexterity',
                'intelligence',
                'wisdom',
                'charisma',
                'constitution',
              ])
                a: 10,
            },
          );
          final world = WorldHistory();
          if (settledWorld) {
            // Some events settled, some not, so every mix gets walked.
            outcomes.forEach((flag, values) {
              if (random.nextInt(4) > 0) {
                world.legacy[flag] = values[random.nextInt(values.length)];
              }
            });
          }
          final dice = DiceRoller(random: random);
          String? ending;
          for (var step = 0; step < 1500 && ending == null; step++) {
            final scene = scenes[hero.currentSceneId]!;
            visited.add(scene.sceneId);
            if (NpcMind.observe(hero, world, scene, scene.narrative) != null) {
              remarks++;
            }
            if (scene.choices.isEmpty) {
              ending = 'ending:${scene.sceneId}';
              break;
            }
            final evaluator = ConditionEvaluator(character: hero, world: world);
            final open = scene.choices
                .where((c) => evaluator.evaluate(c.conditionExpression))
                .toList();
            expect(open, isNotEmpty,
                reason: 'soft lock at ${scene.sceneId} (seed $seed)');
            // Fatal choices say so on the button. Play like someone who
            // reads: take one only when nothing else is offered.
            final safe = open.where((c) => !c.isFatal).toList();
            final pool = safe.isEmpty ? open : safe;
            final choice = pool[random.nextInt(pool.length)];
            applyChoiceEffects(hero, world, choice.effects);
            if (choice.isFatal) {
              ending = 'death:fatal choice';
              break;
            }
            var next = choice.outcomeSuccessNode;
            if (choice.battle != null) {
              final fight = Battle(
                hero: hero,
                enemy: Enemies.all[choice.battle]!,
                random: random,
              );
              // A sensible fighter who reads the enemy: guard what is
              // heavy or set, cut through a feint, otherwise guard then
              // strike, and run when badly hurt.
              for (var turn = 0; !fight.over; turn++) {
                final read = fight.intentRead ? fight.intent : null;
                if (hero.healthCurrent < 20) {
                  fight.flee();
                } else if (read == Intent.heavy || read == Intent.brace) {
                  fight.guard();
                } else if (read == Intent.feint) {
                  fight.strike();
                } else if (turn.isEven) {
                  fight.guard();
                } else {
                  fight.strike();
                }
              }
              if (fight.lost) {
                ending = 'death:battle';
                break;
              }
              if (fight.fled) next = choice.outcomeFailNode ?? next;
            } else if (choice.hasStatCheck) {
              final roll = dice.check(
                modifier: attributeModifier(
                    hero.attributes[choice.requiredAttribute!] ?? 10),
                difficultyClass: choice.difficultyClass!,
              );
              if (!roll.success) next = choice.outcomeFailNode ?? next;
            }
            hero.currentSceneId =
                land(next, ConditionEvaluator(character: hero, world: world));
            if (hero.isDead) {
              ending = 'death:wounds at ${scene.sceneId.split('_').first}';
            }
          }
          expect(ending, isNotNull,
              reason: 'no ending after 1500 choices, stuck near '
                  '${hero.currentSceneId} (seed $seed)');
          everLearned.addAll(hero.lessons);
          final kind = ending!;
          endings[kind] = (endings[kind] ?? 0) + 1;
        }
        everSeen.addAll(visited);
        // ignore: avoid_print
        print('${archetype.id}: $endings, ${visited.length} scenes seen, '
            '${(remarks / 300).toStringAsFixed(1)} remarks a run');
        if (settledWorld) {
          expect(visited.where((id) => id.endsWith('_settled')), isNotEmpty,
              reason: 'no settled event was ever reached');
        }
      });
    }
  }
}
