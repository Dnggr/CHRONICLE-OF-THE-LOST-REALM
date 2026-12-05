import 'package:flutter/material.dart';

import '../../data/portraits.dart';
import '../../models/character_state.dart';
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
    final portrait = Portraits.byId(character.portraitId);

    return Container(
      color: c.panel,
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
      child: Column(
        children: [
          Row(
            children: [
              PxBox(
                fill: portrait.color,
                border: c.text,
                padding: const EdgeInsets.all(9),
                child: Icon(portrait.icon, color: Colors.white, size: 22),
              ),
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
                        Container(width: 9, height: 9, color: Px.gold),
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
class _HealthBar extends StatelessWidget {
  final int current;
  final int max;

  const _HealthBar({required this.current, required this.max});

  @override
  Widget build(BuildContext context) {
    final filled = max <= 0 ? 0 : (current * 10 / max).ceil().clamp(0, 10);
    final empty = Px.of(context).muted.withOpacity(0.35);
    return Semantics(
      label: 'Health $current of $max',
      child: Row(
        children: [
          for (var i = 0; i < 10; i++)
            Container(
              width: 7,
              height: 10,
              margin: const EdgeInsets.only(right: 2),
              color: i < filled ? Px.oxblood : empty,
            ),
        ],
      ),
    );
  }
}

/// A small readout (health, gold) that crossfades + rises into its new
/// value instead of snapping. Keyed by the text itself so
/// AnimatedSwitcher only plays the transition when the value actually
/// changes, not on every unrelated rebuild of StatBar.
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
