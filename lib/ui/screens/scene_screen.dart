import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:provider/provider.dart';

import '../../engine/game_controller.dart';
import '../../engine/settings_controller.dart';
import '../../models/scene_log_entry.dart';
import '../../models/scene_node.dart';
import '../../engine/dice_roller.dart';
import '../../engine/npc_mind.dart';
import '../../data/items.dart';
import '../effects.dart';
import '../pictures.dart';
import '../pixel.dart';
import '../widgets/choice_button.dart';
import '../widgets/narrative_text.dart';
import '../widgets/stat_bar.dart';
import 'battle_screen.dart';
import 'death_screen.dart';
import 'journal_screen.dart';
import 'pack_screen.dart';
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
///      position visibly juddered - traced to `_followNarrativeReveal`
///      being called on every animation FRAME instead of once per
///      line (see narrative_text.dart for the actual fix) and to a
///      second, competing scroll-to-bottom animation firing at the
///      same time as that per-line follow.
/// SOLUTION: see `_LogEntryView` for the new confirm-then-collapse
/// transition (AnimatedSwitcher + ChoiceButton's isChosen/isDimmed
/// states), and `_followNarrativeReveal` below for the de-juddered,
/// single-source scroll-follow.
class SceneScreen extends StatefulWidget {
  const SceneScreen({super.key});

  @override
  State<SceneScreen> createState() => _SceneScreenState();
}

class _SceneScreenState extends State<SceneScreen> {
  final _scrollController = ScrollController();

  /// Sits just above the previous entry's "you chose" line. See
  /// [_followNarrativeReveal].
  final _anchorKey = GlobalKey();

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  /// A new entry expands one line at a time. Keep the reading position
  /// attached to that expanding edge so a choice feels like the next
  /// passage is being revealed, rather than a completed page abruptly
  /// appearing below the viewport.
  ///
  /// PROBLEM: this used to be called on every animation tick of every
  /// line (see narrative_text.dart's old `addListener`) and used
  /// `jumpTo`, a hard instant re-snap - stacked across ~15 ticks per
  /// line, across every line in a block, that's what actually produced
  /// the "sucks" judder. It was ALSO a second scroll mechanism running
  /// concurrently with a separate `animateTo` call that used to fire
  /// whenever `sceneLog` grew, fighting over the scroll position.
  /// SOLUTION: narrative_text.dart now calls this once per LINE
  /// (on that line's reveal completing, not on every frame), and this
  /// is now the single, only scroll-follow mechanism in the screen - the
  /// old separate "on log growth" scroll call has been removed entirely
  /// rather than reconciled, since this one already covers every case
  /// that mattered (a fresh scene always animates in, so its own line
  /// completions always carry the scroll down to meet it).
  ///
  /// PROBLEM (pixel UI pass): following all the way to the bottom worked
  /// while scenes were three lines long. With longer passages it scrolled
  /// the opening of the new passage - and the reaction to the choice just
  /// made - off the top of the screen before anyone could read them.
  /// SOLUTION: follow the growing text only until the player's last
  /// choice reaches the top of the viewport, then hold still. The reader
  /// scrolls the rest at their own pace.
  void _followNarrativeReveal() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final anchor = _anchorKey.currentContext?.findRenderObject();
      if (!_scrollController.hasClients || anchor == null) return;
      final anchorTop =
          RenderAbstractViewport.of(anchor).getOffsetToReveal(anchor, 0).offset;
      final position = _scrollController.position;
      _scrollController.animateTo(
        anchorTop.clamp(position.minScrollExtent, position.maxScrollExtent),
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<GameController>(
      builder: (context, controller, _) {
        if (controller.isDead) {
          return const DeathScreen();
        }

        final battle = controller.battle;
        if (battle != null) return BattleScreen(battle: battle);

        if (controller.currentScene == null || controller.sceneLog.isEmpty) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        final showRollBanner =
            context.watch<SettingsController>().settings.showRollBanner;

        final hero = controller.character!;
        // The air on the page follows the last picture the reader saw:
        // embers through the Dragon's chapters, ash under the Legion.
        var air = Weather.none;
        for (final entry in controller.sceneLog.reversed) {
          final weather = Pictures.all[entry.sceneId];
          if (weather != null) {
            air = weather;
            break;
          }
        }

        return Scaffold(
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
                        SingleChildScrollView(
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
                                _LogEntryView(
                                  key: ObjectKey(controller.sceneLog[i]),
                                  entry: controller.sceneLog[i],
                                  isLatest: i == controller.sceneLog.length - 1,
                                  // A scene returned to (the crossroads) shows its
                                  // picture once, not after every errand.
                                  showPicture: i == 0 ||
                                      controller.sceneLog[i - 1].sceneId !=
                                          controller.sceneLog[i].sceneId,
                                  anchorKey: i == controller.sceneLog.length - 2
                                      ? _anchorKey
                                      : null,
                                  arcTitle: i ==
                                              controller.sceneLog.length - 1 &&
                                          controller.currentScene?.nodeType ==
                                              StoryNodeType.worldEvent
                                      ? controller.currentScene?.arcTitle
                                      : null,
                                  animateNarrative:
                                      i == controller.sceneLog.length - 1 &&
                                          controller.sceneLog.length > 1,
                                  controller: controller,
                                  showRollBanner: showRollBanner,
                                  onNarrativeReveal: _followNarrativeReveal,
                                ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  _BottomNav(),
                ],
              ),
            ),
          ),
        );
      },
    );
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
  final Key? anchorKey;
  final String? arcTitle;
  final bool animateNarrative;
  final GameController controller;
  final bool showRollBanner;
  final VoidCallback onNarrativeReveal;

  const _LogEntryView({
    super.key,
    required this.entry,
    required this.isLatest,
    required this.showPicture,
    this.anchorKey,
    this.arcTitle,
    required this.animateNarrative,
    required this.controller,
    required this.showRollBanner,
    required this.onNarrativeReveal,
  });

  @override
  State<_LogEntryView> createState() => _LogEntryViewState();
}

