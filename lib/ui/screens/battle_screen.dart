import 'dart:math';

import 'package:flutter/material.dart' hide Intent;
import 'package:flutter/scheduler.dart';
import 'package:provider/provider.dart';

import '../../data/items.dart';
import '../../data/edges.dart';
import '../../data/enemies.dart';
import '../../engine/battle.dart';
import '../../engine/game_controller.dart';
import '../../engine/settings_controller.dart';
import '../../models/character_state.dart';
import '../effects.dart';
import '../fighter/stage.dart';
import '../pictures.dart';
import '../page_themes.dart';
import '../pixel.dart';
import '../widgets/item_icon.dart';

/// The fight, drawn with the same boxes as the story: the arena where it
/// is played out, what the enemy means to do, both fighters' health, and
/// what the hero can do about it. The rules decide a turn at once; bars
/// and words here follow the [Stage] as it plays the turn back.
class BattleScreen extends StatefulWidget {
  final Battle battle;
  const BattleScreen({super.key, required this.battle});

  @override
  State<BattleScreen> createState() => _BattleScreenState();
}

class _BattleScreenState extends State<BattleScreen>
    with SingleTickerProviderStateMixin {
  Battle get battle => widget.battle;
  Stage? _stage;
  late final Ticker _ticker;
  Duration _last = Duration.zero;

  // What has been seen so far of the turn being played.
  late int _heroHp = battle.hero.healthCurrent;
  late int _foeHp = battle.enemyHp;
  int _lines = 2;
  late int _focus = battle.focus;
  bool _busy = true;
  bool _teaching = false, _rummaging = false;

  @override
  void initState() {
    super.initState();
    _ticker = createTicker((elapsed) {
      final dt = (elapsed - _last).inMicroseconds / 1e6;
      _last = elapsed;
      _stage?.tick(dt);
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_stage != null) return;
    final still = motionOff(context);
    _stage = Stage(
      battle: battle,
      still: still,
      onBeat: (b) => setState(() {
        _heroHp = b.heroHp;
        _foeHp = b.foeHp;
        _focus = b.focus;
        _lines = b.lines;
      }),
      onDone: _ready,
    );
    if (still) {
      _stage!.settle();
      _busy = false;
      _teaching = !_taught;
    } else {
      _ticker.start();
    }
  }

  bool get _taught => context.read<SettingsController>().settings.knowsFighting;

  void _ready() {
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (battle.turn == 0 && !_taught) _teaching = true;
    });
  }

  void _act(void Function(Battle) move) {
    if (_busy) {
      _stage?.hurry();
      return;
    }
    if (battle.over) return;
    _rummaging = false;
    context.read<GameController>().battleAct(move);
    if (battle.beats.isEmpty) return;
    setState(() => _busy = true);
    _stage!.play(List.of(battle.beats));
  }

  @override
  void dispose() {
    _ticker.dispose();
    _stage?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final stage = _stage!;
    final hero = battle.hero;
    // How much fits is the screen's height in lines of text, not in
    // pixels: a small phone with large print has room for the least.
    final height = MediaQuery.sizeOf(context).height;
    final lineRoom = height / MediaQuery.textScalerOf(context).scale(1);
    final short = height < 700 || lineRoom < 620;
    final tight = lineRoom < 560;
    final seen = battle.log.sublist(0, min(_lines, battle.log.length));
    // Half a line is worse than none: a long one has the box to itself.
    final keep = tight || short && seen.last.length > 40 ? 1 : 2;
    final lines = seen.length > keep ? seen.sublist(seen.length - keep) : seen;
    final done = battle.over && !_busy;
    final spoils = context.select((GameController g) => g.spoils);

    final page = Scaffold(
      body: Stack(
        children: [
          SafeArea(
            child: Padding(
              padding: EdgeInsets.fromLTRB(12, short ? 6 : 10, 12, 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  PxBox(
                    fill: Px.oxblood,
                    border: c.text,
                    padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
                    child: _Bar(
                      tight: tight,
                      name: battle.enemy.name,
                      current: _foeHp,
                      max: battle.enemyMax,
                      color: stage.frenzied ? Px.gold : Px.vellum,
                      text: Px.vellum,
                      half: battle.enemy.secondLine != null,
                      tags: [
                        // Its rule, always in sight where there is room.
                        if (!tight)
                          (
                            battle.enemy.quirk.label.toLowerCase(),
                            const Color(0xFFF0C48A)
                          ),
                        if (stage.frenzied) ('frenzied', Px.gold),
                        if (stage.second) ('second wind', Px.gold),
                        if (stage.known)
                          ('knows your rhythm', const Color(0xFFD9BDEB)),
                        if (stage.foeBleeding > 0)
                          (
                            stage.foeBurns
                                ? 'burning ${stage.foeBleeding}'
                                : 'bleeding ${stage.foeBleeding}',
                            const Color(0xFFF0B9A8)
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 8),
                  Expanded(
                    child: PxBox(
                      fill: c.panel,
                      border: c.text,
                      padding: EdgeInsets.zero,
                      child: GestureDetector(
                        behavior: HitTestBehavior.opaque,
                        onTap: _busy ? stage.hurry : null,
                        child: Stack(
                          fit: StackFit.expand,
                          children: [
                            _Arena(
                                key: const Key('arena'),
                                stage: stage,
                                done: done),
                            if (battle.edges.isNotEmpty)
                              _Brought(battle.edges,
                                  shown: battle.turn == 0 && !_busy),
                          ],
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  // One box, two uses: what it is about to do while there
                  // is a choice to make, what just happened otherwise.
                  Stack(
                    children: [
                      AnimatedOpacity(
                        duration: const Duration(milliseconds: 160),
                        opacity: done
                            ? 0
                            : _busy
                                ? 0.35
                                : 1,
                        child: _Tell(
                          key: ValueKey(_busy ? -1 : battle.turn),
                          battle: battle,
                          hidden: _busy || done,
                        ),
                      ),
                      // Won: what is lying there takes its place.
                      if (done && spoils != null)
                        Positioned.fill(child: _SpoilsBox(spoils)),
                    ],
                  ),
                  const SizedBox(height: 8),
                  PxBox(
                    fill: c.panel,
                    border: c.text,
                    padding: const EdgeInsets.fromLTRB(12, 5, 12, 8),
                    child: Builder(
                        builder: (context) => SizedBox(
                              height:
                                  MediaQuery.textScalerOf(context).scale(tight
                                      ? 37
                                      : short
                                          ? 44
                                          : 60),
                              child: Column(
                                mainAxisAlignment: MainAxisAlignment.end,
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  for (final (i, line) in lines.indexed)
                                    Flexible(
                                      flex: i == lines.length - 1 ? 3 : 2,
                                      child: Text(
                                        line,
                                        maxLines: i == lines.length - 1 ? 2 : 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: Px.body(
                                          i == lines.length - 1 ? 14.5 : 12.5,
                                          i == lines.length - 1
                                              ? c.text
                                              : c.muted,
                                          height: 1.25,
                                        ),
                                      ),
                                    ),
                                ],
                              ),
                            )),
                  ),
                  const SizedBox(height: 8),
                  PxBox(
                    fill: c.panel,
                    border: c.text,
                    padding: EdgeInsets.symmetric(
                        horizontal: 10, vertical: tight ? 6 : 10),
                    child: Row(
                      children: [
                        if (!tight) ...[
                          Portrait(hero.portraitId, size: short ? 36 : 44),
                          const SizedBox(width: 10),
                        ],
                        Expanded(
                          child: _Bar(
                            tight: tight,
                            name: hero.name,
                            current: _heroHp,
                            max: hero.healthMax,
                            color: _heroHp * 4 <= hero.healthMax
                                ? const Color(0xFFC4453A)
                                : Px.verdigris,
                            text: c.text,
                            tags: [
                              if (stage.flow > 1)
                                (
                                  'reading x${stage.flow}: +${stage.flow - 1}',
                                  Px.verdigris
                                ),
                              if (stage.heroBleeding > 0)
                                (
                                  'bleeding ${stage.heroBleeding}',
                                  const Color(0xFFB03A35)
                                ),
                              if (stage.rage > 0)
                                (
                                  'roaring ${stage.rage}',
                                  const Color(0xFFC0561E)
                                ),
                              if (stage.stone > 0)
                                ('stone ${stage.stone}', c.muted),
                              if (battle.opening && !_busy)
                                ('opening seen', Px.verdigris),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 8),
                  // The arena must not jump when the fight is over, so the
                  // moves keep their place.
                  Stack(
                    alignment: Alignment.center,
                    children: [
                      Visibility(
                        visible: !done,
                        maintainState: true,
                        maintainAnimation: true,
                        maintainSize: true,
                        child: _moves(c, short, tight),
                      ),
                      if (done)
                        PopIn(
                          child: _Move(
                            label: battle.lost
                                ? 'The road ends here'
                                : battle.won
                                    ? 'Catch your breath and go on'
                                    : 'Keep running',
                            fill: Px.gold,
                            live: true,
                            onTap: context.read<GameController>().finishBattle,
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          if (_teaching)
            _Lesson(
              battle: battle,
              onDone: () {
                context.read<SettingsController>().learnedToFight();
                setState(() => _teaching = false);
              },
            ),
          if (_rummaging && !done)
            _Satchel(
              hero: battle.hero,
              onUse: (item) => _act((b) => b.use(item)),
              onClose: () => setState(() => _rummaging = false),
            ),
          if (!_teaching && !_rummaging && !done)
            Positioned(
              right: 18,
              top: MediaQuery.paddingOf(context).top + (short ? 62 : 74),
              child: Semantics(
                button: true,
                label: 'How a fight goes',
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: _busy ? null : () => setState(() => _teaching = true),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text('?',
                        style: Px.title(20, Px.vellum).copyWith(
                            fontWeight: FontWeight.w700,
                            shadows: const [
                              Shadow(color: Px.ink, offset: Offset(2, 2)),
                              Shadow(color: Px.ink, offset: Offset(-1, -1)),
                            ])),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
    // The fight itself must stay in sight, so here large print gives way.
    return tight
        ? MediaQuery.withClampedTextScaling(maxScaleFactor: 1.15, child: page)
        : page;
  }

  Widget _moves(PageTheme c, bool short, bool tight) {
    final live = !_busy;
    final read = battle.intentRead && live ? battle.intent : null;
    final hero = battle.hero;
    final packed = hero.inventory.where(Items.supplies.contains).length;
    Widget row(List<Widget> kids) => Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            for (final (i, k) in kids.indexed) ...[
              if (i > 0) const SizedBox(width: 8),
              Expanded(child: k),
            ],
          ],
        );
    return Column(
      children: [
        row([
          _Move(
            label: 'Strike',
            hint: short
                ? null
                : battle.offBalance && live
                    ? 'It is wide open'
                    : battle.opening && live
                        ? 'Through the gap'
                        : 'Beats a feint',
            fill: c.panel,
            live: live,
            tight: tight,
            onTap: () => _act((b) => b.strike()),
          ),
          _Move(
            label: 'Break',
            hint: short
                ? null
                : read == Intent.brace
                    ? 'Goes through'
                    : read == Intent.heavy && battle.enemy.quirk == Quirk.fire
                        ? 'Stops the fire'
                        : 'Beats a set guard',
            fill: c.panel,
            live: live,
            tight: tight,
            onTap: () => _act((b) => b.crush()),
          ),
          _Move(
            label: 'Guard',
            hint: short
                ? null
                : read == Intent.heavy
                    ? battle.enemy.quirk == Quirk.fire
                        ? 'Halves the fire'
                        : 'Turn it aside'
                    : 'Turns big blows',
            fill: c.panel,
            live: live,
            tight: tight,
            onTap: () => _act((b) => b.guard()),
          ),
        ]),
        const SizedBox(height: 6),
        IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(
                child: _ArtButton(
                  label: battle.knack.label,
                  hint: battle.knack.hint,
                  cost: Battle.knackCost,
                  focus: _focus,
                  live: live,
                  short: short,
                  fill: const Color(0xFF9CC3B4),
                  onTap: () => _act((b) => b.useKnack()),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _ArtButton(
                  label: battle.art.label,
                  hint: battle.art.hint,
                  cost: Battle.focusMax,
                  focus: _focus,
                  live: live,
                  short: short,
                  fill: Px.gold,
                  onTap: () => _act((b) => b.useArt()),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 6),
        row([
          _Move(
            label: packed > 0 ? 'Satchel ($packed)' : 'Satchel',
            hint: short
                ? null
                : packed == 0
                    ? 'Nothing left in it'
                    : 'Salve, and things to throw',
            fill: c.panel,
            live: live && packed > 0,
            tight: tight,
            onTap: packed == 0
                ? null
                : () =>
                    _busy ? _stage?.hurry() : setState(() => _rummaging = true),
          ),
          _Move(
            label: 'Flee',
            hint: short ? null : 'If it fails, you are hit',
            fill: c.panel,
            live: live,
            tight: tight,
            onTap: () => _act((b) => b.flee()),
          ),
        ]),
      ],
    );
  }
}

/// The backdrop and the stage in front of it. The backdrop moves less
/// than the fighters when the ground shakes, so it stays far away.
class _Arena extends StatelessWidget {
  final Stage stage;
  final bool done;
  const _Arena({super.key, required this.stage, required this.done});

  static const _backdrop = {
    'wolf': 'wild',
    'blight_hound': 'wild',
    'sea_raider': 'coast',
    'legion_soldier': 'night',
    'hungry_levyman': 'night',
    'gate_patrol': 'street',
    'palace_halberdiers': 'hall',
    'echo_fenn': 'street',
    'dragon': 'lowfold',
    'own_shadow': 'door',
    'lamp_mob': 'street',
  };
  static const _weather = {
    'legion_soldier': Weather.ash,
    'echo_fenn': Weather.snow,
    'dragon': Weather.embers,
    'own_shadow': Weather.ash,
    'blight_hound': Weather.ash,
    'lamp_mob': Weather.embers,
    'sea_raider': Weather.rain,
    'gate_patrol': Weather.rain,
  };

  @override
  Widget build(BuildContext context) {
    final battle = stage.battle;
    return ClipRect(
      child: LayoutBuilder(builder: (context, box) {
        // As large as the arena allows, with room for a raised blade and
        // for two people to be apart.
        // Whole pixels of the phone's own, so every square is square.
        final dpr = MediaQuery.devicePixelRatioOf(context);
        final px = (min(box.maxHeight / 78, box.maxWidth / 102) * dpr)
                .clamp(2.0, 40.0)
                .floorToDouble() /
            dpr;
        final floor = ((box.maxHeight - px * 5) * dpr).floorToDouble() / dpr;
        stage.resize(box.maxWidth / px);
        return Stack(
          fit: StackFit.expand,
          children: [
            AnimatedBuilder(
              animation: stage,
              builder: (context, child) => Transform.translate(
                offset: stage.shake * 0.5,
                child: Transform.scale(
                  scale: 1.04 + (stage.zoom - 1) * 0.5,
                  alignment: Alignment.bottomCenter,
                  child: child,
                ),
              ),
              child: PixelPicture(
                'arena_${_backdrop[battle.enemy.id] ?? 'road'}',
                framed: false,
                weather: _weather[battle.enemy.id] ?? Weather.none,
              ),
            ),
            RepaintBoundary(
              child: CustomPaint(painter: _StagePainter(stage, px, floor)),
            ),
            if (done)
              Align(
                alignment: const Alignment(0, -0.55),
                child: PopIn(
                  from: 2.2,
                  rise: 0,
                  bounce: true,
                  duration: const Duration(milliseconds: 420),
                  child: Text(
                    battle.won
                        ? 'VICTORY'
                        : battle.lost
                            ? 'FALLEN'
                            : 'ESCAPED',
                    style: Px.title(
                      34,
                      battle.won
                          ? Px.gold
                          : battle.lost
                              ? const Color(0xFFD9756B)
                              : Px.vellum,
                    ).copyWith(shadows: const [
                      Shadow(color: Px.ink, offset: Offset(3, 3)),
                      Shadow(color: Px.ink, offset: Offset(-2, -2)),
                      Shadow(color: Px.ink, offset: Offset(2, -2)),
                      Shadow(color: Px.ink, offset: Offset(-2, 2)),
                    ]),
                  ),
                ),
              ),
          ],
        );
      }),
    );
  }
}

class _StagePainter extends CustomPainter {
  final Stage stage;
  final double px, floor;
  _StagePainter(this.stage, this.px, this.floor) : super(repaint: stage);

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.translate(stage.shake.dx, stage.shake.dy);
    if (stage.zoom > 1.001) {
      // Close in on the blow, but keep the ground on the ground.
      final at = Offset(stage.eye.dx * px, floor);
      canvas.translate(at.dx, at.dy);
      canvas.scale(stage.zoom);
      canvas.rotate(stage.tilt);
      canvas.translate(-at.dx, -at.dy);
    }
    stage.paint(canvas, size, px, floor);
    canvas.restore();
    if (stage.flash > 0) {
      canvas.drawRect(
          Offset.zero & size,
          Paint()
            ..color = stage.flashColor
                .withValues(alpha: stage.flash.clamp(0.0, 1.0) * 0.8));
    }
    // Two shutters open on the fight.
    if (!stage.still && stage.now < 0.45) {
      final shut = 1 - Curves.easeInCubic.transform(stage.now / 0.45);
      final paint = Paint()..color = Px.ink;
      const n = 9;
      for (var i = 0; i < n; i++) {
        final w = (size.width / 2) * (shut * 1.35 - (i % 3) * 0.12).clamp(0, 1);
        final top = size.height * i / n;
        canvas.drawRect(Rect.fromLTWH(0, top, w, size.height / n + 1), paint);
        canvas.drawRect(
            Rect.fromLTWH(size.width - w, top, w, size.height / n + 1), paint);
      }
    }
  }

  @override
  bool shouldRepaint(_StagePainter old) =>
      old.stage != stage || old.px != px || old.floor != floor;
}

class _Move extends StatelessWidget {
  final String label;
  final String? hint;
  final Color fill;
  final bool live, tight;
  final VoidCallback? onTap;
  const _Move({
    required this.label,
    required this.fill,
    required this.live,
    required this.onTap,
    this.tight = false,
    this.hint,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final text = fill == Px.gold ? Px.ink : c.text;
    return PxButton(
      onTap: onTap,
      fill: fill,
      border: live ? c.text : c.muted,
      padding: EdgeInsets.symmetric(
          horizontal: 10,
          vertical: tight
              ? 7
              : hint == null
                  ? 12
                  : 8),
      child: SizedBox(
        width: double.infinity,
        child: Column(
          children: [
            Text(label, style: Px.title(14, live ? text : c.muted)),
            if (hint != null)
              Text(hint!,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Px.body(11.5, c.muted, height: 1.3)),
          ],
        ),
      ),
    );
  }
}

/// One of the hero's two arts, with the points of focus that pay for it.
class _ArtButton extends StatelessWidget {
  final String label, hint;
  final int cost, focus;
  final bool live, short;
  final Color fill;
  final VoidCallback onTap;
  const _ArtButton({
    required this.label,
    required this.hint,
    required this.cost,
    required this.focus,
    required this.live,
    required this.short,
    required this.fill,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final ready = focus >= cost;
    final ink = ready ? Px.ink : c.muted;
    return PxButton(
      onTap: ready ? onTap : null,
      fill: ready ? fill : c.panel,
      border: ready && live ? c.text : c.muted,
      padding: EdgeInsets.symmetric(horizontal: 8, vertical: short ? 5 : 8),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          // The longest names are half a line too long for half a screen.
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(label, style: Px.title(14, ink)),
          ),
          SizedBox(height: short ? 2 : 5),
          Semantics(
            label: 'Focus ${min(focus, cost)} of $cost',
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                for (var i = 0; i < cost; i++)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 220),
                      curve: Curves.easeOutBack,
                      width: short ? 7 : 9,
                      height: short ? 7 : 9,
                      transformAlignment: Alignment.center,
                      transform: Matrix4.rotationZ(pi / 4),
                      decoration: BoxDecoration(
                        color: i < focus
                            ? (ready ? Px.oxblood : Px.gold)
                            : Colors.transparent,
                        border: Border.all(color: ink, width: 1.5),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          if (!short) ...[
            const SizedBox(height: 4),
            SizedBox(
              height: MediaQuery.textScalerOf(context).scale(31),
              child: Text(
                hint,
                maxLines: 2,
                textAlign: TextAlign.center,
                overflow: TextOverflow.ellipsis,
                style: Px.body(11.5, ink, height: 1.25),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _Bar extends StatelessWidget {
  final String name;
  final int current;
  final int max;
  final Color color;
  final Color text;

  /// Marks the middle: something changes there.
  final bool half;
  final List<(String, Color)> tags;

  /// No room for a line of tags: they stand where the name was, so the
  /// fight above keeps its height.
  final bool tight;
  const _Bar({
    required this.name,
    required this.current,
    required this.max,
    required this.color,
    required this.text,
    this.half = false,
    this.tags = const [],
    this.tight = false,
  });

  @override
  Widget build(BuildContext context) {
    final fraction = (current / max).clamp(0.0, 1.0);
    final marks = [
      for (final (label, color) in tags)
        PopIn(
          key: ValueKey(label.split(' ').first),
          from: 0.6,
          bounce: true,
          child: Text(label, style: Px.title(10, color)),
        ),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Stack(
                alignment: Alignment.centerLeft,
                children: [
                  // Kept for its height even when the tags cover for it.
                  Opacity(
                    opacity: tight && marks.isNotEmpty ? 0 : 1,
                    child: Text(name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Px.title(13, text)),
                  ),
                  if (tight && marks.isNotEmpty)
                    Positioned.fill(
                      right: 8,
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        alignment: Alignment.centerLeft,
                        child: Row(spacing: 10, children: marks),
                      ),
                    ),
                ],
              ),
            ),
            Text('$current/$max', style: Px.title(12, text)),
          ],
        ),
        const SizedBox(height: 5),
        Container(
          height: 12,
          decoration: BoxDecoration(border: Border.all(color: text, width: 2)),
          child: Stack(
            children: [
              // What was just lost lingers pale for a moment, then goes.
              TweenAnimationBuilder<double>(
                tween: Tween(end: fraction),
                duration: const Duration(milliseconds: 900),
                curve: Curves.easeInCubic,
                builder: (context, value, _) => FractionallySizedBox(
                  alignment: Alignment.centerLeft,
                  widthFactor: value,
                  child: Container(color: text.withValues(alpha: 0.45)),
                ),
              ),
              TweenAnimationBuilder<double>(
                tween: Tween(end: fraction),
                duration: const Duration(milliseconds: 160),
                builder: (context, value, _) => FractionallySizedBox(
                  alignment: Alignment.centerLeft,
                  widthFactor: value,
                  child: Container(color: color),
                ),
              ),
              if (half) Center(child: Container(width: 2, color: Px.ink)),
            ],
          ),
        ),
        if (marks.isNotEmpty && !tight)
          Padding(
            padding: const EdgeInsets.only(top: 5),
            child: Wrap(spacing: 10, runSpacing: 2, children: marks),
          ),
      ],
    );
  }
}

const _intentNames = {
  Intent.strike: 'Attack',
  Intent.heavy: 'Heavy blow',
  Intent.brace: 'Set guard',
  Intent.feint: 'Feint',
};
const _intentColors = {
  Intent.strike: Px.gold,
  Intent.heavy: Color(0xFFB03A44),
  Intent.brace: Color(0xFF4F76B5),
  Intent.feint: Color(0xFF8E5BA3),
};

/// What the hero can read of the enemy's next move: an icon for the
/// kind of move and a line of what the body is doing. Arrives fresh
/// each turn.
class _Tell extends StatelessWidget {
  final Battle battle;

  /// The turn is still being played; what comes next is not known yet.
  final bool hidden;
  const _Tell({super.key, required this.battle, required this.hidden});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final read = battle.intentRead && !hidden;
    final intent = read ? battle.intent : null;
    final color = _intentColors[intent] ?? c.muted;
    return PopIn(
      rise: 6,
      duration: const Duration(milliseconds: 220),
      child: PxBox(
        fill: c.panel,
        border: color,
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
        child: Row(
          children: [
            SizedBox(
              width: 26,
              height: 26,
              child: CustomPaint(painter: _IntentIcon(intent, color)),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                      hidden
                          ? ' '
                          : battle.offBalance
                              ? 'Off balance'
                              : _intentNames[intent] ?? 'Unreadable',
                      style: Px.title(11, c.text)),
                  const SizedBox(height: 1),
                  SizedBox(
                    height: MediaQuery.textScalerOf(context).scale(38),
                    child: Text(hidden ? '' : battle.tell,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: Px.body(13.5, c.text, height: 1.25)),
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

/// How a fight goes, shown at the first one and whenever asked for.
class _Lesson extends StatelessWidget {
  final Battle battle;
  final VoidCallback onDone;
  const _Lesson({required this.battle, required this.onDone});

  static const _answers = [
    (Intent.strike, 'A plain attack. Guard to halve it, or trade blows.'),
    (
      Intent.heavy,
      'Slow and hard. Guard: you turn it aside and leave it open.'
    ),
    (
      Intent.brace,
      'Waiting for you. Strike and you pay. Break goes through it.'
    ),
    (Intent.feint, 'A trick for people who guard. Strike straight through.'),
  ];

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Positioned.fill(
      child: ColoredBox(
        color: Px.ink.withValues(alpha: 0.72),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: PopIn(
                from: 0.94,
                child: PxBox(
                  fill: c.page,
                  border: c.text,
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text('Read it, then answer it',
                          style: Px.title(18, c.text)),
                      const SizedBox(height: 6),
                      Text(
                          'Before each turn you see what it means to do next. A clever enemy hides it, and learns your habits.',
                          style: Px.body(14, c.muted, height: 1.35)),
                      const SizedBox(height: 12),
                      for (final (intent, text) in _answers)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              SizedBox(
                                width: 24,
                                height: 24,
                                child: CustomPaint(
                                    painter: _IntentIcon(
                                        intent, _intentColors[intent]!)),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Text.rich(TextSpan(children: [
                                  TextSpan(
                                      text: '${_intentNames[intent]}. ',
                                      style: Px.body(14, c.text,
                                          weight: FontWeight.w700,
                                          height: 1.35)),
                                  TextSpan(
                                      text: text,
                                      style: Px.body(14, c.text, height: 1.35)),
                                ])),
                              ),
                            ],
                          ),
                        ),
                      const SizedBox(height: 2),
                      Text(
                          'Good answers fill your focus. Two points buy ${battle.knack.label}. Hold on for a third, and it buys ${battle.art.label}: ${battle.art.hint}',
                          style: Px.body(14, c.text, height: 1.35)),
                      const SizedBox(height: 8),
                      Text(
                          'Every right answer in a row adds 1 damage, up to ${Battle.flowMax - 1}. One wrong answer and you start again.',
                          style: Px.body(14, c.text, height: 1.35)),
                      const SizedBox(height: 8),
                      Text(
                          '${battle.enemy.quirk.label}. ${battle.enemy.quirk.rule}',
                          style: Px.body(14, c.text,
                              weight: FontWeight.w600, height: 1.35)),
                      const SizedBox(height: 8),
                      Text('${battle.weapon.label}. ${battle.weapon.trait}',
                          style: Px.body(14, c.muted, height: 1.35)),
                      const SizedBox(height: 14),
                      _Move(
                          label: 'I have it',
                          fill: Px.gold,
                          live: true,
                          onTap: onDone),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// What there is to use up, one tap each. The fight waits.
class _Satchel extends StatelessWidget {
  final CharacterState hero;
  final void Function(String item) onUse;
  final VoidCallback onClose;
  const _Satchel(
      {required this.hero, required this.onUse, required this.onClose});

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    return Positioned.fill(
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: onClose,
        child: ColoredBox(
          color: Px.ink.withValues(alpha: 0.6),
          child: SafeArea(
            child: Align(
              alignment: Alignment.bottomCenter,
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(12),
                child: PopIn(
                  rise: 24,
                  duration: const Duration(milliseconds: 200),
                  child: PxBox(
                    fill: c.page,
                    border: c.text,
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text('Satchel', style: Px.title(16, c.text)),
                        Text('One thing, and it takes your turn.',
                            style: Px.body(13, c.muted)),
                        const SizedBox(height: 8),
                        for (final item in Items.supplies)
                          if (hero.carries(item) > 0)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 6),
                              child: PxButton(
                                onTap: () => onUse(item),
                                fill: c.panel,
                                border: c.text,
                                padding: const EdgeInsets.all(8),
                                child: Row(
                                  children: [
                                    ItemIcon(Items.byName(item), size: 36),
                                    const SizedBox(width: 10),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                              hero.carries(item) > 1
                                                  ? '$item ×${hero.carries(item)}'
                                                  : item,
                                              style: Px.body(15, c.text,
                                                  weight: FontWeight.w600,
                                                  height: 1.2)),
                                          Text(
                                              item == Items.salve
                                                  ? '${hero.salveHeals} health back, and the bleeding stops'
                                                  : Items.inFight[item]!,
                                              style: Px.body(13, c.muted,
                                                  height: 1.25)),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                        _Move(
                            label: 'Not now',
                            fill: c.page,
                            live: true,
                            tight: true,
                            onTap: onClose),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// What the fight leaves on the ground.
/// What the hero did earlier that is with them now: over the arena until
/// the first blow.
class _Brought extends StatelessWidget {
  final List<Edge> edges;
  final bool shown;
  const _Brought(this.edges, {required this.shown});

  @override
  Widget build(BuildContext context) => IgnorePointer(
        child: AnimatedOpacity(
          duration: const Duration(milliseconds: 220),
          opacity: shown ? 1 : 0,
          child: Align(
            alignment: Alignment.topCenter,
            child: Container(
              width: double.infinity,
              color: Px.ink.withValues(alpha: 0.78),
              padding: const EdgeInsets.fromLTRB(12, 7, 34, 8),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (final edge in edges)
                    Text(edge.line,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: Px.body(13.5, Px.vellum, height: 1.3)),
                ],
              ),
            ),
          ),
        ),
      );
}

class _SpoilsBox extends StatelessWidget {
  final Spoils spoils;
  const _SpoilsBox(this.spoils);

  @override
  Widget build(BuildContext context) {
    final c = Px.of(context);
    final things = [
      if (spoils.gear case final gear?) gear,
      ...spoils.supplies,
    ];
    final words = [
      ...things,
      if (spoils.silver + spoils.returned > 0)
        '${spoils.silver + spoils.returned} silver',
    ].join(', ');
    return PopIn(
      rise: 10,
      bounce: true,
      child: PxBox(
        fill: c.panel,
        border: Px.gold,
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        child: Row(
          children: [
            for (final name in things.take(2))
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: ItemIcon(Items.byName(name), size: 36),
              ),
            Expanded(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Spoils', style: Px.title(11, c.text)),
                  Flexible(
                    child: Text(
                        words.isEmpty ? 'Nothing. You are alive.' : words,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: Px.body(13.5, c.text, height: 1.25)),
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

/// Icons on a 6x6 grid: sword, hammer, shield, crossed arrows, or a
/// question mark when the enemy gives nothing away.
class _IntentIcon extends CustomPainter {
  final Intent? intent;
  final Color color;
  _IntentIcon(this.intent, this.color);

  static const _art = {
    Intent.strike: ['....##', '...##.', '..##..', '#.#...', '.#....', '#.#...'],
    Intent.heavy: ['.####.', '######', '######', '..##..', '..##..', '..##..'],
    Intent.brace: ['######', '######', '######', '.####.', '.####.', '..##..'],
    Intent.feint: ['##..##', '.#..#.', '..##..', '..##..', '.#..#.', '##..##'],
  };
  static const _unknown = [
    '.####.',
    '#...##',
    '...##.',
    '..##..',
    '......',
    '..##..'
  ];

  @override
  void paint(Canvas canvas, Size size) {
    final rows = _art[intent] ?? _unknown;
    final px = size.width / 6;
    final paint = Paint()
      ..isAntiAlias = false
      ..color = color;
    for (var y = 0; y < rows.length; y++) {
      for (var x = 0; x < rows[y].length; x++) {
        if (rows[y][x] == '#') {
          canvas.drawRect(
              Rect.fromLTWH(x * px, y * px, px + 0.5, px + 0.5), paint);
        }
      }
    }
  }

  @override
  bool shouldRepaint(_IntentIcon old) =>
      old.intent != intent || old.color != color;
}
