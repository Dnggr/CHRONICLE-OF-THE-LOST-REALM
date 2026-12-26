import 'dart:math';
import 'dart:ui';

import 'body.dart';
import 'clips.dart';
import 'rig.dart';

/// How the dragon is standing. Angles as in [Pose]: 0 down, 90 forward,
/// 180 up.
class DragonPose {
  final double x, air;

  /// The first bone of the neck, and how much each next one turns from it
  /// toward the ground in front.
  final double neck, bend;

  /// The head from level (nose down is positive), and the jaw 0..1.
  final double nod, jaw;

  /// 0 folded, 1 as wide as they go; [beat] swings them down.
  final double wing, beat;

  /// 0..1: how low the belly is, and how far the legs have gone.
  final double crouch, fold;
  final double claw;

  /// Fire in the throat, 0..1.
  final double fire;
  final double tail;

  const DragonPose({
    this.x = 0,
    this.air = 0,
    this.neck = 158,
    this.bend = 17,
    this.nod = 8,
    this.jaw = 0,
    this.wing = 0.25,
    this.beat = 0,
    this.crouch = 0,
    this.fold = 0,
    this.claw = 0,
    this.fire = 0,
    this.tail = 0,
  });

  static DragonPose lerp(DragonPose a, DragonPose b, double t) {
    double m(double p, double q) => p + (q - p) * t;
    return DragonPose(
      x: m(a.x, b.x),
      air: m(a.air, b.air),
      neck: m(a.neck, b.neck),
      bend: m(a.bend, b.bend),
      nod: m(a.nod, b.nod),
      jaw: m(a.jaw, b.jaw),
      wing: m(a.wing, b.wing),
      beat: m(a.beat, b.beat),
      crouch: m(a.crouch, b.crouch),
      fold: m(a.fold, b.fold),
      claw: m(a.claw, b.claw),
      fire: m(a.fire, b.fire),
      tail: m(a.tail, b.tail),
    );
  }
}

/// Draws her: old iron under ash, and so much larger than the word that she
/// fills the picture a person stands in.
class DragonPainter {
  final art = Canvas2(w: 200, h: 126, ox: 88, oy: 118);

  /// How much bigger than the bones below she is drawn.
  static const size = 1.26;
  Offset mouth = Offset.zero, middle = Offset.zero;
  double time = 0;

  static final _hide = Ramp(0xFF96503A, shine: 0.34);
  static final _far = Ramp(0xFF5E3432, shine: 0.12);
  static final _plate = Ramp(0xFFC99C6C, shine: 0.4);
  static final _skin = Ramp(0xFFB4452E, shine: 0.3);
  static final _bone = Ramp(0xFFD9C3A0, shine: 0.4);
  static const _ash = 0xFFA79F9C;

  static Offset _dir(double deg, double len) {
    final a = deg * pi / 180;
    return Offset(sin(a), cos(a)) * len;
  }

  void _limb(Offset a, Offset b, double ra, double rb, Ramp ramp,
          {int? Function(double, double, int)? paint}) =>
      art.limb(a * size, b * size, ra * size, rb * size, ramp, paint: paint);
  void _dot(double x, double y, int color) =>
      art.set(x * size, y * size, color);

  void _fill(List<Offset> small, int? Function(double x, double y) color) {
    final shape = [for (final p in small) p * size];
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (final p in shape) {
      x0 = min(x0, p.dx);
      x1 = max(x1, p.dx);
      y0 = min(y0, p.dy);
      y1 = max(y1, p.dy);
    }
    for (var y = y0.floor(); y <= y1.ceil(); y++) {
      for (var x = x0.floor(); x <= x1.ceil(); x++) {
        var inside = false;
        for (var i = 0, j = shape.length - 1; i < shape.length; j = i++) {
          final a = shape[i], b = shape[j];
          if ((a.dy > y) != (b.dy > y) &&
              x < (b.dx - a.dx) * (y - a.dy) / (b.dy - a.dy) + a.dx) {
            inside = !inside;
          }
        }
        if (!inside) continue;
        final c = color(x / size, y / size);
        if (c != null) art.set(x, y, c);
      }
    }
  }

