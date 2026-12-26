import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/equipment_kits.dart';
import 'package:lost_realm/data/items.dart';
import 'package:lost_realm/engine/battle.dart';
import 'package:lost_realm/engine/game_controller.dart';
import 'package:lost_realm/models/character_state.dart';

CharacterState _hero(
        {List<String> wears = const [],
        List<String> pack = const [],
        int health = 999,
        int max = 999}) =>
    CharacterState(
        name: 'x',
        originTags: ['wanderer'],
        healthCurrent: health,
        healthMax: max,
        gold: 20,
        inventory: [...wears, ...pack],
        equipped: {for (final w in wears) Items.byName(w).slot.name: w});

Battle _fight(CharacterState hero, String enemy, int seed) =>
    Battle(hero: hero, enemy: Enemies.all[enemy]!, random: Random(seed));

/// Fights on until [seen], over many fights, with [move].
void _until(String what, CharacterState Function() hero, String enemy,
    void Function(Battle) move, bool Function(Battle) seen) {
  for (var seed = 0; seed < 300; seed++) {
    final f = _fight(hero(), enemy, seed);
    for (var turn = 0; turn < 60 && !f.over; turn++) {
      move(f);
      if (seen(f)) return;
    }
  }
  fail('never seen: $what');
}

void _reads(Battle f) => switch (f.intent) {
      Intent.brace => f.crush(),
      Intent.heavy => f.guard(),
      _ => f.strike(),
    };

bool _said(Battle f, BeatKind kind, [String? note]) =>
    f.beats.any((b) => b.kind == kind && (note == null || b.note == note));

