import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../engine/audio.dart';
import '../../engine/game_controller.dart';
import '../../engine/score.dart';
import '../../engine/settings_controller.dart';
import '../../models/scene_log_entry.dart';
import '../../models/scene_node.dart';
import '../../engine/dice_roller.dart';
import '../../engine/npc_mind.dart';
import '../../data/arcs.dart';
import '../../data/items.dart';
import '../widgets/item_icon.dart';
import '../../data/lessons.dart';
import '../../models/character_state.dart';
import '../effects.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../pixel_icons.dart';
import '../widgets/choice_button.dart';
import '../widgets/narrative_text.dart';
import '../widgets/road_walk.dart';
import '../widgets/stat_bar.dart';
import 'battle_screen.dart';
import 'death_screen.dart';
import 'journal_screen.dart';
import 'pack_screen.dart';
import 'trade_screen.dart';
import 'settings_screen.dart';

/// PROBLEM: this used to show exactly one scene at a time - picking a
/// choice replaced the whole reading area with the next scene, like
/// flipping a page rather than reading a continuous book. The user
/// wanted infinite scrolling: each choice appends the next block of
/// story below the current one, so earlier choices/text stay visible
/// (and re-readable) as you scroll up, like a visual-novel log.
///
/// SOLUTION: converted to a StatefulWidget so it can own a
/// ScrollController and auto-scroll to the bottom whenever
/// GameController.sceneLog grows - the actual list of what to render
/// now comes from `controller.sceneLog` (see game_controller.dart)
/// instead of a single `currentScene`.
///
/// PROBLEM (UI pass, this session): the user reported that clicking a
/// choice "sucks" - specifically two things, both traced back to this
/// file and its children:
///   1. The moment you tapped a choice, EVERY button in the list went
///      uniformly gray/disabled with no sense of which one you'd
///      picked, then the whole block vanished in favor of a tiny recap
///      line - an instant, unanimated swap.
///   2. While the next block's text revealed itself, the scroll
///      position visibly juddered - traced to the old scroll-follow
///      being called on every animation FRAME instead of once per
///      line (see narrative_text.dart for the actual fix) and to a
///      second, competing scroll-to-bottom animation firing at the
///      same time as that per-line follow.
/// SOLUTION: see `_LogEntryView` for the new confirm-then-collapse
/// transition (AnimatedSwitcher + ChoiceButton's isChosen/isDimmed
/// states).
///
/// Reading (2026-12-07): a scene now arrives one paragraph per tap,
/// anywhere on the page (a long press shows the rest). Each paragraph
/// lands at the bottom and the page moves up by itself (`_toBottom`),
/// so the reader never scrolls. Short narration lines hold back and
/// fade in slowly, for suspense. Choices appear after the last one.
class SceneScreen extends StatefulWidget {
  const SceneScreen({super.key});

  @override
  State<SceneScreen> createState() => _SceneScreenState();
}

