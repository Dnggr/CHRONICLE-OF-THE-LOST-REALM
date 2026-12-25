import '../models/character_state.dart';
import '../models/world_history.dart';

/// Evaluates the small condition-expression language used in scene JSON.
///
/// Supported forms (whitespace-insensitive):
///   flags.<key> == true
///   legacy.<key> == 'value'  (also != , == true/false) what earlier heroes
///                                      left the realm; legacy.heroes >= 1
///   regard.<npc_id> >= 3              how they felt about the last hero
///   flags.<key> == false
///   flags.<key> == 'someString'
///   flags.<key> >= 2                  (also <=, >, <, ==) numeric counter
///                                      set by the world_add.<key> effect;
///                                      unset counts as 0
///   inventory.contains('itemName')     (the name may contain apostrophes)
///   <any> && <any> && ...              every part must be true
///   gold >= 15                         (also <=, >, <, ==)
///   attributes.<key> >= 12            (also <=, >, <, ==)
///   origin.<tag> == true              (also == false) - checks the archetype/
///                                      background/trait the player chose at
///                                      creation, e.g. "origin.royal == true"
///   reputation.<track> >= 3           (also <=, >, <, ==; negative values
///                                      allowed, e.g. "reputation.honor < -2")
///                                      tracks: honor, infamy, crown,
///                                      commonfolk (see Story & Systems Bible
///                                      section 4)
///   npc.<npc_id>.trust >= 3           (also <=, >, <, ==; negative allowed)
///   npc.<npc_id>.status == 'dead'     (also !=) absent from CharacterState.npcStatus
///                                      implicitly means 'alive'
///
/// This is intentionally NOT a full expression parser - it covers the
/// handful of patterns the game actually needs. If you find yourself
/// wanting AND/OR combinators, either add a second condition field
/// (conditionAll: [...]) rather than growing this into a real parser,
/// or write a second expression and check both from Dart.
class ConditionEvaluator {
  final CharacterState character;
  final WorldHistory world;

  ConditionEvaluator({required this.character, required this.world});

