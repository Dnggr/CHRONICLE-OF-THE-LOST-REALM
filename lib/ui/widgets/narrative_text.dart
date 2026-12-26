import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../engine/game_controller.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../voices.dart';

/// Renders narrative prose in a serif "book page" style, with an
/// optional illustration dropped inline (matching the reference
/// screenshot, where the image sits between two blocks of text).
///
/// [illustrationId] maps to assets/images/illustrations/<id>.png.
/// If the asset is missing (e.g. you haven't added art yet), this
/// widget shows a placeholder box instead of crashing - useful while
/// you're still writing scenes before sourcing final art.
///
/// PROBLEM (this session): scene JSON had no way to write actual
/// back-and-forth dialogue - every line rendered as plain narration
/// prose, even a line like `"No understand. This is happy, question?"`
/// with no indication of who's speaking. The reference screenplay
/// excerpt shows the format the user wants: a centered/indented
/// character name, then their line below it, with italics used for
/// emphasis. SOLUTION: added a small text markup scene writers can use
/// directly inside a `narrative` string in JSON:
///   - a line starting with `@Name: ` renders as a screenplay-style
///     dialogue block (name label above, indented line below), instead
///     of a plain paragraph.
///   - `_word or phrase_` (inside ANY line, narration or dialogue)
///     renders in italics, for the kind of mid-sentence emphasis the
///     reference script uses ("The _exact opposite_ of the stoic
///     demeanor...").
/// No new JSON fields were needed - this all lives inside the existing
/// `narrative`/`narrativeVariants` strings, so every scene already
/// written keeps working unchanged; only scenes that opt into the `@`
/// prefix get the dialogue treatment.
class NarrativeText extends StatelessWidget {
  final String text;
  final String? illustrationId;

  /// When a player has just selected a choice, the next story block unfolds
  /// line-by-line instead of appearing fully rendered below the scroll.
  final bool animate;
  final VoidCallback? onRevealProgress;

  /// How long each line takes to arrive. A paragraph read on its own,
  /// one per tap, arrives slower than lines in a running passage.
  final Duration revealDuration;

  /// Milliseconds between one word and the next while text fades in.
  final int wordPace;

  /// A wait before the first word, for a line that should land late.
  final int startDelay;

  /// Fires to finish every word fade at once: the reader tapped while a
  /// paragraph was still arriving.
  static final finishAll = ValueNotifier<int>(0);

  static const _wordFade = 280;
  static final _word = RegExp(r'\s*\S+\s*');

  /// About how long [text] takes to fade in at [wordPace], so the screen
  /// knows whether a tap should finish it or move on.
  static int revealTime(String text, {int wordPace = 45, int startDelay = 0}) {
    var clock = startDelay;
    for (final line in text.split('\n')) {
      final m = _dialoguePattern.firstMatch(line.trim());
      final body = m?.group(2) ?? line;
      if (m != null) clock += 220;
      clock += _word.allMatches(body.replaceAll('_', '')).length * wordPace;
    }
    return clock + _wordFade;
  }

  /// How a speaker feels about the hero right now, as one word for the
  /// name plate (see NpcMind.mood). Null hides it.
  final String? Function(String speaker)? moodOf;

  static final RegExp _dialoguePattern = RegExp(r'^@([^:]+):\s*(.*)$');
  static final RegExp _emphasisPattern = RegExp(r'_(.+?)_');

  const NarrativeText({
    super.key,
    required this.text,
    this.illustrationId,
    this.animate = false,
    this.onRevealProgress,
    this.revealDuration = const Duration(milliseconds: 260),
    this.wordPace = 45,
    this.startDelay = 0,
    this.moodOf,
  });