class _SceneScreenState extends State<SceneScreen>
    with SingleTickerProviderStateMixin {
  final _scrollController = ScrollController();
  int _logLength = 0;
  @override
  void dispose() {
    _follow.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  /// The page never asks to be scrolled: each new paragraph lands at the
  /// bottom and everything above it glides up. While the paragraph opens
  /// its space, the view closes a part of the way to the bottom on every
  /// frame the screen draws, so it follows the growing page smoothly
  /// instead of jumping to wherever the bottom was when the tap happened.
  late final _follow = createTicker(_glide);
  Duration _glided = Duration.zero;
  static const _followFor = Duration(milliseconds: 1400);

  /// The newest chapter card, and how many seconds are left to look at it.
  BuildContext? _card;
  double _cardFor = 0;

  void _toBottom() {
    _follow.stop();
    _glided = Duration.zero;
    _follow.start();
  }

  void _glide(Duration elapsed) {
    final dt = (elapsed - _glided).inMicroseconds / 1e6;
    _glided = elapsed;
    // Two pages for a moment, when one fades out as the next comes in.
    if (_scrollController.positions.length != 1) return;
    final position = _scrollController.position;
    if (!position.hasContentDimensions) return;
    // A chapter card is looked at first, then the page moves on to the
    // words. A tap moves it on at once.
    final card = _card;
    _cardFor -= dt;
    final held = card != null && _cardFor > 0;
    var to = position.maxScrollExtent;
    if (held && card.mounted) {
      final box = card.findRenderObject();
      if (box != null && box.attached) {
        final top =
            RenderAbstractViewport.of(box).getOffsetToReveal(box, 0).offset;
        to = min(to, top - 10);
      }
    }
    final gap = to - position.pixels;
    if (gap.abs() < 0.5) {
      if (!held && elapsed > _followFor) _follow.stop();
      return;
    }
    // The same glide at 60 frames a second and at 120.
    _scrollController.jumpTo(position.pixels + gap * (1 - exp(-11 * dt)));
  }

  /// One tap, one paragraph. A long press shows the rest of the scene at
  /// once, for a reader who has been here before.
  ///
  /// A tap while the words of a paragraph are still fading in finishes
  /// that paragraph instead; the next tap moves on.
  void _advance(GameController controller, {bool all = false}) {
    if (controller.sceneLog.isEmpty) return;
    final entry = controller.sceneLog.last;
    if (entry.chosenLabel != null) return;
    _cardFor = 0;
    if (DateTime.now().isBefore(_busyUntil)) {
      setState(() {
        _busyUntil = DateTime(0);
        _finished++;
      });
      NarrativeText.finishAll.value++;
      if (!all) return;
    }
    final beats = beatsOf(entry.narrative);
    if (entry.beatsShown >= beats.length) return;
    HapticFeedback.selectionClick();
    Audio.play(Sfx.page, volume: 0.45);
    setState(
        () => entry.beatsShown = all ? beats.length : entry.beatsShown + 1);
    if (!all) _arriving(beats[entry.beatsShown - 1]);
    _toBottom();
  }

  /// When the paragraph just shown will have finished fading in.
  DateTime _busyUntil = DateTime(0);

  /// Times the reader has finished a paragraph early; the choices are
  /// keyed on it so they come up at once instead of on the old timer.
  int _finished = 0;

  void _arriving(String beat) {
    _busyUntil =
        DateTime.now().add(Duration(milliseconds: beatRevealTime(beat)));
    Score.hear(beat);
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<GameController>(
      builder: (context, controller, _) => AnimatedSwitcher(
        // A fight or a death comes up out of the page, never as a cut.
        duration: const Duration(milliseconds: 320),
        switchInCurve: Curves.easeOut,
        switchOutCurve: const Interval(0.6, 1),
        child: _screen(context, controller),
      ),
    );
  }

  Widget _screen(BuildContext context, GameController controller) {
    if (controller.isDead) {
      return const DeathScreen(key: ValueKey('death'));
    }

    final battle = controller.battle;
    if (battle != null) {
      return BattleScreen(key: ObjectKey(battle), battle: battle);
    }

    if (controller.currentScene == null || controller.sceneLog.isEmpty) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    final showRollBanner =
        context.watch<SettingsController>().settings.showRollBanner;
    if (controller.sceneLog.length != _logLength) {
      _logLength = controller.sceneLog.length;
      final beats = beatsOf(controller.sceneLog.last.narrative);
      if (beats.isNotEmpty) _arriving(beats.first);
      _toBottom();
      Pictures.warmUp(context, controller.comingUp);
    }

    final hero = controller.character!;
    // The air on the page follows the last picture the reader saw:
    // embers through the Dragon's chapters, ash under the Legion.
    var air = Weather.none;
    for (final entry in controller.sceneLog.reversed) {
      final weather = Pictures.all[entry.picture];
      if (weather != null) {
        air = weather;
        break;
      }
    }

    return Scaffold(
      key: const ValueKey('page'),
      body: Impact(
        value: hero.healthCurrent,
        danger: hero.healthCurrent * 4 <= hero.healthMax,
        child: SafeArea(
          child: Column(
            children: [
              // Safe to force-unwrap: reaching this line means isDead
              // was false and sceneLog/currentScene were non-empty
              // above, and GameController only ever has those non-null
              // while character is also non-null.
              StatBar(character: controller.character!),
              Container(height: Px.unit, color: Px.of(context).text),
              Expanded(
                child: Stack(
                  children: [
                    Positioned.fill(
                      child: AmbientLayer(weather: air, strength: 0.45),
                    ),
                    // The whole page, not only as far down as the words go:
                    // a short page has empty room under it, and that is
                    // where the thumb is.
                    Positioned.fill(
                        child: GestureDetector(
                      behavior: HitTestBehavior.translucent,
                      onTap: () => _advance(controller),
                      onLongPress: () => _advance(controller, all: true),
                      // A reader dragging the page takes over from the
                      // auto-follow at once.
                      child: NotificationListener<ScrollStartNotification>(
                        onNotification: (n) {
                          if (n.dragDetails != null) _follow.stop();
                          return false;
                        },
                        child: SingleChildScrollView(
                          controller: _scrollController,
                          padding: const EdgeInsets.fromLTRB(16, 18, 16, 28),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              if (controller.grave != null &&
                                  controller.sceneLog.length == 1)
                                _GraveCard(controller: controller),
                              for (var i = 0;
                                  i < controller.sceneLog.length;
                                  i++)
                                _entry(controller, i, showRollBanner),
                            ],
                          ),
                        ),
                      ),
                    )),
                  ],
                ),
              ),
              _BottomNav(),
            ],
          ),
        ),
      ),
    );
  }

  /// Scenes further back than this are only looked at.
  static const _awake = 2;

  /// Pages already read, built once: nothing about them changes, and the
  /// page is rebuilt with every choice.
  final _read = <SceneLogEntry, Widget>{};
  bool? _readWithRolls;

  Widget _entry(GameController controller, int i, bool showRollBanner) {
    final log = controller.sceneLog, entry = log[i];
    if (_readWithRolls != showRollBanner) {
      _readWithRolls = showRollBanner;
      _read.clear();
    }
    if (log.length == 1) _read.clear();
    final settled = i < log.length - 1 - _awake;
    if (settled) {
      if (_read[entry] case final page?) return page;
    }
    final latest = i == log.length - 1;
    final arcTitle =
        latest && controller.currentScene?.nodeType == StoryNodeType.worldEvent
            ? controller.currentScene?.arcTitle
            : null;
    if (latest && arcTitle == null) _card = null;
    final before = i == 0 ? null : log[i - 1];
    final page = RepaintBoundary(
      key: ObjectKey(entry),
      child: Awake(
        on: !settled,
        child: _LogEntryView(
          entry: entry,
          isLatest: latest,
          // A scene returned to (the crossroads) shows its picture once,
          // not after every errand.
          showPicture: before?.picture != entry.picture,
          arcTitle: arcTitle,
          onCard: (card) {
            if (_card == card) return;
            _card = card;
            _cardFor = 3.2;
          },
          animateNarrative: latest && log.length > 1,
          controller: controller,
          showRollBanner: showRollBanner,
          onNarrativeReveal: _toBottom,
          onAdvance: () => _advance(controller),
          finished: _finished,
          first: i == 0,
          turnsView: entry.viewpoint != null &&
              (before == null || before.viewpoint != entry.viewpoint),
        ),
      ),
    );
    if (settled) _read[entry] = page;
    return page;
  }
}

/// Renders one block of the scroll: its narrative + illustration, then
/// EITHER a small "you chose..." recap line (already-answered entries)
/// OR the live, tappable choice buttons (only ever true for the last
/// entry in the log) - and, in between those two, a brief confirm beat
/// on the exact button that was tapped.
class _LogEntryView extends StatefulWidget {
  final SceneLogEntry entry;
  final bool isLatest;
  final bool showPicture;
  final String? arcTitle;
  final bool animateNarrative;
  final GameController controller;
  final bool showRollBanner;
  final VoidCallback onNarrativeReveal;

  /// Told where this entry's chapter card stands, if it has one.
  final void Function(BuildContext card) onCard;

  const _LogEntryView({
    required this.onCard,
    required this.entry,
    required this.isLatest,
    required this.showPicture,
    this.arcTitle,
    required this.animateNarrative,
    required this.controller,
    required this.showRollBanner,
    required this.onNarrativeReveal,
    required this.onAdvance,
    this.finished = 0,
    this.first = false,
    this.turnsView = false,
  });

  final VoidCallback onAdvance;
  final int finished;

  /// The top of the scroll.
  final bool first;

  /// The eyes this scene is seen through are not the last scene's.
  final bool turnsView;

  @override
  State<_LogEntryView> createState() => _LogEntryViewState();
}

/// A scene's paragraphs, the unit the reader taps through. A wall of
/// text on a phone was skimmed or skipped; one paragraph at a time is
/// read, and the pause before the next one is where the tension lives.
/// A long paragraph comes in two or three taps, broken between sentences.
List<String> beatsOf(String text) => [
      for (final b in text.split('\n\n'))
        if (b.trim().isNotEmpty) ..._bites(b),
    ];

/// The most words one tap brings, before a paragraph is broken.
const _bite = 48;

final _sentenceEnd =
    RegExp(r"""[.!?]["'\u2019\u201d_]*\s+(?=["'\u2018\u201c_A-Z])""");
final _speakerTag = RegExp(r'^@[^:]+:\s*');

