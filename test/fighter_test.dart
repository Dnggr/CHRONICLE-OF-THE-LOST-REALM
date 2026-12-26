import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/archetypes.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/items.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/ui/fighter/beast.dart';
import 'package:lost_realm/ui/fighter/clips.dart';
import 'package:lost_realm/ui/fighter/look.dart';
import 'package:lost_realm/ui/fighter/person.dart';
import 'package:lost_realm/ui/fighter/rig.dart';

/// Set FIGHTER_SHEET=<dir> to also write contact sheets (PPM) to look at.
final _sheets = Platform.environment['FIGHTER_SHEET'];

void _sheet(String name, List<List<Uint32List>> grid) {
  final dir = _sheets;
  if (dir == null) return;
  final w = Canvas2().w, h = Canvas2().h;
  final cols = grid.fold(0, (m, r) => r.length > m ? r.length : m);
  final out = BytesBuilder();
  out.add('P6 ${cols * w} ${grid.length * h} 255\n'.codeUnits);
  final data = Uint8List(cols * w * grid.length * h * 3);
  for (var i = 0; i < data.length; i += 3) {
    data[i] = 0x6F;
    data[i + 1] = 0x8A;
    data[i + 2] = 0x86;
  }
  for (final (gy, row) in grid.indexed) {
    for (final (gx, px) in row.indexed) {
      for (var i = 0; i < px.length; i++) {
        if (px[i] == 0) continue;
        final o = ((gy * h + i ~/ w) * cols * w + gx * w + i % w) * 3;
        data[o] = px[i] >> 16 & 255;
        data[o + 1] = px[i] >> 8 & 255;
        data[o + 2] = px[i] & 255;
      }
    }
  }
  out.add(data);
  File('$dir/$name.ppm').writeAsBytesSync(out.toBytes());
}

CharacterState _hero(String origin, String gender, String weapon,
        [String? armor, String? off]) =>
    CharacterState(name: 'x', gender: gender, originTags: [
      origin
    ], equipped: {
      'weapon': weapon,
      if (armor != null) 'armor': armor,
      if (off != null) 'artifact': off,
    });

Uint32List _draw(Look look, Pose pose) {
  final p = PersonPainter(look)..draw(pose);
  return Uint32List.fromList(p.art.px);
}

int _count(Uint32List px) => px.where((c) => c != 0).length;

