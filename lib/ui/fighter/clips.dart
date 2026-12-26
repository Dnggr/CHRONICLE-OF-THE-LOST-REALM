import 'dart:math';

import 'beast.dart';
import 'look.dart';
import 'rig.dart';

/// Motion. Each clip is a list of poses with the time each is reached and
/// how it is approached; a clip runs 0..1 and says when its blow lands.

typedef Ease = double Function(double);

double _linear(double t) => t;
double _out(double t) => 1 - pow(1 - t, 3).toDouble();
double _in(double t) => t * t * t;
double _smooth(double t) => t * t * (3 - 2 * t);
double _over(double t) {
  const c = 1.9;
  return 1 + (c + 1) * pow(t - 1, 3) + c * pow(t - 1, 2).toDouble();
}

class Key<P> {
  final double at;
  final P pose;
  final Ease ease;
  const Key(this.at, this.pose, [this.ease = _smooth]);
}

class Clip<P> {
  final List<Key<P>> keys;
  final P Function(P, P, double) mix;

  /// When the blow meets something, 0..1.
  final double hit;
  const Clip(this.keys, this.mix, {this.hit = 0.5});

  P at(double t) {
    if (t <= keys.first.at) return keys.first.pose;
    for (var i = 1; i < keys.length; i++) {
      final b = keys[i];
      if (t <= b.at) {
        final a = keys[i - 1];
        return mix(a.pose, b.pose, b.ease((t - a.at) / max(1e-6, b.at - a.at)));
      }
    }
    return keys.last.pose;
  }
}

/// How one kind of fighter moves, from what is in the hand.
class Moves {
  final Pose ready;
  final List<Clip<Pose>> attacks;
  final Clip<Pose> heavy;
  final Pose guard;
  const Moves(this.ready, this.attacks, this.heavy, this.guard);

  static Clip<Pose> _clip(List<Key<Pose>> keys, double hit) =>
      Clip(keys, Pose.lerp, hit: hit);

  static final Map<Hold, Moves> _made = {};
  static Moves of(Hold hold) => _made[hold] ??= _make(hold);

  static Moves _make(Hold hold) => switch (hold) {
        Hold.spear || Hold.halberd => _polearm(hold == Hold.halberd),
        Hold.bow => _bow(),
        Hold.staff || Hold.wand => _magic(),
        Hold.dagger => _knife(),
        Hold.fist => _fist(),
        Hold.axe || Hold.club || Hold.billhook => _heavyHand(),
        Hold.chain => _heavyHand(),
        Hold.sword || Hold.falchion => _sword(),
      };

  // Weight low and forward: the shape of a landed blow.
  static const _lunge = Pose(
      x: 4, lean: 24, nod: -6, nThigh: -44, nShin: -58, fThigh: 58, fShin: -4);

  static Pose _back(Pose p) =>
      p.copy(lean: -9, nThigh: -30, nShin: -8, fThigh: 34, fShin: 14, x: -3);

