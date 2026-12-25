import 'dart:math';
import 'dart:ui';

import '../pixel.dart';

/// The loud half of a fight: focus lines, crescents, impact stars, cracked
/// ground, burning auras. All of it is filled a row at a time on the same
/// grid as the fighters, so it reads as part of the picture.

/// A pen for the arena's grid. Units are cells; y is 0 on the ground and
/// negative above it.
class Ink {
  final Canvas canvas;
  final double px, floor;

  /// The edges of what can be seen, with a little over for the shake.
  final double left, right, top, bottom;
  final _paint = Paint()..isAntiAlias = false;

  Ink(this.canvas, Size size, this.px, this.floor)
      : left = -8,
        right = size.width / px + 8,
        top = -floor / px - 8,
        bottom = (size.height - floor) / px + 8;

  void row(double x0, double x1, double y, Color c) {
    final a = x0.roundToDouble(), b = x1.roundToDouble();
    if (b <= a) return;
    _paint.color = c;
    canvas.drawRect(
        Rect.fromLTWH(a * px, floor + y * px, (b - a) * px, px), _paint);
  }

  void flood(Color c) {
    _paint.color = c;
    canvas.drawRect(
        Rect.fromLTRB(
            left * px, floor + top * px, right * px, floor + bottom * px),
        _paint);
  }

  /// Fills a shape, one run of cells at a time.
  void poly(List<Offset> pts, Color c) {
    if (c.a <= 0.01) return;
    var lo = double.infinity, hi = -double.infinity;
    for (final p in pts) {
      lo = min(lo, p.dy);
      hi = max(hi, p.dy);
    }
    final xs = <double>[];
    for (var y = max(lo, top).floorToDouble(); y <= min(hi, bottom); y++) {
      xs.clear();
      final mid = y + 0.5;
      for (var i = 0; i < pts.length; i++) {
        final a = pts[i], b = pts[(i + 1) % pts.length];
        if ((a.dy <= mid) == (b.dy <= mid)) continue;
        xs.add(a.dx + (mid - a.dy) / (b.dy - a.dy) * (b.dx - a.dx));
      }
      xs.sort();
      for (var i = 0; i + 1 < xs.length; i += 2) {
        row(max(xs[i], left), min(xs[i + 1], right), y, c);
      }
    }
  }

  /// A stroke [wide] in the middle and nothing at the ends.
  void sliver(Offset a, Offset b, double wide, Color c) {
    final d = b - a;
    final n = Offset(-d.dy, d.dx) / max(0.01, d.distance) * (wide / 2);
    final m = Offset.lerp(a, b, 0.5)!;
    poly([a, m + n, b, m - n], c);
  }
}

abstract class Fx {
  final double life;

  /// Drawn behind the fighters.
  final bool under;
  double age = 0;
  Fx(this.life, {this.under = false});
  double get t => (age / life).clamp(0.0, 1.0);
  void paint(Ink ink);
}

/// Lines from the edges of the picture to one point: look here.
class FocusLines extends Fx {
  final Offset Function() at;
  final Color color;
  final double strength;
  FocusLines(this.at, super.life, this.color, {this.strength = 1})
      : super(under: true);

  @override
  void paint(Ink ink) {
    final ease = min(1.0, min(t * 6, (1 - t) * 5));
    focusLines(ink, at(), color.withValues(alpha: color.a * ease),
        seed: (age * 16).floor(), strength: strength);
  }
}

void focusLines(Ink ink, Offset at, Color c,
    {required int seed, double strength = 1}) {
  final r = Random(seed);
  final far = (ink.right - ink.left) + (ink.bottom - ink.top);
  final n = (30 * strength).round();
  for (var i = 0; i < n; i++) {
    final a = (i + r.nextDouble() * 0.8) / n * 2 * pi;
    final near = 34 + r.nextDouble() * 26;
    final half = 0.012 + r.nextDouble() * 0.028;
    ink.poly([
      at + Offset.fromDirection(a, near),
      at + Offset.fromDirection(a - half, far),
      at + Offset.fromDirection(a + half, far),
    ], c);
  }
}

/// The world going past: streaks across the whole picture.
class SpeedLines extends Fx {
  final int side;
  final Color color;
  final int _seed = Random().nextInt(1 << 20);
  SpeedLines(this.side, super.life, this.color) : super(under: true);

  @override
  void paint(Ink ink) {
    final fade = min(1.0, (1 - t) * 2.5);
    speedLines(ink, side, age, color.withValues(alpha: color.a * fade),
        seed: _seed, top: ink.top, bottom: 0, n: 26);
  }
}

