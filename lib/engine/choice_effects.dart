import '../models/character_state.dart';
import '../models/world_history.dart';
import '../data/echoes.dart';
import 'legacy_engine.dart';

/// Applies one choice's `effects` map to the run. Lives outside
/// GameController so the play-through test can drive the real rules
/// without Hive or a widget tree.
void applyChoiceEffects(
  CharacterState character,
  WorldHistory world,
  Map<String, dynamic> effects,
) {
  for (final echo in Echo.of(effects)) {
    if (!character.owed.contains(echo.id)) character.owed.add(echo.id);
  }
  effects.forEach((key, value) {
    if (key.startsWith('world_flags.')) {
      final flagKey = key.substring('world_flags.'.length);
      LegacyEngine.applyFlagEffect(world, flagKey, value);
    } else if (key.startsWith('world_add.')) {
      // A DELTA on a numeric world flag (a counter), e.g.
      // { "world_add.household": 1 }. Unset or non-numeric counts as 0.
      final flagKey = key.substring('world_add.'.length);
      final current = world.worldFlags[flagKey];
      world.worldFlags[flagKey] =
          (current is num ? current.toInt() : 0) + (value as num).toInt();
    } else if (key == 'run_history') {
      character.runHistory.add(value as String);
    } else if (key.startsWith('reputation.')) {
      // value is a DELTA (e.g. -2, +5), not an absolute value - so
      // repeated choices accumulate naturally instead of overwriting.
      final track = key.substring('reputation.'.length);
      final delta = (value as num).toInt();
      character.reputation[track] = (character.reputation[track] ?? 0) + delta;
    } else if (key.startsWith('attributes.')) {
      final name = key.substring('attributes.'.length);
      character.attributes[name] =
          (character.attributes[name] ?? 10) + (value as num).toInt();
    } else if (key.startsWith('npc.') && key.endsWith('.trust')) {
      final npcId = key.substring(4, key.length - '.trust'.length);
      final delta = (value as num).toInt();
      character.npcTrust[npcId] = (character.npcTrust[npcId] ?? 0) + delta;
    } else if (key.startsWith('npc.') && key.endsWith('.status')) {
      final npcId = key.substring(4, key.length - '.status'.length);
      character.npcStatus[npcId] = value as String;
    } else if (key == 'gold') {
      // PROBLEM: several Harvest Failure choices promise a gold cost
      // in their label ("-15 Gold") but nothing applied it - effects
      // only understood world_flags/run_history/reputation/npc keys.
      // SOLUTION: a plain numeric delta on character.gold, same
      // pattern as every other numeric effect here.
      final delta = (value as num).toInt();
      // Floors at 0: a robbery takes what there is. Refusing the choice
      // instead left the player stuck on scenes with one costly exit.
      character.gold = (character.gold + delta).clamp(0, 1 << 31).toInt();
    } else if (key == 'inventory_add') {
      // PROBLEM: Old Hendrik's aftermath scenes hand the player a
      // physical keepsake (his toolkit if he lived, his whetstone if
      // he didn't) - narratively real, but nothing applied it to the
      // save data, so "inheriting" his tools was prose with no
      // mechanical weight behind it.
      // SOLUTION: appends a single item name to inventory, same
      // list Archetype/EquipmentKit starting gear already populates.
      character.take(value as String);
    } else if (key == 'lesson') {
      // What the hero takes from what they have seen. The flag lets later
      // scenes quote the newest one with {lesson}.
      character.learn(value as String);
      world.worldFlags['last_lesson'] = value;
    } else if (key == 'health') {
      // A delta, like gold. Clamped to 0..max; at 0 the run ends (see
      // CharacterState.isDead), with the choice's fatalCause if it has one.
      character.healthCurrent =
          (character.healthCurrent + (value as num).toInt())
              .clamp(0, character.healthMax);
    }
  });
}
