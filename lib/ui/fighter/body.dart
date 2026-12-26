import 'dart:math';
import 'dart:ui';

import 'beast.dart';
import 'clips.dart';
import 'look.dart';
import 'person.dart';
import 'rig.dart';

/// Things a body does once.
enum Motion {
  light,
  heavy,
  parry,
  dodge,
  hurt,
  hurtHard,
  die,
  dieBack,
  cheer,
  roar,
  command,
  stride,
  digIn,
  salute,
  crouch,
  stamp,
  unfurl,
  kick,
  dare,
  fling
}

/// How each origin does its small art, in the order of the knacks
/// in lib/data/arts.dart.
const knackMotions = [
  Motion.stride,
  Motion.digIn,
  Motion.salute,
  Motion.crouch,
  Motion.stamp,
  Motion.unfurl,
  Motion.kick,
  Motion.dare,
  Motion.fling,
];

/// Ways it stands until told otherwise.
enum Stance {
  ready,
  guard,
  windup,
  brace,
  feint,
  press,
  dazed,
  run,
  tired,
  walk
}

/// A body on the stage: plays motions, blends between them, and knows
/// where its middle and the end of its weapon are. Coordinates are art
/// pixels from its feet, as if it faced right.
abstract class Body<P> {
  Clip<P>? _clip;
  double _t = 0, _secs = 1;
  P? _from;
  double _blend = 1;
  P? _now;
  bool _holds = false;

  Stance _stance = Stance.ready;
  Stance get stance => _stance;
  set stance(Stance s) {
    if (s == _stance) return;
    _stance = s;
    if (_clip == null) _settle();
  }

  double time = Random().nextDouble() * 9;

  /// -1..1, how fast it is moving, for cloaks and hair.
  double drift = 0;

  /// 0..1: how badly hurt it looks.
  double tired = 0;

  Canvas2 get art;
  Offset get middle;
  Offset get mouth;
  Offset get tip;

  P mix(P a, P b, double t);
  Clip<P> clipFor(Motion m, int variant);
  P standing();
  void draw(P pose, {required bool shut, required bool shout});

  bool get busy => _clip != null && !(_holds && _t >= 1);

  /// Starts [m], to last [secs]; returns the seconds until its blow lands.
  double begin(Motion m, double secs, {int variant = 0}) {
    _settle();
    _clip = clipFor(m, variant);
    _t = 0;
    _secs = secs;
    _holds = m == Motion.die || m == Motion.dieBack || m == Motion.cheer;
    return _clip!.hit * secs;
  }

  static double hitAt(Body b, Motion m, double secs, {int variant = 0}) =>
      b.clipFor(m, variant).hit * secs;

  void _settle() {
    _from = _now;
    _blend = 0;
  }

  void update(double dt) {
    time += dt;
    final clip = _clip;
    if (clip != null) {
      _t += dt / _secs;
      if (_t >= 1 && !_holds) {
        _clip = null;
        _settle();
      }
    }
    _blend = min(1, _blend + dt / 0.085);
    final aim = _clip?.at(min(1, _t)) ?? standing();
    final from = _from;
    _now = _blend < 1 && from != null
        ? mix(from, aim, _blend * _blend * (3 - 2 * _blend))
        : aim;
  }

  bool shut = false, shout = false;
  void render() {
    final blink = (time % 3.7) < 0.11;
    draw(_now ?? standing(), shut: shut || blink, shout: shout);
  }

  /// The path of the weapon over the last moment of a swing, as pairs of
  /// (near the hand, the end), oldest first. Empty when nothing swings.
  List<(Offset, Offset)> trail() {
    final clip = _clip;
    if (clip == null || clip.hit <= 0) return const [];
    final a = max(clip.hit - 0.13, _t - 0.17), b = min(clip.hit + 0.13, _t);
    if (b <= a) return const [];
    return [
      for (var i = 0; i <= 36; i++) edge(clip.at(a + (b - a) * i / 36)),
    ];
  }

  (Offset, Offset) edge(P pose);
}

class PersonBody extends Body<Pose> {
  final Look look;
  late final painter = PersonPainter(look);
  late final moves = Moves.of(look.hold);
  PersonBody(this.look);

  @override
  Canvas2 get art => painter.art;
  @override
  Offset get middle =>
      Offset.lerp(painter.joints.chest, painter.joints.pelvis, 0.3)!;
  @override
  Offset get mouth => painter.joints.head + const Offset(4, 1);
  @override
  Offset get tip => look.hold == Hold.bow
      ? painter.joints.fHand + const Offset(4, 0)
      : painter.tip;

