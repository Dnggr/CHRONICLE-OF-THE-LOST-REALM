import 'dart:math';

import 'package:flutter/material.dart';

import '../effects.dart';
import '../pixel.dart';

/// Where the hero lies. The stone comes up out of the hill, somebody has
/// left a candle, and it takes; then the flowers. A hero who lived out
/// their years gets a morning, one who did not gets a night.
class GraveScene extends StatefulWidget {
  final bool lived;
  const GraveScene({super.key, required this.lived});

  @override
  State<GraveScene> createState() => _GraveSceneState();
}

class _GraveSceneState extends State<GraveScene>
    with SingleTickerProviderStateMixin {
  late final _ticker = createTicker(_tick);
  final _time = ValueNotifier<double>(0);
  Duration _drawn = Duration.zero;

  void _tick(Duration now) {
    // Pixels this size step, thirty times a second is all they show.
    if ((now - _drawn).inMilliseconds < 32) return;
    _drawn = now;
    _time.value = now.inMicroseconds / 1e6;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (motionOff(context)) {
      _ticker.stop();
      _time.value = 12;
    } else if (!_ticker.isActive) {
      _ticker.start();
    }
  }

  @override
  void dispose() {
    _ticker.dispose();
    _time.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
        label: widget.lived
            ? 'A gravestone on a hill in the morning, with flowers'
            : 'A gravestone on a hill at night, with a candle',
        image: true,
        child: PxBox(
          fill: Px.ink,
          border: Px.vellum.withValues(alpha: 0.7),
          padding: const EdgeInsets.all(Px.unit),
          child: RepaintBoundary(
            child: SizedBox(
              height: 150,
              width: double.infinity,
              child: CustomPaint(painter: _GravePainter(_time, widget.lived)),
            ),
          ),
        ),
      );
}

class _GravePainter extends CustomPainter {
  final ValueNotifier<double> time;
  final bool lived;
  _GravePainter(this.time, this.lived) : super(repaint: time);

  static const px = 2.5;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final paint = Paint()..isAntiAlias = false;
    void rect(double x, double y, double w, double h, Color color) {
      paint.color = color;
      canvas.drawRect(
          Rect.fromLTWH(
              x.roundToDouble() * px, y.roundToDouble() * px, w * px, h * px),
          paint);
    }

    final cols = size.width / px, rows = size.height / px;
    final t = time.value;
    final mid = (cols / 2).floorToDouble();
    final (top, low, far, near, light) = lived
        ? (
            const Color(0xFF5B7FA8),
            const Color(0xFFF2C39A),
            const Color(0xFF8A8296),
            const Color(0xFF4F6B3C),
            const Color(0xFFFFF0C0)
          )
        : (
            const Color(0xFF0D1230),
            const Color(0xFF3A4272),
            const Color(0xFF1E2648),
            const Color(0xFF141B30),
            const Color(0xFFE8ECFF)
          );
    for (var i = 0; i < 10; i++) {
      rect(0, i * rows / 10, cols + 1, rows / 10 + 1,
          Color.lerp(top, low, i / 9)!);
    }
    if (!lived) {
      for (var i = 0; i < 40; i++) {
        rect((i * 47.3) % cols, (i * 19.7) % (rows * 0.55), 1, 1,
            light.withValues(alpha: 0.45 + 0.4 * sin(t * 1.7 + i * 2.3)));
      }
      // One star falls, a little after the stone has risen.
      final fall = (t - 3.2) / 0.7;
      if (fall > 0 && fall < 1) {
        for (var k = 0; k < 9; k++) {
          rect(cols * 0.12 + fall * 42 - k * 1.6, 5 + fall * 15 - k * 0.6, 1, 1,
              light.withValues(alpha: (1 - k / 9) * (1 - fall * 0.5)));
        }
      }
    }
    // The sun comes up; the moon only hangs.
    final sun =
        lived ? 30 - 12 * Curves.easeOut.transform(min(1, t / 9)) : 14.0;
    for (var y = -6; y <= 6; y++) {
      final w = sqrt(42 - y * y).floorToDouble();
      rect(cols * 0.8 - w, sun + y, w * 2, 1, light);
    }
    for (var x = 0.0; x < cols; x += 2) {
      final h = 14 + 5 * sin(x * 0.07) + 3 * sin(x * 0.19 + 1);
      rect(x, rows - h - 6, 2, h, far);
    }

    double hill(double x) {
      final d = (x - mid) / cols;
      return rows - 19 + d * d * 44;
    }