/// Breaks a long paragraph into even pieces at sentence ends, never
/// inside a quotation or a run of italics. A long speech keeps its
/// speaker on every piece.
List<String> _bites(String paragraph) {
  int words(String s) => s.trim().split(RegExp(r'\s+')).length;
  final total = words(paragraph);
  if (total <= _bite || paragraph.contains('\n')) return [paragraph];
  final tag = _speakerTag.firstMatch(paragraph)?.group(0) ?? '';
  final body = paragraph.substring(tag.length);
  final sentences = <String>[];
  var from = 0;
  for (final m in _sentenceEnd.allMatches(body)) {
    final sofar = body.substring(0, m.end);
    if ('"'.allMatches(sofar).length.isOdd ||
        '_'.allMatches(sofar).length.isOdd) {
      continue;
    }
    // "Mr. Gull" and "St. Aldith" are not sentence ends.
    if (RegExp(r'\b(Mr|Mrs|St|Lt|Dr)\.\s$').hasMatch(sofar)) continue;
    sentences.add(body.substring(from, m.end).trim());
    from = m.end;
  }
  sentences.add(body.substring(from).trim());
  final pieces = (total / _bite).ceil();
  final each = total / pieces;
  final out = <String>[];
  var piece = '';
  for (final (i, s) in sentences.indexed) {
    piece = piece.isEmpty ? s : '$piece $s';
    final left = words(sentences.skip(i + 1).join(' '));
    // A last scrap of a few words stays with what came before it.
    if (i < sentences.length - 1 && words(piece) >= each * 0.8 && left >= 8) {
      out.add('$tag$piece');
      piece = '';
    }
  }
  if (piece.isNotEmpty) out.add('$tag$piece');
  return out;
}

/// How long [beat] takes to fade in on screen, matching how it is shown.
int beatRevealTime(String beat) => _dramatic(beat)
    ? NarrativeText.revealTime(beat,
        wordPace: _heldPace, startDelay: _heldDelay)
    : NarrativeText.revealTime(beat);

/// A held line waits [_heldDelay] ms, then its words come slowly.
const _heldDelay = 500, _heldPace = 150;

/// A short line of plain narration ("Then the screaming stops.") is a
/// held breath: it waits a moment and fades in slowly.
bool _dramatic(String beat) {
  final t = beat.trim();
  return t.length <= 60 &&
      !t.contains('\n') &&
      !t.startsWith('@') &&
      !t.startsWith('+') &&
      !t.startsWith('-');
}

class _LogEntryViewState extends State<_LogEntryView> {
  /// [widget.finished] when the last paragraph first showed: a later
  /// early finish is the reader cutting short the wait for the choices.
  int? _finishedAtLast;
  SceneLogEntry get entry => widget.entry;
  bool get isLatest => widget.isLatest;
  bool get showPicture => widget.showPicture;
  String? get arcTitle => widget.arcTitle;
  bool get animateNarrative => widget.animateNarrative;
  GameController get controller => widget.controller;
  bool get showRollBanner => widget.showRollBanner;
  VoidCallback get onNarrativeReveal => widget.onNarrativeReveal;

  String? _moodIn(Map<String, String?> frozen, String speaker) =>
      frozen.putIfAbsent(speaker, () {
        final hero = controller.character;
        return hero == null ? null : NpcMind.mood(hero, speaker);
      });

  String? _moodOf(String speaker) => _moodIn(widget.entry.moods, speaker);
  String? _aftermathMoodOf(String speaker) =>
      _moodIn(widget.entry.aftermathMoods, speaker);

  @override
  Widget build(BuildContext context) {
    final eventNotice = _WorldEventNotice.forScene(entry.sceneId);
    // Only the scene still being read holds paragraphs back.
    final beats = beatsOf(entry.narrative);
    final reading = isLatest && entry.chosenLabel == null;
    final shown = reading ? min(entry.beatsShown, beats.length) : beats.length;
    final more = shown < beats.length;
    if (!more) _finishedAtLast ??= widget.finished;
    // Choices and remarks wait for the last word of the last paragraph.
    final lastBeatTime = beats.isEmpty ? 0 : beatRevealTime(beats.last);

    // PROBLEM (UI pass, this session): the old code branched purely on
    // `entry.chosenLabel != null` - meaning the instant a choice was
    // tapped (and chosenLabel got written), the whole block already
    // switched to the recap line with nothing in between. SOLUTION:
    // a third, brief state - "confirming" - covers the window between
    // "tapped" and "the next scene is actually ready" (see
    // GameController.selectChoice's minFeedback delay). Only the entry
    // that's both still `isLatest` AND mid-selection can be confirming;
    // the instant the next entry is appended, `isLatest` flips false
    // for THIS entry and it falls straight through to the recap state.
    final isConfirming =
        isLatest && controller.isSelectingChoice && entry.chosenLabel != null;
    final showingRecap = entry.chosenLabel != null && !isConfirming;

    // Somebody else's pages have a coloured rule down the side, so it is
    // always clear whose head this is.
    final theirs = entry.viewpoint != null && entry.viewpoint != 'You';
    final page = Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: theirs ? const EdgeInsets.only(left: 12) : null,
      decoration: theirs
          ? BoxDecoration(
              border: Border(
                  left:
                      BorderSide(color: Px.of(context).accent, width: Px.unit)))
          : null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (arcTitle != null)
            PopIn(
              from: 0.9,
              bounce: true,
              duration: const Duration(milliseconds: 520),
              child: Glint(child: Builder(builder: (context) {
                widget.onCard(context);
                return _ArcTitleCard(
                    title: arcTitle!,
                    arc: Arcs.byTitle(arcTitle!),
                    hero: controller.character,
                    chapter: entry.sceneId.split('_').first);
              })),
            ),
          if (entry.viewpoint case final who? when widget.turnsView)
            PopIn(
              from: 0.94,
              duration: const Duration(milliseconds: 620),
              child: _ViewpointCard(who: who),
            ),
          if (Pictures.all[entry.picture] case final weather? when showPicture)
            Padding(
              padding: const EdgeInsets.only(bottom: 16),
              child: _Developing(
                animate: animateNarrative,
                child: PixelPicture(entry.picture, weather: weather),
              ),
            ),
          for (var p = 0; p < shown; p++) ...[
            if (p > 0) const SizedBox(height: 12),
            () {
              // The newest paragraph arrives; earlier ones stay put.
              final fresh = p == shown - 1 && (animateNarrative || reading);
              final held = fresh && _dramatic(beats[p]);
              final text = NarrativeText(
                key: ValueKey('beat$p'),
                text: beats[p],
                animate: fresh,
                wordPace: held ? _heldPace : 45,
                startDelay: held ? _heldDelay : 0,
                onRevealProgress: onNarrativeReveal,
                moodOf: _moodOf,
              );
              if (!held) return text;
              // The space opens first, then the line fades into it.
              return TweenAnimationBuilder<double>(
                key: ValueKey('held$p'),
                tween: Tween(begin: 0, end: 1),
                duration: const Duration(milliseconds: 450),
                curve: Curves.easeOutCubic,
                builder: (context, t, child) => ClipRect(
                  child: Align(
                    alignment: Alignment.topLeft,
                    heightFactor: t,
                    child: child,
                  ),
                ),
                child: text,
              );
            }(),
          ],
          if (more)
            _TapOn(
              key: ValueKey('tap$shown'),
              onTap: widget.onAdvance,
            ),
          if (!more && entry.observation != null)
            _Observation(
              text: entry.observation!,
              animate: animateNarrative,
              delay: Duration(milliseconds: lastBeatTime + 150),
              moodOf: _moodOf,
            ),
          // PROBLEM: the choices-vs-recap swap used to happen instantly,
          // mid-frame, with no transition at all - the single biggest
          // contributor to the "clicking a choice sucks" complaint.
          // SOLUTION: AnimatedSwitcher cross-fades + collapses the
          // height between the two states instead of popping between
          // them. Each branch gets a stable ValueKey so the switcher
          // can tell them apart.
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 260),
            switchInCurve: Curves.easeOut,
            switchOutCurve: Curves.easeIn,
            transitionBuilder: (child, animation) => FadeTransition(
              opacity: animation,
              child: SizeTransition(
                sizeFactor: animation,
                axisAlignment: -1,
                child: child,
              ),
            ),
            child: more
                ? const SizedBox.shrink(key: ValueKey('reading'))
                : showingRecap
                    ? _RecapLine(key: const ValueKey('recap'), entry: entry)
                    : _ChoiceList(
                        key: const ValueKey('choices'),
                        entry: entry,
                        controller: controller,
                        showRollBanner: showRollBanner,
                        eventNotice: eventNotice,
                        isConfirming: isConfirming,
                        stagger: animateNarrative || beats.length > 1,
                        lead: widget.finished > _finishedAtLast!
                            ? 0
                            : lastBeatTime + 150,
                        generation: widget.finished,
                      ),
          ),
          // The dice first, then what they decided.
          if (showingRecap && showRollBanner && entry.check != null)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child:
                  _CheckResultBanner(result: entry.check!, animate: !isLatest),
            ),
          if (showingRecap && entry.consequences.isNotEmpty)
            _Consequences(entry.consequences, animate: !isLatest),
          // The aftermath line only appears once the block has actually
          // settled into the recap state - showing it during the brief
          // confirm beat (while the chosen button is still highlighted
          // above) would have it competing for attention with that
          // animation.
          if (showingRecap && entry.chosenAftermath != null)
            // NarrativeText, not Text: aftermath lines use the same
            // `@Name:` dialogue and `_emphasis_` markup as scenes do.
            NarrativeText(
                text: entry.chosenAftermath!, moodOf: _aftermathMoodOf),
          if (showingRecap && entry.lesson != null)
            _LessonCard(Lessons.byId(entry.lesson)!, animate: !isLatest),
          if (showingRecap) const SizedBox(height: 14),
        ],
      ),
    );
    if (!entry.resumed || !widget.first) return page;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _StorySoFar(
            hero: controller.character!, chapterCardAbove: arcTitle != null),
        page,
      ],
    );
  }
}