  static Moves _sword() {
    const ready = Pose();
    final windup = _back(ready)
        .copy(nArm: 196, nFore: 226, weapon: 262, fArm: 52, fFore: 96);
    final cut =
        _lunge.copy(nArm: 84, nFore: 82, weapon: 74, fArm: -30, fFore: -8);
    final through = _lunge.copy(
        nArm: 34, nFore: 40, weapon: 12, fArm: -44, fFore: -30, x: 5);
    final low = _back(ready).copy(
        nArm: -58, nFore: -42, weapon: -72, fArm: 60, fFore: 110, lean: 12);
    final rise = _lunge.copy(
        nArm: 104, nFore: 116, weapon: 118, fArm: -20, fFore: 10, lean: 14);
    final riseThrough = _lunge.copy(
        nArm: 150, nFore: 168, weapon: 196, fArm: -28, fFore: 0, lean: 4);
    final cock = _back(ready)
        .copy(nArm: -66, nFore: 66, weapon: 92, fArm: 70, fFore: 88, lean: -4);
    final stab = _lunge.copy(
        nArm: 86, nFore: 90, weapon: 90, fArm: -50, fFore: -40, lean: 30, x: 7);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.34, windup, _out),
          Key(0.40, windup),
          Key(0.52, cut, _in),
          Key(0.66, through, _out),
          Key(0.76, through),
          const Key(1, ready),
        ], 0.515),
        _clip([
          const Key(0, ready),
          Key(0.32, low, _out),
          Key(0.40, low),
          Key(0.52, rise, _in),
          Key(0.64, riseThrough, _out),
          Key(0.74, riseThrough),
          const Key(1, ready),
        ], 0.515),
        _clip([
          const Key(0, ready),
          Key(0.34, cock, _out),
          Key(0.42, cock),
          Key(0.51, stab, _in),
          Key(0.68, stab),
          const Key(1, ready),
        ], 0.515),
      ],
      _clip([
        const Key(0, ready),
        Key(0.42, windup.copy(lean: -16, nArm: 206, weapon: 278, air: 0), _out),
        Key(0.54, windup.copy(lean: -18, nArm: 208, weapon: 284)),
        Key(0.60, cut.copy(air: 5, x: 5), _in),
        Key(0.66, through.copy(x: 8, lean: 34, weapon: 4), _out),
        Key(0.82, through.copy(x: 8, lean: 34, weapon: 4)),
        const Key(1, ready),
      ], 0.6),
      const Pose(
          lean: 2,
          nArm: 34,
          nFore: 118,
          weapon: 172,
          fArm: 52,
          fFore: 128,
          nThigh: -24,
          nShin: -34,
          fThigh: 36,
          fShin: 0),
    );
  }

  static Moves _heavyHand() {
    const ready = Pose(nArm: -6, nFore: 62, weapon: 126, lean: 8);
    final up = _back(ready).copy(
        nArm: 200, nFore: 222, weapon: 248, fArm: 150, fFore: 190, lean: -14);
    final down = _lunge.copy(
        nArm: 70, nFore: 66, weapon: 56, fArm: 62, fFore: 62, lean: 32, x: 5);
    final buried = down.copy(nArm: 44, nFore: 40, weapon: 24, lean: 38);
    final wide = _back(ready).copy(
        nArm: -84, nFore: -70, weapon: -98, fArm: 74, fFore: 100, lean: 2);
    final across =
        _lunge.copy(nArm: 92, nFore: 98, weapon: 92, fArm: -34, fFore: -20);
    final spun = _lunge.copy(
        nArm: 140, nFore: 176, weapon: 214, fArm: -30, fFore: 10, lean: 12);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.38, up, _out),
          Key(0.44, up),
          Key(0.54, down, _in),
          Key(0.62, buried, _out),
          Key(0.78, buried),
          const Key(1, ready),
        ], 0.535),
        _clip([
          const Key(0, ready),
          Key(0.36, wide, _out),
          Key(0.44, wide),
          Key(0.54, across, _in),
          Key(0.66, spun, _out),
          Key(0.76, spun),
          const Key(1, ready),
        ], 0.535),
      ],
      _clip([
        const Key(0, ready),
        Key(0.44, up.copy(lean: -20, nArm: 208, weapon: 272), _out),
        Key(0.56, up.copy(lean: -21, nArm: 210, weapon: 276)),
        Key(0.62, down.copy(air: 6), _in),
        Key(0.67, buried.copy(x: 7, lean: 42), _out),
        Key(0.85, buried.copy(x: 7, lean: 42)),
        const Key(1, ready),
      ], 0.64),
      const Pose(
          lean: 0,
          nArm: 44,
          nFore: 124,
          weapon: 200,
          fArm: 60,
          fFore: 140,
          nThigh: -24,
          nShin: -34,
          fThigh: 36,
          fShin: 0),
    );
  }

  static Moves _polearm(bool blade) {
    const ready =
        Pose(nArm: -28, nFore: 58, fArm: 34, fFore: 80, weapon: 98, lean: 8);
    final cock = _back(ready)
        .copy(nArm: -80, nFore: 28, fArm: 12, fFore: 84, weapon: 91, lean: -6);
    final stab = _lunge.copy(
        nArm: 58, nFore: 86, fArm: 74, fFore: 88, weapon: 89, lean: 28, x: 7);
    final lowStab = stab.copy(
        weapon: 74, nArm: 50, nFore: 70, fArm: 64, fFore: 70, lean: 34);
    final up = _back(ready).copy(
        nArm: 168, nFore: 186, fArm: 142, fFore: 172, weapon: 226, lean: -14);
    final chop = _lunge.copy(
        nArm: 62, nFore: 72, fArm: 76, fFore: 80, weapon: 58, lean: 34, x: 5);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.36, cock, _out),
          Key(0.44, cock),
          Key(0.52, stab, _in),
          Key(0.66, stab),
          const Key(1, ready),
        ], 0.51),
        _clip([
          const Key(0, ready),
          Key(0.30, cock.copy(weapon: 100), _out),
          Key(0.40, cock.copy(weapon: 100)),
          Key(0.51, lowStab, _in),
          Key(0.66, lowStab),
          const Key(1, ready),
        ], 0.5),
      ],
      _clip([
        const Key(0, ready),
        Key(0.44, up, _out),
        Key(0.56, up.copy(weapon: 232)),
        Key(0.63, blade ? chop : stab.copy(x: 10, lean: 34), _in),
        Key(0.84, blade ? chop.copy(weapon: 44) : stab.copy(x: 10, lean: 34)),
        const Key(1, ready),
      ], 0.62),
      const Pose(
          lean: 0,
          nArm: 40,
          nFore: 96,
          fArm: 70,
          fFore: 150,
          weapon: 160,
          nThigh: -24,
          nShin: -34,
          fThigh: 36,
          fShin: 0),
    );
  }

  static Moves _knife() {
    const ready = Pose(
        lean: 14,
        nArm: -14,
        nFore: 74,
        weapon: 96,
        fArm: 40,
        fFore: 98,
        nThigh: -26,
        nShin: -44,
        fThigh: 44,
        fShin: 0);
    final cock = _back(ready).copy(nArm: -60, nFore: 40, weapon: 100, lean: 4);
    final stab = _lunge.copy(
        nArm: 88, nFore: 92, weapon: 90, fArm: -30, fFore: 40, lean: 34, x: 9);
    final high = _back(ready).copy(nArm: 160, nFore: 214, weapon: 300, lean: 0);
    final rip = _lunge.copy(
        nArm: 60, nFore: 64, weapon: 40, fArm: -20, fFore: 50, x: 8);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.30, cock, _out),
          Key(0.42, stab, _in),
          Key(0.50, stab),
          Key(0.60, cock.copy(x: 4), _out),
          Key(0.70, stab.copy(lean: 30), _in),
          Key(0.78, stab.copy(lean: 30)),
          const Key(1, ready),
        ], 0.41),
        _clip([
          const Key(0, ready),
          Key(0.34, high, _out),
          Key(0.48, rip, _in),
          Key(0.68, rip.copy(weapon: 10, nArm: 30, nFore: 24), _out),
          const Key(1, ready),
        ], 0.46),
      ],
      _clip([
        const Key(0, ready),
        Key(0.46, high.copy(lean: -10), _out),
        Key(0.56, high.copy(lean: -12)),
        Key(0.62, rip.copy(air: 7, x: 10), _in),
        Key(0.70, rip.copy(x: 11, weapon: 14, lean: 40), _out),
        Key(0.84, rip.copy(x: 11, weapon: 14, lean: 40)),
        const Key(1, ready),
      ], 0.62),
      const Pose(
          lean: -2,
          nArm: 40,
          nFore: 132,
          weapon: 150,
          fArm: 60,
          fFore: 140,
          nThigh: -26,
          nShin: -40,
          fThigh: 38,
          fShin: 0),
    );
  }

  static Moves _fist() {
    const ready = Pose(
        lean: 10,
        nArm: 6,
        nFore: 128,
        weapon: 90,
        fArm: 44,
        fFore: 132,
        nThigh: -22,
        nShin: -38,
        fThigh: 38,
        fShin: 0);
    final cock =
        _back(ready).copy(nArm: -58, nFore: 80, fArm: 60, fFore: 120, lean: -2);
    final jab =
        _lunge.copy(nArm: 90, nFore: 91, fArm: 10, fFore: 120, lean: 28, x: 9);
    final hook =
        _lunge.copy(nArm: 70, nFore: 150, fArm: 0, fFore: 110, lean: 16, x: 9);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.34, cock, _out),
          Key(0.48, jab, _in),
          Key(0.62, jab),
          const Key(1, ready),
        ], 0.47),
        _clip([
          const Key(0, ready),
          Key(0.36, cock.copy(nFore: 20, lean: 16), _out),
          Key(0.50, hook, _in),
          Key(0.66, hook.copy(nArm: 110, nFore: 176), _out),
          const Key(1, ready),
        ], 0.48),
      ],
      _clip([
        const Key(0, ready),
        Key(
            0.46,
            cock.copy(nArm: 190, nFore: 220, fArm: 180, fFore: 200, lean: -14),
            _out),
        Key(0.62, jab.copy(nArm: 60, nFore: 62, fArm: 64, fFore: 66, air: 4),
            _in),
        Key(0.82, jab.copy(nArm: 48, nFore: 50, fArm: 52, fFore: 54, lean: 38)),
        const Key(1, ready),
      ], 0.61),
      const Pose(
          lean: -2,
          nArm: 48,
          nFore: 160,
          weapon: 90,
          fArm: 58,
          fFore: 158,
          nThigh: -24,
          nShin: -36,
          fThigh: 36,
          fShin: 0),
    );
  }

  static Moves _bow() {
    const ready = Pose(
        lean: 2,
        fArm: 52,
        fFore: 76,
        nArm: 8,
        nFore: 72,
        weapon: 90,
        nThigh: -22,
        nShin: -28,
        fThigh: 26,
        fShin: 4);
    final nock =
        ready.copy(fArm: 88, fFore: 90, nArm: 78, nFore: 96, charge: 0.05);
    final drawn = nock.copy(nArm: -76, nFore: 102, charge: 1, lean: -5);
    final loosed = drawn.copy(nArm: -92, nFore: -60, charge: 0, lean: -7);
    final kneel = drawn.copy(
        nThigh: -10,
        nShin: -84,
        fThigh: 78,
        fShin: 4,
        lean: -8,
        fArm: 94,
        fFore: 96);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.16, nock, _out),
          Key(0.40, drawn, _out),
          Key(0.50, drawn),
          Key(0.52, loosed, _linear),
          Key(0.72, loosed),
          const Key(1, ready),
        ], 0.52),
      ],
      _clip([
        const Key(0, ready),
        Key(0.18, nock, _out),
        Key(0.44, kneel, _out),
        Key(0.60, kneel),
        Key(0.62, kneel.copy(nArm: -92, nFore: -60, charge: 0), _linear),
        Key(0.84, kneel.copy(nArm: -92, nFore: -60, charge: 0)),
        const Key(1, ready),
      ], 0.62),
      ready.copy(
          fArm: 70,
          fFore: 130,
          nArm: 40,
          nFore: 120,
          lean: -4,
          nThigh: -28,
          nShin: -38,
          fThigh: 40,
          fShin: 0),
    );
  }

  static Moves _magic() {
    const ready = Pose(nArm: 10, nFore: 78, weapon: 168, fArm: 20, fFore: 70);
    final gather = _back(ready).copy(
        nArm: 150, nFore: 176, weapon: 196, fArm: 120, fFore: 150, charge: 1);
    final cast = _lunge.copy(
        nArm: 84,
        nFore: 90,
        weapon: 98,
        fArm: 70,
        fFore: 96,
        lean: 18,
        charge: 0.6);
    final flick =
        _back(ready).copy(nArm: 60, nFore: 150, weapon: 210, charge: 0.8);
    return Moves(
      ready,
      [
        _clip([
          const Key(0, ready),
          Key(0.36, gather, _out),
          Key(0.44, gather),
          Key(0.52, cast, _in),
          Key(0.70, cast.copy(charge: 0)),
          const Key(1, ready),
        ], 0.51),
        _clip([
          const Key(0, ready),
          Key(0.34, flick, _out),
          Key(0.43, flick),
          Key(0.51, cast.copy(lean: 12), _in),
          Key(0.68, cast.copy(lean: 12, charge: 0)),
          const Key(1, ready),
        ], 0.5),
      ],
      _clip([
        const Key(0, ready),
        Key(0.42, gather.copy(air: 5, lean: -10), _out),
        Key(0.56, gather.copy(air: 7, lean: -10)),
        Key(0.62, cast, _in),
        Key(0.82, cast.copy(charge: 0)),
        const Key(1, ready),
      ], 0.61),
      const Pose(
          lean: 0,
          nArm: 58,
          nFore: 110,
          weapon: 178,
          fArm: 64,
          fFore: 124,
          nThigh: -24,
          nShin: -34,
          fThigh: 36,
          fShin: 0),
    );
  }

  // ---- what anyone does, whatever they hold

  static Pose breathe(Pose p, double time, [double tired = 0]) {
    final s = sin(time * (2.0 + tired * 2.4));
    final deep = 1 + tired * 1.8;
    return p.copy(
      lean: p.lean + s * 1.3 * deep + tired * 9,
      nod: p.nod - s * 1.6 - tired * 8,
      nArm: p.nArm + s * 2.2 * deep,
      nFore: p.nFore - s * 2.6 * deep - tired * 14,
      fArm: p.fArm - s * 1.8 * deep,
      weapon: p.weapon - s * 3 - tired * 22,
      fThigh: p.fThigh + s * 0.8,
      nShin: p.nShin - s * 1.0 - tired * 4,
    );
  }

  Clip<Pose> hurt({bool hard = false}) {
    final k = hard ? 1.7 : 1.0;
    final reel = ready.copy(
      x: -4 * k,
      lean: -14 * k,
      nod: -16,
      nArm: 44 + 40 * (k - 1),
      nFore: 96,
      fArm: 74,
      fFore: 108,
      weapon: ready.weapon + 34 * k,
      nThigh: -34 * (k > 1 ? 1.25 : 1),
      nShin: -30,
      fThigh: 26,
      fShin: 22,
    );
    final bent =
        ready.copy(x: -5 * k, lean: 16 * k, nod: 18, fThigh: 40, nShin: -44);
    return _clip([
      Key(0, ready),
      Key(0.14, reel, _out),
      Key(0.34, reel),
      Key(0.62, bent),
      Key(1, ready),
    ], 0);
  }

  /// Off balance: the feet go looking for the floor.
  Pose dazed(double time) => ready.copy(
        lean: 12 + sin(time * 5) * 9,
        nod: 16 + sin(time * 5 + 1) * 10,
        nArm: -10 + sin(time * 4) * 10,
        nFore: 20,
        fArm: 10 + cos(time * 4) * 14,
        fFore: 30,
        weapon: 40,
        nThigh: -26,
        nShin: -44,
        fThigh: 40,
        fShin: -6,
      );

  Clip<Pose> parry() => _clip([
        Key(0, guard),
        Key(
            0.12,
            guard.copy(
                x: -3,
                lean: -8,
                nArm: guard.nArm + 14,
                weapon: guard.weapon + 10),
            _out),
        Key(
            0.34,
            guard.copy(
                x: 3,
                lean: 14,
                nArm: 92,
                nFore: 130,
                weapon: 200,
                fArm: 80,
                fFore: 120),
            _out),
        Key(0.6, guard.copy(x: 2, lean: 10, nArm: 80, nFore: 120, weapon: 190)),
        Key(1, ready),
      ], 0.1);

  Clip<Pose> dodge() => _clip([
        Key(0, ready),
        Key(
            0.22,
            ready.copy(
                x: -9,
                air: 5,
                lean: -16,
                fThigh: 50,
                fShin: 30,
                nThigh: -6,
                nShin: -50),
            _out),
        Key(
            0.45,
            ready.copy(
                x: -12,
                lean: 18,
                nThigh: -34,
                nShin: -56,
                fThigh: 54,
                fShin: -6),
            _in),
        Key(0.6, ready.copy(x: -11, lean: 14)),
        Key(1, ready),
      ], 0.2);

  /// To the knees, then down. [back] is thrown on the back instead.
  Clip<Pose> die({bool back = false}) => back
      ? _clip([
          Key(0, ready),
          Key(
              0.18,
              ready.copy(
                  x: -2,
                  air: 6,
                  lean: -26,
                  nod: -20,
                  nArm: 100,
                  nFore: 130,
                  fArm: 110,
                  fFore: 140,
                  roll: -24,
                  weapon: 190),
              _out),
          Key(
              0.42,
              ready.copy(
                  x: -3,
                  roll: -84,
                  lean: 0,
                  nArm: 150,
                  nFore: 168,
                  fArm: 140,
                  fFore: 160,
                  nThigh: 24,
                  nShin: 4,
                  fThigh: 40,
                  fShin: 8,
                  weapon: 176),
              _in),
          Key(
              0.5,
              ready.copy(
                  x: -3,
                  air: 2,
                  roll: -86,
                  lean: 0,
                  nArm: 140,
                  nFore: 160,
                  fArm: 130,
                  fFore: 150,
                  nThigh: 18,
                  nShin: 0,
                  fThigh: 30,
                  fShin: 4,
                  weapon: 172),
              _out),
          Key(
              0.6,
              ready.copy(
                  x: -3,
                  roll: -90,
                  lean: 0,
                  nod: 0,
                  nArm: 128,
                  nFore: 150,
                  fArm: 40,
                  fFore: 20,
                  nThigh: 6,
                  nShin: 2,
                  fThigh: 26,
                  fShin: -20,
                  weapon: 168),
              _in),
        ], 0)
      : _clip([
          Key(0, ready),
          Key(0.16, ready.copy(lean: -12, nod: -18, nArm: 50, nFore: 70, x: -3),
              _out),
          Key(
              0.40,
              ready.copy(
                  lean: 20,
                  nod: 26,
                  nThigh: 6,
                  nShin: -84,
                  fThigh: 40,
                  fShin: -48,
                  nArm: 10,
                  nFore: 14,
                  fArm: 30,
                  fFore: 60,
                  weapon: 70,
                  x: -3),
              _in),
          Key(
              0.62,
              ready.copy(
                  lean: 26,
                  nod: 34,
                  nThigh: 4,
                  nShin: -88,
                  fThigh: 30,
                  fShin: -60,
                  nArm: 6,
                  nFore: 8,
                  fArm: 14,
                  fFore: 20,
                  weapon: 82,
                  x: -3)),
          Key(
              0.86,
              ready.copy(
                  roll: 88,
                  lean: 0,
                  nod: 0,
                  nThigh: -8,
                  nShin: -20,
                  fThigh: 6,
                  fShin: -10,
                  nArm: 150,
                  nFore: 170,
                  fArm: 40,
                  fFore: 60,
                  weapon: 178,
                  x: 4),
              _in),
          Key(
              1,
              ready.copy(
                  roll: 90,
                  lean: 0,
                  nod: 0,
                  nThigh: -4,
                  nShin: -14,
                  fThigh: 4,
                  fShin: -8,
                  nArm: 148,
                  nFore: 168,
                  fArm: 36,
                  fFore: 56,
                  weapon: 178,
                  x: 4)),
        ], 0);

  Clip<Pose> cheer() => _clip([
        Key(0, ready),
        Key(0.3, ready.copy(lean: 10, nArm: -20, nFore: 20, weapon: 40), _out),
        Key(
            0.6,
            ready.copy(
                lean: -6,
                nod: -10,
                nArm: 168,
                nFore: 176,
                weapon: 182,
                fArm: 20,
                fFore: 60,
                nThigh: -12,
                nShin: -12,
                fThigh: 14,
                fShin: 6),
            _over),
        Key(
            1,
            ready.copy(
                lean: -5,
                nod: -8,
                nArm: 166,
                nFore: 174,
                weapon: 181,
                fArm: 18,
                fFore: 58,
                nThigh: -12,
                nShin: -12,
                fThigh: 14,
                fShin: 6)),
      ], 0);

  /// Head back, chest out: a shout that is meant to be felt.
  Clip<Pose> roar() => _clip([
        Key(0, ready),
        Key(
            0.28,
            ready.copy(
                lean: 30,
                nod: 24,
                nArm: -40,
                nFore: 10,
                fArm: -20,
                fFore: 30,
                weapon: 30),
            _out),
        Key(
            0.44,
            ready.copy(
                lean: -18,
                nod: -26,
                nArm: -60,
                nFore: -20,
                fArm: 70,
                fFore: 40,
                weapon: 0,
                nThigh: -30,
                fThigh: 36),
            _over),
        Key(
            0.8,
            ready.copy(
                lean: -17,
                nod: -24,
                nArm: -62,
                nFore: -24,
                fArm: 72,
                fFore: 44,
                weapon: 2,
                nThigh: -30,
                fThigh: 36)),
        Key(1, ready),
      ], 0.44);

  /// An arm thrown out: an order, or a handful of dirt.
  Clip<Pose> command() => _clip([
        Key(0, ready),
        Key(0.26, ready.copy(lean: -8, fArm: -40, fFore: 30, x: -2), _out),
        Key(
            0.4,
            ready.copy(
                lean: 14,
                nod: -6,
                fArm: 92,
                fFore: 92,
                nArm: -30,
                nFore: -10,
                weapon: 30,
                x: 3),
            _over),
        Key(
            0.8,
            ready.copy(
                lean: 12,
                nod: -6,
                fArm: 90,
                fFore: 91,
                nArm: -30,
                nFore: -10,
                weapon: 30,
                x: 3)),
        Key(1, ready),
      ], 0.38);

  // ---- the small arts: one gesture each, so no two origins move alike

  Clip<Pose> _gesture(Pose gather, Pose strike, {Pose? hold}) => _clip([
        Key(0, ready),
        Key(0.3, gather, _out),
        Key(0.5, strike, _over),
        Key(0.82, hold ?? strike),
        Key(1, ready),
      ], 0.5);

  /// One long low step, ready to be somewhere else.
  Clip<Pose> stride() => _gesture(
      ready.copy(x: -4, lean: -6, nThigh: 6, nShin: -50, fThigh: 10),
      ready.copy(
          x: 6,
          lean: 30,
          nod: -12,
          nThigh: 62,
          nShin: 10,
          fThigh: -46,
          fShin: -60,
          fArm: -40,
          fFore: -10));

  /// Bent over, a hand on the knee, then up behind the guard.
  Clip<Pose> digIn() => _gesture(
      ready.copy(
          lean: 38,
          nod: 24,
          fArm: 18,
          fFore: 24,
          nThigh: 34,
          nShin: -30,
          fThigh: 40,
          fShin: -34,
          weapon: 60),
      ready.copy(
          lean: -4, nod: -10, nArm: 40, nFore: 110, fArm: 50, fFore: 120));

  /// Heels together, chin up, the blade raised in salute.
  Clip<Pose> salute() => _gesture(
      ready.copy(
          lean: 0,
          nod: 6,
          nArm: 10,
          nFore: 120,
          nThigh: 0,
          nShin: 0,
          fThigh: 2,
          fShin: 0,
          weapon: 176),
      ready.copy(
          lean: -8,
          nod: -20,
          nArm: 70,
          nFore: 170,
          weapon: 184,
          fArm: -24,
          fFore: -10,
          nThigh: 2,
          nShin: 0,
          fThigh: 0,
          fShin: 0));

  /// Down among the ferns, the blade held back.
  Clip<Pose> crouch() => _gesture(
      ready.copy(
          lean: 34, nod: -16, nThigh: 60, nShin: -60, fThigh: 58, fShin: -70),
      ready.copy(
          lean: 52,
          nod: -38,
          nArm: -50,
          nFore: -30,
          weapon: -60,
          fArm: 60,
          fFore: 80,
          nThigh: 82,
          nShin: -58,
          fThigh: -14,
          fShin: -86));

  /// A knee brought up, and a boot put down like a cornerstone.
  Clip<Pose> stamp() => _gesture(
      ready.copy(
          lean: -10,
          nThigh: 88,
          nShin: 0,
          fThigh: 4,
          fShin: 0,
          nArm: 30,
          fArm: 60,
          fFore: 110),
      ready.copy(
          lean: 16,
          nod: 8,
          nThigh: 48,
          nShin: -18,
          fThigh: -34,
          fShin: -30,
          nArm: 34,
          nFore: 70,
          fArm: 20,
          fFore: 70));

  /// Arms wide and up on the toes, going to nothing.
  Clip<Pose> unfurl() => _gesture(
      ready.copy(lean: 26, nod: 26, nArm: 24, nFore: 130, fArm: 30, fFore: 140),
      ready.copy(
          lean: -16,
          nod: -24,
          air: 5,
          nArm: -70,
          nFore: -50,
          fArm: 104,
          fFore: 120,
          nThigh: -12,
          nShin: -34,
          fThigh: 6,
          fShin: -30));

  /// A boot to the back of the knee.
  Clip<Pose> kick() => _gesture(
      ready.copy(lean: -4, x: -2, fThigh: 60, fShin: -50, nThigh: 0, nShin: 0),
      ready.copy(
          x: 5,
          lean: -26,
          nod: 10,
          fThigh: 74,
          fShin: 62,
          nThigh: -8,
          nShin: -16,
          fArm: -20,
          fFore: 30,
          nArm: -30,
          nFore: 30));

  /// Fist on the chest: hit it, then.
  Clip<Pose> dare() => _gesture(
      ready.copy(
          lean: -6,
          fArm: 70,
          fFore: 40,
          nThigh: 34,
          nShin: 0,
          fThigh: -34,
          fShin: -8),
      ready.copy(
          lean: 12,
          nod: -14,
          fArm: 26,
          fFore: 140,
          nArm: -40,
          nFore: 10,
          weapon: 40,
          nThigh: 36,
          nShin: 0,
          fThigh: -36,
          fShin: -8));

  /// Cupped low, then flung from an open hand.
  Clip<Pose> fling() => _gesture(
      ready.copy(lean: 18, nod: 14, fArm: -50, fFore: 10, x: -3),
      ready.copy(
          x: 5,
          lean: 20,
          nod: -8,
          fArm: 124,
          fFore: 108,
          nArm: -40,
          nFore: -20,
          nThigh: 40,
          nShin: 0,
          fThigh: -40,
          fShin: -30));

  /// Walking, [phase] in strides: upright, in no hurry.
  Pose walk(double phase) {
    final s = sin(phase * 2 * pi), c = cos(phase * 2 * pi);
    return ready.copy(
      lean: 7,
      nod: -2,
      air: c.abs() * 0.8,
      nThigh: s * 27,
      nShin: s * 25 - 6 - 26 * max(0, c),
      fThigh: -s * 27,
      fShin: -s * 25 - 6 - 26 * max(0, -c),
      nArm: -s * 20,
      nFore: -s * 16 + 20,
      fArm: s * 24,
      fFore: s * 22 + 20,
      weapon: 24 - s * 6,
    );
  }

  /// Running, [phase] in strides.
  Pose run(double phase, {double lean = 22}) {
    final s = sin(phase * 2 * pi), c = cos(phase * 2 * pi);
    return ready.copy(
      lean: lean,
      air: max(0, c.abs() * 3 - 1),
      nThigh: s * 48,
      nShin: s * 48 - 34 - 34 * max(0, c),
      fThigh: -s * 48,
      fShin: -s * 48 - 34 - 34 * max(0, -c),
      nArm: -s * 34,
      nFore: -s * 24 + 62,
      fArm: s * 40,
      fFore: s * 30 + 74,
      weapon: ready.weapon,
    );
  }
}

