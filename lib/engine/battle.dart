import 'dart:math';

import '../data/enemies.dart';
import '../models/character_state.dart';
import 'dice_roller.dart';

/// What the enemy means to do this turn. Each has an answer:
/// guard a [heavy] blow or a [brace], strike through a [feint].
enum Intent { strike, heavy, brace, feint }

/// What the hero did, remembered so the enemy can learn the pattern.
enum HeroMove { strike, guard, flee }

/// One turn-based fight. It wounds the real hero, so losing is dying.
/// Each action is the hero's turn; unless the fight ended, the enemy
/// answers at once with the move it had already chosen ([intent]).
///
/// The enemy thinks. Before every turn it picks an intent, and the
/// cleverer it is ([Enemy.cunning]) the more often that pick is a
/// counter to what it expects the hero to do next, learned from what
/// the hero has done so far. The hero gets a [tell] each turn: a read
/// of the enemy's body, true when shown, hidden when the enemy is
/// too good for the hero's wits that turn.
class Battle {
  final CharacterState hero;
  final Enemy enemy;
  final Random _random;

  int enemyHp;
  bool fled = false;

  /// The enemy broke and ran. Counts as a win.
  bool routed = false;
  bool _guarding = false;
  bool _opening = false;

  /// A heavy blow parried or missed leaves the enemy off balance for one
  /// turn: it cannot set a guard, so the riposte the parry earned lands.
  /// A predicting enemy used to brace at once and waste it.
  bool staggered = false;
  final List<String> log = [];

  /// What the last action looked like, for the screen to animate:
  /// null = did not happen, 0 = missed, otherwise the damage.
  int turn = 0;
  int? lastDealt;
  int? lastTaken;
  bool lastCrit = false;

  /// What the enemy did on the turn just played (for its animation).
  Intent? lastIntent;

  /// The move the enemy has chosen for the coming turn.
  late Intent intent;

  /// True when the hero can see it coming; then [tell] names it.
  bool intentRead = true;
  String tell = '';

  /// A wounded beast stops being careful.
  bool frenzied = false;

  /// How many times the enemy has guessed the hero's move right.
  int outguessed = 0;
  bool _guessed = false;
  HeroMove? _guess;

  final List<HeroMove> _history = [];

  Battle({required this.hero, required this.enemy, Random? random})
      : _random = random ?? Random(),
        enemyHp = enemy.hp {
    log.add(enemy.intro);
    _plan();
  }

  bool get won => enemyHp <= 0 || routed;
  bool get lost => hero.healthCurrent <= 0;
  bool get over => won || lost || fled;

  /// "Halla Wend, Reckoner" is "Halla Wend" in the telling.
  String get _foe => enemy.name.split(',').first;

  /// Enemy damage in data is written on a small scale; heroes have 100
  /// health. At 1x a bandit landing every blow took a fifth of it, so no
  /// early fight could threaten anyone. Tuned by simulating 3000 fights
  /// per enemy. At 2x a playtester came out of a bandit fight 6 health
  /// down; at 2.5x a bandit costs a careful fighter about 15 and a
  /// swinger 25, a deserter a third of their blood, and the Legion or a
  /// gate patrol kills one in five who fight them well.
  static double damageScale = 2.5;

  int _d(int sides) => _random.nextInt(sides) + 1;
  int _mod(String attribute) =>
      attributeModifier(hero.attributes[attribute] ?? 10);
  int get _fighting => max(_mod('strength'), _mod('dexterity'));
  int get _insight => max(_mod('wisdom'), _mod('intelligence'));

