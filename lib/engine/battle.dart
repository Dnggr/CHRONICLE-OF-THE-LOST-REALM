import 'dart:math';

import '../data/arts.dart';
import '../data/edges.dart';
import '../data/enemies.dart';
import '../data/items.dart';
import '../data/weapons.dart';
import '../models/character_state.dart';
import 'dice_roller.dart';

/// What the enemy means to do this turn. Each has an answer: guard a
/// [heavy] blow, break a [brace], strike through a [feint].
enum Intent { strike, heavy, brace, feint }

/// What the hero did, remembered so the enemy can learn the pattern.
enum HeroMove { strike, guard, crush, flee }

/// One thing that happened, in the order it happened. The rules decide a
/// whole turn at once; the arena plays it back beat by beat.
enum BeatKind {
  /// The hero's blow, the enemy's blow.
  heroBlow,
  foeBlow,
  heroGuard,
  foeBrace,

  /// The origin's art begins; any blows of it follow as [heroBlow]s.
  art,
  salve,

  /// Something out of the satchel; [Beat.note] is its name.
  supply,

  /// A rule of the enemy's, or of something the hero wears, showed
  /// itself. [Beat.note] is its name.
  quirk,
  charm,
  heroBleeds,
  foeBleeds,

  /// The enemy is off balance, or has no turn to take.
  stagger,
  frenzy,
  second,
  learned,
  rout,
  escape,
  caught,
  foeFalls,
  heroFalls,
}

enum Outcome {
  hit,
  miss,

  /// Swung into a set guard.
  braced,

  /// The hero's guard took some, or, against a heavy blow, nearly all.
  guarded,
  parried,
}

class Beat {
  final BeatKind kind;
  final Outcome outcome;

  /// Damage, or health given back.
  final int amount;
  final bool crit, riposte, ofArt;

  /// The slow blow that goes through a set guard; [finish] is a strike at
  /// somebody who cannot answer it.
  final bool crush, finish;
  final String? note;

  /// Right answers in a row, this one included.
  final int flow;

  /// The small art, which is staged quickly.
  final bool knack;
  final Intent? intent;

  /// Everything the screen shows, as it stood just after this.
  final int heroHp, foeHp, focus, lines;

  const Beat(
    this.kind, {
    this.outcome = Outcome.hit,
    this.amount = 0,
    this.crit = false,
    this.riposte = false,
    this.ofArt = false,
    this.crush = false,
    this.finish = false,
    this.note,
    this.flow = 0,
    this.knack = false,
    this.intent,
    required this.heroHp,
    required this.foeHp,
    required this.focus,
    required this.lines,
  });
}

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
///
/// Reading it well earns [focus]; three points of it buy the hero's
/// [art], the one thing only their origin can do.
class Battle {
  final CharacterState hero;
  final Enemy enemy;
  final Random _random;
  final Hold weapon;
  final Art art;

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

  /// The turn just played, in order.
  final List<Beat> beats = [];
  int turn = 0;

  static const focusMax = 3, knackCost = 2;
  int focus = 0;
  bool get artReady => focus >= focusMax;
  bool get knackReady => focus >= knackCost;
  Knack get knack => Knack.values[art.index];

  /// Turns left of each thing that lasts.
  int foeBleeding = 0, heroBleeding = 0, rage = 0, stone = 0;
  bool _slip = false, _usingKnack = false;
  bool _kneeling = false;
  bool _arrowReady;
  bool _usingArt = false;

  /// The fight's second half: see [Enemy.secondLine].
  bool second = false;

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

  /// Right answers in a row. Each past the first adds a point of damage,
  /// so reading well is worth more than any sword; one wrong answer and it
  /// is gone.
  int flow = 0;
  static const flowMax = 5;
  int get flowBonus => max(0, flow - 1);

  /// Silver a thief has had out of the hero's purse this fight.
  int stolen = 0;

  /// The guard of [Quirk.closedRanks] has been broken.
  bool ranksOpen = false;

  /// The hero is halfway through a slow blow.
  bool _exposed = false;
  bool _burns = false;
  bool _firstHit = true, _firstMiss = true, _savedOnce = false;
  bool _untouched = true;
  int _greatArts = 0;
  Intent? _lastIntent;

  /// What it is that goes on hurting the enemy.
  bool get foeBurns => _burns;

  /// How hard this player wants it.
  final Trial trial;

  /// What the hero did earlier that matters now.
  final List<Edge> edges;

  /// Where in its drill something that fights by the book is.
  int _form = 0;

  /// The hero's last move, for something that copies it. Null for anything
  /// that is not one of the four.
  HeroMove? _did;