/// How a beast moves.
class BeastMoves {
  static const ready = BeastPose();
  static Clip<BeastPose> _clip(List<Key<BeastPose>> k, double hit) =>
      Clip(k, BeastPose.lerp, hit: hit);

  static BeastPose breathe(double time, [double tired = 0]) {
    final s = sin(time * (2.4 + tired * 3));
    return BeastPose(
        pitch: s * 0.8,
        neck: 28 + s * 3 - tired * 18,
        jaw: tired * (0.35 + 0.15 * s),
        fn: 6 - s,
        hn: 22 + s,
        tail: -62 + tired * 30);
  }

  /// Low, circling, waiting.
  static BeastPose stalk(double time) => BeastPose(
      pitch: -5,
      neck: 4,
      fn: 30 + sin(time * 2) * 5,
      fnLow: -34,
      ff: 44,
      ffLow: -22,
      hn: 40,
      hnLow: -52,
      hf: 26,
      hfLow: -60,
      tail: -84);

  static const _coil = BeastPose(
      x: -7,
      pitch: 7,
      neck: 6,
      jaw: 0.25,
      fn: 34,
      fnLow: 10,
      ff: 46,
      ffLow: 20,
      hn: 58,
      hnLow: -62,
      hf: 46,
      hfLow: -70,
      tail: -88);
  static const _leap = BeastPose(
      x: 9,
      air: 13,
      pitch: 12,
      neck: 30,
      jaw: 1,
      fn: 74,
      fnLow: 84,
      ff: 88,
      ffLow: 96,
      hn: -52,
      hnLow: -66,
      hf: -62,
      hfLow: -78,
      tail: -98);
  static const _snap = BeastPose(
      x: 11,
      pitch: -6,
      neck: 6,
      jaw: 0,
      fn: 26,
      fnLow: 12,
      ff: 40,
      ffLow: 20,
      hn: -10,
      hnLow: -40,
      hf: -24,
      hfLow: -54,
      tail: -80);

