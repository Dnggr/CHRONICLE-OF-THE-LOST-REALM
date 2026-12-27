import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/scene_repository.dart';

/// Who the hero was matters the whole way, not only on the first pages.
void main() {
  final scenes = {
    for (final path in SceneRepository.sceneFiles)
      for (final s in jsonDecode(File(path).readAsStringSync()) as List)
        (s as Map<String, dynamic>)['sceneId'] as String: s,
  };
  const origins = [
    'wanderer', 'civilian', 'royal', 'elf', 'dwarf', //
    'vampire', 'mercenary', 'orc', 'demon',
  ];
  List<Map<String, dynamic>> choices(String id) =>
      (scenes[id]!['choices'] as List).cast();

  test('every origin has something of its own to say in every late chapter',
      () {
    // Four chapters in a row once had nothing for six of the nine.
    final silent = <String>[];
    for (final chapter in ['event4', 'event5', 'event6', 'event7', 'event8']) {
      final said = [
        for (final id in scenes.keys)
          if (id.startsWith(chapter))
            for (final c in choices(id)) c['condition'] as String? ?? '',
      ].join('\n');
      for (final o in origins) {
        if (!said.contains('origin.$o == true')) silent.add('$chapter: $o');
      }
    }
    expect(silent, isEmpty);
  });

  test('what an origin finished can be used at the last door', () {
    final door = [
      for (final c in choices('event8_threshold'))
        c['condition'] as String? ?? '',
    ];
    final asked = [
      for (final c in choices('road_crossroads'))
        c['condition'] as String? ?? '',
    ].join('\n');
    for (final o in origins) {
      expect(asked, contains('origin.$o == true && flags.own_called == false'),
          reason: 'nobody comes for $o');
      final ends = {
        for (final last in ['one', 'two'])
          for (final c in choices('own_${o}_$last'))
            (c['effects'] as Map)['world_flags.own_end'] as String,
      };
      expect(ends.length, greaterThan(1), reason: o);
      for (final e in ends) {
        expect(
            door.where((d) =>
                d.contains('origin.$o == true') && d.contains("== '$e'")),
            hasLength(1),
            reason: '$o $e');
      }
    }
  });

  test('a name goes missing in every chapter before anyone knows why', () {
    final kept = [
      for (final id in scenes.keys)
        for (final c in choices(id))
          if ((c['effects'] as Map?)?.containsKey('world_add.gaps_kept') ??
              false)
            id.split('_').first,
    ];
    expect(kept.toSet(), {
      'event1', 'event2', 'event3', 'dragon', 'event4', 'event5', 'event6' //
    });
    expect(kept.length, 7, reason: 'one each');
  });

  test('a button added to a page keeps what the page always records', () {
    // Whoever sleeps by the fire in event2_eve has been handed a letter.
    for (final (page, flag) in const [
      ('event1_guild_office', 'rebellion_salt_road'),
      ('event2_eve', 'war_fenn_letter'),
      ('event7_omens', 'dark_legion'),
    ]) {
      for (final c in choices(page)) {
        expect((c['effects'] as Map).keys, contains('world_flags.$flag'),
            reason: '$page: ${c['id']}');
      }
    }
  });
}