/// The last fallen hero's grave, at the start of a new life: who they
/// were, how they ended, and up to four things they left, one of which
/// the new hero may take up. The legacy made visible.
class _GraveCard extends StatelessWidget {
  final GameController controller;
  const _GraveCard({required this.controller});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final dead = controller.grave!;
    String lower(String s) =>
        s.isEmpty ? s : s[0].toLowerCase() + s.substring(1);
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: PopIn(
        from: 0.9,
        duration: const Duration(milliseconds: 600),
        child: PxBox(
          fill: c.panel,
          border: Px.gold,
          shadow: Px.unit,
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Glint(
                child: Text('THE GRAVE OF ${dead.name.toUpperCase()}',
                    style: Px.title(15, c.text)),
              ),
              const SizedBox(height: 4),
              Text(
                '${dead.title}. ${dead.outlived ? 'Died' : 'Fell'} in ${dead.yearOfDeath}, aged '
                '${dead.ageAtDeath}: ${lower(dead.causeOfDeath)}. '
                'Buried ${dead.graveLocation}.',
                style: Px.body(14, c.text, height: 1.4)
                    .copyWith(fontStyle: FontStyle.italic),
              ),
              if (Lessons.byId(dead.stone) case final lesson?) ...[
                const SizedBox(height: 12),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    PxIcon(PxGlyph.lamp, size: 20, color: c.accent),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(lesson.line,
                              style: Px.body(16, c.text,
                                  weight: FontWeight.w600, height: 1.3)),
                          Text(
                            'It is cut into the stone. You read it twice, and '
                            'you find that you know it now.',
                            style: Px.body(13, c.muted, height: 1.35),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 10),
              if (controller.graveRelics.isNotEmpty)
                Text(
                  'Before you set out, you stand at the grave a while. Some of '
                  'what ${dead.name} carried is still there. You may take up '
                  'one thing, and carry it on.',
                  style: Px.body(14, c.muted, height: 1.4),
                ),
              const SizedBox(height: 10),
              for (final relic in controller.graveRelics)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: PxButton(
                    onTap: () => controller.claimRelic(relic),
                    fill: c.page,
                    border: rarityColor[Items.byName(relic).rarity]!,
                    padding:
                        const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                    child: Row(
                      children: [
                        ItemIcon(Items.byName(relic), size: 36),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(relic,
                                  style: Px.body(15, c.text,
                                      weight: FontWeight.w600, height: 1.2)),
                              Text(Items.byName(relic).lore,
                                  style: Px.body(12, c.muted, height: 1.3)),
                            ],
                          ),
                        ),
                        const SizedBox(width: 8),
                        Text('TAKE', style: Px.title(11, c.text)),
                      ],
                    ),
                  ),
                ),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: controller.leaveGrave,
                  child: Text(
                      controller.graveRelics.isEmpty
                          ? 'Walk on'
                          : 'Leave it all for whoever comes after',
                      style: Px.body(14, c.muted)),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// There is more to read. Nothing is drawn (tapping anywhere on the
/// page reads on); this is the labelled target for screen readers, and
/// a little room under the last paragraph.
class _TapOn extends StatelessWidget {
  final VoidCallback onTap;
  const _TapOn({super.key, required this.onTap});

  @override
  Widget build(BuildContext context) => Semantics(
        button: true,
        label: 'Continue reading',
        onTap: onTap,
        child: const SizedBox(width: double.infinity, height: 40),
      );
}

/// The live/confirming half of the AnimatedSwitcher in [_LogEntryView].
/// Reads choices from `entry.choices` (frozen at the moment this entry
/// was created) rather than the controller's live `availableChoices` -
/// see the doc comment on `SceneLogEntry.choices` for why that matters
/// once the controller has already moved `currentScene` on to the next
/// scene during the confirm beat.
class _ChoiceList extends StatefulWidget {
  final SceneLogEntry entry;
  final GameController controller;
  final bool showRollBanner;
  final String? eventNotice;
  final bool isConfirming;

  /// Choices of a scene just arrived at come in one after another.
  final bool stagger;

  /// How long to wait for the last paragraph before the first choice.
  final int lead;