void speedLines(Ink ink, int side, double age, Color c,
    {required int seed,
    required double top,
    required double bottom,
    required int n}) {
  final r = Random(seed);
  final span = ink.right - ink.left;
  for (var i = 0; i < n; i++) {
    final y = (top + r.nextDouble() * (bottom - top)).floorToDouble();
    final long = 18 + r.nextDouble() * 42;
    final speed = 380 + r.nextDouble() * 320;
    final x =
        (r.nextDouble() * (span + long) + age * speed) % (span + long) - long;
    final a = side > 0 ? ink.right - x - long : ink.left + x;
    ink.row(a, a + long, y, c);
    if (i % 4 == 0) ink.row(a + long * 0.2, a + long * 0.8, y + 1, c);
  }
}

/// The spiked star of a blow landing.
class ImpactStar extends Fx {
  final Offset at;
  final double size;
  final Color color;
  final _spikes = <double>[];
  final double _turn;
  ImpactStar(this.at, this.size, this.color, {double life = 0.16})
      : _turn = Random().nextDouble() * pi,
        super(life) {
    final r = Random();
    for (var i = 0; i < 9; i++) {
      _spikes.add(0.6 + r.nextDouble() * 0.7);
    }
  }

  @override
  void paint(Ink ink) {
    final grow = 0.65 + 0.35 * min(1, t * 4);
    final thin = 1 - t * t;
    List<Offset> star(double k) => [
          for (var i = 0; i < _spikes.length * 2; i++)
            at +
                Offset.fromDirection(
                    _turn + i * pi / _spikes.length,
                    i.isEven
                        ? size * grow * _spikes[i ~/ 2] * k
                        : size * 0.3 * thin * k),
        ];
    ink.poly(star(1), color);
    ink.poly(star(0.62), const Color(0xFFFFFFFF));
  }
}

/// Short strokes thrown outward from a hit.
class Rays extends Fx {
  final Offset at;
  final double reach;
  final Color color;
  final int n;
  final int _seed = Random().nextInt(1 << 20);
  Rays(this.at, this.reach, this.color, {this.n = 12, double life = 0.24})
      : super(life);

  @override
  void paint(Ink ink) {
    final r = Random(_seed);
    final out = 1 - pow(1 - t, 3).toDouble();
    for (var i = 0; i < n; i++) {
      final a = (i + r.nextDouble()) / n * 2 * pi;
      final far = reach * (0.55 + r.nextDouble() * 0.6);
      ink.sliver(
          at +
              Offset.fromDirection(
                  a, far * (0.25 + 0.75 * out) * t.clamp(0.3, 1)),
          at + Offset.fromDirection(a, far * (0.35 + 0.65 * out)),
          2.6 * (1 - t) + 0.6,
          i.isEven ? color : const Color(0xFFFFFFFF));
    }
  }
}

/// A crescent of light hanging where the blade went.
class Crescent extends Fx {
  final Offset at;
  final double radius, angle, sweep;
  final Color color;

  /// 1 or -1: which way the blade travelled.
  final int turn;
  Crescent(this.at, this.radius, this.angle, this.color,
      {this.sweep = 2.5, this.turn = 1, double life = 0.3})
      : super(life);

  @override
  void paint(Ink ink) {
    // Drawn on fast, then eaten from the tail.
    final head = min(1.0, t * 5);
    final tail = pow(t, 1.6).toDouble();
    if (tail >= head) return;
    void moon(double fat, double lift, Color c) {
      const n = 22;
      final outer = <Offset>[], inner = <Offset>[];
      for (var i = 0; i <= n; i++) {
        final u = tail + (head - tail) * i / n;
        final a = angle + turn * (u - 0.5) * sweep;
        final w = sin((i / n) * pi) * fat * (1 - t * 0.6);
        // An ellipse, for a swing seen from the side.
        Offset on(double r) => at + Offset(cos(a) * r, sin(a) * r * 0.82);
        outer.add(on(radius + lift + w * 0.35));
        inner.add(on(radius + lift - w));
      }
      ink.poly([...outer, ...inner.reversed], c);
    }

    moon(radius * 0.5, 1.5, color.withValues(alpha: 0.55));
    moon(radius * 0.34, 0.8, color);
    moon(radius * 0.17, 0, const Color(0xFFFFFFFF));
  }
}

/// A thrust: straight in, and light out of the far side.
class Thrust extends Fx {
  final Offset from, to;
  final double wide;
  final Color color;
  Thrust(this.from, this.to, this.wide, this.color) : super(0.26);

  @override
  void paint(Ink ink) {
    final head = Offset.lerp(from, to, min(1, t * 5))!;
    final tail = Offset.lerp(from, to, pow(t, 1.8).toDouble())!;
    final w = wide * (1 - t * t);
    ink.sliver(tail, head, w, color);
    ink.sliver(tail, head, w * 0.45, const Color(0xFFFFFFFF));
  }
}

/// One straight cut across everything.
class Cut extends Fx {
  final Offset at;
  final double angle;
  final Color color;
  final double long;
  Cut(this.at, this.angle, this.color, {this.long = 170, double life = 0.42})
      : super(life);