  Battle(
      {required this.hero,
      required this.enemy,
      this.trial = Trial.fair,
      this.edges = const [],
      Random? random})
      : _random = random ?? Random(),
        weapon = Hold.of(hero.equipped['weapon']),
        art = Art.of(hero.originTags),
        _arrowReady = Hold.of(hero.equipped['weapon']) == Hold.bow,
        enemyHp = (enemy.hp * healthScale).round() {
    log.add(enemy.intro);
    log.add('${enemy.quirk.label}. ${enemy.quirk.rule}');
    focus = min(focusMax,
        (hero.has(Power.head) ? 1 : 0) + (hero.has(Power.hands) ? 1 : 0));
    for (final edge in edges) {
      enemyHp -= (enemyMax * edge.foe).round();
      focus = min(focusMax, focus + edge.focus);
      hero.mend(edge.heal);
    }
    _plan();
  }

  /// A Break stops this: a set guard, or a dragon with her breath half in.
  bool get _breakable =>
      intent == Intent.brace ||
      intent == Intent.heavy && enemy.quirk == Quirk.fire;

  int get enemyMax => (enemy.hp * healthScale).round();
  bool get won => enemyHp <= 0 || routed;
  bool get lost => hero.healthCurrent <= 0;
  bool get over => won || lost || fled;

  /// The next strike has the gap a guard found.
  bool get opening => _opening;

  /// "Halla Wend, Reckoner" is "Halla Wend" in the telling.
  String get _foe => enemy.name.split(',').first;

  /// Enemy damage and health in data are written on a small scale; heroes
  /// have 100 health. Tuned by playing 2000 fights per enemy (see
  /// tool/balance.dart): long enough to earn an art, a bandit costs a
  /// careful fighter about a tenth of their blood and a swinger a third,
  /// and the hard fights kill people who fight them badly.
  static double damageScale = 2.35;
  static double healthScale = 1.65;

  int _d(int sides) => _random.nextInt(sides) + 1;
  int _mod(String attribute) =>
      attributeModifier(hero.attributes[attribute] ?? 10);
  int get _fighting => max(_mod('strength'), _mod('dexterity'));
  int get _insight => max(_mod('wisdom'), _mod('intelligence'));

  void _beat(
    BeatKind kind, {
    String? line,
    Outcome outcome = Outcome.hit,
    int amount = 0,
    bool crit = false,
    bool riposte = false,
    Intent? intent,
    bool crush = false,
    bool finish = false,
    String? note,
  }) {
    if (line != null) log.add(line);
    beats.add(Beat(
      kind,
      outcome: outcome,
      amount: amount,
      crit: crit,
      riposte: riposte,
      ofArt: _usingArt,
      crush: crush,
      finish: finish,
      note: note,
      flow: flow,
      knack: _usingKnack,
      intent: intent,
      heroHp: hero.healthCurrent,
      foeHp: enemyHp,
      focus: focus,
      lines: log.length,
    ));
  }

  void _gain(int points) => focus = min(focusMax, focus + points);
  void _right() => flow = min(flowMax, flow + 1);
  void _wrong() => flow = 0;

  /// Something with a rule of its own did what it does.
  void _charm(Power power, String note, [String? line]) =>
      _beat(BeatKind.charm, note: note, line: line);
  void _quirk([String? line]) =>
      _beat(BeatKind.quirk, note: enemy.quirk.label, line: line);

