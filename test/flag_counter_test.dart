import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/backgrounds.dart';
import 'package:lost_realm/data/equipment_kits.dart';
import 'package:lost_realm/data/traits.dart';
import 'package:lost_realm/engine/choice_effects.dart';
import 'package:lost_realm/engine/condition_evaluator.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/models/world_history.dart';

/// The harem routes count heroines with numeric world flags:
/// `world_add.<key>` adds to one, `flags.<key> >= N` reads it.
void main() {
  CharacterState hero() => CharacterState.fromCreationData(
        name: 'Walker',
        gender: 'Unspecified',
        portraitId: 'p',
        archetype: Archetypes.all.first,
        background: Backgrounds.all.first,
        trait: Traits.all.first,
        equipmentKit: EquipmentKits.all.first,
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

  test('world_add counts up and down, unset reads as 0', () {
    final character = hero();
    final world = WorldHistory();
    final check = ConditionEvaluator(character: character, world: world);

    expect(check.evaluate('flags.household == 0'), isTrue);
    expect(check.evaluate('flags.household >= 1'), isFalse);

    applyChoiceEffects(character, world, {'world_add.household': 1});
    applyChoiceEffects(character, world, {'world_add.household': 1});
    expect(check.evaluate('flags.household >= 2'), isTrue);
    expect(check.evaluate('flags.household < 2'), isFalse);

    applyChoiceEffects(character, world, {'world_add.household': -2});
    expect(check.evaluate('flags.household == 0'), isTrue);
  });

  test('a non-numeric flag counts as 0 and string checks still work', () {
    final character = hero();
    final world = WorldHistory();
    final check = ConditionEvaluator(character: character, world: world);

    applyChoiceEffects(character, world, {'world_flags.love_mira': 'begun'});
    expect(check.evaluate('flags.love_mira == 0'), isTrue);
    expect(check.evaluate("flags.love_mira == 'begun'"), isTrue);
    applyChoiceEffects(character, world, {'world_add.love_mira': 1});
    expect(check.evaluate('flags.love_mira == 1'), isTrue);
  });
}