  void _wing(Offset root, DragonPose p, {required bool far}) {
    final w = p.wing.clamp(0.0, 1.0);
    double m(double a, double b) => a + (b - a) * w;
    final down = p.beat * 46;
    final elbow = root + _dir(m(238, 208) + down * 0.5, m(9, 15));
    final wrist = elbow + _dir(m(150, 168) + down * 0.7, m(9, 22));
    final tips = <Offset>[
      for (var i = 0; i < 4; i++)
        wrist +
            _dir(
                m(262 + i * 9, 196 + i * 27) + down, m(24 - i * 2, 31 - i * 1)),
    ];
    // Skin between the fingers, cut back in a curve from tip to tip.
    final edge = <Offset>[root, elbow, wrist];
    for (var i = 0; i < 4; i++) {
      edge.add(tips[i]);
      final next = i < 3 ? tips[i + 1] : root + const Offset(-13, 5);
      for (final t in const [0.3, 0.5, 0.7]) {
        final on = Offset.lerp(tips[i], next, t)!;
        edge.add(Offset.lerp(on, wrist, 0.24 * sin(t * pi))!);
      }
    }
    edge.add(root + const Offset(-13, 5));
    final skin = far ? Ramp(_skin[1], shine: 0.1) : _skin;
    final bone = far ? _far : _hide;
    art.part(() => _fill(edge, (x, y) {
          // Light comes through where the skin is thinnest.
          final d = (Offset(x, y) - wrist).distance / 32;
          final n = ((x * 7).toInt() ^ (y * 13).toInt()) % 11;
          return skin[d > 0.8
              ? 1
              : d > 0.42 || n == 0
                  ? 2
                  : 3];
        }));
    art.part(() {
      for (final t in tips) {
        _limb(wrist, t, 1.3, 0.6, bone);
      }
    }, edge: false);
    art.part(() {
      _limb(root, elbow, 2.8, 2.1, bone);
      _limb(elbow, wrist, 2.1, 1.6, bone);
      _limb(wrist, wrist + _dir(150, 4), 1.1, 0.5, _bone);
    });
  }

  void draw(DragonPose p, {bool shut = false}) {
    final c = art..clear();
    final up = 26.0 * (1 - p.fold * 0.66) - p.crouch * 6 + p.air;
    final body = Offset(p.x - 6, -up);
    final chest = body + Offset(12, -2.5 + p.crouch * 2);
    final rump = body + const Offset(-13, 1.5);
    middle = (chest + const Offset(-2, 1)) * size;

    void leg(Offset hip, double reach, {required bool far, bool fore = false}) {
      final ramp = far ? _far : _hide;
      final floor = -p.air * 0.92 - 1.8;
      final foot = Offset(hip.dx + reach, floor);
      final mid = Offset.lerp(hip, foot, 0.5)! +
          Offset(fore ? -3.5 : 5.5, p.fold * -3 - 1);
      c.part(() {
        _limb(hip, mid, fore ? 4.4 : 6.2, fore ? 3.0 : 3.4, ramp);
        _limb(mid, foot, fore ? 2.9 : 3.2, 2.1, ramp);
        _limb(foot, foot + const Offset(4.5, 0.4), 2.1, 1.6, ramp);
        for (var i = 0; i < 3; i++) {
          _dot(foot.dx + 5.5 + i * 0.9, foot.dy + 1 - (i == 1 ? 1 : 0),
              _bone[far ? 1 : 3]);
        }
      });
    }

    _wing(chest + const Offset(-3, -7), p, far: true);
    leg(chest + const Offset(3, 3), 6 + p.claw * 5, far: true, fore: true);
    leg(rump + const Offset(3, 2), 3, far: true);

    // The tail goes back and round, thinning to a barb.
    var from = rump + const Offset(-3, 0);
    var angle = 286.0 + p.tail - p.fold * 22;
    for (var i = 0; i < 6; i++) {
      final to = from + _dir(angle + sin(time * 1.7 + i * 0.8) * 5, 6.2);
      final a = from, r = 5.2 - i * 0.78;
      c.part(() => _limb(a, to, r, r - 0.78, _hide,
          paint: (t, s, shade) => s > 0.45 ? _plate[shade - 1] : null));
      from = to;
      angle -= 17 - p.fold * 8;
    }
    c.part(() {
      _limb(from, from + _dir(angle + 8, 5), 2.6, 0.4, _bone);
    });

    c.part(() {
      _limb(rump, chest, 8.6, 10.2, _hide, paint: (t, s, shade) {
        final x = (t * 26).floor(), y = (s * 6).floor();
        if (s > 0.5) return _plate[x % 3 == 0 ? shade - 1 : shade];
        // Scales in rows, and the ash that has settled on her back.
        if (s < -0.62 && (x * 5 + y * 3) % 7 < 3) return _ash;
        if ((x + (y.isOdd ? 1 : 0)) % 3 == 0 && y.isEven) {
          return _hide[shade - 1];
        }
        return null;
      });
    });

    leg(rump + const Offset(1, 2), -2, far: false);

    // The neck, bone by bone. Its last bone carries the head.
    final joints = <Offset>[chest + const Offset(4, -5)];
    var turn = p.neck;
    for (var i = 0; i < 6; i++) {
      joints.add(joints.last + _dir(turn + sin(time * 1.3 + i) * 1.2, 7.0));
      turn -= p.bend;
    }
    for (var i = 0; i < 6; i++) {
      final a = joints[i], b = joints[i + 1];
      final r = 7.6 - i * 0.72;
      final lit = (p.fire * 1.7 - (i - 1) * 0.12).clamp(0.0, 1.0);
      c.part(() => _limb(a, b, r, r - 0.72, _hide, paint: (t, s, shade) {
            if (s > 0.2) {
              final band = (t * 3).floor().isEven;
              final plate = _plate[band ? shade : shade - 1];
              return lit > 0.05
                  ? mixColor(plate, band ? 0xFFFFE08A : 0xFFFF7A1E, min(1, lit))
                  : plate;
            }
            if (s < -0.7 && (t * 7).floor().isEven) return _ash;
            return (t * 6).floor() % 3 == 0 && s.abs() < 0.5
                ? _hide[shade - 1]
                : null;
          }));
      // Spines, longest at the nape.
      final back = a + _dir(p.neck - p.bend * i + 90, r - 1);
      c.part(
          () => _limb(back, back + _dir(p.neck - p.bend * i + 128, 4.4), 1.3,
              0.4, _bone),
          edge: false);
    }

    _wing(chest + const Offset(-6, -5), p, far: false);
    leg(chest + const Offset(0, 4), 3 + p.claw * 14, far: false, fore: true);
    _head(joints.last, 90 - p.nod, p, shut);
    c.outline();
  }