  static final bite = _clip(const [
    Key(0, ready),
    Key(0.34, _coil, _out),
    Key(0.42, _coil),
    Key(0.50, _leap, _in),
    Key(0.56, _snap, _in),
    Key(0.70, _snap),
    Key(1, ready),
  ], 0.51);

  static final claw = _clip(const [
    Key(0, ready),
    Key(
        0.30,
        BeastPose(
            x: -3,
            pitch: 26,
            neck: 44,
            jaw: 0.6,
            fn: 96,
            fnLow: 130,
            ff: 70,
            ffLow: 100,
            hn: 30,
            hnLow: -40,
            hf: 16,
            hfLow: -46),
        _out),
    Key(
        0.42,
        BeastPose(
            x: -2,
            pitch: 30,
            neck: 44,
            jaw: 0.8,
            fn: 110,
            fnLow: 140,
            ff: 70,
            ffLow: 100,
            hn: 30,
            hnLow: -40,
            hf: 16,
            hfLow: -46)),
    Key(
        0.52,
        BeastPose(
            x: 9,
            pitch: -4,
            neck: 14,
            jaw: 0.5,
            fn: 44,
            fnLow: 20,
            ff: 56,
            ffLow: 30,
            hn: -8,
            hnLow: -40),
        _in),
    Key(
        0.70,
        BeastPose(
            x: 9,
            pitch: -4,
            neck: 14,
            jaw: 0.3,
            fn: 30,
            fnLow: 6,
            ff: 46,
            ffLow: 20,
            hn: -8,
            hnLow: -40)),
    Key(1, ready),
  ], 0.5);