/// Paragraphs per page of a long scene. A long scene arrived as one wall
/// to scroll on a phone; now it comes a page at a time, and its choices
/// wait under the last page.
const _pageParagraphs = 7;

/// Splits [text] at blank lines into pages of [_pageParagraphs]; a short
/// tail (two paragraphs or fewer) stays on the page before it.
List<String> _pagesOf(String text) {
  final blocks = text.split('\n\n');
  final pages = <List<String>>[];
  for (var i = 0; i < blocks.length; i += _pageParagraphs) {
    pages.add(blocks.sublist(i, min(i + _pageParagraphs, blocks.length)));
  }
  if (pages.length > 1 &&
      pages.last.where((b) => b.trim().isNotEmpty).length <= 2) {
    final tail = pages.removeLast();
    pages.last.addAll(tail);
  }
  return [for (final page in pages) page.join('\n\n')];
}

class _LogEntryViewState extends State<_LogEntryView> {
  int _shown = 1;

  SceneLogEntry get entry => widget.entry;
  bool get isLatest => widget.isLatest;
  bool get showPicture => widget.showPicture;
  Key? get anchorKey => widget.anchorKey;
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
    // Pages stay split once read (so nothing re-animates); only the
    // scene still being read holds pages back.
    final pages = _pagesOf(entry.narrative);
    final reading = isLatest && entry.chosenLabel == null;
    final shown = reading ? min(_shown, pages.length) : pages.length;
    final more = shown < pages.length;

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

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (arcTitle != null)
            PopIn(
              from: 0.9,
              bounce: true,
              duration: const Duration(milliseconds: 520),
              child: Glint(child: _ArcTitleCard(title: arcTitle!)),
            ),
          if (Pictures.all[entry.sceneId] case final weather? when showPicture)
            Padding(
              padding: const EdgeInsets.only(bottom: 16),
              child: _Developing(
                animate: animateNarrative,
                child: PixelPicture(entry.sceneId, weather: weather),
              ),
            ),
          for (var p = 0; p < shown; p++) ...[
            if (p > 0) const SizedBox(height: 12),
            NarrativeText(
              text: pages[p],
              illustrationId:
                  p == pages.length - 1 ? entry.illustrationId : null,
              // A page turned is read as it arrives; earlier pages stay put.
              animate:
                  p == shown - 1 && (animateNarrative || (reading && p > 0)),
              onRevealProgress: onNarrativeReveal,
              moodOf: _moodOf,
            ),
          ],
          if (more) ...[
            const SizedBox(height: 16),
            _ReadOn(
              page: shown,
              of: pages.length,
              onTap: () => setState(() => _shown = shown + 1),
            ),
          ],
          if (!more && entry.observation != null)
            _Observation(
              text: entry.observation!,
              animate: animateNarrative,
              delay: Duration(
                  milliseconds:
                      min(1400, entry.narrative.split('\n').length * 75 + 200)),
              moodOf: _moodOf,
            ),
          SizedBox(key: anchorKey),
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
                        stagger: animateNarrative,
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
          if (showingRecap) const SizedBox(height: 14),
        ],
      ),
    );
  }
}

/// The last fallen hero's grave, at the start of a new life: who they
/// were, how they ended, and up to four things they left, one of which
/// the new hero may take up. The legacy made visible.
class _GraveCard extends StatelessWidget {
  final GameController controller;
  const _GraveCard({required this.controller});

