import 'dart:io';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/engine/audio.dart';
import 'package:lost_realm/engine/score.dart';
import 'package:lost_realm/ui/pictures.dart';

Iterable<String> _strings(Object? o) sync* {
  if (o is String) yield o;
  if (o is List) yield* o.expand(_strings);
  if (o is Map) yield* o.values.expand(_strings);
}

void main() {
  test('every sound the game can ask for is on disk, and nothing else is', () {
    final wanted = {
      for (final s in Sfx.values)
        for (var take = 1; take <= s.takes; take++) 'assets/${s.file(take)}',
      for (final t in Track.values) 'assets/audio/music/${t.name}.ogg',
      for (final a in Air.values) 'assets/audio/ambience/${a.stem}.ogg',
      'assets/audio/places.json',
      'assets/audio/cues.json',
    };
    final found = Directory('assets/audio')
        .listSync(recursive: true)
        .whereType<File>()
        .map((f) => f.path.replaceAll(r'\', '/'))
        .toSet();
    expect(wanted.difference(found), isEmpty, reason: 'missing files');
    expect(found.difference(wanted), isEmpty, reason: 'files nothing plays');
  });

  test('each chapter has its own tune', () {
    // These used to be matched on an arc id that no scene carries, and
    // later one tune of 78 seconds played over half of all the words.
    expect(trackFor('event1_toll_trouble'), Track.unrest);
    expect(trackFor('event2_envoy'), Track.war);
    expect(trackFor('event3_vault'), Track.faith);
    expect(trackFor('event4_pit'), Track.plague);
    expect(trackFor('event5_belltower'), Track.court);
    expect(trackFor('event6_net_loft'), Track.sea);
    expect(trackFor('event7_fool'), Track.dread);
    expect(trackFor('event8_barn'), Track.door);
    expect(trackFor('event8_survived'), Track.menu);
    expect(trackFor('dragon_supper'), Track.hills);
    expect(trackFor('event5_mourning'), Track.elegy);
    expect(trackFor('love_orin_1'), Track.love);
    expect(trackFor('own_elf'), Track.wander);
    expect(trackFor('road_crossroads'), Track.hearth);
    expect(trackFor('prologue_start'), Track.road);
  });

  test('no tune carries more than a fifth of the story', () {
    final words = <Track, int>{};
    var all = 0;
    for (final path in SceneRepository.sceneFiles) {
      for (final s in jsonDecode(File(path).readAsStringSync()) as List) {
        final n = (s['narrative'] as String).split(' ').length;
        final t = trackFor(s['sceneId'] as String, s['arcId'] as String? ?? '');
        words[t] = (words[t] ?? 0) + n;
        all += n;
      }
    }
    expect(words.entries.where((e) => e.value > all / 5).map((e) => e.key),
        isEmpty,
        reason: '$words');
  });

  test('a page sounds like the place in its picture', () {
    final places =
        jsonDecode(File('assets/audio/places.json').readAsStringSync())
            as Map<String, dynamic>;
    expect(places.values.where((v) => Score.airNamed(v as String) == null),
        isEmpty);
    expect(places['event4_stove'], isNot('wind'));
    expect(places['event6_net_loft'], 'barn');
    // A close-up keeps the air of the page before; there are few of them.
    var without = 0;
    for (final path in SceneRepository.sceneFiles) {
      for (final s in jsonDecode(File(path).readAsStringSync()) as List) {
        if (!places.containsKey(s['sceneId'])) without++;
      }
    }
    expect(without, lessThan(30), reason: 'run tool/find_places.py');
    expect(airFor(Weather.none, Air.coast), Air.coast);
    expect(airFor(Weather.rain, Air.coast), Air.rain);
    expect(airFor(Weather.snow, Air.birds), Air.wind);
    expect(airFor(Weather.snow, Air.tavern), Air.tavern);
    expect(airFor(Weather.none, null), Air.wind);
  });

  test('every sound a page describes is in the page, and can be played', () {
    final cues = jsonDecode(File('assets/audio/cues.json').readAsStringSync())
        as Map<String, dynamic>;
    final story = [
      for (final path in SceneRepository.sceneFiles)
        for (final s in jsonDecode(File(path).readAsStringSync()) as List)
          ..._strings(s),
    ].join('\n');
    expect(cues.keys.where((k) => !story.contains(k)), isEmpty);
    expect(
        cues.values
            .where((v) => v != 'hush' && Score.cueNamed(v as String) == null),
        isEmpty);
    expect(
        Sfx.values.where((s) =>
            s.stem.startsWith('cue_') &&
            !cues.values.contains(s.stem.substring(4))),
        isEmpty);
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
          Track.unrest,
          Track.war,
          Track.faith,
          Track.plague,
          Track.hills,
          Track.sea,
          Track.wander,
          Track.door,
        ]));
  });
}
