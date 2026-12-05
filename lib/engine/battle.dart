import 'dart:math';

import '../data/enemies.dart';
import '../models/character_state.dart';
import 'dice_roller.dart';

/// One turn-based fight. It wounds the real hero, so losing is dying.
/// Each action is the hero's turn; unless the fight ended, the enemy
/// answers at once.
class Battle {
  final CharacterState hero;
  final Enemy enemy;
  final Random _random;

  int enemyHp;
  bool fled = false;
  bool _guarding = false;
  bool _opening = false;
  final List<String> log = [];

  /// What the last action looked like, for the screen to animate:
  /// null = did not happen, 0 = missed, otherwise the damage.
  int turn = 0;
  int? lastDealt;
  int? lastTaken;

  Battle({required this.hero, required this.enemy, Random? random})
      : _random = random ?? Random(),
        enemyHp = enemy.hp {
    log.add(enemy.intro);
  }

  bool get won => enemyHp <= 0;
  bool get lost => hero.healthCurrent <= 0;
  bool get over => won || lost || fled;

  int _d(int sides) => _random.nextInt(sides) + 1;
  int _mod(String attribute) =>
      attributeModifier(hero.attributes[attribute] ?? 10);
  int get _fighting => max(_mod('strength'), _mod('dexterity'));

  /// Hit on d20 + 2 (the hero is armed and has done this before) + the
  /// better of strength/dexterity. A guard taken last
  /// turn gives +4: you watched how they move.
  void strike() {
    if (over) return;
    _begin();
    final roll = _d(20);
    final total = roll +
        2 +
        _fighting +
        hero.gear((i) => i.hit) +
        (_opening ? 4 : 0);
    _opening = false;
    if (roll == 20 || total >= enemy.defense) {
      var damage =
          max(1, _d(8) + 2 + _fighting + hero.gear((i) => i.damage));
      if (roll == 20) damage *= 2;
      enemyHp = max(0, enemyHp - damage);
      lastDealt = damage;
      log.add(roll == 20
          ? 'A clean opening. You hit for $damage.'
          : 'You strike for $damage.');
    } else {
      lastDealt = 0;
      log.add('You swing ($total against ${enemy.defense}) and miss.');
    }
    if (won) {
      log.add('${enemy.name} goes down.');
    } else {
      _enemyTurn();
    }
  }

  /// Halves the next blow and sets up the next strike.
  void guard() {
    if (over) return;
    _begin();
    _guarding = true;
    _opening = true;
    log.add('You give ground and watch for an opening.');
    _enemyTurn();
  }

  /// Dexterity against the enemy's reach. Failing costs a free hit.
  void flee() {
    if (over) return;
    _begin();
    if (_d(20) + _mod('dexterity') >= 5 + enemy.attack) {
      fled = true;
      log.add('You break away and run.');
    } else {
      log.add('You turn to run. It was waiting for that.');
      _enemyTurn();
    }
  }

  void _begin() {
    turn++;
    lastDealt = null;
    lastTaken = null;
  }

  void _enemyTurn() {
    final total = _d(20) + enemy.attack;
    final defense = 12 +
        _mod('dexterity') +
        hero.gear((i) => i.defense) +
        (_guarding ? 3 : 0);
    if (total >= defense) {
      var damage =
          enemy.minDamage + _random.nextInt(enemy.maxDamage - enemy.minDamage + 1);
      if (_guarding) damage = (damage / 2).ceil();
      hero.healthCurrent = max(0, hero.healthCurrent - damage);
      lastTaken = damage;
      log.add('${enemy.name} hits you for $damage.');
    } else {
      lastTaken = 0;
      log.add('${enemy.name} attacks and you turn it aside.');
    }
    _guarding = false;
    if (lost) log.add('You fall.');
  }
}