  /// Changes when the reader cut the wait short, so the choices restart
  /// their entrance with no wait.
  final int generation;

  const _ChoiceList({
    super.key,
    required this.entry,
    required this.controller,
    required this.showRollBanner,
    required this.eventNotice,
    required this.isConfirming,
    this.stagger = false,
    this.lead = 300,
    this.generation = 0,
  });

  @override
  State<_ChoiceList> createState() => _ChoiceListState();
}

class _ChoiceListState extends State<_ChoiceList> {
  SceneLogEntry get entry => widget.entry;
  GameController get controller => widget.controller;
  String? get eventNotice => widget.eventNotice;
  bool get isConfirming => widget.isConfirming;
  bool get stagger => widget.stagger;
  int get lead => widget.lead;
  int get generation => widget.generation;

  /// The reader taps the page to read on, and the choices come up under
  /// the same thumb. For a moment after they appear they do not answer,
  /// so a tap meant for the page can never decide the story.
  bool _live = false;
  Timer? _wake;
  static const _settle = 450;

  /// A crowded place shows a handful of its choices until asked.
  bool _all = false;
  static const _most = 6;

  void _hold() {
    _live = false;
    _wake?.cancel();
    if (!stagger) {
      _live = true;
      return;
    }
    _wake = Timer(Duration(milliseconds: lead + _settle), () {
      if (mounted) setState(() => _live = true);
    });
  }

  @override
  void initState() {
    super.initState();
    _hold();
  }

  @override
  void didUpdateWidget(_ChoiceList old) {
    super.didUpdateWidget(old);
    if (old.generation != generation) _hold();
  }

  @override
  void dispose() {
    _wake?.cancel();
    super.dispose();
  }

  /// The choices to draw: all of them, or in a crowd the ones that open
  /// something new, with the way onward always last and always there.
  List<SceneChoice> get _shown {
    final choices = entry.choices;
    if (_all || choices.length <= _most) return choices;
    final onward = choices.last;
    final rest = choices.take(choices.length - 1).toList();
    final first = [
      ...rest.where((c) => c.outcomeSuccessNode != entry.sceneId),
      ...rest.where((c) => c.outcomeSuccessNode == entry.sceneId),
    ].take(_most - 2).toSet();
    return [...rest.where(first.contains), onward];
  }

  static ChoiceKind _kindOf(SceneChoice c, int? silver) => c.isFatal
      ? ChoiceKind.deadly
      : c.battle != null
          ? ChoiceKind.fight
          : c.hasStatCheck
              ? ChoiceKind.roll
              : silver != null && silver < 0
                  ? ChoiceKind.pay
                  : RegExp('^["\u201c]').hasMatch(c.label)
                      ? ChoiceKind.speak
                      : ChoiceKind.act;

  Widget _enter(String key, int place, Widget child) => stagger
      ? PopIn(
          key: ValueKey('$key/$generation'),
          delay: Duration(milliseconds: lead + min(place, 6) * 80),
          rise: 14,
          child: child,
        )
      : KeyedSubtree(key: ValueKey(key), child: child);

