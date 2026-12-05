import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/backgrounds.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/equipment_kits.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/data/traits.dart';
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

  for (final archetype in Archetypes.all) {
    test('${archetype.id} always reaches an ending', () {
      final endings = <String, int>{};
      final visited = <String>{};
      var remarks = 0;
      for (var seed = 0; seed < 300; seed++) {
        final random = Random(seed);
        final hero = CharacterState.fromCreationData(
          name: 'Walker',
          gender: 'Unspecified',
          portraitId: 'p',
          archetype: archetype,
          background: Backgrounds.all[seed % Backgrounds.all.length],
          trait: Traits.all[seed % Traits.all.length],
          equipmentKit: EquipmentKits.all[seed % EquipmentKits.all.length],
          baseAttributes: {
            for (final a in [
              'strength', 'dexterity', 'intelligence',
              'wisdom', 'charisma', 'constitution',
            ]) a: 10,
          },
        );
        final world = WorldHistory();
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
          hero.currentSceneId = next;
          if (hero.isDead) ending = 'death:wounds at ${scene.sceneId.split('_').first}';
        }
        expect(ending, isNotNull,
            reason: 'no ending after 1500 choices, stuck near '
                '${hero.currentSceneId} (seed $seed)');
        final kind = ending!;
        endings[kind] = (endings[kind] ?? 0) + 1;
      }
      // ignore: avoid_print
      print('${archetype.id}: $endings, ${visited.length} scenes seen, '
          '${(remarks / 300).toStringAsFixed(1)} remarks a run');
    });
  }
}