  void _head(Offset at, double aim, DragonPose p, bool shut) {
    final c = art;
    final fwd = _dir(aim, 1), above = _dir(aim + 90, 1);
    final open = p.jaw * 30;
    final nose = at + _dir(aim + p.jaw * 9, 14);
    final hinge = at + fwd * 1 - above * 2.6;
    final chin = hinge + _dir(aim - 7 - open, 11.5);
    final lips = Offset.lerp(nose, chin, 0.5)!;
    mouth = lips * size;
    // Horns, swept back.
    for (final (dx, far) in const [(1.5, true), (-0.5, false)]) {
      final root = at + fwd * dx + above * 3;
      final mid = root + _dir(aim + 152, 6);
      c.part(() {
        _limb(root, mid, 1.9, 1.4, far ? Ramp(_bone[1]) : _bone);
        _limb(mid, mid + _dir(aim + 172, 6), 1.4, 0.4,
            far ? Ramp(_bone[1]) : _bone);
      });
    }
    if (p.jaw > 0.12) {
      c.part(() => _limb(hinge, Offset.lerp(hinge, lips, 0.8)!, 2.6, 1.8,
          p.fire > 0.3 ? Ramp(0xFFFFB347, shine: 0.7) : Ramp(0xFF7A2230)));
    }
    c.part(() => _limb(hinge, chin, 2.7, 1.4, _hide,
        paint: (t, s, shade) => s > 0 ? _plate[shade] : null));
    c.part(() {
      _limb(at, at + fwd * 3, 5.2, 4.4, _hide);
      _limb(at + fwd * 3, nose, 3.7, 2.4, _hide,
          paint: (t, s, shade) =>
              s < -0.4 && (t * 6).floor().isEven ? _ash : null);
    });
    if (p.jaw > 0.12) {
      for (var i = 0; i < 4; i++) {
        final a = Offset.lerp(at + fwd * 3, nose, 0.25 + i * 0.22)! -
            above * (2.8 - i * 0.25);
        _dot(a.dx, a.dy, 0xFFF4EEDC);
        if (i.isEven) _dot(a.dx, a.dy + 1, 0xFFF4EEDC);
        final b = Offset.lerp(hinge, chin, 0.42 + i * 0.17)! + above * 2;
        if (i < 3) _dot(b.dx, b.dy, 0xFFE8DCC0);
      }
    }
    _dot(nose.dx - 1, nose.dy - 1.4, 0xFF2A1A1C);
    final eye = at + fwd * 3.4 + above * 1.7;
    c.part(() {
      for (var i = -1; i < 3; i++) {
        _dot(eye.dx + i, eye.dy - 1, _hide[0]);
      }
      _dot(eye.dx, eye.dy, shut ? _hide[0] : 0xFFFFD25A);
      _dot(eye.dx + 1, eye.dy, shut ? _hide[0] : 0xFF17121F);
      _dot(eye.dx + 2, eye.dy, shut ? _hide[0] : 0xFFF0A02E);
    }, edge: false);
  }
}