  @override
  Widget build(BuildContext context) {
    final stillDeciding = entry.chosenLabel == null;
    final c = Px.of(context);
    final shown = _shown;
    final folded = entry.choices.length - shown.length;
    // One way on and nothing else in sight is a page turn.
    final quiet = entry.choices.length == 1 &&
        entry.outOfReach.isEmpty &&
        !entry.choices.first.hasStatCheck &&
        !entry.choices.first.isFatal &&
        entry.choices.first.battle == null;

    Widget option(SceneChoice choice) {
      final isThisChosen = entry.chosenLabel == choice.label;
      final read = readLabel(choice.label);
      // The price, when the scene names it: in the label, or by asking
      // for that much silver before it will let you.
      final cost = choice.effects['gold'];
      final silver = read.silver ??
          (cost is num &&
                  cost < 0 &&
                  (choice.conditionExpression ?? '').contains('gold')
              ? cost.toInt()
              : null);
      return ChoiceButton(
        label: read.text,
        preview: choice.preview,
        kind: _kindOf(choice, silver),
        quiet: quiet,
        silver: silver,
        check: choice.hasStatCheck ? choice.requiredAttribute : null,
        chance: _chance(controller, choice),
        onTap: entry.chosenLabel != null
            ? null
            : () {
                if (_live) controller.selectChoice(choice);
              },
        isChosen: isConfirming && isThisChosen,
        isDimmed: isConfirming && !isThisChosen,
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // The world-event notice describes how the player ARRIVED at this
        // entry, not the choice they are about to make, so it is only
        // shown while genuinely still deciding.
        if (stillDeciding) ...[
          if (eventNotice != null)
            _EntranceFade(child: _WorldEventNotice(text: eventNotice!)),
          const SizedBox(height: 8),
        ],
        if (stillDeciding && controller.canTrade)
          _enter(
            'trade',
            0,
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 5),
              child: PxButton(
                onTap: _live
                    ? () => Navigator.of(context).push(MaterialPageRoute<void>(
                        builder: (_) => const TradeScreen()))
                    : null,
                fill: Px.gold,
                border: c.text,
                child: Row(
                  children: [
                    ItemIcon(Items.byName(Items.oil), size: 24, framed: false),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Buy, sell, or have something worked on',
                              style: Px.body(16, Px.ink,
                                  weight: FontWeight.w700, height: 1.2)),
                          Text(
                              'You have ${controller.character?.gold ?? 0} silver.',
                              style:
                                  Px.body(13, Px.ink.withValues(alpha: 0.75))),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        for (final (i, choice) in shown.indexed) ...[
          // What was folded away sits just above the way onward.
          if (folded > 0 && i == shown.length - 1)
            _enter(
              'more',
              i,
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 5),
                child: Semantics(
                  button: true,
                  child: GestureDetector(
                    behavior: HitTestBehavior.opaque,
                    onTap: stillDeciding && _live
                        ? () {
                            Audio.play(Sfx.tap);
                            setState(() => _all = true);
                          }
                        : null,
                    child: SizedBox(
                      height: 44,
                      child: Row(
                        children: [
                          PxIcon(PxGlyph.plus, size: 14, color: c.accent),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              'Look around: $folded more '
                              '${folded == 1 ? 'thing' : 'things'} to do here',
                              style: Px.body(15, c.muted,
                                  weight: FontWeight.w600, height: 1.2),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          _enter(choice.id, folded > 0 && i == shown.length - 1 ? i + 1 : i,
              option(choice)),
        ],
        if (stillDeciding)
          for (final (choice, need) in entry.outOfReach.take(2))
            _enter(
              'no/${choice.id}',
              shown.length,
              ChoiceButton(
                label: readLabel(choice.label).text,
                kind: ChoiceKind.locked,
                needs: need,
                onTap: null,
              ),
            ),
        if (controller.atEnding && entry.choices.isEmpty)
          PopIn(
            key: ValueKey('end/$generation'),
            delay: Duration(milliseconds: lead + 900),
            rise: 14,
            child: Padding(
              padding: const EdgeInsets.only(top: 14, bottom: 8),
              child: SizedBox(
                width: double.infinity,
                child: PxButton(
                  onTap: controller.closeTheBook,
                  fill: Px.gold,
                  border: Px.ink,
                  padding:
                      const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  child: Column(
                    children: [
                      Text('Close the book', style: Px.title(15, Px.ink)),
                      Text(
                        '${controller.character!.name} goes into the Chronicle',
                        textAlign: TextAlign.center,
                        style: Px.body(13, Px.ink.withValues(alpha: 0.75)),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// The settled/answered half of the AnimatedSwitcher in [_LogEntryView].
class _RecapLine extends StatelessWidget {
  final SceneLogEntry entry;

  const _RecapLine({super.key, required this.entry});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 12, bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('> ', style: Px.title(12, Px.gold)),
          Expanded(
            child: Text(
              readLabel(entry.chosenLabel ?? '').text,
              style: Px.body(14, c.muted, weight: FontWeight.w600, height: 1.3),
            ),
          ),
        ],
      ),
    );
  }
}

/// A chapter plate. It marks that an arc has turned without stopping the
/// prose for a modal.
class _ArcTitleCard extends StatelessWidget {
  final String title;

  /// What is happening and what is at stake, in plain words.
  final Arc? arc;

  final CharacterState? hero;
  final String chapter;

  const _ArcTitleCard(
      {required this.title, this.arc, this.hero, required this.chapter});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 18, top: 6),
      child: SizedBox(
        width: double.infinity,
        child: PxBox(
          fill: Px.ink,
          border: Px.gold,
          shadow: Px.unit,
          child: Column(
            children: [
              if (hero case final hero?) ...[
                RoadWalk(hero: hero, chapter: chapter),
                const SizedBox(height: 12),
              ],
              Text(
                title,
                textAlign: TextAlign.center,
                style: Px.title(14, Px.gold),
              ),
              if (arc case final arc?) ...[
                const SizedBox(height: 8),
                Text(
                  arc.now,
                  textAlign: TextAlign.center,
                  style: Px.body(15, Px.vellum, height: 1.35),
                ),
                const SizedBox(height: 6),
                Text(
                  arc.stake,
                  textAlign: TextAlign.center,
                  style: Px.body(15, Px.gold,
                          weight: FontWeight.w600, height: 1.35)
                      .copyWith(fontStyle: FontStyle.italic),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// Whose eyes the next pages are seen through.
class _ViewpointCard extends StatelessWidget {
  final String who;
  const _ViewpointCard({required this.who});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final back = who == 'You';
    return Padding(
      padding: const EdgeInsets.only(top: 6, bottom: 16),
      child: PxBox(
        fill: c.panel,
        border: c.accent,
        shadow: Px.unit,
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11),
        child: Row(
          children: [
            PxIcon(PxGlyph.eye, size: 30, color: c.accent),
            const SizedBox(width: 13),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(back ? 'YOUR OWN EYES AGAIN' : 'THROUGH THEIR EYES',
                      style: Px.title(11, c.muted)),
                  const SizedBox(height: 3),
                  Text(
                    back ? 'What do you take from it?' : who,
                    style: Px.body(17, c.text,
                        weight: FontWeight.w600, height: 1.2),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// What the hero has just learned, and what it is worth to them.
class _LessonCard extends StatelessWidget {
  final Lesson lesson;
  final bool animate;
  const _LessonCard(this.lesson, {required this.animate});

  @override
  Widget build(BuildContext context) {
    final card = Padding(
      padding: const EdgeInsets.only(top: 16, bottom: 4),
      child: PxBox(
        fill: Px.ink,
        border: Px.gold,
        shadow: Px.unit,
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Padding(
              padding: EdgeInsets.only(top: 2),
              child: PxIcon(PxGlyph.lamp, size: 28, color: Px.gold),
            ),
            const SizedBox(width: 13),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('LEARNED', style: Px.title(10, Px.gold)),
                  const SizedBox(height: 4),
                  Text(lesson.line,
                      style: Px.body(17, Px.vellum,
                          weight: FontWeight.w600, height: 1.3)),
                  const SizedBox(height: 6),
                  Text(
                    '${lesson.attribute[0].toUpperCase()}'
                    '${lesson.attribute.substring(1)} +1. '
                    'It is written in your Journal.',
                    style: Px.body(13, Px.vellum.withValues(alpha: 0.75),
                        height: 1.25),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
    return animate
        ? PopIn(
            delay: const Duration(milliseconds: 500),
            duration: const Duration(milliseconds: 520),
            from: 0.9,
            bounce: true,
            child: card)
        : card;
  }
}

/// For a reader opening the book again: where they are, why it matters,
/// and the last things they did.
class _StorySoFar extends StatelessWidget {
  final CharacterState hero;

  /// The chapter card has just said what the chapter is about.
  final bool chapterCardAbove;
  const _StorySoFar({required this.hero, required this.chapterCardAbove});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final title = hero.chapters.lastOrNull?.$2;
    final arc = title == null || chapterCardAbove ? null : Arcs.byTitle(title);
    final deeds = hero.runHistory.length > 3
        ? hero.runHistory.sublist(hero.runHistory.length - 3)
        : hero.runHistory;
    if (arc == null && deeds.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: PxBox(
        fill: c.panel,
        border: c.accent,
        shadow: Px.unit,
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                PxIcon(PxGlyph.book, size: 18, color: c.accent),
                const SizedBox(width: 9),
                Text('THE STORY SO FAR', style: Px.title(12, c.text)),
              ],
            ),
            if (arc != null) ...[
              const SizedBox(height: 9),
              Text('${arc.now} ${arc.stake}',
                  style: Px.body(15, c.text, height: 1.4)),
            ],
            if (deeds.isNotEmpty) ...[
              const SizedBox(height: 9),
              Text('Lately, you:',
                  style: Px.body(14, c.muted, weight: FontWeight.w600)),
              for (final deed in deeds)
                Padding(
                  padding: const EdgeInsets.only(top: 3),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.only(top: 8, right: 8),
                        child: Container(width: 5, height: 5, color: c.accent),
                      ),
                      Expanded(
                        child: Text(
                          deed.isEmpty
                              ? deed
                              : deed[0].toLowerCase() + deed.substring(1),
                          style: Px.body(15, c.text, height: 1.35),
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

/// Kept deliberately small: this is a breath before a major turn, not a
/// quest marker or a warning modal. The story itself remains the context.
class _WorldEventNotice extends StatelessWidget {
  final String text;

  const _WorldEventNotice({required this.text});

  static const _notices = <String, String>{
    'event1_coda': 'War is gathering in the Northern Reach.',
    'event2_coda': 'Smoke over Skell Ridge.',
    'event3_coda': 'Smoke over Skell Ridge.',
    'dragon_coda': 'Sickness is spreading in the Hollow Reaches.',
    'event4_coda': 'The King is dying. The court is counting heirs.',
    'event5_coda': 'Strange sails in the west.',
    'event6_coda': 'The Dark Legion is coming.',
    'event7_realm_falls': 'The last world event is close.',
  };

  static String? forScene(String sceneId) => _notices[sceneId];

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 14, bottom: 4),
      child: Row(
        children: [
          Container(width: 9, height: 9, color: Px.gold),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: Px.body(14, Px.of(context).muted, weight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }
}

/// The dice, shown at the top of the scene they led to. On arrival the
/// number tumbles before it lands, then the verdict is stamped on.
class _CheckResultBanner extends StatelessWidget {
  final StatCheckResult result;
  final bool animate;

  const _CheckResultBanner({required this.result, this.animate = false});

  @override
  Widget build(BuildContext context) {
    final success = result.success;
    final color = success ? Px.verdigris : Px.oxblood;
    final still = !animate || motionOff(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 12, top: 4),
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: still ? 1 : 0, end: 1),
        duration: const Duration(milliseconds: 1100),
        builder: (context, t, _) {
          final landed = t >= 0.6;
          // Slows as it settles: a new face every step, steps get longer.
          final face = landed
              ? result.roll
              : 1 + ((pow(t / 0.6, 0.5) * 14).floor() * 7 + result.roll) % 20;
          final stamp =
              landed ? Curves.easeOutBack.transform((t - 0.6) / 0.4) : 0.0;
          final mod = result.modifier;
          return PxBox(
            fill: landed ? color : Px.inkPanel,
            border: landed ? color : Px.gold,
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            shadow: Px.unit,
            child: Row(
              children: [
                SizedBox(
                  width: 46,
                  height: 46,
                  child: CustomPaint(
                    painter: _DiePainter(t, face,
                        success: success, best: success && result.roll == 20),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Opacity(
                    // The sum would give the roll away while it still turns.
                    opacity: landed ? 1 : 0,
                    child: Text(
                      '${result.roll} ${mod < 0 ? '-' : '+'} ${mod.abs()} = '
                      '${result.total}  against ${result.difficultyClass}',
                      style: Px.body(14, Px.vellum,
                          weight: FontWeight.w600, height: 1.2),
                    ),
                  ),
                ),
                Transform.scale(
                  scale: 0.4 + 0.6 * stamp,
                  child: Opacity(
                    opacity: stamp.clamp(0.0, 1.0),
                    child: Transform.rotate(
                      angle: -0.08,
                      child: Text(
                        success ? 'SUCCESS' : 'FAILED',
                        style: Px.title(13, Px.vellum),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

/// A twenty-sided die that comes tumbling in, bounces twice and settles
/// on its number. A pass throws off light; a fail cracks the face.
class _DiePainter extends CustomPainter {
  final double t;
  final int face;
  final bool success, best;
  const _DiePainter(this.t, this.face,
      {required this.success, required this.best});

  static double _hop(double s) => s < 0.45
      ? sin(s / 0.45 * pi) * 20
      : s < 0.8
          ? sin((s - 0.45) / 0.35 * pi) * 9
          : sin((s - 0.8) / 0.2 * pi) * 3;

  @override
  void paint(Canvas canvas, Size size) {
    final roll = (t / 0.6).clamp(0.0, 1.0);
    final after = ((t - 0.6) / 0.4).clamp(0.0, 1.0);
    final center = size.center(Offset.zero);
    final slow = Curves.easeOutQuad.transform(roll);
    final at =
        center.translate((1 - slow) * 150, -(roll < 1 ? _hop(roll) : 0.0));
    final r = size.width * 0.46;
    final paint = Paint();

    canvas.drawOval(
        Rect.fromCenter(
            center: Offset(at.dx, center.dy + r * 0.95),
            width: r * 1.5,
            height: r * 0.3),
        paint..color = const Color(0x55000000));

    if (after > 0 && after < 1 && success) {
      paint.color = (best ? Px.gold : Px.vellum).withValues(alpha: 1 - after);
      final many = best ? 14 : 8;
      for (var i = 0; i < many; i++) {
        final a = i * 2 * pi / many;
        final d = r * (1 + after * (best ? 1.5 : 0.8));
        canvas.drawRect(
            Rect.fromCenter(
                center: center + Offset(cos(a), sin(a)) * d,
                width: 3,
                height: 3),
            paint);
      }
    }

    canvas
      ..save()
      ..translate(at.dx, at.dy)
      ..rotate((1 - slow) * 11);
    Offset p(double turn, double far) =>
        Offset(sin(turn * pi / 3), -cos(turn * pi / 3)) * (r * far);
    void side(List<Offset> points, Color color) =>
        canvas.drawPath(Path()..addPolygon(points, true), paint..color = color);
    final rim = [for (var i = 0; i < 6; i++) p(i.toDouble(), 1)];
    final top = [p(0, 0.62), p(2, 0.62), p(4, 0.62)];
    side(rim, Px.ink);
    final edge = [for (final o in rim) o * 0.93];
    const lit = Color(0xFFF2EBDD),
        mid = Color(0xFFCFC3A8),
        dim = Color(0xFFA6977C);
    side([edge[5], edge[0], top[0]], lit);
    side([edge[0], edge[1], top[0]], mid);
    side([edge[1], top[0], top[1]], mid);
    side([edge[1], edge[2], top[1]], dim);
    side([edge[2], edge[3], top[1]], dim);
    side([edge[3], top[1], top[2]], dim);
    side([edge[3], edge[4], top[2]], dim);
    side([edge[4], edge[5], top[2]], mid);
    side([edge[5], top[2], top[0]], lit);
    side(top, best ? const Color(0xFFFFE08A) : const Color(0xFFFFF9EA));
    final line = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1
      ..color = Px.ink.withValues(alpha: 0.5);
    canvas.drawPath(Path()..addPolygon(top, true), line);
    for (var i = 0; i < 6; i++) {
      canvas.drawLine(edge[i], top[(i ~/ 2) % 3], line);
      if (i.isOdd) canvas.drawLine(edge[i], top[((i + 1) ~/ 2) % 3], line);
    }
    if (!success && after > 0) {
      canvas.drawPath(
          Path()
            ..moveTo(-r * 0.5 * after, -r * 0.75 * after)
            ..lineTo(-r * 0.34, -r * 0.3)
            ..lineTo(-r * 0.5, 0)
            ..lineTo(-r * 0.28 * after, r * 0.5 * after),
          line
            ..strokeWidth = 2
            ..color = Px.oxblood);
    }
    final text = TextPainter(
      text: TextSpan(text: '$face', style: Px.title(12, Px.ink)),
      textDirection: TextDirection.ltr,
    )..layout();
    text.paint(canvas, Offset(-text.width / 2, -text.height / 2 + r * 0.06));
    text.dispose();
    canvas.restore();
  }

  @override
  bool shouldRepaint(_DiePainter old) => old.t != t || old.face != face;
}

/// Someone in the scene has noticed something about the hero. Set apart
/// from the authored passage by a gold rule, because it is a reaction
/// to this hero rather than part of the scene as written.
class _Observation extends StatelessWidget {
  final String text;
  final bool animate;
  final Duration delay;
  final String? Function(String) moodOf;

  const _Observation({
    required this.text,
    required this.animate,
    required this.delay,
    required this.moodOf,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final box = Padding(
      padding: const EdgeInsets.only(top: 14, bottom: 4),
      child: Container(
        decoration: const BoxDecoration(
          border: Border(left: BorderSide(color: Px.gold, width: Px.unit)),
        ),
        padding: const EdgeInsets.fromLTRB(12, 2, 0, 2),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const _Eye(),
                const SizedBox(width: 7),
                Text('NOTICED', style: Px.title(9, c.muted)),
              ],
            ),
            const SizedBox(height: 4),
            NarrativeText(text: text, moodOf: moodOf),
          ],
        ),
      ),
    );
    return animate
        ? PopIn(
            delay: delay,
            duration: const Duration(milliseconds: 460),
            child: box)
        : box;
  }
}

/// A small pixel eye that blinks now and then.
class _Eye extends StatefulWidget {
  const _Eye();

  @override
  State<_Eye> createState() => _EyeState();
}

class _EyeState extends State<_Eye> with SingleTickerProviderStateMixin {
  late final _c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 3400));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat();
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (context, _) {
          final shut = _c.value > 0.93;
          return SizedBox(
            width: 15,
            height: 9,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Container(
                  width: 15,
                  height: shut ? 3 : 9,
                  color: Px.gold,
                ),
                if (!shut) Container(width: 5, height: 5, color: Px.ink),
              ],
            ),
          );
        },
      );
}

/// What the choice changed, as small tags that arrive one by one.
class _Consequences extends StatelessWidget {
  final List<Consequence> items;
  final bool animate;
  const _Consequences(this.items, {required this.animate});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Wrap(
        spacing: 8,
        runSpacing: 6,
        children: [
          for (final (i, item) in items.indexed)
            () {
              final color = switch (item.tone) {
                'good' => c.good,
                'bad' => c.bad,
                _ => c.muted,
              };
              final tag = Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.14),
                  border: Border.all(color: color, width: 2),
                ),
                child: Text(
                  item.text,
                  style: Px.body(13, c.text,
                      weight: FontWeight.w600, height: 1.15),
                ),
              );
              return animate
                  ? PopIn(
                      delay: Duration(milliseconds: 260 + i * 140),
                      from: 0.7,
                      bounce: true,
                      rise: 6,
                      child: tag,
                    )
                  : tag;
            }(),
        ],
      ),
    );
  }
}

/// A picture arrives as blocks clearing off it, like a plate developing.
class _Developing extends StatelessWidget {
  final Widget child;
  final bool animate;
  const _Developing({required this.child, required this.animate});

  @override
  Widget build(BuildContext context) {
    if (!animate || motionOff(context)) return child;
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 900),
      child: child,
      builder: (context, t, child) => CustomPaint(
        foregroundPainter: t >= 1
            ? null
            : _BlockPainter(t, Theme.of(context).scaffoldBackgroundColor),
        child: child,
      ),
    );
  }
}

class _BlockPainter extends CustomPainter {
  final double t;
  final Color cover;
  _BlockPainter(this.t, this.cover);

  @override
  void paint(Canvas canvas, Size size) {
    const cols = 20, rows = 11;
    final w = size.width / cols, h = size.height / rows;
    final paint = Paint()
      ..isAntiAlias = false
      ..color = cover;
    final r = Random(3);
    for (var y = 0; y < rows; y++) {
      for (var x = 0; x < cols; x++) {
        // Clears roughly top-left to bottom-right, raggedly.
        final at = (x / cols + y / rows) * 0.35 + r.nextDouble() * 0.3;
        if (t < at) {
          canvas.drawRect(
              Rect.fromLTWH(x * w - 0.5, y * h - 0.5, w + 1, h + 1), paint);
        }
      }
    }
  }

  @override
  bool shouldRepaint(_BlockPainter old) => old.t != t;
}

/// A gentle, self-driving fade+rise used for anything that should ease
/// into view the first time it appears (arc title cards, world-event
/// notices) instead of popping in at full opacity. Built on
/// TweenAnimationBuilder rather than a StatefulWidget of its own -
/// Flutter preserves its internal AnimationController across rebuilds
/// at the same tree position, so it plays once on first mount and never
/// replays just because a parent rebuilt.
class _EntranceFade extends StatelessWidget {
  final Widget child;

  const _EntranceFade({required this.child});

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 320),
      curve: Curves.easeOut,
      builder: (context, value, child) => Opacity(
        opacity: value,
        child: Transform.translate(
          offset: Offset(0, (1 - value) * 8),
          child: child,
        ),
      ),
      child: child,
    );
  }
}

/// Non-destructive: every choice already autosaves via
/// SaveManager.saveRun(), so leaving mid-scroll and returning via
/// "Continue" resumes exactly where sceneLog left off (see
/// GameController.resumeGame - it only rebuilds the log from scratch if
/// it's empty, which it won't be after a same-session round trip).
class _BottomNav extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final controller = context.read<GameController>();
    final c = Px.of(context);

    void open(Widget screen) =>
        Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));

    Widget tab(String label, VoidCallback onTap) => Expanded(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4),
            child: PxButton(
              onTap: onTap,
              fill: c.page,
              border: c.text,
              padding: const EdgeInsets.symmetric(vertical: 11),
              child: Text(
                label,
                textAlign: TextAlign.center,
                style: Px.title(11, c.text),
              ),
            ),
          ),
        );

    return Container(
      decoration: BoxDecoration(
        color: c.panel,
        border: Border(top: BorderSide(color: c.text, width: Px.unit)),
      ),
      padding: const EdgeInsets.fromLTRB(8, 8, 8, 8),
      child: Row(
        children: [
          tab('Menu', controller.goToMainMenu),
          tab('Pack', () => open(const PackScreen())),
          tab('Journal', () => open(const JournalScreen())),
          tab('Settings', () => open(const SettingsScreen())),
        ],
      ),
    );
  }
}

/// The hero's odds on a stat check: a d20 plus the attribute's modifier
/// must reach the difficulty, so the chance is in steps of 5%.
int? _chance(GameController controller, SceneChoice choice) {
  final hero = controller.character;
  final attribute = choice.requiredAttribute;
  final dc = choice.difficultyClass;
  if (!choice.hasStatCheck || hero == null || attribute == null || dc == null) {
    return null;
  }
  final need = dc - attributeModifier(hero.attributes[attribute] ?? 10);
  return ((21 - need) * 5).clamp(0, 100);
}
