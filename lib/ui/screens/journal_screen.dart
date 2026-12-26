import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/arcs.dart';
import '../../data/lessons.dart';
import '../../data/npcs.dart';
import '../../engine/game_controller.dart';
import '../../models/character_state.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../pixel_icons.dart';

/// The hero's own book: where the story stands in plain words, what life
/// has taught them, what they have done, and what people think of them.
/// Everyone who came before is in the Chronicle (history_screen.dart).
class JournalScreen extends StatelessWidget {
  const JournalScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final controller = context.watch<GameController>();
    final hero = controller.character;
    final c = Px.of(context);
    // The hero can die while the book is open behind another screen.
    if (hero == null) return const Scaffold();

    final title = hero.chapters.lastOrNull?.$2;
    final arc = title == null ? null : Arcs.byTitle(title);
    final chapters =
        _chapters(hero).reversed.where((e) => e.$2.isNotEmpty).toList();
    final people = hero.npcTrust.entries.where((e) => e.value != 0).toList()
      ..sort((a, b) => b.value.compareTo(a.value));

    return Scaffold(
      appBar: AppBar(title: Text("${hero.name}'s Journal")),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
        children: [
          if (arc != null)
            _Page(
              title: 'Where you are now',
              icon: PxGlyph.book,
              children: [
                Text(title!, style: Px.title(14, c.accent)),
                const SizedBox(height: 6),
                Text(arc.now, style: Px.body(16, c.text, height: 1.4)),
                const SizedBox(height: 6),
                Text(arc.stake,
                    style: Px.body(16, c.text,
                        weight: FontWeight.w600, height: 1.4)),
              ],
            ),
          _Page(
            title: 'What life has taught you',
            icon: PxGlyph.lamp,
            children: [
              if (hero.lessons.isEmpty)
                Text(
                  'Nothing yet. After each great event you will see it through '
                  'somebody else\'s eyes. Then you decide what it meant.',
                  style: Px.body(15, c.muted, height: 1.4),
                )
              else
                for (final (i, id) in hero.lessons.indexed)
                  if (Lessons.byId(id) case final lesson?) ...[
                    if (i > 0)
                      Divider(height: 18, color: c.text.withValues(alpha: 0.2)),
                    Text(lesson.line,
                        style: Px.body(16, c.text,
                            weight: FontWeight.w600, height: 1.3)),
                    const SizedBox(height: 2),
                    Text(
                      '${lesson.title}. ${_word(lesson.attribute)} +1.',
                      style: Px.body(13, c.muted, height: 1.3),
                    ),
                  ],
            ],
          ),
          _Page(
            title: 'What you have done',
            icon: PxGlyph.forward,
            children: [
              if (chapters.isEmpty)
                Text('Nothing worth writing down. Yet.',
                    style: Px.body(15, c.muted))
              else
                // The chapter being lived is on top; each reads in order.
                for (final (i, (name, deeds)) in chapters.indexed) ...[
                  if (i > 0) const SizedBox(height: 14),
                  Text(name, style: Px.title(13, c.accent)),
                  const SizedBox(height: 3),
                  for (final deed in deeds) _Line(deed),
                ],
            ],
          ),
          _Page(
            title: 'What they say of you',
            icon: PxGlyph.speech,
            children: [
              for (final (label, key, up, down) in const [
                ('Honour', 'honor', 'keeps their word', 'breaks their word'),
                ('Infamy', 'infamy', 'to be feared', 'nobody fears you'),
                ('The Crown', 'crown', 'a friend of the Crown', 'no friend'),
                (
                  'Common folk',
                  'commonfolk',
                  'one of their own',
                  'not one of theirs'
                ),
              ])
                _Standing(label, hero.reputation[key] ?? 0, up, down,
                    bad: key == 'infamy'),
            ],
          ),
          if (people.isNotEmpty)
            _Page(
              title: 'People who remember you',
              icon: PxGlyph.eye,
              children: [
                for (final MapEntry(:key, :value) in people)
                  _Person(
                    name: Npcs.byId(key)?.displayName ?? _word(key),
                    trust: value,
                    dead: hero.npcStatus[key] == 'dead',
                  ),
              ],
            ),
        ],
      ),
    );
  }
}