void main() {
  test('every item has its own picture, and no picture is left over', () {
    final made = {
      for (final f in Directory('assets/images/items').listSync())
        f.path.replaceAll('\\', '/'),
    };
    expect({for (final i in Items.all) i.asset}, made);
    expect({for (final i in Items.all) i.name}, hasLength(Items.all.length));
  });

  test('gear and what an enemy leaves are all things that exist', () {
    final names = {for (final i in Items.all) i.name};
    for (final e in Enemies.all.values) {
      if (e.loot != null) expect(names, contains(e.loot));
      expect(Items.supplies, containsAll(e.drops), reason: e.id);
    }
    for (final kit in EquipmentKits.all) {
      expect(names, containsAll(kit.items));
      expect(kit.items.where(Items.supplies.contains), hasLength(1));
    }
    for (final s in Items.supplies) {
      expect(Items.byName(s).slot, ItemSlot.supply);
      expect(Items.prices[s], isNotNull);
      expect(Items.inFight[s], isNotNull);
    }
    // Every armour and off-hand thing is more than a number.
    for (final i in Items.all) {
      if (i.slot == ItemSlot.armor || i.slot == ItemSlot.artifact) {
        expect(i.power, isNotNull, reason: i.name);
      }
    }
  });

  test('break goes through a set guard and costs the enemy its turn', () {
    _until('a broken guard', _hero, 'gate_patrol', (f) => f.crush(), (f) {
      final blow = f.beats.first;
      if (!(blow.crush &&
          blow.intent == Intent.brace &&
          blow.outcome == Outcome.hit)) {
        return false;
      }
      expect(_said(f, BeatKind.foeBlow), isFalse);
      expect(f.offBalance, isTrue);
      expect(f.ranksOpen, isTrue);
      // And nobody off balance can get out of the way.
      f.strike();
      expect(f.beats.first.finish, isTrue);
      expect(f.beats.first.outcome, Outcome.hit);
      return true;
    });
  });

  test('right answers in a row add up, and one wrong one ends it', () {
    var best = 0, fell = false;
    for (var seed = 0; seed < 40; seed++) {
      final f = _fight(_hero(), 'gate_patrol', seed);
      while (!f.over) {
        _reads(f);
        best = max(best, f.flow);
        expect(f.flow, lessThanOrEqualTo(Battle.flowMax));
        if (f.intent == Intent.feint && f.flow > 1 && !f.over) {
          f.guard();
          fell |= f.flow == 0;
        }
      }
    }
    expect(best, greaterThan(2));
    expect(fell, isTrue);
  });

  test('every enemy keeps its own rule', () {
    CharacterState weak() => _hero(health: 400);
    void shows(String enemy, void Function(Battle) move) =>
        _until(enemy, weak, enemy, move, (f) => _said(f, BeatKind.quirk));
    shows('cutpurse', (f) => f.guard());
    shows('palace_halberdiers', (f) => f.strike());
    shows('lamp_mob', (f) => f.guard());
    shows(
        'legion_soldier', (f) => f.log.length.isEven ? f.guard() : f.strike());
    // She has a page for the second one.
    _until(
        'ledger',
        _hero,
        'reckoner',
        (f) => f.artReady ? f.useArt() : _reads(f),
        (f) => _said(f, BeatKind.quirk));
    // He never does the same thing twice, unless he is off balance.
    for (var seed = 0; seed < 30; seed++) {
      final f = _fight(_hero(), 'sea_raider', seed);
      var last = f.intent;
      while (!f.over) {
        f.guard();
        if (f.beats.length > 200) break;
        if (!f.offBalance && !f.over) expect(f.intent, isNot(last));
        last = f.intent;
        if (f.turn > 25) break;
      }
    }
  });

  test('a thief gives it back when he falls, not when he runs', () {
    _until('stolen', _hero, 'cutpurse', (f) => f.guard(), (f) {
      if (f.stolen == 0) return false;
      final hero = f.hero;
      expect(hero.gold + f.stolen, 20);
      f.routed = true;
      expect(f.reclaim(), 0);
      expect(hero.gold, lessThan(20));
      return true;
    });
    _until('stolen', _hero, 'cutpurse', (f) => f.guard(), (f) {
      if (f.stolen == 0) return false;
      f.reclaim();
      expect(f.hero.gold, 20);
      return true;
    });
  });

  test('gear does what its words say', () {
    void charm(String item, String enemy, void Function(Battle) move,
            [bool Function(Battle)? seen]) =>
        _until(item, () => _hero(wears: [item], health: 500), enemy, move,
            seen ?? (f) => _said(f, BeatKind.charm));
    charm('Legion Black Blade', 'bandit', (f) => f.strike());
    charm('Steel Longsword', 'legion_soldier', (f) => f.guard());
    charm('Riveted Mail Shirt', 'wolf', (f) => f.strike());
    charm("Deserter's Brigandine", 'wolf', (f) => f.guard());
    charm('Holy Symbol', 'wolf', (f) => f.guard());
    charm('Scale-Edge of Skell Ridge', 'legion_soldier', (f) => f.strike(),
        (f) => f.foeBurns);
    charm('Blight-Hound Fang', 'wolf', (f) => f.crush(),
        (f) => f.foeBleeding > 0);
    charm(
        'Sealed Ember Pendant', 'bandit', (f) => f.strike(), (f) => f.foeBurns);
    expect(_fight(_hero(wears: ['Family Heirloom Ring']), 'wolf', 1).focus, 1);
    expect(_fight(_hero(wears: ["The Carriers' Coat"]), 'wolf', 1).focus, 1);
    expect(_hero(pack: ["Orin's Hemmed White Band"]).salveHeals, 40);
    // Sealed: nothing makes them bleed.
    for (var seed = 0; seed < 60; seed++) {
      final f = _fight(_hero(wears: ['Cold Iron Ring (sealed)']), 'wolf', seed);
      while (!f.over) {
        f.strike();
        expect(f.heroBleeding, 0);
      }
    }
    for (final item in ['The Temple Hinge', "Wren's Twist of Wool"]) {
      var saved = 0;
      for (var seed = 0; seed < 60; seed++) {
        final hero = _hero(health: 12, max: 100);
        hero.take(item);
        final f = _fight(hero, 'legion_soldier', seed);
        while (!f.over) {
          f.strike();
          if (_said(f, BeatKind.charm, 'not yet')) saved++;
        }
      }
      expect(saved, inInclusiveRange(20, 60), reason: item);
    }
  });

  test('each supply does its one thing, once', () {
    for (final item in Items.supplies) {
      final hero = _hero(pack: [item], health: 500);
      final f = _fight(hero, 'legion_soldier', 3);
      f.use(item);
      expect(hero.carries(item), 0, reason: item);
      expect(f.turn, 1);
      switch (item) {
        case Items.salve:
          expect(f.beats.first.amount, 30);
        case Items.oil:
          expect(f.beats.first.amount, greaterThan(6));
          expect(f.foeBleeding, 2, reason: 'it burns even what cannot bleed');
        case Items.lime:
          expect(_said(f, BeatKind.foeBlow), isFalse);
          expect(f.offBalance, isTrue);
        case Items.smoke:
          expect(f.fled, isTrue);
        case Items.root:
          expect(f.focus, greaterThanOrEqualTo(2));
      }
      f.use(item);
      expect(f.turn, 1, reason: 'nothing left, no turn');
    }
  });

  test('a win always leaves something, and never the same coat twice', () {
    final luck = Random(4);
    for (final enemy in Enemies.all.values) {
      for (final again in [false, true]) {
        final hero =
            _hero(pack: [if (again && enemy.loot != null) enemy.loot!]);
        final f = _fight(hero, enemy.id, 2)..enemyHp = 0;
        final s = Spoils.of(f, hero, luck);
        expect(s.gear, again ? null : enemy.loot);
        if (again && enemy.silver > 0) expect(s.silver, greaterThan(0));
      }
    }
  });

  test("a smith's work counts, and lasts through a save", () {
    final hero = _hero(wears: ['Iron Sword']);
    hero.worked['Iron Sword'] = 2;
    expect(hero.gear((i) => i.damage), 3);
    final back = CharacterState.fromJson(hero.toJson());
    expect(back.gear((i) => i.damage), 3);
    // A save from before there was any such thing.
    final old = CharacterState.fromJson(hero.toJson()..remove('worked'));
    expect(old.gear((i) => i.damage), 1);
    // Worked twice, it is better than a plain falchion, so it stays in hand.
    hero.take('Levy Billhook');
    expect(hero.equipped['weapon'], 'Iron Sword');
  });
}
