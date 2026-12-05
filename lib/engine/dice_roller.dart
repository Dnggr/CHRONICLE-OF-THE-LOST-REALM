import 'dart:math';

class StatCheckResult {
  final int roll;
  final int modifier;
  final int total;
  final int difficultyClass;
  final bool success;

  const StatCheckResult({
    required this.roll,
    required this.modifier,
    required this.total,
    required this.difficultyClass,
    required this.success,
  });
}

/// Attributes run 8-18; added raw to a d20 they beat every difficulty in
/// the game, so no check could fail. 10 is average (+0), every 2 points
/// above is +1.
int attributeModifier(int score) => ((score - 10) / 2).floor();

class DiceRoller {
  final Random _random;

  DiceRoller({Random? random}) : _random = random ?? Random();

  /// Rolls 1d20, adds [modifier] (an attribute score, or a derived
  /// modifier if you switch to D&D-style (score-10)/2 later), and
  /// compares to [difficultyClass].
  StatCheckResult check({
    required int modifier,
    required int difficultyClass,
  }) {
    final roll = _random.nextInt(20) + 1; // 1-20
    final total = roll + modifier;
    return StatCheckResult(
      roll: roll,
      modifier: modifier,
      total: total,
      difficultyClass: difficultyClass,
      success: total >= difficultyClass,
    );
  }
}
