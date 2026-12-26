import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/data/arcs.dart';
import 'package:lost_realm/data/lessons.dart';
import 'package:lost_realm/data/scene_repository.dart';
import 'package:lost_realm/models/app_settings.dart';
import 'package:lost_realm/models/character_state.dart';
import 'package:lost_realm/ui/page_themes.dart';
import 'package:lost_realm/ui/screens/scene_screen.dart';
import 'package:lost_realm/ui/widgets/choice_button.dart';

/// Reading: the pages, the paragraphs, the buttons and what is learned.
void main() {
  final scenes = [
    for (final path in SceneRepository.sceneFiles)
      ...jsonDecode(File(path).readAsStringSync()) as List,
  ].cast<Map<String, dynamic>>();

  double contrast(Color a, Color b) {
    final x = a.computeLuminance(), y = b.computeLuminance();
    return (max(x, y) + 0.05) / (min(x, y) + 0.05);
  }

  test('every page theme is easy to read', () {
    expect(PageTheme.all.map((t) => t.id).toSet().length, PageTheme.all.length);
    for (final t in PageTheme.all) {
      for (final paper in [t.page, t.panel]) {
        expect(contrast(t.text, paper), greaterThan(7), reason: t.id);
        expect(contrast(t.muted, paper), greaterThan(4.5), reason: t.id);
        expect(contrast(t.accent, paper), greaterThan(4), reason: t.id);
        expect(contrast(t.good, paper), greaterThan(4.5), reason: t.id);
        expect(contrast(t.bad, paper), greaterThan(4.5), reason: t.id);
      }
    }
  });

  test('an old dark-mode save opens on Night', () {
    expect(AppSettings.fromJson({'darkMode': true}).pageTheme, 'night');
    expect(AppSettings.fromJson({'darkMode': false}).pageTheme, 'parchment');
    expect(AppSettings.fromJson({'pageTheme': 'rose'}).pageTheme, 'rose');
  });

  test('long paragraphs are broken up and no word is lost', () {
    String bare(String s) => s
        .replaceAll(RegExp(r'(^|\n)@[^:\n]+:'), ' ')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
    var longest = 0;
    for (final s in scenes) {
      for (final raw in [
        s['narrative'] as String,
        ...(s['narrativeVariants'] as Map? ?? {}).values.cast<String>(),
        for (final m in s['remembers'] as List? ?? const []) m['text'] as String,
      ]) {
        // Names are filled in before the page is broken up.
        final text = raw.replaceAll(RegExp(r'\{[^}]*\}'), 'Ada');
        final beats = beatsOf(text);
        expect(bare(beats.map((b) => '\n$b').join('\n')), bare(text),
            reason: s['sceneId'] as String);
        for (final b in beats) {
          expect('_'.allMatches(b).length.isEven, isTrue,
              reason: 'italics cut in half in ${s['sceneId']}: $b');
          longest = max(longest, b.split(RegExp(r'\s+')).length);
        }
      }
    }
    expect(longest, lessThan(80));
  });

  test('a label sheds its stage directions', () {
    expect(readLabel('Read the soil (Wisdom check)'),
        (text: 'Read the soil', silver: null));
    expect(readLabel('Give what you can (-15 Silver)'),
        (text: 'Give what you can', silver: -15));
    expect(readLabel('"Hold on." (Charisma check)').text, '"Hold on."');
    expect(readLabel('Sit (quietly)').text, 'Sit (quietly)');
    for (final s in scenes) {
      for (final c in s['choices'] as List) {
        expect(readLabel(c['label'] as String).text, isNotEmpty);
      }
    }
  });

  test('every chapter says what is happening and what is at stake', () {
    for (final s in scenes) {
      final title = s['arcTitle'] as String?;
      if (title == null ||
          title.contains('Afterward') ||
          title.contains('Long Quiet')) {
        continue;
      }
      expect(Arcs.byTitle(title), isNotNull, reason: title);
    }
  });

  test('a lesson is learned once, helps once, and survives a save', () {
    final hero = CharacterState(name: 'A');
    expect(hero.learn('share'), isTrue);
    expect(hero.learn('share'), isFalse);
    expect(hero.learn('no such thing'), isFalse);
    expect(hero.attributes['charisma'], 11);
    final again = CharacterState.fromJson(
        jsonDecode(jsonEncode(hero.toJson())) as Map<String, dynamic>);
    expect(again.lessons, ['share']);
    final old = hero.toJson()..remove('lessons');
    expect(
        CharacterState.fromJson(
                jsonDecode(jsonEncode(old)) as Map<String, dynamic>)
            .lessons,
        isEmpty);
  });

  test('every lesson in the story exists, and each question offers three', () {
    var asked = 0;
    for (final s in scenes) {
      final taught = [
        for (final c in s['choices'] as List)
          if ((c['effects'] as Map?)?['lesson'] case final id?) id,
      ];
      if (taught.isEmpty) continue;
      asked++;
      expect(taught.toSet().length, 3, reason: s['sceneId'] as String);
      expect(taught.every((id) => Lessons.byId(id) != null), isTrue);
    }
    expect(asked * 3, Lessons.all.length);
  });
}