  @override
  Pose mix(Pose a, Pose b, double t) => Pose.lerp(a, b, t);

  @override
  Clip<Pose> clipFor(Motion m, int variant) => switch (m) {
        Motion.light => moves.attacks[variant % moves.attacks.length],
        Motion.heavy => moves.heavy,
        Motion.parry => moves.parry(),
        Motion.dodge => moves.dodge(),
        Motion.hurt => moves.hurt(),
        Motion.hurtHard => moves.hurt(hard: true),
        Motion.die => moves.die(),
        Motion.dieBack => moves.die(back: true),
        Motion.cheer => moves.cheer(),
        Motion.roar => moves.roar(),
        Motion.command => moves.command(),
        Motion.stride => moves.stride(),
        Motion.digIn => moves.digIn(),
        Motion.salute => moves.salute(),
        Motion.crouch => moves.crouch(),
        Motion.stamp => moves.stamp(),
        Motion.unfurl => moves.unfurl(),
        Motion.kick => moves.kick(),
        Motion.dare => moves.dare(),
        Motion.fling => moves.fling(),
      };

  @override
  Pose standing() {
    final base = switch (stance) {
      Stance.ready => moves.ready,
      Stance.guard || Stance.brace => moves.guard,
      Stance.windup =>
        moves.heavy.at(moves.heavy.hit - 0.1).copy(air: 0, charge: 0.7),
      Stance.press => moves.ready
          .copy(lean: moves.ready.lean + 9, nShin: -46, fThigh: 40, x: 2),
      Stance.feint => Pose.lerp(moves.ready, moves.attacks.last.at(0.36),
          0.25 + 0.25 * sin(time * 3.4)),
      Stance.dazed => moves.dazed(time),
      Stance.run => moves.run(time * 2.6),
      Stance.walk => moves.walk(time * 0.95),
      Stance.tired => moves.ready,
    };
    if (stance == Stance.run ||
        stance == Stance.walk ||
        stance == Stance.dazed) {
      return base;
    }
    return Moves.breathe(base, time, tired * 0.8);
  }

  @override
  void draw(Pose pose, {required bool shut, required bool shout}) {
    painter
      ..drift = drift
      ..time = time;
    painter.draw(pose, shut: shut, shout: shout);
  }

  @override
  (Offset, Offset) edge(Pose pose) {
    final j = Joints(pose, height: look.height, width: look.bulk);
    final d = Offset(sin(j.weapon), cos(j.weapon)) * look.height;
    return (
      j.nHand + d * (painter.reach * 0.35),
      j.nHand + d * painter.reach,
    );
  }
}

class BeastBody extends Body<BeastPose> {
  final BeastPainter painter;
  BeastBody(Pelt pelt) : painter = BeastPainter(pelt);

  @override
  Canvas2 get art => painter.art;
  @override
  Offset get middle => painter.middle;
  @override
  Offset get mouth => painter.mouth;
  @override
  Offset get tip => painter.mouth;

  @override
  BeastPose mix(BeastPose a, BeastPose b, double t) => BeastPose.lerp(a, b, t);

  @override
  Clip<BeastPose> clipFor(Motion m, int variant) => switch (m) {
        Motion.light => variant.isEven ? BeastMoves.bite : BeastMoves.claw,
        Motion.heavy => BeastMoves.pounce,
        Motion.die || Motion.dieBack => BeastMoves.die,
        Motion.roar ||
        Motion.cheer ||
        Motion.command ||
        Motion.stride ||
        Motion.digIn ||
        Motion.salute ||
        Motion.crouch ||
        Motion.stamp ||
        Motion.unfurl ||
        Motion.kick ||
        Motion.dare ||
        Motion.fling =>
          BeastMoves.howl,
        Motion.hurt ||
        Motion.hurtHard ||
        Motion.parry ||
        Motion.dodge =>
          BeastMoves.hurt,
      };

  @override
  BeastPose standing() => switch (stance) {
        Stance.windup => BeastMoves.pounce.at(0.5),
        Stance.dazed => BeastMoves.dazed(time),
        Stance.run || Stance.walk => BeastMoves.run(time * 2.4),
        Stance.press || Stance.feint || Stance.brace => BeastMoves.stalk(time),
        _ => BeastMoves.breathe(time, tired),
      };

  @override
  void draw(BeastPose pose, {required bool shut, required bool shout}) {
    painter.time = time;
    painter.draw(pose, shut: shut);
  }

  @override
  (Offset, Offset) edge(BeastPose pose) => (Offset.zero, Offset.zero);
  @override
  List<(Offset, Offset)> trail() => const [];
}