  /// Hit on d20 + 2 (the hero is armed and has done this before) + the
  /// better of strength/dexterity. A guard taken last turn gives +4: you
  /// watched how they move. A braced enemy is harder to reach, one
  /// winding up a heavy blow is easier.
  void strike() {
    if (over) return;
    _begin(HeroMove.strike);
    final roll = _d(20);
    final total = roll +
        2 +
        _fighting +
        hero.gear((i) => i.hit) +
        (_opening ? 4 : 0) +
        (intent == Intent.heavy ? 2 : 0);
    final opened = _opening;
    _opening = false;
    final defense =
        enemy.defense + (intent == Intent.brace ? 4 : 0) - (frenzied ? 2 : 0);
    var missed = false;
    if (roll == 20 || total >= defense) {
      // A riposte: the hero watched the last blow come and knows where
      // the gap is. It hits harder, not only more surely.
      final riposte = opened ? 3 : 0;
      final honed = hero.inventory.any((i) => i.endsWith('Whetstone')) ? 1 : 0;
      var damage = max(1,
          _d(8) + 2 + _fighting + hero.gear((i) => i.damage) + riposte + honed);
      if (roll == 20) damage *= 2;
      lastCrit = roll == 20;
      enemyHp = max(0, enemyHp - damage);
      lastDealt = damage;
      log.add(roll == 20
          ? 'A clean opening. You hit for $damage.'
          : opened
              ? 'You go through the gap you saw. $damage.'
              : intent == Intent.heavy
                  ? 'You cut in under the wind-up for $damage.'
                  : 'You strike for $damage.');
    } else {
      missed = true;
      lastDealt = 0;
      log.add(intent == Intent.brace
          ? 'You swing into a set guard ($total against $defense). Nothing.'
          : 'You swing ($total against $defense) and miss.');
    }
    if (enemyHp <= 0) {
      log.add('$_foe goes down.');
    } else if (!_breaks()) {
      _enemyTurn(heroStruck: true, heroMissed: missed);
    }
  }

  /// Halves the next blow and sets up the next strike. Wasted on a feint.
  void guard() {
    if (over) return;
    _begin(HeroMove.guard);
    _guarding = true;
    _opening = true;
    log.add('You give ground and watch for an opening.');
    _enemyTurn(heroStruck: false, heroMissed: false);
  }

  /// Dexterity against the enemy's reach. Failing costs a free hit.
  void flee() {
    if (over) return;
    _begin(HeroMove.flee);
    final bonus = intent == Intent.brace ? 4 : 0;
    if (_d(20) + _mod('dexterity') + bonus >= 5 + enemy.attack) {
      fled = true;
      log.add('You break away and run.');
    } else {
      log.add('You turn to run. It was waiting for that.');
      _enemyTurn(heroStruck: false, heroMissed: false);
    }
  }

  void _begin(HeroMove move) {
    turn++;
    lastDealt = null;
    lastTaken = null;
    lastCrit = false;
    lastIntent = intent;
    _guessed = _guess != null && _guess == move;
    _history.add(move);
  }

  /// A coward with a third of his blood left stops being paid enough.
  bool _breaks() {
    if (enemy.nature != Nature.coward) return false;
    if (enemyHp * 3 > enemy.hp || _d(20) > 9) return false;
    routed = true;
    log.add(enemy.routLine ?? '$_foe breaks and runs.');
    return true;
  }

  void _enemyTurn({required bool heroStruck, required bool heroMissed}) {
    final move = intent;
    var attackBonus = enemy.attack + (frenzied ? 2 : 0);
    var scale = 1.0;
    var ignoresGuard = false;
    var attacks = true;

    switch (move) {
      case Intent.strike:
        break;
      case Intent.heavy:
        attackBonus += 2;
        scale = 1.75;
      case Intent.brace:
        // A set guard only bites when something runs onto it.
        if (heroStruck && heroMissed) {
          attackBonus += 3;
          log.add('$_foe was waiting behind that guard.');
        } else {
          attacks = false;
          lastTaken = null;
          log.add(heroStruck
              ? '$_foe gives a step and stays set.'
              : 'You circle each other. Nothing is spent.');
        }
      case Intent.feint:
        if (_guarding) {
          ignoresGuard = true;
          attackBonus += 2;
          _opening = false;
          log.add('A feint. Your guard goes to the wrong side.');
        } else {
          attackBonus -= 4;
          scale = 0.6;
        }
    }

    if (attacks) {
      final guarded = _guarding && !ignoresGuard;
      final total = _d(20) + attackBonus;
      final defense = 12 +
          _mod('dexterity') +
          hero.gear((i) => i.defense) +
          (guarded ? 3 : 0);
      if (total >= defense) {
        var damage = enemy.minDamage +
            _random.nextInt(enemy.maxDamage - enemy.minDamage + 1);
        damage = (damage * scale * damageScale).round();
        // A guard set for a heavy blow is a parry: the hero saw it
        // coming from the shoulder. Any other guard only softens.
        if (guarded) {
          damage =
              move == Intent.heavy ? (damage / 4).ceil() : (damage / 2).ceil();
        }
        damage = max(1, damage);
        if (guarded && move == Intent.heavy) staggered = true;
        hero.healthCurrent = max(0, hero.healthCurrent - damage);
        lastTaken = damage;
        log.add(switch (move) {
          Intent.heavy => guarded
              ? 'The big blow lands on your guard. $damage gets through.'
              : '$_foe puts everything into it. $damage.',
          Intent.feint when !_guarding =>
            'The feint finds you ready. It only clips you for $damage.',
          _ => '$_foe hits you for $damage.',
        });
      } else {
        lastTaken = 0;
        log.add(move == Intent.heavy
            ? 'The big blow goes past you and takes $_foe with it.'
            : '$_foe attacks and you turn it aside.');
        // A missed heavy blow leaves the enemy open and off balance.
        if (move == Intent.heavy) {
          _opening = true;
          staggered = true;
        }
      }
    }
    _guarding = false;

    if (lost) {
      log.add('You fall.');
      return;
    }
    if (_guessed) {
      outguessed++;
      if (outguessed == 2) {
        log.add(enemy.learnLine ?? '$_foe has your rhythm now. Change it.');
      }
    }
    if (!frenzied && enemy.nature == Nature.beast && enemyHp * 3 <= enemy.hp) {
      frenzied = true;
      log.add('$_foe is past caution now. Faster, and wide open.');
    }
    _plan();
  }

