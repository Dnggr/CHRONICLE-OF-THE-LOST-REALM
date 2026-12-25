import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/lessons.dart';
import '../../engine/game_controller.dart';
import '../../engine/legacy_engine.dart';
import '../../models/world_history.dart';
import '../pixel.dart';
import '../pixel_icons.dart';

/// The Chronicle, reached from the main menu: what the world has become,
/// then every hero who has fallen in it, newest first, as gravestones
/// that open to show their deeds. The Journal covers the hero on the
/// road now; this covers everyone before them. Every figure is worked
/// out from WorldHistory when drawn, never saved separately.
class HistoryScreen extends StatelessWidget {
  const HistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final world = context.watch<GameController>().world;
    final heroes = world.deceasedHeroes.reversed.toList();
    final c = Px.of(context);

    return Scaffold(
      appBar: AppBar(title: const Text('The Chronicle')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
        children: [
          _Realm(world: world),
          if (LegacyEngine.remembered(world) case final facts
              when facts.isNotEmpty) ...[
            const SizedBox(height: 22),
            Text('WHAT THE REALM REMEMBERS', style: Px.title(12, c.muted)),
            const SizedBox(height: 8),
            PxBox(
              fill: c.panel,
              border: c.text,
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (final fact in facts)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Padding(
                            padding: const EdgeInsets.only(top: 8, right: 8),
                            child: Container(
                                width: 5, height: 5, color: Px.oxblood),
                          ),
                          Expanded(
                            child: Text(fact,
                                style: Px.body(15, c.text, height: 1.4)),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 4),
                  Text(
                    'Every hero after inherits this realm, and may change it.',
                    style: Px.body(13, c.muted, height: 1.3)
                        .copyWith(fontStyle: FontStyle.italic),
                  ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 22),
          Text('THOSE WHO CAME BEFORE', style: Px.title(12, c.muted)),
          const SizedBox(height: 8),
          if (heroes.isEmpty)
            PxBox(
              fill: c.panel,
              border: c.text.withValues(alpha: 0.4),
              padding: const EdgeInsets.all(20),
              child: Column(
                children: [
                  PxIcon(PxGlyph.book, color: c.muted, size: 32),
                  const SizedBox(height: 10),
                  Text(
                    'No hero is written here yet. When one is, their name, '
                    'their deeds and what they left behind are written here, '
                    'and the next hero walks in a world that remembers them.',
                    textAlign: TextAlign.center,
                    style: Px.body(15, c.muted, height: 1.45),
                  ),
                ],
              ),
            )
          else
            for (final (i, h) in heroes.indexed)
              _Grave(hero: h, world: world, initiallyOpen: i == 0),
        ],
      ),
    );
  }
}

/// The state of the world: year and monarch large, then a few tallies.
class _Realm extends StatelessWidget {
  final WorldHistory world;
  const _Realm({required this.world});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final heroes = world.deceasedHeroes;
    final deeds = heroes.fold<int>(0, (n, h) => n + h.majorCanonEvents.length);

    final causes = <String, int>{};
    for (final h in heroes) {
      causes[h.causeOfDeath] = (causes[h.causeOfDeath] ?? 0) + 1;
    }
    final commonest = causes.entries.isEmpty
        ? null
        : causes.entries.reduce((a, b) => a.value >= b.value ? a : b);
    final eldest = heroes.isEmpty
        ? null
        : heroes.reduce((a, b) => a.ageAtDeath >= b.ageAtDeath ? a : b);

    return PxBox(
      fill: c.panel,
      border: c.text,
      shadow: Px.unit,
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('THE REALM', style: Px.title(12, c.muted)),
          const SizedBox(height: 6),
          Text('Year ${world.currentYear}', style: Px.title(24, c.text)),
          Text('${world.monarchInPower} reigns',
              style: Px.body(16, c.text, height: 1.3)
                  .copyWith(fontStyle: FontStyle.italic)),
          const SizedBox(height: 14),
          Row(
            children: [
              _Tally('${heroes.length}',
                  heroes.length == 1 ? 'hero recorded' : 'heroes recorded'),
              _Tally('$deeds', deeds == 1 ? 'deed recorded' : 'deeds recorded'),
            ],
          ),
          if (eldest != null) ...[
            const SizedBox(height: 12),
            Divider(height: 1, color: c.text.withValues(alpha: 0.25)),
            const SizedBox(height: 10),
            _Fact(
                'Lived longest', '${eldest.name}, ${eldest.ageAtDeath} years'),
            if (commonest != null && commonest.value > 1)
              _Fact('Most often the end',
                  '${commonest.key} (${commonest.value} of ${heroes.length})'),
          ],
        ],
      ),
    );
  }
}