  @override
  Widget build(BuildContext context) {
    final lines = text.split('\n');
    final c = Px.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        ...(() {
          final widgets = <Widget>[];
          final moodShown = <String>{};
          var revealIndex = 0;
          // When the next line's first word starts, in milliseconds.
          var clock = startDelay;
          Widget words(String source, TextStyle style,
              {int lead = 0, Color? glow}) {
            final spans = _emphasisSpans(source, style);
            if (!animate) return Text.rich(TextSpan(children: spans));
            final start = clock + lead;
            final count = spans.fold<int>(
                0, (n, s) => n + _word.allMatches(s.text ?? '').length);
            clock = start + count * wordPace;
            return _WordFade(
              spans: spans,
              delay: start,
              pace: wordPace,
              glow: glow,
              onDone: onRevealProgress,
            );
          }

          Widget reveal(Widget child) {
            final index = revealIndex++;
            if (!animate) return child;
            return _RevealLine(
              duration: revealDuration,
              delay: Duration(milliseconds: index * 75),
              onProgress: onRevealProgress,
              child: child,
            );
          }

          for (final rawLine in lines) {
            final line = rawLine;
            final trimmed = line.trim();
            final dialogueMatch = _dialoguePattern.firstMatch(trimmed);

            if (trimmed.startsWith('+') || trimmed.startsWith('-')) {
              widgets.add(reveal(
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 2),
                  child: Text(
                    trimmed,
                    style: Px.body(
                      15,
                      trimmed.startsWith('+')
                          ? Px.of(context).good
                          : Px.of(context).bad,
                      weight: FontWeight.w600,
                    ),
                  ),
                ),
              ));
            } else if (dialogueMatch != null) {
              final speaker = dialogueMatch.group(1)!.trim();
              final at = clock;
              final said = dialogueMatch.group(2)!.trim();
              final talk =
                  _word.allMatches(said.replaceAll('_', '')).length * wordPace;
              widgets.add(_FadeAt(
                delay: animate ? at : 0,
                child: _DialogueLine(
                  speaker: speaker,
                  words: words(
                    said,
                    Voices.line(Voices.of(speaker), 17, c.text),
                    lead: 220,
                    glow: _DialogueLine.plateOf(speaker),
                  ),
                  startAt: at,
                  talk: talk,
                  felt: LiveArt.moodOf(speaker, said),
                  shout: said.contains('!'),
                  // Once per speaker per block: a mood on every line of a
                  // shouting match read as a stuck label.
                  mood: moodShown.add(dialogueMatch.group(1)!.trim())
                      ? moodOf?.call(dialogueMatch.group(1)!.trim())
                      : null,
                  speaking: animate,
                ),
              ));
            } else if (trimmed.isEmpty) {
              widgets.add(reveal(const SizedBox(height: 12)));
            } else {
              widgets.add(words(line, Px.body(17, c.text)));
            }
          }
          return widgets;
        })(),
        if (illustrationId != null) ...[
          const SizedBox(height: 16),
          // PROBLEM (UI pass, this session): every text line in a fresh
          // block eased in via _RevealLine, but the illustration next to
          // them just popped in at full opacity - inconsistent with the
          // rest of the "relaxing to read" reveal. SOLUTION: reuse the
          // same [animate] flag this widget already receives, so the
          // image only fades in when it's part of a genuinely new block
          // (never replays for already-read entries on rebuild).
          animate
              ? TweenAnimationBuilder<double>(
                  tween: Tween(begin: 0, end: 1),
                  duration: const Duration(milliseconds: 420),
                  curve: Curves.easeOut,
                  builder: (context, value, child) => Opacity(
                    opacity: value,
                    child: child,
                  ),
                  child: _Illustration(illustrationId: illustrationId!),
                )
              : _Illustration(illustrationId: illustrationId!),
          const SizedBox(height: 16),
        ],
      ],
    );
  }

  /// Splits [source] on `_..._` runs, returning alternating normal/
  /// italic TextSpans built from [baseStyle]. Shared by both plain
  /// narration lines and _DialogueLine below, so emphasis markup works
  /// identically in either.
  static List<TextSpan> _emphasisSpans(String source, TextStyle baseStyle) {
    final spans = <TextSpan>[];
    var cursor = 0;
    for (final match in _emphasisPattern.allMatches(source)) {
      if (match.start > cursor) {
        spans.add(TextSpan(
            text: source.substring(cursor, match.start), style: baseStyle));
      }
      spans.add(TextSpan(
        text: match.group(1),
        // Emphasis inside an italic line (all speech) stands upright.
        style: baseStyle.copyWith(
            fontStyle: baseStyle.fontStyle == FontStyle.italic
                ? FontStyle.normal
                : FontStyle.italic),
      ));
      cursor = match.end;
    }
    if (cursor < source.length) {
      spans.add(TextSpan(text: source.substring(cursor), style: baseStyle));
    }
    return spans;
  }
}