    for (var x = 0.0; x < cols; x += 2) {
      rect(x, hill(x), 2, rows, near);
    }
    // A bare tree on the hill, its last leaves going.
    final bark = Color.lerp(near, Colors.black, 0.45)!;
    final tx = mid - 31, ty = hill(tx) + 1;
    rect(tx, ty - 27, 2, 28, bark);
    for (final (up, side, long) in [
      (12.0, 1, 9),
      (17.0, -1, 10),
      (21.0, 1, 7),
      (25.0, -1, 5)
    ]) {
      for (var n = 0; n < long; n++) {
        rect(tx + (side > 0 ? 2 + n : -1 - n), ty - up - n * 0.8, 1, 1, bark);
      }
    }
    for (var i = 0; i < 8; i++) {
      final life = (t * 0.11 + i / 8) % 1;
      rect(
          tx - 6 + i * 2 + life * 52 + sin(t * 1.6 + i) * 3,
          ty - 26 + life * 28 + sin(t * 2.1 + i * 2) * 1.5,
          2,
          1,
          (lived ? const Color(0xFFE79AA8) : const Color(0xFF9A6A48))
              .withValues(alpha: sin(life * pi)));
    }

    // The stone.
    final up = Curves.easeOutCubic.transform(((t - 0.5) / 1.6).clamp(0.0, 1.0));
    final base = hill(mid) + 3;
    canvas
      ..save()
      ..clipRect(Rect.fromLTWH(0, 0, size.width, base.roundToDouble() * px));
    final y = base - 27 * up;
    final shake = up > 0 && up < 0.96 ? sin(t * 46) * 0.7 : 0.0;
    final face = lived ? const Color(0xFFB9B2AC) : const Color(0xFF7C8098);
    final dark = Color.lerp(face, Px.ink, 0.45)!;
    final x = mid - 9 + shake;
    rect(x + 3, y - 1, 12, 1, dark);
    rect(x + 1, y, 16, 2, dark);
    rect(x - 1, y + 2, 20, 28, dark);
    rect(x + 3, y, 12, 2, face);
    rect(x + 1, y + 2, 16, 28, face);
    rect(x + 14, y + 3, 3, 27, Color.lerp(face, dark, 0.5)!);
    // Its line of words, cut one after another.
    for (final (k, w) in [8.0, 10.0, 6.0].indexed) {
      final cut = ((t - 2.3 - k * 0.35) / 0.35).clamp(0.0, 1.0);
      rect(mid - w / 2 + shake, y + 7 + k * 4, (w * cut).ceilToDouble(), 1,
          k == 2 ? Px.gold : dark);
    }
    canvas.restore();
    if (up > 0 && up < 1) {
      for (var i = 0; i < 12; i++) {
        final a = (t * 2.6 + i * 0.37) % 1;
        rect(mid - 12 + i * 2.1 + (i - 6) * a * 0.9, base - sin(a * pi) * 5, 1,
            1, Color.lerp(near, Px.vellum, 0.35)!.withValues(alpha: 1 - a));
      }
    }

    // A candle, which catches; and flowers, one by one.
    final cx = mid + 15, cy = hill(cx) + 2;
    rect(cx, cy - 5, 2, 5, Px.vellum);
    final lit = ((t - 3.6) / 0.5).clamp(0.0, 1.0);
    if (lit > 0) {
      final flick = 0.8 + 0.2 * sin(t * 13) * sin(t * 7.1);
      paint
        ..color = const Color(0xFFFFB45A)
            .withValues(alpha: (lived ? 0.07 : 0.11) * lit * flick)
        ..isAntiAlias = true;
      for (final r in [24.0, 19.0, 14.0, 10.0, 6.0]) {
        canvas.drawCircle(
            Offset((cx + 1) * px, (cy - 6) * px), r * px * 0.8, paint);
      }
      paint.isAntiAlias = false;
      rect(cx, cy - 7 - (flick > 0.85 ? 1 : 0), 2, 2, const Color(0xFFFFC860));
      rect(cx, cy - 6, 1, 1, const Color(0xFFFFF4D0));
    }
    const petals = [
      Color(0xFFD9756B),
      Color(0xFFEAD27A),
      Color(0xFFC9A6E0),
      Color(0xFFF2EBDD),
      Color(0xFFD9756B)
    ];
    for (final (i, color) in petals.indexed) {
      final grown = ((t - 4.4 - i * 0.45) / 0.5).clamp(0.0, 1.0);
      if (grown == 0) continue;
      final fx = mid + const [-19.0, -15.0, -11.0, 8.0, 12.0][i];
      final fy = hill(fx) + 4, h = (5 * grown).roundToDouble();
      rect(fx, fy - h, 1, h, const Color(0xFF5E7A44));
      if (grown > 0.6) {
        final sway = sin(t * 1.5 + i) > 0.3 ? 1 : 0;
        rect(fx - 1 + sway, fy - h - 1, 3, 1, color);
        rect(fx + sway, fy - h - 2, 1, 3, color);
      }
    }
    // Mist along the ground.
    for (var i = 0; i < 7; i++) {
      final w = 22 + i * 7.0;
      final mx = (i * 41 + t * (2 + i * 0.5)) % (cols + w) - w;
      rect(mx, rows - 5 - i % 3 * 3, w, 2, low.withValues(alpha: 0.16));
    }
  }

  @override
  bool shouldRepaint(_GravePainter old) => old.lived != lived;
}
