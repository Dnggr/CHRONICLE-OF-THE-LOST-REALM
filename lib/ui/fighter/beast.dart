import 'dart:math';
import 'dart:ui';

import 'rig.dart';

/// How a four-legged thing is standing. Angles as in [Pose]. Legs are
/// front (f) and hind (h), near (n) and far (f).
class BeastPose {
  final double x, air;

  /// Nose-up tilt of the back, neck raised from level, jaw 0..1 open, and
  /// the body turned on its side (0..1).
  final double pitch, neck, jaw, side;
  final double fn, fnLow, ff, ffLow, hn, hnLow, hf, hfLow, tail;

  const BeastPose({
    this.x = 0,
    this.air = 0,
    this.pitch = 0,
    this.neck = 28,
    this.jaw = 0,
    this.side = 0,
    this.fn = 6,
    this.fnLow = -4,
    this.ff = 18,
    this.ffLow = 6,
    this.hn = 22,
    this.hnLow = -26,
    this.hf = 6,
    this.hfLow = -34,
    this.tail = -62,
  });

  static BeastPose lerp(BeastPose a, BeastPose b, double t) {
    double m(double p, double q) => p + (q - p) * t;
    return BeastPose(
      x: m(a.x, b.x),
      air: m(a.air, b.air),
      pitch: m(a.pitch, b.pitch),
      neck: m(a.neck, b.neck),
      jaw: m(a.jaw, b.jaw),
      side: m(a.side, b.side),
      fn: m(a.fn, b.fn),
      fnLow: m(a.fnLow, b.fnLow),
      ff: m(a.ff, b.ff),
      ffLow: m(a.ffLow, b.ffLow),
      hn: m(a.hn, b.hn),
      hnLow: m(a.hnLow, b.hnLow),
      hf: m(a.hf, b.hf),
      hfLow: m(a.hfLow, b.hfLow),
      tail: m(a.tail, b.tail),
    );
  }
}

class Pelt {
  final Ramp fur, dark;
  final int eye;
  final double size;

  /// Bare grey patches and ribs: the blight.
  final bool sick;
  Pelt(int fur, int dark, this.eye, {this.size = 1, this.sick = false})
      : fur = Ramp(fur),
        dark = Ramp(dark);

  static final all = <String, Pelt>{
    'wolf': Pelt(0xFF7F7A85, 0xFF3C3743, 0xFFEAC04A, size: 1.12),
    'blight_hound':
        Pelt(0xFFA9A5A0, 0xFF6B5E66, 0xFFE4F0C0, size: 1.2, sick: true),
  };
}

class BeastPainter {
  final Pelt pelt;
  final art = Canvas2();
  Offset mouth = Offset.zero, middle = Offset.zero;
  double time = 0;
  BeastPainter(this.pelt);