  /// For the throat: longer coil, higher leap.
  static final pounce = _clip(const [
    Key(0, ready),
    Key(0.40, _coil, _out),
    Key(
        0.55,
        BeastPose(
            x: -9,
            pitch: 9,
            neck: 2,
            jaw: 0.5,
            fn: 38,
            fnLow: 12,
            ff: 50,
            ffLow: 24,
            hn: 62,
            hnLow: -66,
            hf: 52,
            hfLow: -74,
            tail: -92)),
    Key(
        0.62,
        BeastPose(
            x: 13,
            air: 22,
            pitch: 16,
            neck: 34,
            jaw: 1,
            fn: 80,
            fnLow: 92,
            ff: 94,
            ffLow: 104,
            hn: -56,
            hnLow: -70,
            hf: -66,
            hfLow: -82,
            tail: -100),
        _in),
    Key(0.70, _snap, _in),
    Key(0.84, _snap),
    Key(1, ready),
  ], 0.63);

  static final hurt = _clip(const [
    Key(0, ready),
    Key(
        0.16,
        BeastPose(
            x: -6,
            air: 3,
            pitch: 14,
            neck: 60,
            jaw: 0.8,
            fn: 30,
            fnLow: 20,
            hn: 46,
            hnLow: -30,
            tail: -20),
        _out),
    Key(
        0.4,
        BeastPose(
            x: -8,
            pitch: -4,
            neck: 0,
            jaw: 0.4,
            fn: 20,
            fnLow: -20,
            hn: 36,
            hnLow: -44,
            tail: -10)),
    Key(1, ready),
  ], 0);

