import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/edges.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/models/character_state.dart';

CharacterState _hero() => CharacterState(
    name: 'x', originTags: ['civilian'], healthCurrent: 100, healthMax: 100);

Battle _fight(String id,
        {int seed = 1,
        Trial trial = Trial.fair,
        List<Edge> edges = const [],
        CharacterState? hero}) =>
    Battle(
        hero: hero ?? _hero(),
        enemy: Enemies.all[id]!,
        trial: trial,
        edges: edges,
        random: Random(seed));

final _scenes = [
  for (final f in Directory('assets/scenes').listSync().whereType<File>())
    if (f.path.endsWith('.json'))
      ...(jsonDecode(f.readAsStringSync()) as List).cast<Map>()
];

Iterable<Map> _choices(Map scene) => (scene['choices'] as List).cast<Map>();

void main() {
  test('Once-Ser Aldous keeps to the drill', () {
    final b = _fight('echo_fenn');
    final seen = <Intent>[];
    while (seen.length < 5 && !b.second && !b.over) {
      // Knocked off its feet it lashes out, and then takes the drill up again.
      if (!b.offBalance) seen.add(b.intent);
      b.guard();
      b.hero.healthCurrent = b.hero.healthMax;
    }
    expect(seen, [
      Intent.strike,
      Intent.heavy,
      Intent.brace,
      Intent.feint,
      Intent.strike
    ]);
  });

  test('your own shadow does what you did last', () {
    // One that did not begin behind its guard: it will not hide twice.
    final b = [for (var i = 0; i < 40; i++) _fight('own_shadow', seed: i)]
        .firstWhere((b) => b.intent == Intent.strike);
    b.guard();
    expect(b.intent, Intent.brace);
    // Swinging at a set guard leaves it standing, so it copies the swing.
    b.strike();
    if (!b.second && !b.offBalance) expect(b.intent, Intent.strike);
  });

  test('hiding behind a guard for ever is not a way to win or to wait', () {
    for (final id in Enemies.all.keys) {
      final b = _fight(id);
      for (var i = 0; i < 400 && !b.over; i++) {
        b.guard();
      }
      expect(b.over, isTrue, reason: id);
    }
  });

  test('a Break stops the fire, and a guard only halves it', () {
    var stopped = 0, burned = 0;
    for (var seed = 0; seed < 200; seed++) {
      final b = _fight('dragon', seed: seed);
      if (b.intent != Intent.heavy) continue;
      final before = b.hero.healthCurrent;
      b.crush();
      // Always, whatever the die says.
      expect(b.hero.healthCurrent, before);
      stopped++;
      final g = _fight('dragon', seed: seed)..guard();
      if (g.log.any((l) => l.contains('The fire goes round it'))) burned++;
    }
    expect(stopped, greaterThan(10));
    expect(burned, greaterThan(10));
  });

  test('what came before the fight tells in it', () {
    final edge = Edges.all['dragon']!.first;
    final plain = _fight('dragon'), helped = _fight('dragon', edges: [edge]);
    expect(helped.enemyHp, lessThan(plain.enemyHp));
    expect(helped.edges.single.line, contains('bolt'));
  });

  test('every edge is something the story can set', () {
    final set = <String>{
      for (final s in _scenes)
        for (final c in _choices(s)) ...((c['effects'] as Map?) ?? {}).keys
    };
    for (final MapEntry(key: id, value: edges) in Edges.all.entries) {
      expect(Enemies.all, contains(id));
      for (final edge in edges) {
        final what = edge.condition.split(' ').first;
        if (what == 'lessons') continue;
        expect(set, contains(what.replaceFirst('flags.', 'world_flags.')),
            reason: '$id: $what');
      }
    }
  });

  test('the gentle road hurts less, the grim one more, and no one dies at once',
      () {
    int lost(Trial t) {
      var sum = 0;
      for (var seed = 0; seed < 150; seed++) {
        final b = _fight('deserter', seed: seed, trial: t);
        final before = b.hero.healthCurrent;
        b.strike();
        sum += before - b.hero.healthCurrent;
      }
      return sum;
    }

    expect(lost(Trial.gentle), lessThan(lost(Trial.fair)));
    expect(lost(Trial.fair), lessThan(lost(Trial.grim)));
    for (var seed = 0; seed < 100; seed++) {
      final hero = _hero()..healthCurrent = 4;
      _fight('dragon', seed: seed, trial: Trial.gentle, hero: hero).strike();
      expect(hero.healthCurrent, greaterThan(0));
    }
  });

  test('the dragon, the door and Aldous are fought', () {
    for (final id in ['dragon', 'own_shadow', 'echo_fenn']) {
      expect([
        for (final s in _scenes)
          for (final c in _choices(s))
            if (c['battle'] == id) c['id']
      ], hasLength(1), reason: id);
    }
  });

  test('two buttons are never the same button', () {
    // Pages told through somebody else's eyes change nothing on purpose.
    for (final s in _scenes) {
      final all = _choices(s).toList();
      if (all.length < 2 || '${s['sceneId']}'.startsWith('eyes_')) continue;
      final kinds = {
        for (final c in all)
          jsonEncode([
            c['outcomeSuccessNode'],
            c['requiredAttribute'],
            c['battle'],
            {...?(c['effects'] as Map?)}
              ..removeWhere((k, _) => '$k'.startsWith('run_history')),
          ])
      };
      expect(kinds.length, greaterThan(1), reason: '${s['sceneId']}');
    }
  });
}