  @override
  void paint(Ink ink) {
    final d = Offset.fromDirection(angle, long / 2);
    final head = min(1.0, t * 7);
    final a = at - d, b = Offset.lerp(at - d, at + d, head)!;
    final wide = t < 0.3 ? 7.0 : 7 * (1 - (t - 0.3) / 0.7);
    ink.sliver(a, b, wide, color);
    ink.sliver(a, b, wide * 0.5, const Color(0xFFFFFFFF));
  }
}

/// Broken ground under a heavy landing.
class Crack extends Fx {
  final double x, size;
  final _lines = <List<Offset>>[];
  Crack(this.x, this.size) : super(2.6, under: true) {
    final r = Random();
    for (final side in const [-1, 1, -1, 1, -1, 1]) {
      var p = Offset(x + side * 2.0, 0.5);
      final line = [p];
      final lean = r.nextDouble() * 0.5 - 0.1;
      for (var i = 0; i < 5; i++) {
        p += Offset(side * size * (0.12 + r.nextDouble() * 0.16),
            lean * 2.4 + r.nextDouble() * 1.6 - 0.8);
        line.add(Offset(p.dx, p.dy.clamp(-2.0, 5.0)));
      }
      _lines.add(line);
    }
  }

  @override
  void paint(Ink ink) {
    final open = min(1.0, age / 0.08);
    final c = Px.ink.withValues(alpha: 0.75 * min(1, (1 - t) * 2));
    for (final line in _lines) {
      final n = (line.length * open).ceil();
      for (var i = 0; i + 1 < n; i++) {
        final a = line[i], b = line[i + 1];
        final steps = max(1, (b.dx - a.dx).abs().ceil());
        for (var s = 0; s < steps; s++) {
          final p = Offset.lerp(a, b, s / steps)!;
          ink.row(p.dx.floorToDouble(), p.dx.floorToDouble() + 1,
              p.dy.floorToDouble(), c);
        }
      }
    }
  }
}

/// Dust driven out along the ground both ways.
class GroundWave extends Fx {
  final double x, reach;
  final Color color;
  GroundWave(this.x, this.reach, this.color) : super(0.42);

  @override
  void paint(Ink ink) {
    final out = 1 - pow(1 - t, 2.4).toDouble();
    for (final side in const [-1, 1]) {
      for (var i = 0; i < 6; i++) {
        final at = x + side * reach * out * (1 - i * 0.12);
        final tall = (9 - i) * (1 - t) * (1 - (i - 1).abs() * 0.1);
        final half = 1.6 + i * 0.5;
        ink.poly([
          Offset(at - half, 1),
          Offset(at + side * 1.5, -tall),
          Offset(at + half, 1),
        ], color.withValues(alpha: color.a * (1 - t) * (1 - i * 0.1)));
      }
    }
  }
}

/// Fire that is not fire: what stands round someone about to do something.
/// Tongues that lick upward, thin at the ground and torn at the tips.
void aura(
    Ink ink, Offset feet, double tall, double level, Color c, double now) {
  if (level < 0.03) return;
  final paint = ink._paint;
  void layer(double wide, double high, Color color, double phase) {
    for (var x = -wide; x <= wide; x++) {
      final u = x / wide;
      final body = pow(1 - u * u, 0.7).toDouble();
      // Three tongues that lean and trade places.
      final lick = 0.58 +
          0.26 * sin(x * 0.75 + phase + sin(now * 5 + phase) * 1.6) +
          0.16 * sin(now * 17 - x * 1.9 + phase * 2);
      final h = (high * body * lick * (0.5 + 0.5 * level)).roundToDouble();
      if (h < 2) continue;
      final left = (feet.dx + x).floorToDouble() * ink.px;
      void run(double from, double to, double k) {
        if (to <= from) return;
        paint.color = color.withValues(alpha: color.a * k);
        ink.canvas.drawRect(
            Rect.fromLTWH(left, ink.floor + (feet.dy - to) * ink.px, ink.px,
                (to - from) * ink.px),
            paint);
      }

      // Lifts off the ground toward the sides, and fades in from below.
      final base = (u * u * 7).roundToDouble();
      final a = base + (h - base) * 0.16, b = base + (h - base) * 0.34;
      run(base, a.roundToDouble(), 0.3);
      run(a.roundToDouble(), b.roundToDouble(), 0.65);
      run(b.roundToDouble(), h, 1);
    }
  }

  layer(18, tall * 1.75, c.withValues(alpha: 0.3 * level), now * 3);
  layer(14, tall * 1.5, c.withValues(alpha: 0.42 * level), now * 4 + 1.7);
  layer(
      9,
      tall * 1.25,
      Color.lerp(c, const Color(0xFFFFFFFF), 0.5)!
          .withValues(alpha: 0.32 * level),
      now * 5 + 3.1);
}