/// A small, staggered reveal is intentionally used instead of a character
/// typewriter: the latter would briefly mis-parse `@Name:` dialogue markup
/// while only half a speaker tag had appeared. Expanding complete lines keeps
/// screenplay dialogue formatted correctly throughout the animation.
///
/// PROBLEM (UI pass, this session): this is the actual root cause of the
/// "clicking choices sucks" complaint. `onProgress` (SceneScreen's
/// `_followNarrativeReveal`, which keeps the scroll position pinned to
/// the growing bottom edge) was wired to `AnimationController.addListener`
/// - which fires on EVERY animation tick, not once per line. A single
/// 260ms reveal at 60fps calls it roughly 15 times, and every one of
/// those calls used to trigger `ScrollController.jumpTo` (see
/// SceneScreen), i.e. a hard, instant re-snap of the scroll position -
/// once per frame, per line, stacked across every line in the new
/// block. That's what actually "sucked": the reading area visibly
/// juddered instead of smoothly following the text as it appeared.
/// SOLUTION: switch from `addListener` (every tick) to
/// `addStatusListener` firing only on `AnimationStatus.completed` (once
/// per line, right as that line finishes revealing). Paired with
/// SceneScreen switching its follow-scroll from `jumpTo` to a short
/// `animateTo`, the scroll now eases along with the text instead of
/// snapping repeatedly underneath it.
class _RevealLine extends StatefulWidget {
  final Duration delay;
  final VoidCallback? onProgress;
  final Duration duration;
  final Widget child;

  const _RevealLine({
    required this.delay,
    required this.onProgress,
    this.duration = const Duration(milliseconds: 260),
    required this.child,
  });

  @override
  State<_RevealLine> createState() => _RevealLineState();
}

class _RevealLineState extends State<_RevealLine>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: widget.duration,
    )..addStatusListener((status) {
        // Fires once, right as this specific line finishes revealing -
        // NOT on every intermediate frame. See the class doc above for
        // why the old per-frame version was the actual source of the
        // "clicking a choice feels janky" complaint.
        if (status == AnimationStatus.completed) {
          widget.onProgress?.call();
        }
      });
    _startAfterDelay();
  }

  Future<void> _startAfterDelay() async {
    await Future<void>.delayed(widget.delay);
    if (mounted) _controller.forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final curved =
        CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic);
    return SizeTransition(
      sizeFactor: curved,
      axisAlignment: -1,
      child: FadeTransition(
        opacity: curved,
        child: SlideTransition(
          position: Tween<Offset>(
            begin: const Offset(0, 0.08),
            end: Offset.zero,
          ).animate(curved),
          child: widget.child,
        ),
      ),
    );
  }
}

/// A line of speech: the speaker's name on a small coloured plate, then
/// their words set against a bar of the same colour. Each speaker keeps
/// one colour for the whole game, so a long exchange can be followed by
/// colour alone without re-reading the names.
class _DialogueLine extends StatelessWidget {
  final String speaker;
  final Widget words;
  final String? mood;

  /// True while the line is newly arrived: the face nods as it speaks.
  final bool speaking;

  /// When the line starts (ms after the paragraph), and how long its
  /// words take: the face talks for exactly that long.
  final int startAt;
  final int talk;

  /// A line with "!" in it: the face jolts as the shout starts.
  final bool shout;

  /// What their face does with this line.
  final Mood felt;

  const _DialogueLine({
    this.felt = Mood.own,
    required this.speaker,
    required this.words,
    this.mood,
    this.speaking = false,
    this.startAt = 0,
    this.talk = 1650,
    this.shout = false,
  });

  /// Each speaker keeps one colour: their name plate, the bar beside
  /// their words, the glow of a word as it is spoken.
  static Color plateOf(String speaker) =>
      _plates[speaker.codeUnits.fold<int>(0, (a, b) => a + b) % _plates.length];

  static const _moodColors = {
    'devoted': Px.gold,
    'trusting': Px.verdigris,
    'warming': Px.verdigris,
    'wary': Px.oxblood,
    'hostile': Px.oxblood,
    'estranged': Px.oxblood,
  };

  static const _plates = [
    Px.oxblood,
    Px.verdigris,
    Color(0xFF3B5B8C),
    Color(0xFF6B3F7A),
    Color(0xFF8A5A2B),
  ];