String _word(String id) {
  final s = id.replaceAll('_', ' ');
  return s.isEmpty ? s : s[0].toUpperCase() + s.substring(1);
}

class _Page extends StatelessWidget {
  final String title;
  final PxGlyph icon;
  final List<Widget> children;
  const _Page(
      {required this.title, required this.icon, required this.children});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: PxBox(
        fill: c.panel,
        border: c.text,
        shadow: Px.unit,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                PxIcon(icon, size: 18, color: c.accent),
                const SizedBox(width: 10),
                Expanded(child: Text(title, style: Px.title(15, c.text))),
              ],
            ),
            const SizedBox(height: 10),
            ...children,
          ],
        ),
      ),
    );
  }
}

class _Line extends StatelessWidget {
  final String text;
  const _Line(this.text);

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 8, right: 9),
            child: Container(width: 5, height: 5, color: c.muted),
          ),
          Expanded(child: Text(text, style: Px.body(15, c.text, height: 1.35))),
        ],
      ),
    );
  }
}

/// A reputation: the word for it, then a run of ten marks. Reputation can
/// go below nothing, so the marks change colour rather than direction.
class _Standing extends StatelessWidget {
  final String label;
  final int value;
  final String up;
  final String down;
  final bool bad;
  const _Standing(this.label, this.value, this.up, this.down,
      {this.bad = false});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final good = bad ? value <= 0 : value >= 0;
    final said = value.abs() < 3
        ? 'not much either way'
        : value > 0
            ? up
            : down;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(label,
                  style: Px.body(15, c.text,
                      weight: FontWeight.w600, height: 1.2)),
              const SizedBox(width: 8),
              Expanded(
                child: Text(said,
                    textAlign: TextAlign.right,
                    style: Px.body(14, c.muted, height: 1.2)),
              ),
              const SizedBox(width: 8),
              SizedBox(
                width: 34,
                child: Text(value > 0 ? '+$value' : '$value',
                    textAlign: TextAlign.right,
                    style: Px.body(15, c.text,
                        weight: FontWeight.w700, height: 1.2)),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              for (var i = 0; i < 10; i++)
                Expanded(
                  child: Container(
                    height: 7,
                    margin: const EdgeInsets.only(right: 3),
                    color: i < min(10, (value.abs() / 2).ceil())
                        ? (good ? c.good : c.bad)
                        : c.text.withValues(alpha: 0.13),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Person extends StatelessWidget {
  final String name;
  final int trust;
  final bool dead;
  const _Person({required this.name, required this.trust, required this.dead});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final feeling = switch (trust) {
      >= 8 => 'would do anything for you',
      >= 4 => 'trusts you',
      > 0 => 'is glad of you',
      <= -4 => 'will not forgive you',
      _ => 'is wary of you',
    };
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (Portrait.forPerson(name) case final face?)
            Padding(
              padding: const EdgeInsets.only(right: 10),
              child: Opacity(
                opacity: dead ? 0.45 : 1,
                child: Portrait(face, size: 40),
              ),
            ),
          Padding(
            padding: const EdgeInsets.only(top: 6, right: 9),
            child: Container(
                width: 9, height: 9, color: trust > 0 ? c.good : c.bad),
          ),
          Expanded(
            child: Text.rich(
              TextSpan(children: [
                TextSpan(
                    text: name,
                    style: Px.body(15, c.text,
                        weight: FontWeight.w600, height: 1.35)),
                TextSpan(
                    text: dead ? ' is gone. You remember.' : ' $feeling.',
                    style: Px.body(15, c.muted, height: 1.35)),
              ]),
            ),
          ),
        ],
      ),
    );
  }
}

/// The run's deeds under the chapter each was done in.
List<(String, List<String>)> _chapters(CharacterState hero) {
  final history = hero.runHistory;
  final marks = [(0, 'The Road Begins'), ...hero.chapters];
  return [
    for (var i = 0; i < marks.length; i++)
      (
        marks[i].$2,
        history.sublist(
          min(marks[i].$1, history.length),
          min(i + 1 < marks.length ? marks[i + 1].$1 : history.length,
              history.length),
        ),
      ),
  ];
}
