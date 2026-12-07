import 'dart:math';

import 'package:flutter/material.dart' hide Intent;
import 'package:provider/provider.dart';

import '../../engine/battle.dart';
import '../../engine/game_controller.dart';
import '../effects.dart';
import '../pictures.dart';
import '../../engine/audio.dart';
import '../pixel.dart';
import '../sprites.dart';

/// The fight, drawn with the same boxes as the story: both fighters in
/// an arena, two health bars, the last few lines of what happened, and
/// three things to do.
class BattleScreen extends StatefulWidget {
  final Battle battle;
  const BattleScreen({super.key, required this.battle});

  @override
  State<BattleScreen> createState() => _BattleScreenState();
}

class _BattleScreenState extends State<BattleScreen>
    with TickerProviderStateMixin {
  /// One exchange: the hero's move plays in the first half, the enemy's
  /// answer in the second.
  late final _exchange = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 760), value: 1);
  late final _breath = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 1400));
  int _shownTurn = 0;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.of(context).disableAnimations) {
      _breath.stop();
    } else if (!_breath.isAnimating) {
      _breath.repeat(reverse: true);
    }
  }

  /// Sounds land on the exchange's beats (760ms): the hero's blade
  /// connects about a sixth of the way in, the enemy's answer past half.
  void _soundExchange(Battle battle) {
    const heroBeat = Duration(milliseconds: 120);
    const foeBeat = Duration(milliseconds: 460);
    final dealt = battle.lastDealt;
    final taken = battle.lastTaken;
    if (battle.fled) {
      Audio.play(Sfx.flee);
    } else if (dealt == null) {
      Audio.play(Sfx.guard);
    } else {
      Audio.play(Sfx.swing, volume: 0.8);
      Audio.later(
          heroBeat,
          dealt == 0
              ? Sfx.miss
              : battle.lastCrit
                  ? Sfx.crit
                  : Sfx.hit);
    }
    if (taken != null) {
      Audio.later(
          foeBeat,
          taken == 0
              ? Sfx.clang
              : battle.lastIntent == Intent.heavy
                  ? Sfx.heavy
                  : Sfx.hurt);
    }
    if (battle.won) {
      Audio.later(const Duration(milliseconds: 800), Sfx.victory);
    } else if (battle.lost) {
      Audio.later(const Duration(milliseconds: 800), Sfx.defeat);
    }
  }

  @override
  void dispose() {
    _exchange.dispose();
    _breath.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final battle = widget.battle;
    final c = Px.of(context);
    final controller = context.read<GameController>();
    final hero = battle.hero;
    final lines = battle.log.length > 4
        ? battle.log.sublist(battle.log.length - 4)
        : battle.log;

    if (battle.turn != _shownTurn) {
      _shownTurn = battle.turn;
      if (!MediaQuery.of(context).disableAnimations) {
        _exchange.forward(from: 0);
      }
      _soundExchange(battle);
    }

    return Scaffold(
      body: SafeArea(
        child: AnimatedBuilder(
          animation: _exchange,
          builder: (context, child) {
            // The whole screen jolts when the hero is hit, harder for a
            // heavy blow, and flashes white on a perfect strike.
            final t = _exchange.value;
            final hit = (battle.lastTaken ?? 0) > 0 && t > 0.55 && t < 0.8;
            final heavy = battle.lastIntent == Intent.heavy;
            final crit = battle.lastCrit && t > 0.16 && t < 0.3;
            return Stack(
              fit: StackFit.passthrough,
              children: [
                Transform.translate(
                  offset: hit
                      ? Offset(sin(t * 90) * (heavy ? 10 : 5),
                          heavy ? cos(t * 70) * 4 : 0)
                      : Offset.zero,
                  child: child,
                ),
                if (crit)
                  Positioned.fill(
                    child: IgnorePointer(
                      child:
                          ColoredBox(color: Px.vellum.withValues(alpha: 0.55)),
                    ),
                  ),
                if (hit)
                  Positioned.fill(
                    child: IgnorePointer(
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          border: Border.all(
                            color: Px.oxblood.withValues(alpha: 0.7),
                            width: heavy ? 14 : 8,
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            );
          },
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                PxBox(
                  fill: Px.oxblood,
                  border: c.text,
                  child: _Bar(
                    name: battle.enemy.name,
                    current: battle.enemyHp,
                    max: battle.enemy.hp,
                    color: battle.frenzied ? Px.gold : Px.vellum,
                    text: Px.vellum,
                    tag: battle.frenzied
                        ? 'FRENZIED'
                        : battle.outguessed >= 2
                            ? 'KNOWS YOUR RHYTHM'
                            : null,
                  ),
                ),
                const SizedBox(height: 12),
                PxBox(
                  fill: c.panel,
                  border: c.text,
                  padding: EdgeInsets.zero,
                  child: SizedBox(
                    height: 150,
                    child: AnimatedBuilder(
                      animation: Listenable.merge([_exchange, _breath]),
                      builder: (context, _) => _Arena(
                        battle: battle,
                        t: _exchange.value,
                        breath: _breath.value,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                if (!battle.over)
                  _Tell(
                    key: ValueKey(battle.turn),
                    battle: battle,
                    breath: _breath,
                  ),
                const SizedBox(height: 10),
                Expanded(
                  child: PxBox(
                    fill: c.panel,
                    border: c.text,
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.end,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final (i, line) in lines.indexed)
                          Flexible(
                            child: Padding(
                              padding: const EdgeInsets.only(top: 6),
                              child: Text(
                                line,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: Px.body(
                                  15,
                                  i == lines.length - 1 ? c.text : c.muted,
                                  height: 1.35,
                                ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                PxBox(
                  fill: c.panel,
                  border: c.text,
                  child: Row(
                    children: [
                      Portrait(hero.portraitId, size: 44),
                      const SizedBox(width: 10),
                      Expanded(
                        child: _Bar(
                          name: hero.name,
                          current: hero.healthCurrent,
                          max: hero.healthMax,
                          color: Px.verdigris,
                          text: c.text,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 10),
                if (battle.over)
                  _Action(
                    label: battle.lost
                        ? 'The road ends here'
                        : battle.won
                            ? 'Catch your breath and go on'
                            : 'Keep running',
                    hint: null,
                    fill: Px.gold,
                    onTap: controller.finishBattle,
                  )
                else ...[
                  _Action(
                    label: 'Strike',
                    hint:
                        'Attack. Cuts through a feint. Weak into a set guard.',
                    fill: c.panel,
                    onTap: () => controller.battleAct((b) => b.strike()),
                  ),
                  _Action(
                    label: 'Guard',
                    hint:
                        'Halve a blow and set up your strike. A feint beats it.',
                    fill: c.panel,
                    onTap: () => controller.battleAct((b) => b.guard()),
                  ),
                  _Action(
                    label: 'Flee',
                    hint: 'Try to run. If it fails, you are hit.',
                    fill: c.panel,
                    onTap: () => controller.battleAct((b) => b.flee()),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Both fighters on a ground line. [t] runs 0..1 across one exchange.
class _Arena extends StatelessWidget {
  final Battle battle;
  final double t;
  final double breath;
  const _Arena({
    required this.battle,
    required this.t,
    required this.breath,
  });

  static const _backdrop = {
    'wolf': 'wild',
    'blight_hound': 'wild',
    'sea_raider': 'coast',
    'legion_soldier': 'night',
    'hungry_levyman': 'night',
    'gate_patrol': 'night',
    'palace_halberdiers': 'night',
    'lamp_mob': 'night',
  };

  /// 0 -> 1 -> 0 across [from]..[to]: out and back.
  double _pulse(double from, double to) {
    if (t <= from || t >= to) return 0;
    return sin((t - from) / (to - from) * pi);
  }

  @override
  Widget build(BuildContext context) {
    const pixel = 3.5;
    final hero = Fighters.hero;
    final foe = Fighters.byEnemy[battle.enemy.id] ?? Fighters.hero;
    final dealt = battle.lastDealt;
    final taken = battle.lastTaken;
    final heroMove = dealt == null ? 0.0 : _pulse(0, 0.4);
    final foeMove = taken == null ? 0.0 : _pulse(0.45, 0.85);
    final foeHurt = (dealt ?? 0) > 0 && t > 0.15 && t < 0.4;
    final heroHurt = (taken ?? 0) > 0 && t > 0.6 && t < 0.85;
    // What it is about to do shows in how it stands, if you can read it.
    final next =
        battle.over || !battle.intentRead || t < 1 ? null : battle.intent;
    final windup = next == Intent.heavy ? breath * 6 : 0.0;
    final crouch = next == Intent.brace ? 3.0 : 0.0;
    final sway = next == Intent.feint ? sin(breath * pi * 2) * 4 : 0.0;

    // Hits land in the whole arena: it shakes on a heavy blow taken or a
    // critical given, and whoever is struck is knocked back a step.
    final still = MediaQuery.of(context).disableAnimations;
    final quake = still
        ? 0.0
        : heroHurt
            ? (battle.lastIntent == Intent.heavy ? 6.0 : 3.0)
            : foeHurt && battle.lastCrit
                ? 5.0
                : 0.0;
    final shake = Offset(sin(t * 97) * quake, cos(t * 71) * quake * 0.5);
    final heroKnock = heroHurt && !still ? -8 * (1 - (t - 0.6) / 0.25) : 0.0;
    final foeKnock = foeHurt && !still ? 10 * (1 - (t - 0.15) / 0.25) : 0.0;

    return LayoutBuilder(builder: (context, box) {
      final floor = box.maxHeight - 14;
      final heroX =
          box.maxWidth * 0.14 + heroMove * box.maxWidth * 0.3 + heroKnock;
      final foeW = foe.stand.width * pixel;
      final foeX =
          box.maxWidth * 0.86 - foeW - foeMove * box.maxWidth * 0.3 + foeKnock;
      // A beaten enemy sinks out of the arena; a beaten hero lies down.
      final sunk = battle.won ? t * 30 : 0.0;

      return Transform.translate(
        offset: shake,
        child: Stack(
          clipBehavior: Clip.hardEdge,
          children: [
            Positioned.fill(
              child: PixelPicture(
                'arena_${_backdrop[battle.enemy.id] ?? 'road'}',
                framed: false,
              ),
            ),
            Positioned(
              left: heroX,
              top: floor - hero.stand.height * pixel,
              child: Opacity(
                opacity: battle.fled ? (1 - t).clamp(0.0, 1.0) : 1,
                child: Transform.rotate(
                  angle: battle.lost ? -pi / 2 * t : 0,
                  alignment: Alignment.bottomCenter,
                  child: SpriteView(
                    hero.frame(
                      move: heroMove,
                      breath: battle.lost ? 0 : breath,
                      hurtNow: heroHurt || battle.lost,
                    ),
                    pixel: pixel,
                    flash: heroHurt && t < 0.68 ? Px.vellum : null,
                  ),
                ),
              ),
            ),
            Positioned(
              left: foeX + (foeHurt ? sin(t * 120) * 4 : 0) + windup + sway,
              top: floor - foe.stand.height * pixel + sunk + crouch,
              child: Opacity(
                opacity: battle.won ? (1 - t).clamp(0.0, 1.0) : 1,
                child: SpriteView(
                  // A heavy blow coming shows as the wind-up on each breath.
                  next == Intent.heavy && foeMove == 0 && breath > 0.5
                      ? foe.windup
                      : foe.frame(
                          move: foeMove,
                          breath: breath,
                          hurtNow: foeHurt || battle.won,
                        ),
                  pixel: pixel,
                  flip: true,
                  flash: foeHurt && t < 0.26
                      ? Px.vellum
                      : battle.frenzied && breath > 0.8
                          ? Px.oxblood
                          : null,
                ),
              ),
            ),
            // The cut and what flies off it.
            if ((dealt ?? 0) > 0)
              Positioned.fill(
                child: CustomPaint(
                  painter: SlashPainter(
                    t: ((t - 0.12) / 0.3).clamp(0.0, 1.0),
                    center: Offset(box.maxWidth * 0.86 - foeW / 2,
                        floor - foe.stand.height * pixel / 2),
                    leftward: false,
                    color: battle.lastCrit ? Px.gold : Px.vellum,
                  ),
                ),
              ),
            if ((dealt ?? 0) > 0)
              Positioned.fill(
                child: CustomPaint(
                  painter: SparkPainter(
                    t: ((t - 0.16) / 0.5).clamp(0.0, 1.0),
                    origin: Offset(box.maxWidth * 0.86 - foeW / 2,
                        floor - foe.stand.height * pixel / 2),
                    color: battle.lastCrit ? Px.gold : const Color(0xFFE07B2E),
                    count: battle.lastCrit ? 22 : 10,
                    seed: battle.turn,
                    reach: battle.lastCrit ? 70 : 44,
                  ),
                ),
              ),
            if ((taken ?? 0) > 0)
              Positioned.fill(
                child: CustomPaint(
                  painter: SlashPainter(
                    t: ((t - 0.56) / 0.3).clamp(0.0, 1.0),
                    center: Offset(
                        box.maxWidth * 0.14 + hero.stand.width * pixel / 2,
                        floor - hero.stand.height * pixel / 2),
                    leftward: true,
                    color: Px.oxblood,
                  ),
                ),
              ),
            if ((taken ?? 0) > 0)
              Positioned.fill(
                child: CustomPaint(
                  painter: SparkPainter(
                    t: ((t - 0.6) / 0.4).clamp(0.0, 1.0),
                    origin: Offset(
                        box.maxWidth * 0.14 + hero.stand.width * pixel / 2,
                        floor - hero.stand.height * pixel / 2),
                    color: Px.oxblood,
                    count: battle.lastIntent == Intent.heavy ? 18 : 9,
                    seed: battle.turn + 50,
                  ),
                ),
              ),
            // A set guard throws a strike back with a dull flash.
            if (dealt == 0 && battle.lastIntent == Intent.brace && t < 0.4)
              Positioned(
                left: foeX - 10,
                top: floor - foe.stand.height * pixel,
                child: Container(
                  width: 6,
                  height: foe.stand.height * pixel,
                  color: Px.vellum.withValues(alpha: 1 - t / 0.4),
                ),
              ),
            if (dealt != null && t < 0.6)
              _Float(
                text: dealt == 0
                    ? 'miss'
                    : battle.lastCrit
                        ? '-$dealt!'
                        : '-$dealt',
                x: box.maxWidth * 0.72,
                progress: (t / 0.6).clamp(0.0, 1.0),
                color: dealt == 0 ? Px.of(context).muted : Px.gold,
              ),
            if (taken != null && t > 0.5)
              _Float(
                text: taken == 0 ? 'blocked' : '-$taken',
                x: box.maxWidth * 0.16,
                progress: ((t - 0.5) / 0.5).clamp(0.0, 1.0),
                color: taken == 0 ? Px.of(context).muted : Px.oxblood,
              ),
          ],
        ),
      );
    });
  }
}

/// A number that rises off a fighter and fades.
class _Float extends StatelessWidget {
  final String text;
  final double x;
  final double progress;
  final Color color;
  const _Float({
    required this.text,
    required this.x,
    required this.progress,
    required this.color,
  });

  @override
  Widget build(BuildContext context) => Positioned(
        left: x,
        top: 34 - progress * 26,
        child: Opacity(
          opacity: progress >= 1 ? 0 : (1 - progress * progress),
          // Hard ink shadow so the number reads on sky and on ground.
          child: Text(
            text,
            style: Px.title(16, color).copyWith(
              shadows: const [
                Shadow(color: Px.ink, offset: Offset(2, 2)),
                Shadow(color: Px.ink, offset: Offset(-1, -1)),
              ],
            ),
          ),
        ),
      );
}

class _Action extends StatelessWidget {
  final String label;
  final String? hint;
  final Color fill;
  final VoidCallback onTap;
  const _Action({
    required this.label,
    required this.hint,
    required this.fill,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final text = fill == Px.gold ? Px.ink : c.text;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: PxButton(
        onTap: onTap,
        fill: fill,
        border: c.text,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: Px.title(14, text)),
            if (hint != null)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Text(hint!, style: Px.body(13, c.muted)),
              ),
          ],
        ),
      ),
    );
  }
}

class _Bar extends StatelessWidget {
  final String name;
  final int current;
  final int max;
  final Color color;
  final Color text;
  final String? tag;
  const _Bar({
    required this.name,
    required this.current,
    required this.max,
    required this.color,
    required this.text,
    this.tag,
  });

  @override
  Widget build(BuildContext context) {
    final fraction = (current / max).clamp(0.0, 1.0);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(child: Text(name, style: Px.title(13, text))),
            Text('$current/$max', style: Px.title(12, text)),
          ],
        ),
        const SizedBox(height: 6),
        Container(
          height: 12,
          decoration: BoxDecoration(border: Border.all(color: text, width: 2)),
          child: Stack(
            children: [
              // What was just lost lingers pale for a moment, then goes.
              TweenAnimationBuilder<double>(
                tween: Tween(end: fraction),
                duration: const Duration(milliseconds: 1100),
                curve: Curves.easeInCubic,
                builder: (context, value, _) => FractionallySizedBox(
                  alignment: Alignment.centerLeft,
                  widthFactor: value,
                  child: Container(color: text.withValues(alpha: 0.45)),
                ),
              ),
              TweenAnimationBuilder<double>(
                tween: Tween(end: fraction),
                duration: const Duration(milliseconds: 220),
                builder: (context, value, _) => FractionallySizedBox(
                  alignment: Alignment.centerLeft,
                  widthFactor: value,
                  child: Container(color: color),
                ),
              ),
            ],
          ),
        ),
        if (tag != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: PopIn(
              key: ValueKey(tag),
              from: 0.6,
              bounce: true,
              child: Text(tag!, style: Px.title(10, Px.gold)),
            ),
          ),
      ],
    );
  }
}

/// What the hero can read of the enemy's next move: an icon for the
/// kind of move and a line of what the body is doing. Arrives fresh
/// each turn.
class _Tell extends StatelessWidget {
  final Battle battle;
  final Animation<double> breath;
  const _Tell({super.key, required this.battle, required this.breath});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final read = battle.intentRead;
    final intent = battle.intent;
    final color = !read
        ? c.muted
        : switch (intent) {
            Intent.heavy => Px.oxblood,
            Intent.feint => const Color(0xFF6B3F7A),
            Intent.brace => const Color(0xFF3B5B8C),
            Intent.strike => Px.gold,
          };
    final label = !read
        ? 'UNREADABLE'
        : switch (intent) {
            Intent.heavy => 'HEAVY BLOW',
            Intent.feint => 'FEINT',
            Intent.brace => 'SET GUARD',
            Intent.strike => 'ATTACK',
          };
    return PopIn(
      rise: 6,
      duration: const Duration(milliseconds: 240),
      child: PxBox(
        fill: c.panel,
        border: color,
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
        child: Row(
          children: [
            AnimatedBuilder(
              animation: breath,
              builder: (context, _) => Transform.scale(
                scale: read && intent == Intent.heavy
                    ? 1 + breath.value * 0.18
                    : 1,
                child: SizedBox(
                  width: 26,
                  height: 26,
                  child: CustomPaint(
                    painter: _IntentIcon(read ? intent : null, color),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(label, style: Px.title(10, color)),
                  const SizedBox(height: 2),
                  Text(battle.tell, style: Px.body(14, c.text, height: 1.25)),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Icons on a 6x6 grid: sword, hammer, shield, crossed arrows, or a
/// question mark when the enemy gives nothing away.
class _IntentIcon extends CustomPainter {
  final Intent? intent;
  final Color color;
  _IntentIcon(this.intent, this.color);

  static const _art = {
    Intent.strike: ['....##', '...##.', '..##..', '#.#...', '.#....', '#.#...'],
    Intent.heavy: ['.####.', '######', '######', '..##..', '..##..', '..##..'],
    Intent.brace: ['######', '######', '######', '.####.', '.####.', '..##..'],
    Intent.feint: ['##..##', '.#..#.', '..##..', '..##..', '.#..#.', '##..##'],
  };
  static const _unknown = [
    '.####.',
    '#...##',
    '...##.',
    '..##..',
    '......',
    '..##..'
  ];

  @override
  void paint(Canvas canvas, Size size) {
    final rows = _art[intent] ?? _unknown;
    final px = size.width / 6;
    final paint = Paint()
      ..isAntiAlias = false
      ..color = color;
    for (var y = 0; y < rows.length; y++) {
      for (var x = 0; x < rows[y].length; x++) {
        if (rows[y][x] == '#') {
          canvas.drawRect(
              Rect.fromLTWH(x * px, y * px, px + 0.5, px + 0.5), paint);
        }
      }
    }
  }

  @override
  bool shouldRepaint(_IntentIcon old) =>
      old.intent != intent || old.color != color;
}