  /// What the hero is likely to do next: what they did after doing the
  /// same thing before, else what they do most.
  HeroMove? _predict() {
    if (_history.length < 2) return null;
    final last = _history.last;
    final after = <HeroMove, int>{};
    for (var i = 0; i < _history.length - 1; i++) {
      if (_history[i] == last) {
        after[_history[i + 1]] = (after[_history[i + 1]] ?? 0) + 1;
      }
    }
    final pool = after.isNotEmpty
        ? after
        : {
            for (final m in HeroMove.values)
              m: _history.where((h) => h == m).length,
          };
    HeroMove? best;
    var bestCount = 0;
    pool.forEach((move, count) {
      if (count > bestCount) {
        best = move;
        bestCount = count;
      }
    });
    return best;
  }

  /// Chooses the coming turn's move and what the hero can read of it.
  void _plan() {
    _guess = null;
    if (staggered) {
      // Recovering from its own swing: it can only lash out.
      staggered = false;
      intent = Intent.strike;
      intentRead = true;
      tell = _staggerTell;
      return;
    }
    if (frenzied) {
      intent = _d(4) == 1 ? Intent.heavy : Intent.strike;
    } else {
      final guess = _predict();
      // Cunning 0 never reads you; cunning 3 does three turns in four.
      if (guess != null && _d(4) <= enemy.cunning) {
        _guess = guess;
        intent = switch (guess) {
          HeroMove.guard => Intent.feint,
          // You swing after a guard with +4: meet it set.
          HeroMove.strike =>
            _opening || _d(3) == 1 ? Intent.brace : Intent.heavy,
          HeroMove.flee => Intent.strike,
        };
      } else {
        final weights = enemy.nature.habits;
        var pick = _random.nextInt(weights.values.fold(0, (a, b) => a + b));
        intent = Intent.strike;
        for (final entry in weights.entries) {
          if (pick < entry.value) {
            intent = entry.key;
            break;
          }
          pick -= entry.value;
        }
      }
    }
    // Reading a clever fighter takes wits; a beast hides nothing.
    intentRead = enemy.cunning == 0 ||
        _d(20) + _insight * 2 + 10 >= 8 + enemy.cunning * 4;
    tell = intentRead
        ? (enemy.tells[intent] ?? _defaultTells[intent]!)
        : (enemy.blankTell ?? 'You cannot read what comes next.');
  }

  static const _staggerTell =
      'Off balance from that swing, guard wide open. Now.';

  static const _defaultTells = {
    Intent.strike: 'Weight forward. A plain attack is coming.',
    Intent.heavy: 'The weapon goes back, high and slow. A heavy blow.',
    Intent.brace: 'Feet set, guard closed. Waiting for you to come in.',
    Intent.feint: 'The shoulders say one thing and the eyes another.',
  };
}
