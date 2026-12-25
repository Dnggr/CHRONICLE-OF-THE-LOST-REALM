import 'dart:io';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/audio.dart';
import 'package:lost_realm/engine/score.dart';
import 'package:lost_realm/ui/pictures.dart';

void main() {
  test('every sound the game can ask for is on disk, and nothing else is', () {
    final wanted = {
      for (final s in Sfx.values)
        for (var take = 1; take <= s.takes; take++) 'assets/${s.file(take)}',
      for (final t in Track.values) 'assets/audio/music/${t.name}.ogg',
      for (final a in Air.values) 'assets/audio/ambience/${a.name}.ogg',
    };
    final found = Directory('assets/audio')
        .listSync(recursive: true)
        .whereType<File>()
        .map((f) => f.path.replaceAll(r'\', '/'))
        .toSet();
    expect(wanted.difference(found), isEmpty, reason: 'missing files');
    expect(found.difference(wanted), isEmpty, reason: 'files nothing plays');
  });

  test('the Legion, the door and the plague are scored with dread', () {
    // These used to be matched on an arc id that no scene carries.
    expect(trackFor('event7_fool'), Track.dread);
    expect(trackFor('event8_barn'), Track.dread);
    expect(trackFor('event4_pit'), Track.dread);
    expect(trackFor('event5_belltower'), Track.court);
    expect(trackFor('event5_mourning'), Track.elegy);
    expect(trackFor('love_orin_1'), Track.love);
    expect(trackFor('road_crossroads'), Track.hearth);
    expect(trackFor('prologue_start'), Track.road);
    expect(airFor('event6_strange_sails', Weather.none), Air.coast);
    expect(airFor('event1_toll_trouble', Weather.rain), Air.rain);
  });

  test('every story track is heard somewhere', () {
    final heard = <Track>{};
    for (final path in SceneRepository.sceneFiles) {
      for (final s in jsonDecode(File(path).readAsStringSync()) as List) {
        heard.add(trackFor(s['sceneId'] as String));
      }
    }
    expect(
        heard,
        containsAll([
          Track.road,
          Track.hearth,
          Track.dread,
          Track.elegy,
          Track.court,
          Track.love,
        ]));
  });
}
