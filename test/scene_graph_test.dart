import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/enemies.dart';
import 'package:lost_realm/data/portraits.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/ui/pictures.dart';

/// The story is data, so its bugs are data bugs: a scene file nobody
/// loads, a choice pointing at a scene that does not exist, a condition
/// the evaluator cannot read (which silently hides the choice). Each of
/// these has shipped once already. This reads the real JSON and fails on
/// all three, plus the worst outcome: a scene where no choice can ever
/// be shown.
void main() {
  final conditionForms = [
    r"^flags\.\w+\s*==\s*(true|false)$",
    r"^lesson\.\w+\s*==\s*(true|false)$",
    r"^lessons\s*(>=|<=|>|<|==)\s*\d+$",
    r"^legacy\.heroes\s*(>=|<=|>|<|==)\s*\d+$",
    r"^legacy\.\w+\s*==\s*(true|false)$",
    r"^legacy\.\w+\s*(==|!=)\s*'[^']*'$",
    r"^regard\.\w+\s*(>=|<=|>|<|==)\s*-?\d+$",
    r"^flags\.\w+\s*==\s*'[^']*'$",
    r"^flags\.\w+\s*(>=|<=|>|<|==)\s*-?\d+$",
    r"^inventory\.contains\('.*'\)$",
    r"^gold\s*(>=|<=|>|<|==)\s*-?\d+$",
    r"^attributes\.\w+\s*(>=|<=|>|<|==)\s*\d+$",
    r"^reputation\.\w+\s*(>=|<=|>|<|==)\s*-?\d+$",
    r"^npc\.\w+\.trust\s*(>=|<=|>|<|==)\s*-?\d+$",
    r"^npc\.\w+\.status\s*(==|!=)\s*'[^']*'$",
    r"^origin\.\w+\s*==\s*(true|false)$",
  ].map(RegExp.new).toList();
  final effectForms = RegExp(r'^(world_flags\.\w+|world_add\.\w+|'
      r'reputation\.\w+|attributes\.\w+|npc\.\w+\.(trust|status)|gold|'
      r'inventory_add|lesson|health|run_history(_fail)?)$');
  bool readable(String c) => c
      .split('&&')
      .every((part) => conditionForms.any((f) => f.hasMatch(part.trim())));

  test('every scene file is loaded, linked and readable', () {
    final onDisk = Directory('assets/scenes')
        .listSync()
        .map((f) => f.path.replaceAll(r'\', '/'))
        .where((p) => p.endsWith('.json'))
        .toSet();
    expect(onDisk.difference(SceneRepository.sceneFiles.toSet()), isEmpty,
        reason: 'scene files on disk that SceneRepository never loads');

    final scenes = <String, Map<String, dynamic>>{};
    for (final path in SceneRepository.sceneFiles) {
      for (final s in jsonDecode(File(path).readAsStringSync()) as List) {
        final id = s['sceneId'] as String;
        expect(scenes.containsKey(id), isFalse, reason: 'duplicate scene $id');
        scenes[id] = s as Map<String, dynamic>;
      }
    }

    final problems = <String>[];
    scenes.forEach((id, s) {
      for (final key in (s['narrativeVariants'] as Map? ?? {}).keys) {
        if (!readable(key as String)) problems.add('$id: variant "$key"');
      }
      // A remembered passage that cannot be read, or has lost the
      // paragraph it follows, would vanish or land in the wrong place.
      for (final m in s['remembers'] as List? ?? const []) {
        if (!readable(m['when'] as String)) {
          problems.add('$id: remembers "${m['when']}"');
        }
        final after = m['after'];
        for (final opening in [
          if (after is List) ...after else if (after != null) after
        ]) {
          final found = [
            s['narrative'] as String,
            ...(s['narrativeVariants'] as Map? ?? {}).values.cast<String>(),
          ].any((n) =>
              n.split('\n\n').any((p) => p.startsWith(opening as String)));
          if (!found) problems.add('$id: nothing starts with "$opening"');
        }
      }
      (s['redirects'] as Map? ?? {}).forEach((key, target) {
        if (!readable(key as String)) problems.add('$id: redirect "$key"');
        if (!scenes.containsKey(target)) {
          problems.add('$id: redirect -> missing "$target"');
        }
      });
      for (final c in s['choices'] as List) {
        for (final target in [c['outcomeSuccessNode'], c['outcomeFailNode']]) {
          if (target != null && !scenes.containsKey(target)) {
            problems.add('$id: choice ${c['id']} -> missing "$target"');
          }
        }
        final condition = c['condition'] as String?;
        if (condition != null && !readable(condition)) {
          problems.add('$id: choice ${c['id']} condition "$condition"');
        }
        if (c['battle'] != null && !Enemies.all.containsKey(c['battle'])) {
          problems
              .add('$id: choice ${c['id']} fights unknown "${c['battle']}"');
        }
        for (final key in (c['effects'] as Map? ?? {}).keys) {
          if (!effectForms.hasMatch(key as String)) {
            problems.add('$id: choice ${c['id']} effect "$key" does nothing');
          }
        }
        if (c['requiredAttribute'] != null && c['outcomeFailNode'] == null) {
          problems.add('$id: choice ${c['id']} has a check but no fail node');
        }
      }
    });
    // 93 written scenes once sat here for a dozen versions with no way in.
    final code = Directory('lib')
        .listSync(recursive: true)
        .whereType<File>()
        // Not the screens: they name scenes only to draw them.
        .where((f) => f.path.endsWith('.dart') && !f.path.contains('/ui/'))
        .map((f) => f.readAsStringSync())
        .join();
    final open = [
      for (final id in scenes.keys)
        if (code.contains("'$id'")) id
    ];
    final reached = open.toSet();
    while (open.isNotEmpty) {
      final s = scenes[open.removeLast()]!;
      for (final to in [
        ...(s['redirects'] as Map? ?? {}).values,
        for (final c in s['choices'] as List) ...[
          c['outcomeSuccessNode'],
          c['outcomeFailNode'],
        ],
      ]) {
        if (to != null && scenes.containsKey(to) && reached.add(to as String)) {
          open.add(to);
        }
      }
    }
    for (final id in scenes.keys) {
      if (!reached.contains(id)) problems.add('$id: nothing leads here');
    }
    expect(problems, isEmpty, reason: problems.join('\n'));
    // A page that names a picture gets it through the same door as the rest:
    // one that is not listed was drawn as a raw sheet, both frames at once.
    for (final s in scenes.values) {
      final id = s['illustrationId'];
      if (id != null) {
        expect(Pictures.all, contains(id), reason: '${s['sceneId']}');
      }
    }
  });

  test('no page has only one button, bar the memories', () {
    // Someone else's memory (eyes_) cannot be changed, so it may have one.
    expect([
      for (final f in Directory('assets/scenes').listSync().whereType<File>())
        for (final s in jsonDecode(f.readAsStringSync()) as List)
          if ((s['choices'] as List).length == 1 &&
              !(s['sceneId'] as String).startsWith('eyes_'))
            s['sceneId']
    ], isEmpty);
  });

  test('every picture and hero portrait has its image file', () {
    for (final id in Pictures.all.keys) {
      expect(File('assets/images/illustrations/$id.png').existsSync(), isTrue,
          reason: 'no picture for $id; run python3 tool/make_art.py');
    }
    for (final s in Portrait.speakers) {
      final file = 'assets/images/portraits/${Portrait.forSpeaker(s)}.png';
      expect(File(file).existsSync(), isTrue, reason: 'no face for $s');
    }
    for (final p in Portraits.all) {
      expect(File('assets/images/portraits/$p.png').existsSync(), isTrue,
          reason: 'no portrait $p; run python3 tool/pixel_portraits.py');
    }
  });
}