double _in(double t) => t * t * t;
double _out(double t) => 1 - pow(1 - t, 3).toDouble();

/// How she moves: heavily, and then not.
class DragonMoves {
  static const ready = DragonPose();
  static Clip<DragonPose> _clip(List<Key<DragonPose>> k, double hit) =>
      Clip(k, DragonPose.lerp, hit: hit);

  static DragonPose breathe(double time, double tired) {
    final s = sin(time * (1.5 + tired * 1.6));
    return DragonPose(
      neck: 158 + s * 2 - tired * 10,
      bend: 17 + tired * 3,
      nod: 8 + s * 2 + tired * 10,
      jaw: tired * (0.2 + 0.16 * s),
      wing: 0.25 + s * 0.05 - tired * 0.1,
      crouch: tired * 0.4 + s * 0.05,
      tail: s * 5,
    );
  }

  /// Head drawn back over the shoulders, wings half up.
  static const _coil = DragonPose(
      x: -5,
      neck: 196,
      bend: 25,
      nod: 4,
      jaw: 0.35,
      wing: 0.55,
      crouch: 0.5,
      tail: -14);
  static const _lunge = DragonPose(
      x: 9,
      neck: 116,
      bend: 5,
      nod: 10,
      jaw: 1,
      wing: 0.7,
      beat: 0.5,
      crouch: 0.35,
      tail: 12);
  static const _shut = DragonPose(
      x: 10,
      neck: 112,
      bend: 5,
      nod: 16,
      jaw: 0,
      wing: 0.6,
      beat: 0.6,
      crouch: 0.4,
      tail: 14);

  static final bite = _clip(const [
    Key(0, ready),
    Key(0.32, _coil, _out),
    Key(0.42, _coil),
    Key(0.51, _lunge, _in),
    Key(0.57, _shut, _in),
    Key(0.72, _shut),
    Key(1, ready),
  ], 0.52);

  static const _raised = DragonPose(
      x: -2,
      neck: 170,
      bend: 18,
      nod: 14,
      jaw: 0.5,
      wing: 0.8,
      claw: 1.5,
      tail: -10);
  static final claw = _clip(const [
    Key(0, ready),
    Key(0.34, _raised, _out),
    Key(0.42, _raised),
    Key(
        0.52,
        DragonPose(
            x: 9,
            neck: 140,
            bend: 14,
            nod: 18,
            jaw: 0.7,
            wing: 0.5,
            beat: 0.7,
            claw: 1.1,
            crouch: 0.5,
            tail: 10),
        _in),
    Key(
        0.7,
        DragonPose(
            x: 8,
            neck: 142,
            bend: 14,
            nod: 18,
            jaw: 0.4,
            wing: 0.4,
            beat: 0.5,
            claw: 0.8,
            crouch: 0.5)),
    Key(1, ready),
  ], 0.51);

  /// The breath going in: neck up, wings out, a light coming up the throat.
  static const drawn = DragonPose(
      x: -6,
      neck: 188,
      bend: 21,
      nod: -8,
      jaw: 0.18,
      wing: 1,
      fire: 0.85,
      tail: -18);
  static const _pour = DragonPose(
      x: 3,
      neck: 136,
      bend: 10,
      nod: 16,
      jaw: 1,
      wing: 0.95,
      beat: 0.3,
      fire: 1,
      crouch: 0.3,
      tail: 10);
  static final breath = _clip(const [
    Key(0, ready),
    Key(0.30, drawn, _out),
    Key(0.44, drawn),
    Key(0.52, _pour, _in),
    Key(
        0.80,
        DragonPose(
            x: 4,
            neck: 130,
            bend: 9,
            nod: 20,
            jaw: 1,
            wing: 0.9,
            beat: 0.4,
            fire: 0.9,
            crouch: 0.35,
            tail: 12)),
    Key(1, ready),
  ], 0.52);

  static final roar = _clip(const [
    Key(0, ready),
    Key(0.22, _coil, _out),
    Key(
        0.42,
        DragonPose(neck: 178, bend: 16, nod: -22, jaw: 1, wing: 1, fire: 0.25),
        _out),
    Key(
        0.82,
        DragonPose(
            neck: 176,
            bend: 16,
            nod: -20,
            jaw: 0.95,
            wing: 1,
            beat: 0.15,
            fire: 0.2)),
    Key(1, ready),
  ], 0.42);