class _Tally extends StatelessWidget {
  final String number;
  final String label;
  const _Tally(this.number, this.label);

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Expanded(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.baseline,
        textBaseline: TextBaseline.alphabetic,
        children: [
          Text(number, style: Px.title(22, Px.oxblood)),
          const SizedBox(width: 6),
          Flexible(
              child: Text(label, style: Px.body(14, c.muted, height: 1.2))),
        ],
      ),
    );
  }
}

class _Fact extends StatelessWidget {
  final String label;
  final String value;
  const _Fact(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 130,
            child: Text(label, style: Px.body(14, c.muted, height: 1.3)),
          ),
          Expanded(
            child: Text(value,
                style:
                    Px.body(14, c.text, weight: FontWeight.w600, height: 1.3)),
          ),
        ],
      ),
    );
  }
}

/// One fallen hero: a headstone line that opens to their deeds.
class _Grave extends StatefulWidget {
  final DeceasedHero hero;
  final WorldHistory world;
  final bool initiallyOpen;
  const _Grave(
      {required this.hero, required this.world, this.initiallyOpen = false});

  @override
  State<_Grave> createState() => _GraveState();
}

class _GraveState extends State<_Grave> {
  late bool _open = widget.initiallyOpen;

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final h = widget.hero;
    final deeds = h.majorCanonEvents;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: PxButton(
        onTap: () => setState(() => _open = !_open),
        fill: c.panel,
        border: c.text,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Padding(
                  padding: const EdgeInsets.only(top: 2, right: 10),
                  child: PxIcon(PxGlyph.grave, size: 20, color: c.muted),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(h.name, style: Px.title(17, c.text)),
                      if (h.title.isNotEmpty)
                        Text(h.title,
                            style: Px.body(14, c.text, height: 1.3)
                                .copyWith(fontStyle: FontStyle.italic)),
                      const SizedBox(height: 4),
                      Text(
                        '${h.outlived ? 'Died' : 'Fell'} in ${h.yearOfDeath}, '
                        'aged ${h.ageAtDeath}: '
                        '${h.causeOfDeath}',
                        style: Px.body(
                            14, h.outlived ? Px.verdigris : Px.oxblood,
                            weight: FontWeight.w600, height: 1.3),
                      ),
                    ],
                  ),
                ),
                PxIcon(_open ? PxGlyph.up : PxGlyph.down,
                    size: 14, color: c.muted),
              ],
            ),
            if (_open) ...[
              const SizedBox(height: 10),
              Divider(height: 1, color: c.text.withValues(alpha: 0.25)),
              const SizedBox(height: 10),
              if (h.graveLocation.isNotEmpty)
                _Fact('Rests at', h.graveLocation),
              if (h.alignment.isNotEmpty) _Fact('Remembered as', h.alignment),
              if (widget.world.relicsAt(h) case final still
                  when still.isNotEmpty)
                _Fact('Still at the grave', still.join(', ')),
              for (final relic in h.relicsLeft)
                if (widget.world.relicsTaken['${h.heroId}|$relic']
                    case final taker?)
                  _Fact('Carried on', '$relic, by $taker'),
              if (Lessons.byId(h.stone) case final lesson?)
                _Fact('Cut on the stone', lesson.line),
              const SizedBox(height: 8),
              if (deeds.isEmpty)
                Text('No great deeds were written down.',
                    style: Px.body(14, c.muted))
              else ...[
                Text('DEEDS', style: Px.title(11, c.muted)),
                const SizedBox(height: 4),
                for (final d in deeds)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Padding(
                          padding: const EdgeInsets.only(top: 8, right: 8),
                          child: Container(width: 5, height: 5, color: Px.gold),
                        ),
                        Expanded(
                          child:
                              Text(d, style: Px.body(15, c.text, height: 1.4)),
                        ),
                      ],
                    ),
                  ),
              ],
            ],
          ],
        ),
      ),
    );
  }
}
