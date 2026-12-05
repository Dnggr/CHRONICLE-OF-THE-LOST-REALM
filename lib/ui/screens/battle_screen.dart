import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../engine/battle.dart';
import '../../engine/game_controller.dart';
import '../pixel.dart';

/// The fight, drawn with the same boxes as the story: two health bars,
/// the last few lines of what happened, and three things to do.
class BattleScreen extends StatelessWidget {
  final Battle battle;
  const BattleScreen({super.key, required this.battle});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final controller = context.read<GameController>();
    final hero = battle.hero;
    final lines = battle.log.length > 5
        ? battle.log.sublist(battle.log.length - 5)
        : battle.log;

    return Scaffold(
      body: SafeArea(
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
              const SizedBox(height: 14),
              Expanded(
                child: PxBox(
                  fill: c.panel,
                  border: c.text,
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.end,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      for (final (i, line) in lines.indexed)
                        Padding(
                          padding: const EdgeInsets.only(top: 8),
                          child: Text(
                            line,
                            style: Px.body(
                              16,
                              i == lines.length - 1 ? c.text : c.muted,
                              height: 1.4,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),
              PxBox(
                fill: c.panel,
                border: c.text,
                child: _Bar(
                  name: hero.name,
                  current: hero.healthCurrent,
                  max: hero.healthMax,
                  color: Px.verdigris,
                  text: c.text,
                ),
              ),
              const SizedBox(height: 14),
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
    );
  }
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
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: PxButton(
        onTap: onTap,
        fill: fill,
        border: c.text,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: Px.title(14, text)),
            if (hint != null)
              Padding(
                padding: const EdgeInsets.only(top: 3),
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
        const SizedBox(height: 8),
        Container(
          height: 12,
          decoration: BoxDecoration(border: Border.all(color: text, width: 2)),
          child: FractionallySizedBox(
            alignment: Alignment.centerLeft,
            widthFactor: (current / max).clamp(0.0, 1.0),
            child: Container(color: color),
          ),
        ),
      ],
    );
  }
}