  static final die = _clip(const [
    Key(0, ready),
    Key(
        0.16,
        BeastPose(
            x: -6,
            air: 6,
            pitch: 20,
            neck: 60,
            jaw: 1,
            fn: 40,
            fnLow: 50,
            hn: 40,
            hnLow: 0,
            tail: -20),
        _out),
    Key(
        0.42,
        BeastPose(
            x: -11,
            pitch: 0,
            neck: -4,
            jaw: 0.6,
            side: 1,
            fn: 60,
            fnLow: 70,
            ff: 74,
            ffLow: 84,
            hn: -40,
            hnLow: -58,
            hf: -54,
            hfLow: -70,
            tail: -70),
        _in),
    Key(
        0.52,
        BeastPose(
            x: -11,
            air: 1.5,
            pitch: 0,
            neck: -6,
            jaw: 0.5,
            side: 1,
            fn: 64,
            fnLow: 74,
            ff: 76,
            ffLow: 84,
            hn: -44,
            hnLow: -60,
            hf: -56,
            hfLow: -72,
            tail: -74),
        _out),
    Key(
        0.62,
        BeastPose(
            x: -11,
            pitch: 0,
            neck: -12,
            jaw: 0.35,
            side: 1,
            fn: 66,
            fnLow: 76,
            ff: 78,
            ffLow: 86,
            hn: -46,
            hnLow: -62,
            hf: -58,
            hfLow: -74,
            tail: -78),
        _in),
  ], 0);

