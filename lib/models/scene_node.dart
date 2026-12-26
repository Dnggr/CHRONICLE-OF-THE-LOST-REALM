/// A single choice available inside a scene.
///
/// [conditionExpression] gates whether the choice is even shown, e.g.
/// "flags.sun_temple_destroyed == true" or "inventory.contains('poultice')".
/// Leave null for a choice that is always available.
///
/// [requiredAttribute] + [difficultyClass] together define an optional
/// 1d20 + attribute-modifier stat check. If [requiredAttribute] is null,
/// the choice always resolves to [outcomeSuccessNode] with no roll.
class SceneChoice {
  final String id;
  final String label;
  final String? conditionExpression;
  final String? requiredAttribute;
  final int? difficultyClass;
  final String outcomeSuccessNode;
  final String? outcomeFailNode;

  /// A short, non-spoiler promise shown beneath the choice before it is made.
  /// It tells the reader what immediate kind of moment they are choosing
  /// (conversation, violence, departure, bargain) without revealing a roll or
  /// later branch.
  final String? preview;

  /// The immediate reaction inserted into the reading log after this choice.
  /// This bridges the player's action and the next scene so choices do not
  /// read like teleporters between plot beats.
  final String? aftermath;
  final String? aftermathFailure;

  /// Set of "world_flags" or "run_history" entries to apply when this
  /// choice is taken, regardless of success/fail. Example:
  /// { "world_flags.sun_temple_destroyed": true }
  final Map<String, dynamic> effects;

  /// If true, taking this choice ends the current run in death.
  /// Enemy id from lib/data/enemies.dart. Taking this choice starts a
  /// turn-based fight: win goes to outcomeSuccessNode, fleeing goes to
  /// outcomeFailNode, losing is death.
  final String? battle;

  final bool isFatal;
  final String? fatalCause;

  const SceneChoice({
    required this.id,
    required this.label,
    this.conditionExpression,
    this.requiredAttribute,
    this.difficultyClass,
    required this.outcomeSuccessNode,
    this.outcomeFailNode,
    this.preview,
    this.aftermath,
    this.aftermathFailure,
    this.effects = const {},
    this.battle,
    this.isFatal = false,
    this.fatalCause,
  });

  factory SceneChoice.fromJson(Map<String, dynamic> json) {
    return SceneChoice(
      id: json['id'] as String,
      label: json['label'] as String,
      conditionExpression: json['condition'] as String?,
      requiredAttribute: json['requiredAttribute'] as String?,
      difficultyClass: json['difficultyClass'] as int?,
      outcomeSuccessNode: json['outcomeSuccessNode'] as String,
      outcomeFailNode: json['outcomeFailNode'] as String?,
      preview: json['preview'] as String?,
      aftermath: json['aftermath'] as String?,
      aftermathFailure: json['aftermathFailure'] as String?,
      effects: (json['effects'] as Map?)?.cast<String, dynamic>() ?? const {},
      battle: json['battle'] as String?,
      isFatal: json['isFatal'] as bool? ?? false,
      fatalCause: json['fatalCause'] as String?,
    );
  }

  bool get hasStatCheck => requiredAttribute != null && difficultyClass != null;
}

/// A passage a scene gains when [when] holds: the choice was made long
/// before, and this is where it is remembered. It goes in straight after
/// the paragraph that starts with one of [after], or at the end when that
/// is empty.
class SceneMemory {
  final String when;
  final String text;
  final List<String> after;

  const SceneMemory(
      {required this.when, required this.text, this.after = const []});

  /// `after` is one opening, or a list with one for each variant.
  factory SceneMemory.fromJson(Map<String, dynamic> json) => SceneMemory(
        when: json['when'] as String,
        text: json['text'] as String,
        after: switch (json['after']) {
          null => const [],
          final List<dynamic> many => many.cast<String>(),
          final one => [one as String],
        },
      );

  /// [narrative] with this passage in its place. A variant that holds none
  /// of the paragraphs tells of another outcome, where the passage would be
  /// untrue: it is left as it was.
  String into(String narrative) {
    if (after.isEmpty) return '$narrative\n\n$text';
    final pages = narrative.split('\n\n');
    for (final opening in after) {
      final i = pages.indexWhere((p) => p.startsWith(opening));
      if (i >= 0) return (pages..insert(i + 1, text)).join('\n\n');
    }
    return narrative;
  }
}

/// The scale of a story node. A world event begins/ends an arc; common events
/// are the relationship, travel, conversation, and consequence beats inside it.
enum StoryNodeType { worldEvent, commonEvent }

/// A single node in the story graph. Loaded from assets/scenes/*.json.
///
/// [narrativeVariants] lets one scene id show different prose depending on
/// which world flag is currently true, without needing a separate node.
/// Keys are condition expressions (same syntax as SceneChoice.condition),
/// checked in order; the first match wins, otherwise [narrative] is used.
class SceneNode {
  final String sceneId;
  final String arcId;
  final String? arcTitle;
  final StoryNodeType nodeType;
  final String? illustrationId;

  /// The picture the page opens with: its own, or one it shares.
  String get picture => illustrationId ?? sceneId;
  final String narrative;
  final Map<String, String> narrativeVariants;

  /// What the scene knows about this hero: small things they did or were
  /// told, coming back where they matter. See [SceneMemory].
  final List<SceneMemory> remembers;
  final List<SceneChoice> choices;

  /// Condition -> scene id, checked in order the moment the scene is
  /// entered: the first that holds sends the hero there instead. A great
  /// event an earlier hero already settled redirects to its aftermath.
  final Map<String, String> redirects;

  /// Whose eyes this scene is seen through, when they are not the
  /// hero's ('Wat, a soldier, aged seventeen'). 'You' marks the return.
  final String? viewpoint;

  const SceneNode({
    required this.sceneId,
    this.arcId = 'legacy',
    this.arcTitle,
    this.nodeType = StoryNodeType.commonEvent,
    this.illustrationId,
    required this.narrative,
    this.narrativeVariants = const {},
    this.remembers = const [],
    required this.choices,
    this.redirects = const {},
    this.viewpoint,
  });

  factory SceneNode.fromJson(Map<String, dynamic> json) {
    final choicesJson = (json['choices'] as List?) ?? const [];
    final variantsJson = (json['narrativeVariants'] as Map?) ?? const {};
    return SceneNode(
      sceneId: json['sceneId'] as String,
      arcId: json['arcId'] as String? ?? 'legacy',
      arcTitle: json['arcTitle'] as String?,
      nodeType: json['nodeType'] == 'world'
          ? StoryNodeType.worldEvent
          : StoryNodeType.commonEvent,
      illustrationId: json['illustrationId'] as String?,
      narrative: json['narrative'] as String,
      remembers: [
        for (final m in json['remembers'] as List? ?? const [])
          SceneMemory.fromJson((m as Map).cast<String, dynamic>())
      ],
      narrativeVariants: variantsJson.cast<String, String>(),
      choices: choicesJson
          .map((c) => SceneChoice.fromJson(c as Map<String, dynamic>))
          .toList(),
      redirects:
          (json['redirects'] as Map?)?.cast<String, String>() ?? const {},
      viewpoint: json['viewpoint'] as String?,
    );
  }
}
