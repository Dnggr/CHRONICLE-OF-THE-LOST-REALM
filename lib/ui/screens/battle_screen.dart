import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../engine/battle.dart';
import '../../engine/game_controller.dart';
import '../pictures.dart';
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
    }

    return Scaffold(
      body: SafeArea(
        child: AnimatedBuilder(
          animation: _exchange,
          builder: (context, child) {
            // The whole screen jolts when the hero is hit.
            final t = _exchange.value;
            final hit = (battle.lastTaken ?? 0) > 0 && t > 0.55 && t < 0.8;
            return Transform.translate(
              offset: hit ? Offset(sin(t * 90) * 5, 0) : Offset.zero,
              child: child,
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
                    color: Px.vellum,
                    text: Px.vellum,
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
                const SizedBox(height: 12),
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
                    hint: 'Attack. Hits harder after a guard.',
                    fill: c.panel,
                    onTap: () => controller.battleAct((b) => b.strike()),
                  ),
                  _Action(
                    label: 'Guard',
                    hint: 'Halve the next blow and set up your strike.',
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
  };

  /// 0 -> 1 -> 0 across [from]..[to]: out and back.
  double _pulse(double from, double to) {
    if (t <= from || t >= to) return 0;
    return sin((t - from) / (to - from) * pi);
  }

  @override
  Widget build(BuildContext context) {
    const pixel = 5.0;
    final foe = Fighters.byEnemy[battle.enemy.id] ?? Fighters.hero;
    final dealt = battle.lastDealt;
    final taken = battle.lastTaken;
    final heroMove = dealt == null ? 0.0 : _pulse(0, 0.4);
    final foeMove = taken == null ? 0.0 : _pulse(0.45, 0.85);
    final foeHurt = (dealt ?? 0) > 0 && t > 0.15 && t < 0.4;
    final heroHurt = (taken ?? 0) > 0 && t > 0.6 && t < 0.85;
    final bob = (breath * 2).roundToDouble();

    return LayoutBuilder(builder: (context, box) {
      final floor = box.maxHeight - 14;
      final heroX = box.maxWidth * 0.14 + heroMove * box.maxWidth * 0.3;
      final foeW = foe.stand.width * pixel;
      final foeX = box.maxWidth * 0.86 - foeW - foeMove * box.maxWidth * 0.3;
      // A beaten enemy sinks out of the arena; a beaten hero lies down.
      final sunk = battle.won ? t * 30 : 0.0;

      return Stack(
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
            top: floor - 16 * pixel + (battle.lost ? 0 : bob),
            child: Opacity(
              opacity: battle.fled ? (1 - t).clamp(0.0, 1.0) : 1,
              child: Transform.rotate(
                angle: battle.lost ? -pi / 2 * t : 0,
                alignment: Alignment.bottomCenter,
                child: SpriteView(
                  heroMove > 0.3 ? Fighters.hero.strike : Fighters.hero.stand,
                  pixel: pixel,
                  flash: heroHurt ? Px.vellum : null,
                ),
              ),
            ),
          ),
          Positioned(
            left: foeX + (foeHurt ? sin(t * 120) * 4 : 0),
            top: floor - foe.stand.height * pixel - (2 - bob) + sunk,
            child: Opacity(
              opacity: battle.won ? (1 - t).clamp(0.0, 1.0) : 1,
              child: SpriteView(
                foeMove > 0.3 ? foe.strike : foe.stand,
                pixel: pixel,
                flip: true,
                flash: foeHurt ? Px.vellum : null,
              ),
            ),
          ),
          if (dealt != null && t < 0.6)
            _Float(
              text: dealt == 0 ? 'miss' : '-$dealt',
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
  const _Bar({
    required this.name,
    required this.current,
    required this.max,
    required this.color,
    required this.text,
  });

  @override
  Widget build(BuildContext context) {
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
          // The bar drains over a moment instead of jumping.
          child: TweenAnimationBuilder<double>(
            tween: Tween(end: (current / max).clamp(0.0, 1.0)),
            duration: const Duration(milliseconds: 350),
            builder: (context, value, _) => FractionallySizedBox(
              alignment: Alignment.centerLeft,
              widthFactor: value,
              child: Container(color: color),
            ),
          ),
        ),
      ],
    );
  }
}