  @override
  Widget build(BuildContext context) {
    // Sum of code units, not hashCode: it must be the same on every run.
    final plate = plateOf(speaker);
    // The hero answers with the face they were made with.
    final face = speaker == 'You'
        ? context.read<GameController?>()?.character?.portraitId
        : Portrait.forSpeaker(speaker);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (face != null)
            Padding(
              padding: const EdgeInsets.only(right: 10, top: 1),
              child: speaking
                  ? _Speaker(
                      face: face,
                      felt: felt,
                      plate: plate,
                      startAt: startAt,
                      talk: talk,
                      shout: shout,
                    )
                  : Portrait(face, mood: felt, size: 52),
            ),
          Expanded(child: _speech(context, plate)),
        ],
      ),
    );
  }

  Widget _speech(BuildContext context, Color plate) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            PxBox(
              fill: plate,
              border: plate,
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              child: Text(
                speaker,
                style: Px.body(13, Px.vellum,
                    weight: FontWeight.w700, height: 1.1),
              ),
            ),
            if (mood != null) ...[
              const SizedBox(width: 8),
              Container(
                  width: 7,
                  height: 7,
                  color: _moodColors[mood] ?? Px.of(context).muted),
              const SizedBox(width: 5),
              Text(mood!,
                  style: Px.body(12, Px.of(context).muted, height: 1.1)),
            ],
          ],
        ),
        Container(
          margin: const EdgeInsets.only(left: Px.unit),
          padding: const EdgeInsets.fromLTRB(11, 5, 8, 3),
          decoration: BoxDecoration(
            border: Border(left: BorderSide(color: plate, width: Px.unit)),
          ),
          child: words,
        ),
      ],
    );
  }
}

/// Words that fade in one after another. Every word is laid out from the
/// start, only transparent, so lines never reflow as the text arrives.
class _WordFade extends StatefulWidget {
  final List<TextSpan> spans;
  final int delay;
  final int pace;
  final VoidCallback? onDone;

  /// A spoken word arrives in the speaker's colour and cools to ink.
  final Color? glow;

  const _WordFade({
    required this.spans,
    required this.delay,
    required this.pace,
    this.onDone,
    this.glow,
  });

  @override
  State<_WordFade> createState() => _WordFadeState();
}

class _WordFadeState extends State<_WordFade>
    with SingleTickerProviderStateMixin {
  late final List<(String, TextStyle?)> _words = [
    for (final span in widget.spans)
      for (final m in NarrativeText._word.allMatches(span.text ?? ''))
        (m.group(0)!, span.style),
  ];
  static const _cool = 700;
  late final int _total = widget.delay +
      _words.length * widget.pace +
      NarrativeText._wordFade +
      (widget.glow == null ? 0 : _cool);
  late final _c = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: _total),
  );

  void _finish() => _c.value = 1;

  @override
  void initState() {
    super.initState();
    _c.addStatusListener((s) {
      if (s == AnimationStatus.completed) widget.onDone?.call();
    });
    NarrativeText.finishAll.addListener(_finish);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.of(context).disableAnimations) {
      _c.value = 1;
    } else if (_c.value == 0 && !_c.isAnimating) {
      _c.forward();
    }
  }

  @override
  void dispose() {
    NarrativeText.finishAll.removeListener(_finish);
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final now = _c.value * _total;
          return Text.rich(TextSpan(children: [
            for (final (i, (word, style)) in _words.indexed)
              () {
                final since = now - widget.delay - i * widget.pace;
                final shown = (since / NarrativeText._wordFade).clamp(0.0, 1.0);
                var color = style?.color;
                final glow = widget.glow;
                if (color != null && glow != null && _c.value < 1) {
                  final cool = ((since - NarrativeText._wordFade * 0.5) / _cool)
                      .clamp(0.0, 1.0);
                  color =
                      Color.lerp(glow, color, Curves.easeIn.transform(cool));
                }
                return TextSpan(
                  text: word,
                  style: style?.copyWith(
                    color: color?.withValues(alpha: color.a * shown),
                  ),
                );
              }(),
          ]));
        },
      );
}

