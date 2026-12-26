import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/ui/fighter/body.dart';
import 'package:lost_realm/ui/fighter/look.dart';
import 'package:lost_realm/ui/pictures.dart';

Map<String, dynamic> _json(String path) =>
    jsonDecode(File(path).readAsStringSync()) as Map<String, dynamic>;

void main() {
  test('every expression belongs to a line somebody says', () {
    final said = <String>{};
    for (final f in Directory('assets/scenes').listSync().whereType<File>()) {
      for (final s in jsonDecode(f.readAsStringSync()) as List) {
        final told = [
          s['narrative'],
          for (final c in s['choices'] as List? ?? []) c['aftermath'] ?? '',
        ].join('\n');
        for (final line in told.split('\n')) {
          final m = RegExp(r'^@([^:]+):\s*(.*)$').firstMatch(line.trim());
          if (m != null) {
            said.add(LiveArt.keyOf(m[1]!.trim(), m[2]!.trim()));
          }
        }
      }
    }
    final moods = _json('assets/images/portraits/moods.json');
    expect(moods.keys.where((k) => !said.contains(k)), isEmpty);
    final known = Mood.values.map((m) => m.name).toSet();
    expect(moods.values.where((v) => !known.contains(v)), isEmpty);
  });

  test('every picture knows what moves in it', () {
    final life = _json('assets/images/illustrations/life.json');
    expect(Pictures.all.keys.where((id) => !life.containsKey(id)), isEmpty,
        reason: 'run tool/find_lights.py');
  });

  test('a face sheet holds six frames for every mood', () {
    for (final f in Directory('assets/images/portraits').listSync()) {
      if (!f.path.endsWith('.png')) continue;
      // Width and height stand at bytes 16 to 23 of a PNG.
      final b = (f as File).readAsBytesSync();
      final w = b[18] << 8 | b[19], h = b[22] << 8 | b[23];
      expect(w, h * 6 * Mood.values.length, reason: f.path);
    }
  });

  test('each origin does its small art its own way', () {
    final body = PersonBody(Look());
    final poses = <String>{};
    for (final m in [
      Motion.stride,
      Motion.digIn,
      Motion.salute,
      Motion.crouch,
      Motion.stamp,
      Motion.unfurl,
      Motion.kick,
      Motion.dare,
      Motion.fling,
    ]) {
      final p = body.clipFor(m, 0).at(0.5);
      poses.add([p.lean, p.nArm, p.fArm, p.nThigh, p.fThigh, p.air].join(','));
    }
    expect(poses, hasLength(9));
  });
}
