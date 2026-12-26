// ignore_for_file: avoid_print
//
// Plays thousands of fights and prints what they cost, so the numbers in
// Battle and Enemies can be tuned against something.
//
//     dart run tool/balance.dart            every enemy, a plain hero
//     dart run tool/balance.dart origins    every origin, two enemies: saves for the big art,
//                                           spends at two points, picks its moment
import 'dart:math';

import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/callings.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/items.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/models/character_state.dart';

typedef Play = void Function(Battle, int turn);

void swing(Battle f, int turn) => f.strike();

/// Spends focus as soon as it buys anything.
void hasty(Battle f, int turn) =>
    f.knackReady && !(f.hero.healthCurrent < 40 && f.hero.salves > 0)
        ? f.useKnack()
        : reads(f, turn);

/// Saves for the big one, unless a heavy blow is coming or blood is low.
void thrifty(Battle f, int turn) => f.knackReady &&
        !f.artReady &&
        (f.intentRead && f.intent == Intent.heavy ||
            f.hero.healthCurrent < 45 && f.hero.salves == 0)
    ? f.useKnack()
    : reads(f, turn);
void rote(Battle f, int turn) => turn.isEven ? f.guard() : f.strike();

/// Reads the enemy, spends focus, drinks when hurt.
void reads(Battle f, int turn) {
  // A drill and a mirror can be known without being seen.
  final known = const {Quirk.drill, Quirk.mirror}.contains(f.enemy.quirk);
  final read = f.intentRead || known && !f.second ? f.intent : null;
  if (f.hero.healthCurrent < 40 && f.hero.salves > 0) {
    f.salve();
  } else if (f.artReady) {
    f.useArt();
  } else if (f.offBalance || read == Intent.feint) {
    f.strike();
  } else if (read == Intent.brace ||
      read == Intent.heavy && f.enemy.quirk == Quirk.fire) {
    f.crush();
  } else if (read == Intent.heavy) {
    f.guard();
  } else {
    f.opening ? f.strike() : f.guard();
  }
}

/// The same, and throws whatever is in the satchel.
void packed(Battle f, int turn) {
  for (final item in const [Items.lime, Items.oil, Items.root]) {
    if (f.hero.carries(item) > 0 && !f.artReady) return f.use(item);
  }
  reads(f, turn);
}

void smash(Battle f, int turn) => f.crush();

CharacterState hero(Archetype a, int seed) {
  final past = Callings.all[seed % Callings.all.length];
  return CharacterState.fromCreationData(
    name: 'x',
    gender: 'Male',
    portraitId: 'p',
    archetype: a,
    background: past.background,
    trait: past.trait,
    equipmentKit: past.kit,
    baseAttributes: {
      for (final k in [
        'strength',
        'dexterity',
        'intelligence',
        'wisdom',
        'charisma',
        'constitution',
      ])
        k: 11,
    },
  );
}

String run(Archetype? a, Enemy enemy, Play play) {
  const n = 2000;
  var lost = 0, cost = 0, turns = 0, arts = 0;
  for (var seed = 0; seed < n; seed++) {
    final who = hero(a ?? Archetypes.all[seed % Archetypes.all.length], seed);
    final f = Battle(hero: who, enemy: enemy, random: Random(seed));
    for (var turn = 0; !f.over && turn < 200; turn++) {
      if (play == reads && f.artReady) arts++;
      play(f, turn);
    }
    if (f.lost) lost++;
    cost += 100 - who.healthCurrent;
    turns += f.turn;
  }
  String pad(num v, int w, [int d = 0]) => v.toStringAsFixed(d).padLeft(w);
  return '${pad(lost / n * 100, 4)}% die ${pad(cost / n, 3)} hp ${pad(turns / n, 5, 1)} t ${pad(arts / n, 4, 1)} arts';
}

void main(List<String> args) {
  if (args.contains('origins')) {
    for (final a in Archetypes.all) {
      print('${a.id.padRight(12)} ${[
        for (final e in ['sea_raider', 'legion_soldier'])
          for (final p in [reads, hasty, thrifty]) run(a, Enemies.all[e]!, p)
      ].join(' | ')}');
    }
    return;
  }
  print('${''.padRight(19)} ${[
    'swings',
    'only breaks',
    'by rote',
    'reads',
    'reads, uses the satchel',
  ].map((n) => n.padRight(36)).join(' ')}');
  for (final e in Enemies.all.values) {
    print('${e.id.padRight(19)} ${[
      for (final p in [swing, smash, rote, reads, packed]) run(null, e, p)
    ].join(' | ')}');
  }
}