  static final hurt = _clip(const [
    Key(0,
        DragonPose(x: -3, neck: 188, bend: 30, nod: -14, jaw: 0.8, wing: 0.6)),
    Key(
        0.35,
        DragonPose(
            x: -5,
            neck: 192,
            bend: 28,
            nod: -6,
            jaw: 0.6,
            wing: 0.5,
            crouch: 0.4),
        _out),
    Key(1, ready),
  ], 0);

  /// Out of the way of something small.
  static final aside = _clip(const [
    Key(0, ready),
    Key(
        0.3,
        DragonPose(x: -4, neck: 192, bend: 28, nod: 10, wing: 0.1, crouch: 0.3),
        _out),
    Key(1, ready),
  ], 0);

  static final die = _clip(const [
    Key(0, ready),
    Key(
        0.2,
        DragonPose(x: -3, neck: 184, bend: 14, nod: -26, jaw: 1, wing: 0.95),
        _out),
    Key(
        0.55,
        DragonPose(
            neck: 120,
            bend: 9,
            nod: 26,
            jaw: 0.5,
            wing: 0.5,
            beat: 0.7,
            crouch: 0.6,
            fold: 0.7),
        _in),
    Key(
        0.8,
        DragonPose(
            x: 3,
            neck: 74,
            bend: -4,
            nod: 0,
            jaw: 0.2,
            wing: 0.3,
            beat: 0.9,
            crouch: 0.4,
            fold: 1),
        _in),
    Key(
        1,
        DragonPose(
            x: 3,
            neck: 72,
            bend: -4,
            jaw: 0.12,
            wing: 0.12,
            beat: 0.9,
            crouch: 0.4,
            fold: 1)),
  ], 0);

  static DragonPose dazed(double time) => DragonPose(
      neck: 142 + sin(time * 3) * 7,
      bend: 21 + sin(time * 3 + 1) * 3,
      nod: 24,
      jaw: 0.45,
      wing: 0.35,
      beat: 0.4,
      crouch: 0.6,
      tail: sin(time * 3) * 9);

  /// She comes in on the wing.
  static DragonPose fly(double time) {
    final s = sin(time * 9);
    return DragonPose(
        air: 9 - s * 3,
        neck: 128,
        bend: 8,
        nod: 6,
        jaw: 0.2,
        wing: 1,
        beat: 0.5 + 0.55 * s,
        fold: 0.25);
  }
}

class DragonBody extends Body<DragonPose> {
  final painter = DragonPainter();

  @override
  Canvas2 get art => painter.art;
  @override
  Offset get middle => painter.middle;
  @override
  Offset get mouth => painter.mouth;
  @override
  Offset get tip => painter.mouth;

  @override
  DragonPose mix(DragonPose a, DragonPose b, double t) =>
      DragonPose.lerp(a, b, t);

  @override
  Clip<DragonPose> clipFor(Motion m, int variant) => switch (m) {
        Motion.light => variant.isEven ? DragonMoves.bite : DragonMoves.claw,
        Motion.heavy => DragonMoves.breath,
        Motion.die || Motion.dieBack => DragonMoves.die,
        Motion.hurt || Motion.hurtHard => DragonMoves.hurt,
        Motion.parry || Motion.dodge => DragonMoves.aside,
        _ => DragonMoves.roar,
      };

  @override
  DragonPose standing() => switch (stance) {
        Stance.windup => DragonPose.lerp(DragonMoves.drawn,
            DragonMoves.breathe(time, 0), 0.1 + 0.08 * sin(time * 5)),
        Stance.dazed => DragonMoves.dazed(time),
        Stance.run || Stance.walk => DragonMoves.fly(time),
        // Wings folded in front of everything soft.
        Stance.brace || Stance.guard => DragonPose(
            neck: 190 + sin(time * 1.6) * 2,
            bend: 31,
            nod: 16,
            wing: 0.02,
            crouch: 0.9,
            tail: 14),
        Stance.press => DragonPose(
            x: 3,
            neck: 134 + sin(time * 2.2) * 3,
            bend: 12,
            nod: 12,
            jaw: 0.3,
            wing: 0.45,
            crouch: 0.35),
        Stance.feint => DragonPose(
            neck: 162 + sin(time * 2.6) * 16,
            bend: 18 - sin(time * 2.6) * 4,
            nod: 8,
            jaw: 0.15,
            wing: 0.35,
            tail: sin(time * 2.6) * 18),
        _ => DragonMoves.breathe(time, tired),
      };

  @override
  void draw(DragonPose pose, {required bool shut, required bool shout}) {
    painter
      ..time = time
      ..draw(pose, shut: shut);
  }

  @override
  (Offset, Offset) edge(DragonPose pose) => (Offset.zero, Offset.zero);
  @override
  List<(Offset, Offset)> trail() => const [];
}