  static const _rarity = {
    Rarity.common: Color(0xFF8C8791),
    Rarity.fine: Px.verdigris,
    Rarity.rare: Color(0xFF5B6C8C),
    Rarity.legendary: Px.gold,
  };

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
                '${dead.title}. Fell in ${dead.yearOfDeath}, aged '
                '${dead.ageAtDeath}: ${lower(dead.causeOfDeath)}. '
                'Buried ${dead.graveLocation}.',
                style: Px.body(14, c.text, height: 1.4)
                    .copyWith(fontStyle: FontStyle.italic),
              ),
              const SizedBox(height: 10),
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
                    border: _rarity[Items.byName(relic).rarity]!,
                    padding:
                        const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                    child: Row(
                      children: [
                        Container(
                          width: 8,
                          height: 8,
                          color: _rarity[Items.byName(relic).rarity],
                        ),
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
                  child: Text('Leave it all for whoever comes after',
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

/// Turns the page of a long scene.
class _ReadOn extends StatelessWidget {
  final int page;
  final int of;
  final VoidCallback onTap;

  const _ReadOn({required this.page, required this.of, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    // The tap is on this node, not only on the button inside it: a screen
    // reader activates the labelled node, which used to do nothing.
    return Semantics(
      button: true,
      label: 'Read on, page ${page + 1} of $of',
      onTap: onTap,
      excludeSemantics: true,
      child: PxButton(
        onTap: onTap,
        fill: c.panel,
        border: c.text,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('READ ON', style: Px.title(12, c.text)),
            const SizedBox(width: 10),
            Text('$page / $of', style: Px.title(10, c.muted)),
          ],
        ),
      ),
    );
  }
}

/// The live/confirming half of the AnimatedSwitcher in [_LogEntryView].
/// Reads choices from `entry.choices` (frozen at the moment this entry
/// was created) rather than the controller's live `availableChoices` -
/// see the doc comment on `SceneLogEntry.choices` for why that matters
/// once the controller has already moved `currentScene` on to the next
/// scene during the confirm beat.
class _ChoiceList extends StatelessWidget {
  final SceneLogEntry entry;
  final GameController controller;
  final bool showRollBanner;
  final String? eventNotice;
  final bool isConfirming;

  /// Choices of a scene just arrived at come in one after another.
  final bool stagger;

  const _ChoiceList({
    super.key,
    required this.entry,
    required this.controller,
    required this.showRollBanner,
    required this.eventNotice,
    required this.isConfirming,
    this.stagger = false,
  });

  @override
  Widget build(BuildContext context) {
    final stillDeciding = entry.chosenLabel == null;
    // Wait for most of the passage to have appeared first.
    final lead = min(900, entry.narrative.split('\n').length * 60);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // The roll banner/world-event notice describe how the player
        // ARRIVED at this entry, not the choice they're about to make -
        // once a choice has actually been tapped, `lastCheckResult`
        // will start describing the NEXT scene instead, so these are
        // only shown while genuinely still deciding.
        if (stillDeciding) ...[
          if (eventNotice != null)
            _EntranceFade(child: _WorldEventNotice(text: eventNotice!)),
          const SizedBox(height: 8),
        ],
        for (final (i, choice) in entry.choices.indexed)
          () {
            final isThisChosen = entry.chosenLabel == choice.label;
            final button = ChoiceButton(
              label: choice.label,
              preview: choice.preview,
              danger: choice.isFatal || choice.battle != null,
              check: choice.hasStatCheck ? choice.requiredAttribute : null,
              chance: _chance(controller, choice),
              onTap: entry.chosenLabel != null
                  ? null
                  : () => controller.selectChoice(choice),
              isChosen: isConfirming && isThisChosen,
              isDimmed: isConfirming && !isThisChosen,
            );
            if (!stagger) return button;
            return PopIn(
              key: ValueKey(choice.id),
              delay: Duration(milliseconds: lead + i * 90),
              rise: 14,
              child: button,
            );
          }(),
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
              entry.chosenLabel ?? '',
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

  const _ArcTitleCard({required this.title});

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
          child: Text(
            title,
            textAlign: TextAlign.center,
            style: Px.title(13, Px.gold),
          ),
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
                Transform.rotate(
                  angle: landed ? 0 : sin(t * 40) * 0.25,
                  child: Container(
                    width: 34,
                    height: 34,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: Px.vellum,
                      border: Border.all(color: Px.ink, width: Px.unit),
                    ),
                    child: Text('$face', style: Px.title(14, Px.ink)),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Opacity(
                    opacity: landed ? 1 : 0.55,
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
                'good' => Px.verdigris,
                'bad' => Px.oxblood,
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
