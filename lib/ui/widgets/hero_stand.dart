import 'dart:math';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../../data/arts.dart';
import '../../engine/audio.dart';
import '../../models/character_state.dart';
import '../fighter/body.dart';
import '../fighter/look.dart';
import '../fighter/rig.dart';
import '../pictures.dart';
import '../pixel.dart';

/// The hero in person, wearing what they wear: they breathe, blink, and
/// show off what is new. A tap makes them move. Holds its pose under
/// reduced motion.
class HeroStand extends StatefulWidget {
  final CharacterState hero;
  final double height;
  const HeroStand({super.key, required this.hero, this.height = 156});

  @override
  State<HeroStand> createState() => _HeroStandState();
}

class _HeroStandState extends State<HeroStand>
    with SingleTickerProviderStateMixin {
  late PersonBody _body = PersonBody(Look.hero(widget.hero));
  late String _origin = _originOf(), _worn = _wornOf();
  late final _ticker = createTicker(_tick);
  final _beat = ValueNotifier<double>(0);
  Duration _last = Duration.zero;
  double _due = 0, _wait = 0.6;
  int _taps = 0;
  ui.Picture? _figure;

  /// Light thrown up around the feet when something changed.
  double _shine = 9;

  String _originOf() => '${widget.hero.gender}${widget.hero.originTags}';
  String _wornOf() => '${widget.hero.equipped}';

  @override
  void didUpdateWidget(HeroStand old) {
    super.didUpdateWidget(old);
    final origin = _originOf(), worn = _wornOf();
    if (origin == _origin && worn == _worn) return;
    final time = _body.time;
    _body = PersonBody(Look.hero(widget.hero))
      ..time = time
      ..update(0);
    if (_ticker.isActive) {
      _shine = 0;
      _wait = 6;
      _body.begin(origin != _origin ? _gesture : Motion.light,
          origin != _origin ? 0.8 : 0.6);
    }
    _origin = origin;
    _worn = worn;
    _draw();
  }

  Motion get _gesture =>
      knackMotions[Art.of(widget.hero.originTags).index % knackMotions.length];

  void _tick(Duration now) {
    final dt = min(0.05, (now - _last).inMicroseconds / 1e6);
    _last = now;
    _due += dt;
    _shine += dt;
    if (_due > 1 / 24) {
      // Now and then, unasked, they do the thing they do.
      if ((_wait -= _due) < 0 && !_body.busy) {
        _wait = 7;
        _body.begin(_gesture, 0.9);
      }
      _body.update(_due);
      _due = 0;
      _draw();
      _beat.value = _body.time;
    }
  }

  void _draw() {
    _body.render();
    final recorder = ui.PictureRecorder();
    paintFigure(Canvas(recorder), _body.art, Offset.zero, _StandPainter.px);
    _figure?.dispose();
    _figure = recorder.endRecording();
  }

  void _poke() {
    if (!_ticker.isActive || _body.busy) return;
    final moves = [
      Motion.light,
      _gesture,
      Motion.heavy,
      Motion.parry,
      Motion.light
    ];
    final i = _taps++;
    final swings = i % 5 == 0 || i % 5 == 2 || i % 5 == 4;
    _wait = 7;
    _body.begin(moves[i % 5], i % 5 == 2 ? 0.95 : 0.6, variant: i);
    Audio.play(swings ? Sfx.swingLight : Sfx.tap, volume: 0.5);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final on = Awake.of(context);
    _body.update(0.2);
    _draw();
    if (on && !_ticker.isActive) {
      _last = Duration.zero;
      _ticker.start();
    } else if (!on) {
      _ticker.stop();
    }
  }

  @override
  void dispose() {
    _ticker.dispose();
    _beat.dispose();
    _figure?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
        label: 'Your hero',
        image: true,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: _poke,
          child: RepaintBoundary(
            child: SizedBox(
              height: widget.height,
              width: double.infinity,
              child: CustomPaint(painter: _StandPainter(this)),
            ),
          ),
        ),
      );
}

class _StandPainter extends CustomPainter {
  final _HeroStandState stand;
  _StandPainter(this.stand) : super(repaint: stand._beat);

  static const px = 2.4;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final paint = Paint()..isAntiAlias = false;
    void rect(double x, double y, double w, double h, Color color) {
      paint.color = color;
      canvas.drawRect(Rect.fromLTWH(x * px, y * px, w * px, h * px), paint);
    }

    final cols = size.width / px, rows = size.height / px;
    final t = stand._beat.value;
    final mid = (cols / 2).floorToDouble(), floor = (rows - 9).floorToDouble();

    // Dusk behind, darkest at the edges, and firelight on the ground.
    for (var i = 0; i < 9; i++) {
      rect(0, i * floor / 9, cols, floor / 9 + 1,
          Color.lerp(const Color(0xFF1C1830), const Color(0xFF6A3E46), i / 8)!);
    }
    for (var i = 0; i < 22; i++) {
      final x = (i * 37.7) % cols, y = (i * 23.3) % (floor * 0.5);
      rect(x.floorToDouble(), y.floorToDouble(), 1, 1,
          Px.vellum.withValues(alpha: 0.35 + 0.3 * sin(t * 1.8 + i * 1.9)));
    }
    for (var x = 0.0; x < cols; x += 3) {
      final h = 5 + 3 * sin(x * 0.11) + 2 * sin(x * 0.31 + 2);
      rect(x, floor - h.roundToDouble(), 3, h.roundToDouble(),
          const Color(0xFF2E2436));
    }
    rect(0, floor, cols, 9, const Color(0xFF3A2C2C));
    final warm = 0.5 + 0.06 * sin(t * 9) + 0.05 * sin(t * 14.3);
    for (final (w, a) in [(74.0, 0.25), (52.0, 0.3), (32.0, 0.35)]) {
      rect(mid - w / 2, floor + 1, w, 7,
          const Color(0xFFD98A4A).withValues(alpha: a * warm * 1.6));
    }
    for (var x = 2.0; x < cols; x += 5) {
      final h = 1 + (x * 7.3 % 3).floorToDouble();
      rect(x, floor - h + 1, 1, h, const Color(0xFF4F4A34));
    }

    // Sparks from a fire just out of sight.
    for (var i = 0; i < 9; i++) {
      final life = (t * 0.22 + i * 0.113) % 1;
      final x = mid + (i * 29 % 70 - 35) + sin(t + i * 2) * 4;
      rect(x.floorToDouble(), (floor - life * floor * 0.9).floorToDouble(), 1,
          1, const Color(0xFFFFB45A).withValues(alpha: (1 - life) * 0.8));
    }

    final shine = stand._shine;
    if (shine < 0.7) {
      final s = shine / 0.7;
      for (var i = 0; i < 14; i++) {
        final x = mid - 18 + i * 36 / 13;
        final up = s * (14 + i * 17 % 22);
        rect(x.roundToDouble(), (floor - up).roundToDouble(), 1,
            4 * (1 - s) + 1, Px.gold.withValues(alpha: 1 - s));
      }
    }

    rect(mid - 11, floor + 4, 22, 2, const Color(0x66000000));
    if (stand._figure case final figure?) {
      canvas
        ..save()
        ..translate(mid * px, (floor + 5) * px)
        ..drawPicture(figure)
        ..restore();
    }
  }

  @override
  bool shouldRepaint(_StandPainter old) => true;
}
