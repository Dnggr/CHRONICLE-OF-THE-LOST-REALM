import 'package:flutter_test/flutter_test.dart';
import 'package:lost_realm/models/scene_node.dart';

void main() {
  const page = 'He opens the door.\n\n@Tib: You came.\n\nHe sits.';

  test('a remembered passage follows the paragraph it belongs to', () {
    const m = SceneMemory(when: 'x', text: 'You had.', after: ['@Tib:']);
    expect(m.into(page),
        'He opens the door.\n\n@Tib: You came.\n\nYou had.\n\nHe sits.');
  });

  test('it goes last when it names no paragraph', () {
    const last = SceneMemory(when: 'x', text: 'You had.');
    expect(last.into(page), '$page\n\nYou had.');
  });

  test('a variant with another opening still finds it, or goes without', () {
    const other =
        SceneMemory(when: 'x', text: 'You had.', after: ['She', 'He s']);
    const lost = SceneMemory(when: 'x', text: 'You had.', after: ['She']);
    expect(other.into(page), '$page\n\nYou had.');
    expect(lost.into(page), page);
  });

  test('a scene reads its passages from JSON, and most have none', () {
    final scene = SceneNode.fromJson({
      'sceneId': 'a',
      'narrative': page,
      'choices': <dynamic>[],
      'remembers': [
        {'when': 'flags.x == true', 'text': 'You had.', 'after': 'He s'}
      ],
    });
    expect(scene.remembers.single.when, 'flags.x == true');
    expect(scene.remembers.single.after, ['He s']);
    expect(
        SceneNode.fromJson(
                {'sceneId': 'a', 'narrative': '', 'choices': <dynamic>[]})
            .remembers,
        isEmpty);
  });
}