void main() {
  test('every enemy has a body', () {
    for (final id in Enemies.all.keys) {
      expect(
          Look.enemies.containsKey(id) ||
              Pelt.all.containsKey(id) ||
              const {'dragon', 'own_shadow'}.contains(id),
          isTrue,
          reason: id);
    }
  });

  test('no pose of any motion leaves the canvas or the ground', () {
    for (final hold in Hold.values) {
      final moves = Moves.of(hold);
      final painter = PersonPainter(Look(hold: hold, height: 1.1, bulk: 1.3));
      final clips = [
        ...moves.attacks,
        moves.heavy,
        moves.hurt(hard: true),
        moves.parry(),
        moves.dodge(),
        moves.die(),
        moves.die(back: true),
        moves.cheer(),
        moves.roar(),
        moves.command(),
      ];
      for (final (i, clip) in clips.indexed) {
        for (var t = 0.0; t <= 1; t += 0.05) {
          painter.draw(clip.at(t));
          final px = painter.art.px;
          expect(_count(px), greaterThan(350), reason: '$hold $i $t');
          for (final j in [painter.joints.head, painter.joints.pelvis]) {
            expect(j.dx.abs(), lessThan(48), reason: '$hold clip $i at $t');
            expect(j.dy, inInclusiveRange(-66, 1),
                reason: '$hold clip $i at $t');
          }
        }
      }
    }
  });

  test('man, woman, armour and weapon all change the figure', () {
    const p = Pose();
    final man = _draw(Look.hero(_hero('elf', 'Male', 'Iron Sword')), p);
    final woman = _draw(Look.hero(_hero('elf', 'Female', 'Iron Sword')), p);
    final mail = _draw(
        Look.hero(_hero('elf', 'Male', 'Iron Sword', 'Riveted Mail Shirt')), p);
    final axe = _draw(Look.hero(_hero('elf', 'Male', 'Dwarven War-Axe')), p);
    for (final other in [woman, mail, axe]) {
      expect(other, isNot(equals(man)));
    }
  });

  test('sheets', () {
    const p = Pose();
    _sheet('heroes', [
      for (final g in ['Male', 'Female'])
        [
          for (final a in Archetypes.all)
            _draw(
                Look.hero(_hero(
                    a.id,
                    g,
                    a.startingInventory
                            .where(
                                (i) => Items.byName(i).slot == ItemSlot.weapon)
                            .firstOrNull ??
                        'Iron Sword',
                    a.startingInventory
                        .where((i) => Items.byName(i).slot == ItemSlot.armor)
                        .firstOrNull)),
                p),
        ],
      [
        for (final (w, a, o) in [
          ('Hunting Bow', null, null),
          ("Traveler's Staff", 'Wolf-Pelt Mantle', null),
          ('Wooden Wand', null, "Apprentice's Spellbook"),
          ('Twin Daggers', 'Padded Jack', null),
          ('Iron Sword', 'Riveted Mail Shirt', 'Wooden Shield'),
          ('Legion Black Blade', "Deserter's Brigandine", null),
          ('Scale-Edge of Skell Ridge', "The Carriers' Coat", null),
          ('Iron-Shod Cudgel', null, null),
          ('Levy Billhook', null, null),
        ])
          () {
            final l = Look.hero(_hero('civilian', 'Male', w, a, o));
            return _draw(l, Moves.of(l.hold).ready);
          }(),
      ],
      [
        for (final l in Look.enemies.values.take(9))
          _draw(l, Moves.of(l.hold).ready),
      ],
      [
        for (final l in Look.enemies.values.skip(9))
          _draw(l, Moves.of(l.hold).ready),
      ],
    ]);
    List<Uint32List> strip(Look l, Clip<Pose> c) =>
        [for (var i = 0; i < 9; i++) _draw(l, c.at(i / 8 * 0.9 + 0.05))];
    final sword = Look.hero(_hero('mercenary', 'Male', 'Notched Longsword'));
    final m = Moves.of(Hold.sword);
    _sheet('moves', [
      for (final a in m.attacks) strip(sword, a),
      strip(sword, m.heavy),
      strip(sword, m.hurt(hard: true)),
      strip(sword, m.parry()),
      strip(sword, m.die()),
      strip(sword, m.die(back: true)),
      [for (var i = 0; i < 9; i++) _draw(sword, m.run(i / 9))],
    ]);
    _sheet('holds', [
      for (final (w, who) in [
        ('Hunting Bow', 'elf'),
        ('Dwarven War-Axe', 'dwarf'),
        ('Travel-worn Spear', 'orc'),
        ('Twin Daggers', 'vampire'),
        ('Wooden Wand', 'demon'),
      ])
        () {
          final l = Look.hero(_hero(who, 'Female', w));
          return strip(l, Moves.of(l.hold).attacks.first);
        }(),
      strip(Look.enemies['palace_halberdiers']!, Moves.of(Hold.halberd).heavy),
      strip(Look.enemies['legion_soldier']!, Moves.of(Hold.sword).roar()),
    ]);
    List<Uint32List> beasts(String id, List<BeastPose> poses) {
      final b = BeastPainter(Pelt.all[id]!);
      return [
        for (final p in poses)
          () {
            b.draw(p);
            return Uint32List.fromList(b.art.px);
          }()
      ];
    }

    List<BeastPose> over(Clip<BeastPose> c) =>
        [for (var i = 0; i < 9; i++) c.at(i / 8 * 0.9 + 0.05)];
    _sheet('beasts', [
      beasts('wolf', over(BeastMoves.bite)),
      beasts('blight_hound', over(BeastMoves.pounce)),
      beasts('wolf', over(BeastMoves.claw)),
      beasts('blight_hound', over(BeastMoves.die)),
      beasts('wolf', [for (var i = 0; i < 9; i++) BeastMoves.run(i / 9)]),
      beasts('blight_hound', [
        BeastMoves.breathe(1),
        BeastMoves.stalk(1),
        BeastMoves.dazed(1),
        for (final t in [.1, .2, .4, .6]) BeastMoves.hurt.at(t),
      ]),
    ]);
  });
}