/// Shows [child] after [delay] milliseconds, with a short fade: the
/// speaker's face and name arrive just before their words.
class _FadeAt extends StatelessWidget {
  final int delay;
  final Widget child;
  const _FadeAt({required this.delay, required this.child});

  @override
  Widget build(BuildContext context) {
    if (delay == 0) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: Duration(milliseconds: delay + 260),
      builder: (context, t, child) {
        final ms = t * (delay + 260);
        return Opacity(
          opacity: ((ms - delay) / 260).clamp(0.0, 1.0),
          child: child,
        );
      },
      child: child,
    );
  }
}

class _Illustration extends StatelessWidget {
  final String illustrationId;

  const _Illustration({required this.illustrationId});

  @override
  Widget build(BuildContext context) {
    final path = 'assets/images/illustrations/$illustrationId.png';
    // The frame is drawn only round a picture that loaded: a picture not
    // drawn yet shows nothing at all, never a file name or an empty box.
    return Image.asset(
      path,
      fit: BoxFit.cover,
      frameBuilder: (context, child, frame, _) => frame == null
          ? const SizedBox.shrink()
          : DecoratedBox(
              decoration: BoxDecoration(
                border: Border.all(color: Px.of(context).text, width: Px.unit),
              ),
              child: child,
            ),
      errorBuilder: (context, error, stackTrace) => const SizedBox.shrink(),
    );
  }
}

/// A speaker's face while their line arrives. It slides in from the
/// side, its frame lights in the speaker's colour while they talk, the
/// mouth moves for exactly as long as the words take, the head dips in
/// pixel steps as they speak, and a shout jolts it sideways.
class _Speaker extends StatefulWidget {
  final String face;
  final Mood felt;
  final Color plate;
  final int startAt;
  final int talk;
  final bool shout;

  const _Speaker({
    required this.face,
    required this.felt,
    required this.plate,
    required this.startAt,
    required this.talk,
    required this.shout,
  });

  @override
  State<_Speaker> createState() => _SpeakerState();
}

class _SpeakerState extends State<_Speaker>
    with SingleTickerProviderStateMixin {
  static const _enter = 300, _lead = 220, _fade = 450;
  late final int _total = widget.startAt + _lead + widget.talk + _fade;
  late final _c = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: _total),
  );

  void _finish() => _c.value = 1;

  @override
  void initState() {
    super.initState();
    NarrativeText.finishAll.addListener(_finish);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.of(context).disableAnimations) {
      _c.value = 1;
    } else if (_c.value == 0 && !_c.isAnimating) {
      _c.forward();
    }
  }

  @override
  void dispose() {
    NarrativeText.finishAll.removeListener(_finish);
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final ms = _c.value * _total - widget.startAt;
          final talkFrom = _lead.toDouble(), talkTo = _lead + widget.talk;
          final talking = ms >= talkFrom && ms < talkTo && _c.value < 1;

          // Slide in from the left, overshooting a pixel.
          final enter =
              Curves.easeOutBack.transform((ms / _enter).clamp(0.0, 1.0));
          var dx = (-12 * (1 - enter)).roundToDouble();
          // A shout: three sharp pixel jolts as it starts.
          if (widget.shout && ms >= talkFrom && ms < talkFrom + 240) {
            dx += ((ms - talkFrom) ~/ 40).isEven ? 2 : -2;
          }
          // Dips in pixel steps while the words come.
          final dy = talking && ((ms - talkFrom) ~/ 260).isOdd ? 2.0 : 0.0;
          // The frame glows while talking, then fades back.
          final glow = ms < talkFrom
              ? ((ms / talkFrom).clamp(0.0, 1.0))
              : ms < talkTo
                  ? 1.0
                  : (1 - (ms - talkTo) / _fade).clamp(0.0, 1.0);

          return Transform.translate(
            offset: Offset(dx, dy),
            child: Stack(
              children: [
                Portrait(
                  widget.face,
                  // The feeling comes as they begin to speak.
                  mood: ms >= talkFrom ? widget.felt : Mood.own,
                  size: 52,
                  speaking: talking,
                  talkFor: Duration(milliseconds: widget.talk),
                ),
                if (glow > 0)
                  Positioned.fill(
                    child: IgnorePointer(
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          border: Border.all(
                            color: widget.plate.withValues(alpha: glow),
                            width: 3,
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          );
        },
      );
}