  void draw(BeastPose p, {bool shut = false}) {
    final c = art..clear();
    final k = pelt.size;
    Offset dir(double deg, double len) {
      final a = (deg + p.side * 0) * pi / 180;
      return Offset(sin(a), cos(a)) * len;
    }

    final spine = dir(90 + p.pitch, 1);
    final under = Offset(-spine.dy, spine.dx);
    const at = Offset.zero;
    final chest = at + spine * (9.5 * k), rump = at - spine * (9.5 * k);
    final squash = 1 - p.side * 0.25;

    List<Offset> leg(Offset from, double a, double b, bool hind) {
      final knee = from + dir(a, 7 * k) * (1 - p.side * 0.5);
      final foot = knee + dir(b, 7.2 * k) * (1 - p.side * 0.5);
      return [from, knee, foot];
    }

    final fn = leg(chest + under * 2 * k, p.fn, p.fnLow, false);
    final ff = leg(chest + under * 1.6 * k + spine, p.ff, p.ffLow, false);
    final hn = leg(rump + under * 1.6 * k, p.hn, p.hnLow, true);
    final hf = leg(rump + under * 1.4 * k + spine, p.hf, p.hfLow, true);
    final throat = chest + dir(90 + p.neck + p.pitch * 0.5, 7.5 * k);
    final skull = throat + dir(84 + p.neck * 0.15 + p.pitch, 3 * k);
    var low = -1e9;
    for (final o in [fn[2], ff[2], hn[2], hf[2]]) {
      low = max(low, o.dy + 1.6);
    }
    for (final o in [chest, rump]) {
      low = max(low, o.dy + 5 * k * squash);
    }
    final set = Offset(p.x, -low - p.air);
    middle = at + set;

    void legOf(List<Offset> l, bool far, bool hind) => c.part(() {
          final r = far ? Ramp(pelt.fur[1], shine: 0.1) : pelt.fur;
          c.limb(l[0] + set, l[1] + set, (hind ? 3.9 : 3.0) * k, 1.9 * k, r);
          c.limb(l[1] + set, l[2] + set, 1.8 * k, 1.3 * k, r);
          c.limb(l[2] + set, l[2] + set + const Offset(2.4, 0.3), 1.5, 1.2,
              far ? Ramp(pelt.dark[1]) : pelt.dark);
        });
    legOf(ff, true, false);
    legOf(hf, true, true);

    // The tail, in two pieces so it can curl.
    final t0 = rump + set - spine * 2;
    final t1 = t0 + dir(p.tail + sin(time * 3) * 5, 7 * k);
    final t2 = t1 + dir(p.tail + 26 + sin(time * 3 + 1) * 9, 6 * k);
    c.part(() {
      c.limb(t0, t1, 1.7 * k, 2.2 * k, pelt.fur);
      c.limb(t1, t2, 2.2 * k, 0.9, pelt.dark);
    });

    c.part(() {
      c.limb(
          rump + set, chest + set, 4.6 * k * squash, 5.6 * k * squash, pelt.fur,
          paint: (t, s, shade) {
        if (pelt.sick) {
          if (t > 0.42 &&
              t < 0.88 &&
              (t * 22).floor() % 3 == 0 &&
              s.abs() < 0.75) {
            return pelt.dark[1];
          }
          if (((t * 11).floor() * 7 + (s * 4).floor() * 5) % 9 == 0) {
            return pelt.dark[2];
          }
        }
        // A darker saddle, with a ragged edge.
        final top = -s;
        if (top > 0.45 + ((t * 17).floor().isOdd ? 0.12 : 0)) {
          return pelt.dark[min(3, shade)];
        }
        return null;
      });
    });
    // Hackles.
    c.part(() {
      for (var i = 0; i < 7; i++) {
        final q = Offset.lerp(chest, throat, i / 7)! + set - under * (4.2 * k);
        c.limb(
            q, q + dir(200, 2.2 + (i.isEven ? 1.0 : 0)), 1.0, 0.6, pelt.dark);
      }
    }, edge: false);
    legOf(hn, false, true);
    legOf(fn, false, false);

    c.part(() {
      c.limb(chest + set - under * 1, throat + set, 4.6 * k, 3.5 * k, pelt.fur,
          paint: (t, s, shade) => -s > 0.5 ? pelt.dark[min(3, shade)] : null);
    });
    // The head: skull, muzzle, jaw, ears, eye, teeth.
    final h = skull + set;
    final aim = 90 - p.jaw * 14 + p.pitch * 0.6 - p.neck * 0.25 + 14;
    final nose = h + dir(aim, 8.5 * k);
    final chin = h + dir(aim - 8 - p.jaw * 34, 6.6 * k) + const Offset(0, 1.2);
    mouth = Offset.lerp(nose, chin, 0.5)!;
    c.part(() {
      if (p.jaw > 0.15) {
        c.limb(h + const Offset(1, 1.5), Offset.lerp(h, mouth, 0.85)!, 2.2, 1.6,
            Ramp(0xFF7A2230));
      }
      c.limb(h + const Offset(0, 1.6), chin, 2.0 * k, 1.1, pelt.fur);
      c.limb(h, h + dir(aim, 2), 3.8 * k, 3.4 * k, pelt.fur);
      c.limb(h + dir(aim, 2), nose, 2.5 * k, 1.5 * k, pelt.fur,
          paint: (t, s, shade) =>
              -s > 0.2 ? pelt.dark[min(3, shade + 1)] : null);
      c.limb(nose, nose + const Offset(0.4, 0), 1.3, 1.2, Ramp(0xFF2A222C));
      if (p.jaw > 0.15) {
        for (var i = 0; i < 3; i++) {
          final a = Offset.lerp(h, nose, 0.55 + i * 0.18)! + Offset(0, 1.6 * k);
          final b =
              Offset.lerp(h, chin, 0.6 + i * 0.18)! - const Offset(0, 1.6);
          c.set(a.dx, a.dy, 0xFFF4EEDC);
          c.set(a.dx, a.dy + 1, 0xFFF4EEDC);
          if (i < 2) c.set(b.dx, b.dy, 0xFFF4EEDC);
        }
      }
    });
    final back = p.jaw > 0.4 ? 235.0 : 196.0;
    for (final (dx, far) in [(-1.0, true), (-2.8, false)]) {
      c.part(() => c.limb(
          h + Offset(dx, -2.6 * k),
          h + Offset(dx, -2.6 * k) + dir(back, 4.4 * k),
          1.7,
          0.7,
          far ? pelt.dark : pelt.fur));
    }
    final eye = h + dir(aim, 2.2 * k) + const Offset(0, -1.4);
    c.set(eye.dx - 1, eye.dy - 1, pelt.dark[0]);
    c.part(() {
      c.set(eye.dx, eye.dy, shut ? pelt.dark[0] : pelt.eye);
      c.set(eye.dx + 1, eye.dy, shut ? pelt.dark[0] : 0xFF17121F);
      c.set(eye.dx, eye.dy - 1, pelt.dark[0]);
      c.set(eye.dx + 1, eye.dy - 1, pelt.dark[0]);
    }, edge: false);
    c.outline();
  }
}
