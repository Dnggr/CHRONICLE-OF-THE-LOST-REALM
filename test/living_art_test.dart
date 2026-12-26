import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:ui';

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

  testWidgets('both frames of a picture show the same scene', (tester) async {
    // The second frame is the first with its lights guttering. Once it was
    // left over from another render, and the page flickered between two
    // places. Lights dim; what stands where does not change.
    // Nor does a whole sky or tent turn dark and bright again: a strobe.
    final odd = <String>[], strobe = <String>[];
    await tester.runAsync(() async {
      for (final id in Pictures.all.keys) {
        final bytes =
            File('assets/images/illustrations/$id.png').readAsBytesSync();
        final codec = await instantiateImageCodec(bytes);
        final image = (await codec.getNextFrame()).image;
        final px = (await image.toByteData())!;
        final w = image.width ~/ 2;
        var jumps = 0, high = 0;
        var n = 0, a = 0.0, b = 0.0, aa = 0.0, bb = 0.0, ab = 0.0;
        for (var y = 0; y < image.height; y += 2) {
          for (var x = 0; x < w; x += 2) {
            double lum(int at) =>
                (px.getUint8(at) + px.getUint8(at + 1) + px.getUint8(at + 2)) /
                3;
            final p = lum((y * image.width + x) * 4);
            final q = lum((y * image.width + x + w) * 4);
            n++;
            if (y < image.height ~/ 3) {
              high++;
              if ((p - q).abs() > 30) jumps++;
            }
            a += p;
            b += q;
            aa += p * p;
            bb += q * q;
            ab += p * q;
          }
        }
        final match =
            (n * ab - a * b) / sqrt((n * aa - a * a) * (n * bb - b * b));
        if (match < 0.85) odd.add('$id ${match.toStringAsFixed(2)}');
        if (jumps > high * 0.15) strobe.add(id);
        image.dispose();
      }
    });
    expect(odd, isEmpty);
    expect(strobe, isEmpty);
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
