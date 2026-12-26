import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/arts.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/items.dart';
import 'package:lost_realm/data/weapons.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/models/character_state.dart';

CharacterState _hero(
        {String origin = 'wanderer',
        String? weapon,
        int health = 100,
        int max = 100,
        List<String>? pack}) =>
    CharacterState(
        name: 'x',
        originTags: [origin],
        healthCurrent: health,
        healthMax: max,
        inventory: pack,
        equipped: {if (weapon != null) 'weapon': weapon});

Battle _fight(CharacterState hero, String enemy, [int seed = 1]) =>
    Battle(hero: hero, enemy: Enemies.all[enemy]!, random: Random(seed));

void main() {
  test('every item that is a weapon is some kind of weapon', () {
    for (final item in Items.all.where((i) => i.slot == ItemSlot.weapon)) {
      expect(Hold.of(item.name), isNot(Hold.fist));
    }
    expect(Hold.of('Iron Sword'), Hold.sword);
    expect(Hold.of("Raider's Sea-Axe"), Hold.axe);
    expect(Hold.of('Levy Billhook'), Hold.billhook);
    expect(Hold.of(null), Hold.fist);
  });

  test('the beats of a turn tell the whole turn', () {
    for (final enemy in Enemies.all.keys) {
      for (var seed = 0; seed < 60; seed++) {
        final hero = _hero(
            origin: Art.values[seed % 9].name == 'royalHeir'
                ? 'royal_heir'
                : Art.values[seed % 9].name,
            weapon: Items.all[seed % 19].name,
            pack: [Items.salve]);
        final fight = _fight(hero, enemy, seed);
        for (var turn = 0; !fight.over && turn < 300; turn++) {
          if (fight.artReady) {
            fight.useArt();
          } else if (hero.healthCurrent < 30 && hero.salves > 0) {
            fight.salve();
          } else if (turn % 11 == 10) {
            fight.flee();
          } else {
            turn.isEven ? fight.guard() : fight.strike();
          }
          expect(fight.beats, isNotEmpty);
          final last = fight.beats.last;
          expect(last.heroHp, hero.healthCurrent);
          expect(last.foeHp, fight.enemyHp);
          expect(last.lines, fight.log.length);
          expect(last.focus, fight.focus);
          expect(fight.beats.any((b) => b.kind == BeatKind.foeFalls),
              fight.enemyHp <= 0);
          expect(
              fight.beats.any((b) => b.kind == BeatKind.heroFalls), fight.lost);
        }
        expect(fight.over, isTrue);
      }
    }
  });

  test('an art needs focus, and a good guard earns it', () {
    final fight = _fight(_hero(max: 999, health: 999), 'legion_soldier');
    fight.useArt();
    expect(fight.turn, 0, reason: 'nothing to spend');
    for (var i = 0; i < 60 && !fight.artReady; i++) {
      fight.guard();
    }
    expect(fight.artReady, isTrue);
    fight.useArt();
    expect(fight.beats.first.kind, BeatKind.art);
    expect(fight.enemyHp, lessThan(fight.enemyMax));
  });

  test('each origin has its own art, and each does what it says', () {
    Battle ready(String origin, {int health = 60}) =>
        _fight(_hero(origin: origin, health: health), 'gate_patrol')..focus = 3;
    bool hit(Battle f) => f.beats
        .any((b) => b.kind == BeatKind.foeBlow && b.outcome == Outcome.hit);

    expect(ready('civilian').art, Art.civilian);
    expect(ready('royal_heir').art, Art.royalHeir);
    expect(hit(ready('wanderer')..useArt()), isFalse);
    expect(hit(ready('royal_heir')..useArt()), isFalse);
    final dirty = ready('mercenary')..useArt();
    expect(hit(dirty), isFalse);
    expect(dirty.foeBleeding, greaterThan(0));
    expect(
        (ready('elf')..useArt())
            .beats
            .where((b) => b.kind == BeatKind.heroBlow),
        hasLength(3));
    expect((ready('dwarf')..useArt()).stone, greaterThanOrEqualTo(0));
    expect((ready('orc')..useArt()).rage, 3);
    expect(
        (ready('vampire')..useArt()).beats.any((b) => b.kind == BeatKind.salve),
        isTrue);
    final burnt = ready('demon', health: 3);
    burnt.useArt();
    expect(
        burnt.beats.firstWhere((b) => b.kind == BeatKind.heroBleeds).heroHp, 1,
        reason: 'the fire takes its price but never the last of you');
  });

  test('each small art costs two points and does what it says', () {
    Battle used(String origin) =>
        _fight(_hero(origin: origin, health: 60), 'gate_patrol')
          ..focus = 3
          ..useKnack();
    bool hit(Battle f) => f.beats
        .any((b) => b.kind == BeatKind.foeBlow && b.outcome == Outcome.hit);
    for (final art in Art.values) {
      final f = used(art == Art.royalHeir ? 'royal_heir' : art.name);
      expect(f.beats.first.knack, isTrue);
      expect(f.beats.first.focus, 1, reason: art.name);
      expect(f.beats.length, greaterThan(1));
    }
    expect(hit(used('wanderer')), isFalse);
    expect(hit(used('vampire')), isFalse);
    for (final healer in ['civilian', 'vampire']) {
      expect(used(healer).beats.any((b) => b.kind == BeatKind.salve), isTrue);
    }
    expect(used('elf').foeBleeding, greaterThan(0));
    expect(used('demon').foeBleeding, greaterThan(0));
    expect(used('dwarf').stone, greaterThanOrEqualTo(2));
    expect(used('royal_heir').rage, greaterThan(0));
    final poor = _fight(_hero(origin: 'elf'), 'wolf')..focus = 1;
    poor.useKnack();
    expect(poor.turn, 0, reason: 'one point buys nothing');
  });

  test('a salve is used up, heals, and stops the bleeding', () {
    final hero = _hero(health: 50, pack: [Items.salve]);
    final fight = _fight(hero, 'wolf')..heroBleeding = 3;
    fight.salve();
    expect(hero.salves, 0);
    expect(fight.beats.first.amount, Items.salveHeals);
    final turn = fight.turn;
    fight.salve();
    expect(fight.turn, turn, reason: 'no pot, no turn');
  });

  test('weapons differ in kind', () {
    /// How often the first strike lands across many fights.
    double first(String weapon, String enemy) {
      var n = 0;
      for (var seed = 0; seed < 400; seed++) {
        final f = _fight(_hero(weapon: weapon), enemy, seed)..strike();
        if (f.beats.first.outcome == Outcome.hit) n++;
      }
      return n / 400;
    }

    expect(first('Hunting Bow', 'sea_raider'), 1);
    expect(first('Dwarven War-Axe', 'sea_raider'),
        greaterThan(first('Iron Sword', 'sea_raider')));
  });

  test('a hard enemy changes at half its blood, once', () {
    for (final id in Enemies.bosses) {
      final fight = _fight(_hero(max: 9999, health: 9999), id, 4);
      var changes = 0;
      for (var turn = 0; !fight.over; turn++) {
        fight.strike();
        changes += fight.beats.where((b) => b.kind == BeatKind.second).length;
      }
      expect(changes, 1, reason: id);
    }
    expect(Enemies.bosses, hasLength(8));
  });

  test('bleeding weakens and never kills', () {
    final hero = _hero(health: 2);
    final fight = _fight(hero, 'lamp_mob')..heroBleeding = 3;
    for (var i = 0; i < 3 && !fight.over; i++) {
      fight.guard();
      for (final b in fight.beats) {
        if (b.kind == BeatKind.heroBleeds) expect(b.heroHp, greaterThan(0));
      }
    }
  });
}