  bool evaluate(String? expression) {
    if (expression == null || expression.trim().isEmpty) return true;
    final expr = expression.trim();

    // `A && B && C`: every part must hold. There is no OR and no
    // brackets; write a second choice or variant for an alternative.
    if (expr.contains('&&')) return expr.split('&&').every(evaluate);

    // What this life has taught: lesson.<id> == true, lessons >= n.
    final lesson = RegExp(
      r"^lesson\.(\w+)\s*==\s*(true|false)$",
    ).firstMatch(expr);
    if (lesson != null) {
      return character.lessons.contains(lesson.group(1)) ==
          (lesson.group(2) == 'true');
    }
    final lessonCount = RegExp(
      r"^lessons\s*(>=|<=|>|<|==)\s*(\d+)$",
    ).firstMatch(expr);
    if (lessonCount != null) {
      return _compareInt(character.lessons.length, lessonCount.group(1)!,
          int.parse(lessonCount.group(2)!));
    }

    final flagBool = RegExp(
      r"^flags\.(\w+)\s*==\s*(true|false)$",
    ).firstMatch(expr);
    if (flagBool != null) {
      final key = flagBool.group(1)!;
      final expected = flagBool.group(2) == 'true';
      // `== false` means "never set": a flag holding a word ('begun',
      // 'resolved') is neither true nor false. Before this, a route
      // flag set to 'begun' still passed `== false`, so the first
      // meeting of a love route was offered again and reset it.
      final value = world.worldFlags[key];
      return expected ? value == true : (value == null || value == false);
    }

    // What earlier heroes left the realm (WorldHistory.legacy): the
    // outcome of each great event, the King's last words. `legacy.heroes`
    // is how many have fallen; `regard.<npc_id>` how that person felt
    // about the last hero who knew them (0 if nobody).
    final legacyHeroes = RegExp(
      r"^legacy\.heroes\s*(>=|<=|>|<|==)\s*(\d+)$",
    ).firstMatch(expr);
    if (legacyHeroes != null) {
      return _compareInt(world.deceasedHeroes.length, legacyHeroes.group(1)!,
          int.parse(legacyHeroes.group(2)!));
    }
    final legacyBool = RegExp(
      r"^legacy\.(\w+)\s*==\s*(true|false)$",
    ).firstMatch(expr);
    if (legacyBool != null) {
      final value = world.legacy[legacyBool.group(1)!];
      return legacyBool.group(2) == 'true'
          ? value != null && value != false
          : value == null || value == false;
    }
    final legacyString = RegExp(
      r"^legacy\.(\w+)\s*(==|!=)\s*'([^']*)'$",
    ).firstMatch(expr);
    if (legacyString != null) {
      final same =
          world.legacy[legacyString.group(1)!] == legacyString.group(3);
      return legacyString.group(2) == '==' ? same : !same;
    }
    final regardCompare = RegExp(
      r"^regard\.(\w+)\s*(>=|<=|>|<|==)\s*(-?\d+)$",
    ).firstMatch(expr);
    if (regardCompare != null) {
      final trust =
          (world.regard[regardCompare.group(1)!]?['trust'] as int?) ?? 0;
      return _compareInt(
          trust, regardCompare.group(2)!, int.parse(regardCompare.group(3)!));
    }

    final flagString = RegExp(
      r"^flags\.(\w+)\s*==\s*'([^']*)'$",
    ).firstMatch(expr);
    if (flagString != null) {
      final key = flagString.group(1)!;
      final expected = flagString.group(2)!;
      return world.worldFlags[key] == expected;
    }

    // Numeric world flags: counters kept by the `world_add.<key>` effect,
    // e.g. how many heroines the hero is "together" with. A flag that is
    // unset, or not a number, counts as 0.
    final flagCompare = RegExp(
      r"^flags\.(\w+)\s*(>=|<=|>|<|==)\s*(-?\d+)$",
    ).firstMatch(expr);
    if (flagCompare != null) {
      final raw = world.worldFlags[flagCompare.group(1)!];
      final actual = raw is num ? raw.toInt() : 0;
      return _compareInt(
          actual, flagCompare.group(2)!, int.parse(flagCompare.group(3)!));
    }

    final invContains = RegExp(
      r"^inventory\.contains\('(.*)'\)$",
    ).firstMatch(expr);
    if (invContains != null) {
      final item = invContains.group(1)!;
      return character.inventory.contains(item);
    }

    // PROBLEM: a choice could promise "-15 Gold" yet still be offered to
    // a hero with less than 15 gold; applying the effect then created a
    // negative balance and let the player buy help they could not afford.
    // SOLUTION: expose the current gold balance to scene conditions, so
    // authored paid choices can be hidden unless the hero can pay them.
    final goldCompare = RegExp(
      r"^gold\s*(>=|<=|>|<|==)\s*(-?\d+)$",
    ).firstMatch(expr);
    if (goldCompare != null) {
      final op = goldCompare.group(1)!;
      final value = int.parse(goldCompare.group(2)!);
      return _compareInt(character.gold, op, value);
    }

    // PROBLEM: after adding Archetypes (Royal Heir, Vampire, Elf, etc),
    // scene writers needed a way to gate content on WHICH origin the
    // player picked, separate from world_flags (which are global/shared
    // across every playthrough) and separate from attribute checks
    // (which can be true for any build that rolls well, not just one
    // origin). SOLUTION: mirror the flags.<key> syntax but read from
    // CharacterState.originTags instead of WorldHistory.worldFlags.
    // Example usage in scene JSON: "origin.royal == true"
    final originBool = RegExp(
      r"^origin\.(\w+)\s*==\s*(true|false)$",
    ).firstMatch(expr);
    if (originBool != null) {
      final tag = originBool.group(1)!;
      final expected = originBool.group(2) == 'true';
      final actual = character.originTags.contains(tag);
      return actual == expected;
    }

    final attrCompare = RegExp(
      r"^attributes\.(\w+)\s*(>=|<=|>|<|==)\s*(\d+)$",
    ).firstMatch(expr);
    if (attrCompare != null) {
      final key = attrCompare.group(1)!;
      final op = attrCompare.group(2)!;
      final value = int.parse(attrCompare.group(3)!);
      final actual = character.attributes[key] ?? 0;
      return _compareInt(actual, op, value);
    }

    // PROBLEM (Story & Systems Bible, section 4): a single global honor
    // number can't represent a player who is simultaneously trusted by
    // common folk, feared by the crown, and notorious. SOLUTION: four
    // independent reputation tracks on CharacterState.reputation, each
    // checkable the same way attributes are, including negative values
    // (reputation can go below zero, unlike core stats).
    final reputationCompare = RegExp(
      r"^reputation\.(\w+)\s*(>=|<=|>|<|==)\s*(-?\d+)$",
    ).firstMatch(expr);
    if (reputationCompare != null) {
      final track = reputationCompare.group(1)!;
      final op = reputationCompare.group(2)!;
      final value = int.parse(reputationCompare.group(3)!);
      final actual = character.reputation[track] ?? 0;
      return _compareInt(actual, op, value);
    }

    // PROBLEM: reputation tracks above are PUBLIC (how strangers react
    // on first meeting) - the bible also calls for PRIVATE, per-NPC
    // trust that doesn't leak into public opinion (you can be forgiven
    // by one specific person you wronged while everyone else still
    // distrusts you). SOLUTION: CharacterState.npcTrust, keyed by the
    // npc_id values defined in lib/data/npcs.dart.
    final npcTrustCompare = RegExp(
      r"^npc\.(\w+)\.trust\s*(>=|<=|>|<|==)\s*(-?\d+)$",
    ).firstMatch(expr);
    if (npcTrustCompare != null) {
      final npcId = npcTrustCompare.group(1)!;
      final op = npcTrustCompare.group(2)!;
      final value = int.parse(npcTrustCompare.group(3)!);
      final actual = character.npcTrust[npcId] ?? 0;
      return _compareInt(actual, op, value);
    }

    // Per-NPC status (alive/dead/estranged/turned_enemy/...). Absence
    // from npcStatus means 'alive' - see CharacterState.npcStatus's doc
    // comment for why only CHANGED statuses need an entry.
    final npcStatusCompare = RegExp(
      r"^npc\.(\w+)\.status\s*(==|!=)\s*'([^']*)'$",
    ).firstMatch(expr);
    if (npcStatusCompare != null) {
      final npcId = npcStatusCompare.group(1)!;
      final expected = npcStatusCompare.group(3)!;
      final actual = character.npcStatus[npcId] ?? 'alive';
      // `!=` exists because the Tollkeeper's ending scene already used it:
      // unsupported, it hid all three "he is alive" choices and left a
      // living-Tollkeeper run with nothing to tap.
      return (actual == expected) == (npcStatusCompare.group(2) == '==');
    }

    // Unknown expression format - fail safe by hiding the content rather
    // than crashing the game. Check your JSON syntax against the
    // patterns documented above if a choice/variant is missing.
    return false;
  }

  static bool _compareInt(int actual, String op, int value) {
    switch (op) {
      case '>=':
        return actual >= value;
      case '<=':
        return actual <= value;
      case '>':
        return actual > value;
      case '<':
        return actual < value;
      case '==':
        return actual == value;
      default:
        return false;
    }
  }
}