  static final howl = _clip(const [
    Key(0, ready),
    Key(
        0.25,
        BeastPose(pitch: -6, neck: -6, jaw: 0.2, fn: 24, hn: 36, hnLow: -46),
        _out),
    Key(
        0.42,
        BeastPose(
            pitch: 8, neck: 74, jaw: 1, fn: 2, hn: 30, hnLow: -40, tail: -96),
        _over),
    Key(
        0.82,
        BeastPose(
            pitch: 8,
            neck: 76,
            jaw: 0.9,
            fn: 2,
            hn: 30,
            hnLow: -40,
            tail: -98)),
    Key(1, ready),
  ], 0.42);

  static BeastPose dazed(double time) => BeastPose(
      pitch: sin(time * 5) * 5,
      neck: -4 + sin(time * 5 + 1) * 12,
      jaw: 0.4,
      fn: 20,
      fnLow: -20,
      hn: 34,
      hnLow: -46,
      tail: -30);

  static BeastPose run(double phase) {
    final s = sin(phase * 2 * pi), c = cos(phase * 2 * pi);
    return BeastPose(
      air: max(0, c * 5),
      pitch: s * 7,
      neck: 16,
      jaw: 0.35,
      fn: 50 * c + 10,
      fnLow: 46 * c - 14,
      ff: 50 * c + 24,
      ffLow: 46 * c,
      hn: -50 * c + 8,
      hnLow: -44 * c - 30,
      hf: -50 * c - 8,
      hfLow: -44 * c - 40,
      tail: -92,
    );
  }
}
