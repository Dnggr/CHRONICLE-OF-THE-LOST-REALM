import 'package:flutter/material.dart';

import '../../models/character_state.dart';
import '../pictures.dart';
import '../pixel.dart';

/// The top bar of the reading screen: framed portrait, name, a segmented
/// health bar and gold on one line, then the six attributes in a row.
///
/// STR/DEX/INT/WIS/CHA/CON matches the D&D-style 6-stat system (see
/// DEVLOG.md Session 4) - not a custom stat set.
class StatBar extends StatelessWidget {
  final CharacterState character;

  const StatBar({super.key, required this.character});

  static const _attributes = {
    'STR': 'strength',
    'DEX': 'dexterity',
    'INT': 'intelligence',
    'WIS': 'wisdom',
    'CHA': 'charisma',
    'CON': 'constitution',
  };

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);

    return Container(
      color: c.panel,
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
      child: Column(
        children: [
          Row(
            children: [
              Portrait(character.portraitId, size: 46),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      character.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Px.title(14, c.text),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        _HealthBar(
                          current: character.healthCurrent,
                          max: character.healthMax,
                        ),
                        const SizedBox(width: 8),
                        _AnimatedReadout(
                          text:
                              '${character.healthCurrent}/${character.healthMax}',
                        ),
                        const Spacer(),
                        _Coin(gold: character.gold),
                        const SizedBox(width: 5),
                        _AnimatedReadout(text: '${character.gold}'),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              for (final entry in _attributes.entries)
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 1.5),
                    child: PxBox(
                      fill: c.page,
                      border: c.muted,
                      padding: const EdgeInsets.symmetric(vertical: 5),
                      child: Text(
                        '${entry.key} ${character.attributes[entry.value] ?? 0}',
                        textAlign: TextAlign.center,
                        maxLines: 1,
                        style: Px.body(12, c.text,
                            weight: FontWeight.w600, height: 1),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Ten hard squares. A wound empties a square, which reads faster at a
/// glance than a number changing.
/// Ten segments. A lost segment flashes pale before it empties, one
/// after another from the right, so a wound is seen leaving. The last
/// two segments blink when that is all there is.
class _HealthBar extends StatefulWidget {
  final int current;
  final int max;

  const _HealthBar({required this.current, required this.max});

  @override
  State<_HealthBar> createState() => _HealthBarState();
}

class _HealthBarState extends State<_HealthBar>
    with SingleTickerProviderStateMixin {
  late final _blink = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 700));

  int get _filled => widget.max <= 0
      ? 0
      : (widget.current * 10 / widget.max).ceil().clamp(0, 10);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _sync();
  }

  @override
  void didUpdateWidget(_HealthBar old) {
    super.didUpdateWidget(old);
    _sync();
  }

  void _sync() {
    final low = _filled <= 2 && !MediaQuery.of(context).disableAnimations;
    if (low && !_blink.isAnimating) {
      _blink.repeat(reverse: true);
    } else if (!low && _blink.isAnimating) {
      _blink.stop();
      _blink.value = 0;
    }
  }

  @override
  void dispose() {
    _blink.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final filled = _filled;
    final empty = Px.of(context).muted.withValues(alpha: 0.35);
    return Semantics(
      label: 'Health ${widget.current} of ${widget.max}',
      child: AnimatedBuilder(
        animation: _blink,
        builder: (context, _) => Row(
          children: [
            for (var i = 0; i < 10; i++)
              TweenAnimationBuilder<double>(
                // 1 = full, 0 = empty. Segments further right go first.
                tween: Tween(end: i < filled ? 1 : 0),
                duration: Duration(milliseconds: 260 + (9 - i) * 45),
                builder: (context, value, _) => Container(
                  width: 7,
                  height: 10,
                  margin: const EdgeInsets.only(right: 2),
                  color: value >= 1
                      ? (filled <= 2 && _blink.value > 0.5
                          ? const Color(0xFFE0564A)
                          : Px.oxblood)
                      : value <= 0
                          ? empty
                          // Mid-change: pale, like a struck fighter.
                          : Px.vellum,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _AnimatedReadout extends StatelessWidget {
  final String text;

  const _AnimatedReadout({required this.text});

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 260),
      transitionBuilder: (child, animation) => FadeTransition(
        opacity: animation,
        child: SlideTransition(
          position: Tween<Offset>(
            begin: const Offset(0, 0.3),
            end: Offset.zero,
          ).animate(animation),
          child: child,
        ),
      ),
      child: Text(
        text,
        key: ValueKey(text),
        style: Px.body(13, Px.of(context).text,
            weight: FontWeight.w600, height: 1),
      ),
    );
  }
}

/// The gold marker. It flips, edge-on and back, whenever the purse
/// changes.
class _Coin extends StatelessWidget {
  final int gold;
  const _Coin({required this.gold});

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).disableAnimations) {
      return Container(width: 9, height: 9, color: Px.gold);
    }
    return TweenAnimationBuilder<double>(
      key: ValueKey(gold),
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 520),
      builder: (context, t, _) {
        // Two flips, in four hard steps each.
        final width = [9.0, 5.0, 3.0, 5.0][(t * 8).floor() % 4];
        return SizedBox(
          width: 9,
          height: 9,
          child: Center(
            child: Container(
              width: t >= 1 ? 9 : width,
              height: 9,
              color: t < 1 && width == 3 ? const Color(0xFFEAD27A) : Px.gold,
            ),
          ),
        );
      },
    );
  }
}