  /// What good mail and a closed line take off a quick blow.
  int _turned(int damage) => max(
      1,
      damage -
          switch (enemy.quirk) {
            Quirk.mailed => 2,
            Quirk.closedRanks when !ranksOpen => 3,
            _ => 0,
          });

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
    // Somebody off balance cannot get out of the way.
    final finish = offBalance;
    final sure = _arrowReady || _kneeling || finish;
    final arrow = _arrowReady;
    _arrowReady = false;
    _kneeling = false;
    // An axe hooks a guard aside; light goes round it.
    final braced = intent == Intent.brace &&
        !const {Hold.axe, Hold.billhook, Hold.wand}.contains(weapon);
    final defense = enemy.defense + (braced ? 4 : 0) - (frenzied ? 2 : 0);
    final sharp = roll >= (weapon == Hold.dagger ? 18 : 20);
    var missed = false;
    if (sharp || sure || total >= defense) {
      // A riposte: the hero watched the last blow come and knows where
      // the gap is. It hits harder, not only more surely.
      final blade = weapon == Hold.sword || weapon == Hold.falchion;
      final riposte = opened ? (blade ? 6 : 3) : 0;
      if (opened || finish || intent == Intent.feint) _right();
      var damage = _turned(_damage() + riposte);
      if (finish) damage = (damage * 1.4).round();
      if (sharp) damage *= 2;
      _wound(damage);
      if (sharp || opened || intent == Intent.feint) _gain(1);
      _beat(BeatKind.heroBlow,
          amount: damage,
          crit: sharp,
          riposte: opened,
          finish: finish,
          intent: intent,
          line: finish
              ? 'It cannot get out of the way. $damage.'
              : sharp
                  ? 'A clean opening. You hit for $damage.'
                  : arrow
                      ? 'The first arrow goes where you were looking. $damage.'
                      : opened
                          ? 'You go through the gap you saw. $damage.'
                          : intent == Intent.heavy
                              ? 'You cut in under the wind-up for $damage.'
                              : intent == Intent.feint
                                  ? 'You go straight through the trick. $damage.'
                                  : 'You strike for $damage.');
      if (enemyHp > 0) {
        if (sharp && weapon == Hold.dagger) _bleedFoe(3);
        _touch(sharp);
        if (weapon == Hold.club && _d(4) == 1) {
          staggered = true;
          _beat(BeatKind.stagger, line: '$_foe is rocked by it.');
        }
      }
    } else {
      missed = true;
      if (braced) _wrong();
      _beat(BeatKind.heroBlow,
          outcome: braced ? Outcome.braced : Outcome.miss,
          intent: intent,
          line: braced
              ? 'You swing into a set guard ($total against $defense). Nothing.'
              : 'You swing ($total against $defense) and miss.');
      _lucky();
      _points();
    }
    if (!_ended()) _enemyTurn(heroStruck: true, heroMissed: missed);
  }

  /// What the hero's own edge leaves behind it.
  void _touch(bool sharp) {
    if (hero.has(Power.embers) || sharp && hero.has(Power.kindling)) {
      _burnFoe(2);
    }
    if (hero.has(Power.drinks)) {
      final back = hero.mend(2);
      if (back > 0) _charm(Power.drinks, '+$back');
    }
  }

  void _lucky() {
    if (_firstMiss && hero.has(Power.luck)) {
      _gain(1);
      _charm(Power.luck, 'for luck', 'The nail in your pocket is warm.');
    }
    _firstMiss = false;
  }

  /// Long steel: what a miss costs in a doorway full of points.
  void _points() {
    if (enemy.quirk != Quirk.longSteel || weapon.ranged) return;
    final loss = min(3, hero.healthCurrent - 1);
    if (loss <= 0) return;
    hero.healthCurrent -= loss;
    _quirk('You run onto the points. $loss.');
  }

  /// The slow one: everything behind one blow. It goes through a set guard
  /// and leaves the enemy off balance; against anything else it is easier
  /// to miss with, and easier to hit you during.
  void crush() {
    if (over) return;
    final into = _breakable;
    final fire = into && intent == Intent.heavy;
    _begin(HeroMove.crush);
    final roll = _d(20);
    final opened = _opening;
    _opening = false;
    // Into the fire is a promise: the right answer to the worst blow in
    // the game does not come down to a die.
    final sure = _kneeling || offBalance || fire;
    _kneeling = false;
    final total = roll +
        2 +
        _fighting +
        hero.gear((i) => i.hit) +
        (opened ? 4 : 0) +
        (into ? 5 : -3);
    final defense = enemy.defense - (frenzied ? 2 : 0);
    if (roll == 20 || sure || total >= defense) {
      if (into) {
        _right();
        ranksOpen = true;
      }
      var damage = ((_damage() + (opened ? 3 : 0)) * 1.5).round() +
          (hero.has(Power.breaker) ? 5 : 0) +
          (enemy.quirk == Quirk.slowTurner ? 4 : 0);
      if (enemy.quirk == Quirk.closedRanks && !ranksOpen) {
        damage = max(1, damage - 3);
      }
      if (roll == 20) damage = (damage * 1.6).round();
      _wound(damage);
      if (into) _gain(1);
      _beat(BeatKind.heroBlow,
          amount: damage,
          crit: roll == 20,
          riposte: opened,
          crush: true,
          intent: intent,
          line: fire
              ? 'You go in under the jaw, where it is soft. $damage.'
              : into
                  ? 'You go through the guard and whoever is behind it. $damage.'
                  : 'Slow, and all of you behind it. $damage.');
      if (enemyHp > 0) {
        if (hero.has(Power.rot)) _bleedFoe(4);
        _touch(roll == 20);
      }
      if (_ended()) return;
      if (into) {
        staggered = true;
        _beat(BeatKind.stagger,
            line: fire
                ? 'The fire goes back down. She chokes on it.'
                : "$_foe's guard is in pieces.");
        _close();
        return;
      }
      _exposed = true;
      _enemyTurn(heroStruck: true, heroMissed: false);
      return;
    }
    if (into) _wrong();
    _beat(BeatKind.heroBlow,
        outcome: into ? Outcome.braced : Outcome.miss,
        crush: true,
        intent: intent,
        line:
            'You put everything into it ($total against $defense), and it is not there.');
    _lucky();
    _points();
    _exposed = true;
    _enemyTurn(heroStruck: true, heroMissed: true);
  }

  int _damage() => max(
      1,
      _d(8) +
          2 +
          _fighting +
          hero.gear((i) => i.damage) +
          flowBonus +
          (_usingArt || _usingKnack ? (hero.has(Power.margins) ? 3 : 0) : 0) +
          (hero.has(Power.grudge) && hero.healthCurrent * 2 < hero.healthMax
              ? 3
              : 0) +
          (rage > 0 ? 4 : 0) +
          (hero.inventory.any((i) => i.endsWith('Whetstone')) ? 1 : 0));

  void _wound(int damage) {
    if (damage > 0) _untouched = false;
    enemyHp = max(0, enemyHp - damage);
  }

  /// Fire does not ask what a thing is made of.
  void _burnFoe(int turns) {
    foeBleeding = max(foeBleeding, turns);
    _burns = true;
  }

  void _bleedFoe(int turns) {
    if (enemy.bloodless) return;
    if (foeBleeding == 0) _burns = false;
    foeBleeding = max(foeBleeding, turns);
  }

  /// Down, or running: true when the enemy has no turn to take.
  bool _ended() {
    if (enemyHp <= 0) {
      _beat(BeatKind.foeFalls, line: '$_foe goes down.');
      return true;
    }
    return _breaks();
  }

  /// Halves the next blow and sets up the next strike. Wasted on a feint.
  void guard() {
    if (over) return;
    _begin(HeroMove.guard);
    _guarding = true;
    _opening = true;
    _beat(BeatKind.heroGuard,
        line: 'You give ground and watch for an opening.');
    _enemyTurn(heroStruck: false, heroMissed: false);
  }

  /// Dexterity against the enemy's reach. Failing costs a free hit.
  void flee() {
    if (over) return;
    _begin(HeroMove.flee);
    final bonus = intent == Intent.brace ? 4 : 0;
    if (_d(20) + _mod('dexterity') + bonus + (hero.has(Power.light) ? 6 : 0) >=
        5 + enemy.attack) {
      fled = true;
      _beat(BeatKind.escape, line: 'You break away and run.');
    } else {
      _beat(BeatKind.caught, line: 'You turn to run. It was waiting for that.');
      _enemyTurn(heroStruck: false, heroMissed: false);
    }
  }

  void salve() => use(Items.salve);

  /// Something out of the satchel. It costs the turn, taken half behind a
  /// guard, except where what it does is stop the enemy having one.
  void use(String item) {
    if (over || hero.carries(item) == 0 || !Items.supplies.contains(item)) {
      return;
    }
    _begin(null);
    if (item == Items.salve) {
      final sour = enemy.quirk == Quirk.sourBite;
      final healed = hero.useSalve(part: sour ? 0.5 : 1);
      heroBleeding = 0;
      _beat(BeatKind.salve,
          amount: healed,
          note: item,
          line: sour
              ? 'It stings, and only half of it takes. $healed health back.'
              : 'You get the lid off with your teeth. $healed health back.');
      _guarding = true;
      _enemyTurn(heroStruck: false, heroMissed: false);
      return;
    }
    hero.inventory.remove(item);
    switch (item) {
      case Items.root:
        _gain(2);
        _beat(BeatKind.supply,
            note: item, line: 'It tastes like a slap. Everything is clear.');
        _guarding = true;
        _enemyTurn(heroStruck: false, heroMissed: false);
      case Items.oil:
        final damage = 7 + _d(4);
        _wound(damage);
        _burnFoe(3);
        _beat(BeatKind.supply,
            note: item,
            amount: damage,
            line: 'The flask breaks, and catches. $damage.');
        if (!_ended()) _enemyTurn(heroStruck: false, heroMissed: false);
      case Items.lime:
        staggered = true;
        _beat(BeatKind.supply,
            note: item,
            line: 'White, full in the face. $_foe is blind with it.');
        _close();
      case Items.smoke:
        _beat(BeatKind.supply,
            note: item, line: 'The road goes away, and you go with it.');
        fled = true;
        _beat(BeatKind.escape);
    }
  }

  /// The origin's own move. Never misses; the elf's three may.
  void useArt() {
    if (over || !artReady) return;
    _begin(null);
    focus = 0;
    _usingArt = true;
    _opening = false;
    // Halla Wend has a page for it.
    final known = enemy.quirk == Quirk.ledger && _greatArts > 0;
    _greatArts++;
    final power = known ? _damage() ~/ 2 : _damage();
    var loses = false;

    void hit(int damage, String line) {
      _wound(damage);
      _beat(BeatKind.heroBlow, amount: damage, intent: intent, line: line);
    }

    _beat(BeatKind.art, line: '${art.label}.');
    if (known) _quirk('She has a page for that one. It does half.');
    switch (art) {
      case Art.wanderer:
        hit(power + 4, 'You were never where it was looking. ${power + 4}.');
        _slip = true;
      case Art.civilian:
        final missing = hero.healthMax - hero.healthCurrent;
        final damage = power + 3 + missing ~/ 8;
        hit(damage, 'You have had worse winters than this. $damage.');
        hero.healthCurrent = min(hero.healthMax, hero.healthCurrent + 12);
        _beat(BeatKind.salve, amount: 12, line: 'You are still here. 12 back.');
      case Art.royalHeir:
        hit(max(1, power ~/ 2),
            'You say one word, in the voice you were raised to. $_foe obeys it before thinking.');
        loses = true;
        _kneeling = true;
        _opening = true;
      case Art.elf:
        for (var i = 0; i < 3 && enemyHp > 0; i++) {
          if (_d(20) + 5 + _fighting + hero.gear((i) => i.hit) >=
              enemy.defense) {
            final damage = max(2, (_damage() * 0.62).round());
            hit(damage, '${const ['One', 'Two', 'Three'][i]}. $damage.');
          } else {
            _beat(BeatKind.heroBlow, outcome: Outcome.miss, intent: intent);
          }
        }
      case Art.dwarf:
        hit(power + 3, 'You hit it the way you would hit rock. ${power + 3}.');
        stone = 2;
      case Art.vampire:
        final damage = power + 3;
        hit(damage, 'You open the wound and do not look away. $damage.');
        final drunk = min(damage, hero.healthMax - hero.healthCurrent);
        hero.healthCurrent += drunk;
        _beat(BeatKind.salve,
            amount: drunk,
            line: 'It tastes of iron and other people\'s years. $drunk back.');
      case Art.mercenary:
        hit(power, 'Dirt in the eyes, then the blade. $power.');
        _bleedFoe(4);
        loses = true;
      case Art.orc:
        rage = 4;
        hit(power, 'You tell it the names of your dead, loudly. $power.');
      case Art.demon:
        final damage = power + 8;
        hit(damage, 'What lives behind your eyes puts a hand out. $damage.');
        _burnFoe(2);
        hero.healthCurrent = max(1, hero.healthCurrent - 6);
        _beat(BeatKind.heroBleeds, amount: 6);
    }
    _usingArt = false;
    if (_ended()) return;
    if (loses) {
      staggered = true;
      _beat(BeatKind.stagger, line: '$_foe has lost its turn.');
      _close();
    } else {
      _enemyTurn(heroStruck: true, heroMissed: false);
    }
  }

  /// The origin's small art: two points, mostly a way to live through
  /// this turn or make the next one better.
  void useKnack() {
    if (over || !knackReady) return;
    _begin(null);
    focus -= knackCost;
    _usingKnack = true;
    _beat(BeatKind.art, line: '${knack.label}.');
    final opened = _opening;
    _opening = false;
    void hit(int damage, String line) {
      _wound(damage);
      _beat(BeatKind.heroBlow, amount: damage, intent: intent, line: line);
    }

    void mend(int points, String line) {
      final back = min(points, hero.healthMax - hero.healthCurrent);
      hero.healthCurrent += back;
      _beat(BeatKind.salve, amount: back, line: '$line $back back.');
    }

    switch (knack) {
      case Knack.wanderer:
        final damage = max(2, _damage() ~/ 2);
        hit(damage, 'You go past it, and leave it something. $damage.');
        _slip = true;
        _opening = true;
      case Knack.civilian:
        mend(14, 'In through the nose. You have done this in worse weather.');
        _guarding = true;
        _opening = true;
      case Knack.royalHeir:
        rage = 4;
        _guarding = true;
        _opening = true;
        _beat(BeatKind.heroGuard, line: 'You look at it as if it were late.');
      case Knack.elf:
        final damage = max(2, _damage() * 3 ~/ 4);
        hit(damage, 'It does not feel the cut yet. $damage.');
        _bleedFoe(4);
        _guarding = true;
      case Knack.dwarf:
        stone = 3;
        _opening = opened;
      case Knack.vampire:
        _slip = true;
        mend(7, 'Its fear is thin, but it is warm.');
      case Knack.mercenary:
        final damage = max(2, _damage() * 3 ~/ 4);
        _guarding = true;
        hit(damage, 'You fight like somebody who was paid to. $damage.');
        staggered = true;
        if (enemyHp > 0) {
          _beat(BeatKind.stagger, line: '$_foe is on one knee.');
        }
      case Knack.orc:
        final damage = _damage();
        hit(damage, 'You tell it whose child you are. $damage.');
        _guarding = true;
      case Knack.demon:
        final damage = max(2, _damage() ~/ 2);
        hit(damage, 'You open your hand, and blow. $damage.');
        _burnFoe(3);
    }
    _usingKnack = false;
    if (_ended()) return;
    _enemyTurn(heroStruck: false, heroMissed: false);
  }

  void _begin(HeroMove? move) {
    turn++;
    beats.clear();
    _guessed = _guess != null && _guess == move;
    if (move != null) _history.add(move);
    _did = move;
    _exposed = false;
    _untouched = true;
  }

  /// A coward with a third of his blood left stops being paid enough.
  bool _breaks() {
    if (enemy.nature != Nature.coward) return false;
    final bearing = hero.has(Power.bearing);
    if (enemyHp * (bearing ? 2 : 3) > enemyMax || _d(20) > (bearing ? 13 : 9)) {
      return false;
    }
    routed = true;
    _beat(BeatKind.rout, line: enemy.routLine ?? '$_foe breaks and runs.');
    return true;
  }

  void _enemyTurn({required bool heroStruck, required bool heroMissed}) {
    final move = intent;
    final twice = second && move == Intent.strike;
    var attackBonus = enemy.attack +
        (frenzied ? 2 : 0) +
        (second ? 1 : 0) -
        (rage > 0 ? 3 : 0) -
        (staggered ? 4 : 0) +
        (_exposed ? 3 : 0);
    var scale = twice ? 0.62 : 1.0;
    var ignoresGuard = false;
    var attacks = true;

    switch (move) {
      case Intent.strike:
        break;
      case Intent.heavy:
        attackBonus += 2;
        scale = 1.75;
        // Held off at the length of the shaft.
        if (heroStruck &&
            !heroMissed &&
            (weapon == Hold.spear || weapon == Hold.halberd)) {
          scale = 0.9;
        }
      case Intent.brace:
        // A set guard only bites when something runs onto it.
        if (heroStruck && heroMissed && !weapon.ranged) {
          attackBonus += 3;
          log.add('$_foe was waiting behind that guard.');
        } else {
          attacks = false;
          _beat(BeatKind.foeBrace,
              intent: move,
              line: heroStruck
                  ? '$_foe gives a step and stays set.'
                  : 'You circle each other. Nothing is spent.');
        }
      case Intent.feint:
        if (_guarding) {
          ignoresGuard = true;
          attackBonus += 2;
          _opening = false;
          _wrong();
          log.add('A feint. Your guard goes to the wrong side.');
        } else {
          attackBonus -= 4;
          scale = 0.6;
        }
    }

    if (attacks) {
      for (var i = 0; i < (twice ? 2 : 1) && !lost && enemyHp > 0; i++) {
        _foeBlow(move, attackBonus, scale, ignoresGuard, again: i > 0);
      }
    }
    _guarding = false;

    if (lost) {
      _beat(BeatKind.heroFalls, line: 'You fall.');
      return;
    }
    if (_guessed) {
      outguessed++;
      if (outguessed == 2) {
        _beat(BeatKind.learned,
            line: enemy.learnLine ?? '$_foe has your rhythm now. Change it.');
      }
    }
    _close();
  }

  void _foeBlow(Intent move, int attackBonus, double scale, bool ignoresGuard,
      {required bool again}) {
    final guarded = _guarding && !ignoresGuard;
    final roll = _d(20);
    final total = roll + attackBonus;
    final defense = 12 +
        _mod('dexterity') +
        hero.gear((i) => i.defense) +
        (guarded ? 3 : 0);
    void turnedOnGuard() {
      _right();
      if (hero.has(Power.mercy)) {
        final back = hero.mend(3);
        if (back > 0) _charm(Power.mercy, '+$back');
      }
      if (hero.has(Power.answering)) {
        _wound(2);
        _charm(Power.answering, 'answered', 'The plates bite back for 2.');
      }
      if (enemy.quirk == Quirk.faintHearts) {
        _wound(3);
        _quirk('The front rank looks at that, and thinks of home. 3.');
      }
    }

    if (_slip || total < defense) {
      final slipped = _slip;
      _slip = false;
      // A missed heavy blow leaves the enemy open and off balance.
      if (move == Intent.heavy) {
        _opening = true;
        staggered = true;
      }
      if (guarded) _gain(1);
      final right = guarded;
      _beat(BeatKind.foeBlow,
          outcome: guarded ? Outcome.guarded : Outcome.miss,
          intent: move,
          line: slipped
              ? 'It cuts the air where you were.'
              : move == Intent.heavy
                  ? 'The big blow goes past you and takes ${_foe.replaceFirst(RegExp('^The '), 'the ')} with it.'
                  : again
                      ? 'The second one you see coming.'
                      : '$_foe attacks and you turn it aside.');
      if (right) turnedOnGuard();
      return;
    }
    var damage = enemy.minDamage +
        _random.nextInt(enemy.maxDamage - enemy.minDamage + 1);
    damage = (damage * scale * damageScale * trial.hurt).round() + _extraHurt();
    if (move == Intent.heavy && hero.has(Power.padded)) {
      damage = (damage * 0.75).round();
    }
    // A coat that a trick cannot get all the way round.
    if (ignoresGuard && hero.has(Power.steady)) damage = (damage / 2).ceil();
    // A guard set for a heavy blow is a parry: the hero saw it
    // coming from the shoulder. Any other guard only softens.
    final flame = move == Intent.heavy && enemy.quirk == Quirk.fire;
    final parried = guarded && move == Intent.heavy && !flame;
    if (guarded) {
      damage = (damage /
              (parried
                  ? 4
                  : weapon == Hold.staff
                      ? 3
                      : 2) *
              (hero.has(Power.wall) ? 0.67 : 1))
          .ceil();
    }
    final stony = stone > 0;
    if (stony) {
      damage = (damage / 4).ceil();
      stone--;
    }
    final glanced = _firstHit && !guarded && hero.has(Power.glancing);
    if (glanced) {
      damage = (damage / 2).ceil();
    }
    _firstHit = false;
    damage = max(1, damage);
    String? saved;
    if (damage >= hero.healthCurrent && !_savedOnce) {
      if (hero.has(Power.door) || hero.has(Power.homeward)) {
        _savedOnce = true;
        damage = hero.healthCurrent - 1;
        saved = hero.has(Power.door)
            ? 'The hinge in your hand goes cold, and shuts. Not yet.'
            : 'Red wool, three knots, for getting home. You are still standing.';
      }
    }
    // On the gentle road nobody dies of one mistake.
    if (damage >= hero.healthCurrent &&
        !_savedOnce &&
        trial == Trial.gentle &&
        hero.healthCurrent > 1) {
      _savedOnce = true;
      damage = hero.healthCurrent - 1;
    }
    if (parried) staggered = true;
    if (guarded) _gain(parried ? 2 : 1);
    hero.healthCurrent = max(0, hero.healthCurrent - damage);
    // Cleanest hits only: a heavy blow, or a trick that worked.
    final opened = enemy.bleeds &&
        !guarded &&
        !stony &&
        !hero.has(Power.sealed) &&
        (move == Intent.heavy || ignoresGuard || roll == 20);
    if (opened && !lost) heroBleeding = hero.has(Power.leather) ? 1 : 3;
    if (!guarded && move != Intent.strike) _wrong();
    _beat(BeatKind.foeBlow,
        amount: damage,
        outcome: parried
            ? Outcome.parried
            : guarded || stony
                ? Outcome.guarded
                : Outcome.hit,
        intent: move,
        line: stony
            ? 'It finds you, and finds stone. $damage.'
            : switch (move) {
                Intent.heavy when flame => guarded
                    ? 'You get behind your arm. The fire goes round it. $damage.'
                    : 'Fire. $damage.',
                Intent.heavy => parried
                    ? 'You turn the big blow. $damage gets through.'
                    : '$_foe puts everything into it. $damage.',
                Intent.feint when !_guarding =>
                  'The feint finds you ready. It only clips you for $damage.',
                _ => again
                    ? 'And again, before you are set. $damage.'
                    : '$_foe hits you for $damage.',
              });
    if (glanced) _charm(Power.glancing, 'glances off');
    if (saved != null) {
      _charm(
          hero.has(Power.door) ? Power.door : Power.homeward, 'not yet', saved);
    }
    if (lost) return;
    if (guarded) turnedOnGuard();
    if (parried) {
      if (hero.has(Power.duellist)) {
        _wound(4);
        _charm(
            Power.duellist, 'answered', 'Your edge goes back along theirs. 4.');
      }
    }
    if (ignoresGuard && enemy.quirk == Quirk.lightFingers && hero.gold > 0) {
      final taken = min(hero.gold, 2 + _d(3));
      hero.gold -= taken;
      stolen += taken;
      _quirk('Something is lighter. He has $taken of your silver.');
    }
  }

  /// What the enemy's own rule adds to a blow that lands.
  int _extraHurt() =>
      switch (enemy.quirk) {
        Quirk.bloodScent when heroBleeding > 0 => 3,
        Quirk.opportunist when hero.healthCurrent * 2 < hero.healthMax => 3,
        Quirk.desperate => 4 * (enemyMax - enemyHp) ~/ enemyMax,
        _ => 0,
      } -
      (enemy.nature == Nature.beast && hero.has(Power.pelt) ? 3 : 0);

  /// The fight is won: whatever a thief had is back, if he fell with it.
  int reclaim() {
    final back = routed ? 0 : stolen;
    hero.gold += back;
    stolen = 0;
    return back;
  }

  /// The end of a turn: wounds run, moods change, the enemy thinks.
  void _close() {
    // Something hurt the enemy while it was having its turn.
    if (enemyHp <= 0) {
      _beat(BeatKind.foeFalls, line: '$_foe goes down.');
      return;
    }
    if (enemy.quirk == Quirk.tireless &&
        _untouched &&
        foeBleeding == 0 &&
        enemyHp < enemyMax) {
      final back = min(3, enemyMax - enemyHp);
      enemyHp += back;
      _quirk('It stands there, and there is less wrong with it. $back.');
    }
    if (foeBleeding > 0) {
      foeBleeding--;
      final loss = _burns ? 3 : 2;
      _wound(loss);
      _beat(BeatKind.foeBleeds, amount: loss);
      if (enemyHp <= 0) {
        _beat(BeatKind.foeFalls,
            line: '$_foe looks down at the wound, and goes down after it.');
        return;
      }
    }
    if (heroBleeding > 0) {
      // Running blood weakens; it never finishes anyone.
      final loss = min(3, hero.healthCurrent - 1);
      heroBleeding--;
      if (loss > 0) {
        hero.healthCurrent -= loss;
        _beat(BeatKind.heroBleeds,
            amount: loss,
            line: heroBleeding == 0 ? 'The bleeding slows, and stops.' : null);
      }
    }
    if (rage > 0) rage--;
    if (!frenzied && enemy.nature == Nature.beast && enemyHp * 3 <= enemyMax) {
      frenzied = true;
      _beat(BeatKind.frenzy,
          line: '$_foe is past caution now. Faster, and wide open.');
    }
    if (!second && enemy.secondLine != null && enemyHp * 2 <= enemyMax) {
      second = true;
      _form = 0;
      staggered = false;
      _beat(BeatKind.second, line: enemy.secondLine);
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

  Intent _habit() {
    final weights = enemy.nature.habits;
    var pick = _random.nextInt(weights.values.fold(0, (a, b) => a + b));
    for (final entry in weights.entries) {
      if (pick < entry.value) return entry.key;
      pick -= entry.value;
    }
    return Intent.strike;
  }

  /// Chooses the coming turn's move and what the hero can read of it.
  void _plan() {
    _choose();
    _lastIntent = intent;
  }

  void _choose() {
    _guess = null;
    if (staggered) {
      // Recovering from its own swing: it can only lash out.
      staggered = false;
      intent = Intent.strike;
      intentRead = true;
      offBalance = true;
      tell = _staggerTell;
      return;
    }
    offBalance = false;
    if (frenzied) {
      intent = _d(4) == 1 ? Intent.heavy : Intent.strike;
    } else if (enemy.quirk == Quirk.drill) {
      const forms = [
        Intent.strike,
        Intent.heavy,
        Intent.brace,
        Intent.feint,
      ];
      final at = _form++ % 4;
      intent = forms[second ? 3 - at : at];
    } else if (enemy.quirk == Quirk.mirror && turn > 0 && !second) {
      intent = switch (_did) {
        HeroMove.strike || HeroMove.flee => Intent.strike,
        HeroMove.guard => Intent.brace,
        HeroMove.crush => Intent.heavy,
        null => Intent.feint,
      };
      // Two people behind their guards would stand there for ever.
      if (intent == Intent.brace && _lastIntent == Intent.brace) {
        intent = Intent.feint;
      }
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
          // A slow blow is beaten by a quick one.
          HeroMove.crush || HeroMove.flee => Intent.strike,
        };
      } else {
        intent = _habit();
      }
      if (enemy.quirk == Quirk.restless) {
        while (intent == _lastIntent) {
          intent = _habit();
        }
      }
    }
    // Reading a clever fighter takes wits; a beast hides nothing.
    intentRead = enemy.cunning == 0 ||
        _d(20) +
                _insight * 2 +
                10 +
                trial.read +
                (hero.has(Power.names) ? 5 : 0) >=
            // In its second wind it stops showing you things.
            8 + enemy.cunning * 4 + (second ? 4 : 0);
    tell = intentRead
        ? (enemy.tells[intent] ?? _defaultTells[intent]!)
        : (enemy.blankTell ?? 'You cannot read what comes next.');
  }

  /// The coming turn is one it takes off balance.
  bool offBalance = false;

  static const _staggerTell = 'Off balance from that, guard wide open. Now.';

  static const _defaultTells = {
    Intent.strike: 'Weight forward. A plain attack is coming.',
    Intent.heavy: 'The weapon goes back, high and slow. A heavy blow.',
    Intent.brace: 'Feet set, guard closed. Waiting for you to come in.',
    Intent.feint: 'The shoulders say one thing and the eyes another.',
  };
}
